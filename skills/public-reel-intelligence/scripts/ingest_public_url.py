#!/usr/bin/env python3
"""Download and inspect a publicly accessible video URL without login or cookies.

Requires yt-dlp, FFmpeg and FFprobe. Optional OCR requires Tesseract.
Optional speech-to-text: install requirements-media.txt and pass --transcribe.
This tool deliberately rejects unknown hosts and never reads browser cookies.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from urllib.parse import urlsplit

from inspect_media import inspect\nfrom extract_references import extract as extract_references, segments as parse_caption_segments

ALLOWED_HOSTS = {
    "youtube.com", "youtu.be", "youtube-nocookie.com",
    "instagram.com", "tiktok.com", "facebook.com", "fb.watch",
    "vimeo.com", "dailymotion.com",
}
MAX_DURATION_SECONDS = 20 * 60
MAX_FILESIZE_BYTES = 250 * 1024 * 1024


def validate_public_url(value: str) -> str:
    """Accept only HTTP(S) URLs on explicitly supported public video domains."""
    try:
        parsed = urlsplit(value.strip())
        host = (parsed.hostname or "").lower().rstrip(".")
        if parsed.scheme.lower() not in {"http", "https"}:
            raise ValueError("Only HTTP(S) public video URLs are accepted.")
        if parsed.username or parsed.password:
            raise ValueError("URLs containing embedded credentials are not accepted.")
        if not host or not any(host == allowed or host.endswith("." + allowed) for allowed in ALLOWED_HOSTS):
            raise ValueError("Unsupported host. Supported public hosts: " + ", ".join(sorted(ALLOWED_HOSTS)))
        if parsed.port not in (None, 80, 443):
            raise ValueError("Non-standard URL ports are not accepted.")
        if not parsed.path or parsed.path == "/":
            raise ValueError("The URL does not identify a specific video.")
        return value.strip()
    except ValueError:
        raise
    except Exception as exc:
        raise ValueError("Malformed video URL.") from exc


def download_public_video(url: str, output: Path) -> tuple[Path, dict, list[Path]]:
    try:
        import yt_dlp
    except ImportError as exc:
        raise RuntimeError("Install the URL-ingestion dependency: pip install -r requirements-ingest.txt") from exc

    output.mkdir(parents=True, exist_ok=True)
    options = {
        "outtmpl": str(output / "%(id)s.%(ext)s"),
        "format": "bestvideo*+bestaudio/best",
        "merge_output_format": "mp4",
        "noplaylist": True,
        "no_warnings": True,
        "quiet": True,
        "no_color": True,
        "cachedir": False,
        "cookiefile": None,
        "cookiesfrombrowser": None,
        "ignoreerrors": False,
        "max_filesize": MAX_FILESIZE_BYTES,
        "match_filter": yt_dlp.utils.match_filter_func(
            f"duration <= {MAX_DURATION_SECONDS}"
        ),
        "writesubtitles": True,
        "writeautomaticsub": True,
        "subtitleslangs": ["all"],
        "subtitlesformat": "vtt/best",
        "writedescription": True,
        "writeinfojson": True,
        "overwrites": True,
        "retries": 2,
        "fragment_retries": 2,
        "extractor_retries": 1,
        "socket_timeout": 20,
    }
    with yt_dlp.YoutubeDL(options) as client:
        info = client.extract_info(url, download=True)
        if not info:
            raise RuntimeError("The public page did not expose downloadable media.")
        if info.get("is_live"):
            raise RuntimeError("Live streams are not supported by this offline inspection workflow.")
        if info.get("duration") and info["duration"] > MAX_DURATION_SECONDS:
            raise RuntimeError("The video exceeds the 20-minute safety limit.")
        media_id = str(info.get("id") or "")
        if not media_id or not re.fullmatch(r"[A-Za-z0-9_-]{1,128}", media_id):
            raise RuntimeError("The platform returned an invalid media identifier.")
        prepared = client.prepare_filename(info)
        candidate = Path(prepared)
        if not candidate.is_file():
            merged = candidate.with_suffix(".mp4")
            if merged.is_file():
                candidate = merged
            else:
                possible = [p for p in output.glob(media_id + ".*")
                            if p.suffix.lower() not in {".json", ".vtt", ".srt", ".description", ".jpg", ".png"}]
                if not possible:
                    raise RuntimeError("The download completed without a recognizable video file.")
                candidate = max(possible, key=lambda p: p.stat().st_size)
    sidecars = sorted(p for p in output.glob(media_id + ".*")
                      if p != candidate and p.is_file())
    return candidate, info, sidecars


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url", help="Public video URL")
    parser.add_argument("--output", type=Path, default=Path("reel-analysis"))
    parser.add_argument("--interval", type=float, default=1.5)
    parser.add_argument("--max-frames", type=int, default=240)
    parser.add_argument("--transcribe", action="store_true")
    parser.add_argument("--model", default="small")
    parser.add_argument("--device", choices=("cpu", "cuda"), default="cpu")
    args = parser.parse_args()

    try:
        url = validate_public_url(args.url)
        video, info, sidecars = download_public_video(url, args.output / "source")
        media_report = inspect(
            video, args.output / "inspection", args.interval, args.max_frames,
            True, args.transcribe, args.model, args.device,
        )
        reference_sources = []
        description = info.get("description") or ""
        if description:
            reference_sources.append({
                "source_type": "post_description",
                "segments": [{"start_seconds": None, "end_seconds": None, "text": description}],
            })
        for subtitle_path in sidecars:
            if subtitle_path.suffix.lower() in {".vtt", ".srt"}:
                try:
                    subtitle_text = subtitle_path.read_text(encoding="utf-8", errors="replace")
                    reference_sources.append({
                        "source_type": "subtitle",
                        "file": str(subtitle_path),
                        "segments": parse_caption_segments(subtitle_text),
                    })
                except OSError:
                    continue
        transcript_rows = media_report.get("transcript", {}).get("segments", [])
        if transcript_rows:
            reference_sources.append({"source_type": "speech_transcript", "segments": transcript_rows})
        for item in media_report.get("on_screen_text", []):
            reference_sources.append({
                "source_type": "on_screen_ocr",
                "segments": [{"start_seconds": item.get("timestamp_seconds"),
                              "end_seconds": None, "text": item.get("text", "")}],
            })
        combined_segments = []
        for source in reference_sources:
            for segment in source["segments"]:
                if segment.get("text"):
                    combined_segments.append(segment)
        extracted_references = extract_references(combined_segments)
        metadata = {
            "original_url": url,
            "canonical_url": info.get("webpage_url"),
            "platform": info.get("extractor_key") or info.get("extractor"),
            "title": info.get("title"),
            "creator": info.get("uploader"),
            "creator_handle": info.get("uploader_id"),
            "upload_date": info.get("upload_date"),
            "duration_seconds": info.get("duration"),
            "description": info.get("description"),
            "view_count": info.get("view_count"),
            "like_count": info.get("like_count"),
            "comment_count": info.get("comment_count"),\n            "platform_tags": info.get("tags") or [],\n            "categories": info.get("categories") or [],
            "media_file": str(video),
            "sidecar_files": [str(p) for p in sidecars],\n            "reference_sources": reference_sources,\n            "extracted_references": extracted_references,
            "subtitles": [str(p) for p in sidecars if p.suffix.lower() in {".vtt", ".srt"}],
        }
        (args.output / "source-metadata.json").write_text(
            json.dumps(metadata, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        (args.output / "ingestion-report.json").write_text(
            json.dumps({"source": metadata, "inspection": media_report}, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        print(json.dumps({
            "status": "complete",
            "output": str(args.output.resolve()),
            "title": metadata["title"],
            "frames": len(media_report["frames"]),
            "audio_extracted": media_report["audio"] is not None,
            "subtitle_files": len(metadata["subtitles"]),
            "transcript_status": media_report["transcript"]["status"],
        }, ensure_ascii=False, indent=2))
        return 0
    except (OSError, ValueError, RuntimeError, Exception) as exc:
        print(f"Public video inspection failed: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
