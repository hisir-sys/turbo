#!/usr/bin/env python3
"""Download and inspect a publicly accessible video URL without login or cookies.

Requires yt-dlp, FFmpeg and FFprobe. OCR requires Tesseract.
Optional speech-to-text: install requirements-media.txt and pass --transcribe.
This tool rejects unknown hosts and never reads browser cookies.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from urllib.parse import urlsplit

from inspect_media import inspect, detect_scene_times
from extract_references import extract as extract_references, segments as parse_caption_segments
from render_report import render_markdown_report, render_html_report
from evidence_manifest import write_manifest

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
        if any(ord(character) < 32 for character in value):
            raise ValueError("The URL must not contain control characters.")
        raw = value.strip()
        if not raw or any(character.isspace() for character in raw):
            raise ValueError("The URL must not contain whitespace or control characters.")
        parsed = urlsplit(raw)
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


def validate_downloaded_video(path: Path) -> int:
    if not path.is_file():
        raise RuntimeError("The platform did not produce a local video file.")
    size = path.stat().st_size
    if size <= 0:
        raise RuntimeError("The downloaded media file is empty.")
    if size > MAX_FILESIZE_BYTES:
        raise RuntimeError(f"Downloaded media exceeds the {MAX_FILESIZE_BYTES // (1024 * 1024)} MB file-size limit.")
    return size


def download_public_video(url: str, output: Path, subtitle_languages: list[str] | None = None) -> tuple[Path, dict, list[Path]]:
    try:
        import yt_dlp
    except ImportError as exc:
        raise RuntimeError("Install URL-ingestion dependency: pip install -r requirements-ingest.txt") from exc

    output.mkdir(parents=True, exist_ok=True)
    subtitle_languages = subtitle_languages or ["en.*"]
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
        "writesubtitles": True,
        "writeautomaticsub": True,
        "subtitleslangs": subtitle_languages,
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
            raise RuntimeError("The video exceeds the 20-minute duration limit.")
        media_id = str(info.get("id") or "")
        if not media_id or not re.fullmatch(r"[A-Za-z0-9_-]{1,128}", media_id):
            raise RuntimeError("The platform returned an invalid media identifier.")
        prepared = Path(client.prepare_filename(info))
        if not prepared.is_file():
            merged = prepared.with_suffix(".mp4")
            if merged.is_file():
                prepared = merged
            else:
                excluded = {".json", ".vtt", ".srt", ".description", ".jpg", ".png"}
                possible = [p for p in output.glob(media_id + ".*")
                            if p.suffix.lower() not in excluded and p.is_file()]
                if not possible:
                    raise RuntimeError("Download finished without a recognizable video file.")
                prepared = max(possible, key=lambda p: p.stat().st_size)
    try:
        validate_downloaded_video(prepared)
    except RuntimeError:
        prepared.unlink(missing_ok=True)
        raise
    sidecars = sorted(p for p in output.glob(media_id + ".*") if p != prepared and p.is_file())
    return prepared, info, sidecars


def collect_reference_sources(info: dict, sidecars: list[Path], media_report: dict) -> tuple[list[dict], dict]:
    sources = []
    description = info.get("description") or ""
    if description:
        sources.append({
            "source_type": "post_description",
            "segments": [{"start_seconds": None, "end_seconds": None, "text": description}],
        })
    for subtitle_path in sidecars:
        if subtitle_path.suffix.lower() in {".vtt", ".srt"}:
            try:
                subtitle_text = subtitle_path.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            sources.append({
                "source_type": "subtitle",
                "file": str(subtitle_path),
                "segments": parse_caption_segments(subtitle_text),
            })
    transcript_rows = media_report.get("transcript", {}).get("segments", [])
    if transcript_rows:
        sources.append({"source_type": "speech_transcript", "segments": transcript_rows})
    for item in media_report.get("on_screen_text", []):
        if item.get("text"):
            sources.append({
                "source_type": "on_screen_ocr",
                "segments": [{
                    "start_seconds": item.get("timestamp_seconds"),
                    "end_seconds": None,
                    "text": item["text"],
                }],
            })
    combined = [segment for source in sources for segment in source["segments"] if segment.get("text")]
    return sources, extract_references(combined)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url", help="Public video URL")
    parser.add_argument("--output", type=Path, default=Path("reel-analysis"))
    parser.add_argument("--interval", type=float, default=1.5)
    parser.add_argument("--max-frames", type=int, default=240)
    parser.add_argument("--scene-threshold", type=float, default=0.35, help="Scene-change sensitivity (0.05-0.95); use 0 to disable")
    parser.add_argument("--transcribe", action="store_true")
    parser.add_argument("--subtitle-langs", default="en.*", help="Comma-separated subtitle language patterns (default: en.*; use all to request every available language)")
    parser.add_argument("--no-ocr", action="store_true", help="Skip Tesseract OCR to reduce processing time")
    parser.add_argument("--model", default="small")
    parser.add_argument("--device", choices=("cpu", "cuda"), default="cpu")
    args = parser.parse_args()

    try:
        url = validate_public_url(args.url)
        subtitle_languages = [item.strip() for item in args.subtitle_langs.split(",") if item.strip()]
        if not subtitle_languages:
            raise ValueError("--subtitle-langs must contain at least one language pattern.")
        video, info, sidecars = download_public_video(url, args.output / "source", subtitle_languages)
        scene_times = detect_scene_times(video, args.scene_threshold, args.max_frames) if args.scene_threshold > 0 else []
        media_report = inspect(
            video, args.output / "inspection", args.interval, args.max_frames,
            not args.no_ocr, args.transcribe, args.model, args.device, scene_times,
        )
        reference_sources, references = collect_reference_sources(info, sidecars, media_report)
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
            "comment_count": info.get("comment_count"),
            "platform_tags": info.get("tags") or [],
            "categories": info.get("categories") or [],
            "frame_sampling": {
                "interval_seconds": args.interval,
                "max_frames": args.max_frames,
                "scene_threshold": args.scene_threshold,
                "sampled_frame_count": len(media_report.get("frames") or []),
                "scene_change_count": len(scene_times),
                "ocr_enabled": not args.no_ocr,
                "transcription_enabled": args.transcribe,
            },
            "download_limits": {
                "max_duration_seconds": MAX_DURATION_SECONDS,
                "max_file_size_bytes": MAX_FILESIZE_BYTES,
                "cookies_or_browser_session_used": False,
            },
            "media_file": str(video),
            "sidecar_files": [str(p) for p in sidecars],
            "reference_sources": reference_sources,
            "extracted_references": references,
            "subtitles": [str(p) for p in sidecars if p.suffix.lower() in {".vtt", ".srt"}],
        }
        args.output.mkdir(parents=True, exist_ok=True)
        (args.output / "source-metadata.json").write_text(
            json.dumps(metadata, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        (args.output / "ingestion-report.json").write_text(
            json.dumps({"source": metadata, "inspection": media_report}, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        combined_report = {"source": metadata, "inspection": media_report}
        (args.output / "report.md").write_text(render_markdown_report(combined_report), encoding="utf-8")
        (args.output / "report.html").write_text(render_html_report(combined_report, args.output), encoding="utf-8")
        manifest_path = write_manifest(args.output)
        print(json.dumps({
            "status": "complete",
            "output": str(args.output.resolve()),
            "evidence_manifest": str(manifest_path),
            "title": metadata["title"],
            "frames": len(media_report["frames"]),
            "audio_extracted": media_report["audio"] is not None,
            "subtitle_files": len(metadata["subtitles"]),
            "links": len(references["links"]),
            "mentions": len(references["account_mentions"]),
            "hashtags": len(references["hashtags"]),
            "transcript_status": media_report["transcript"]["status"],
        }, ensure_ascii=False, indent=2))
        return 0
    except (OSError, ValueError, RuntimeError, Exception) as exc:
        print(f"Public video inspection failed: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
