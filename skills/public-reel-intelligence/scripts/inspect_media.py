#!/usr/bin/env python3
"""Inspect a user-provided video file: metadata, sampled frames, audio, OCR and optional speech transcript.

This utility is deliberately local-only. It does not accept URLs or download videos.
Requires ffmpeg and ffprobe. OCR requires the tesseract executable.
Speech transcription is optional: pip install -r requirements-media.txt
"""
from __future__ import annotations

import argparse
import json
import math
import re
import shutil
import subprocess
import sys
from pathlib import Path\nfrom evidence_manifest import write_manifest


def run(command: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run(command, check=True, capture_output=True, text=True)


def probe_media(source: Path) -> dict:
    raw = run([
        "ffprobe", "-v", "error", "-show_format", "-show_streams",
        "-of", "json", str(source),
    ]).stdout
    data = json.loads(raw)
    streams = data.get("streams", [])
    video = next((s for s in streams if s.get("codec_type") == "video"), {})
    audio = next((s for s in streams if s.get("codec_type") == "audio"), {})
    duration = float(data.get("format", {}).get("duration") or video.get("duration") or 0)
    return {
        "filename": source.name,
        "format": data.get("format", {}).get("format_name"),
        "duration_seconds": duration,
        "size_bytes": source.stat().st_size,
        "video": {k: video.get(k) for k in ("codec_name", "width", "height", "avg_frame_rate", "pix_fmt") if video.get(k) is not None},
        "audio": {k: audio.get(k) for k in ("codec_name", "sample_rate", "channels", "channel_layout") if audio.get(k) is not None},
    }


def validate_video_metadata(metadata: dict) -> dict:
    video = metadata.get("video") or {}
    if not video:
        raise ValueError("The supplied file does not contain a video stream.")
    width, height = video.get("width"), video.get("height")
    if not isinstance(width, int) or not isinstance(height, int) or width <= 0 or height <= 0:
        raise ValueError("The video stream has invalid frame dimensions.")
    duration = metadata.get("duration_seconds")
    if not isinstance(duration, (int, float)) or not math.isfinite(duration) or duration <= 0:
        raise ValueError("The video stream has an invalid or unknown duration.")
    return metadata


def sample_times(duration: float, interval: float, maximum: int) -> list[float]:
    if not math.isfinite(duration) or duration <= 0:
        return []
    if not math.isfinite(interval) or interval <= 0:
        raise ValueError("Frame interval must be a positive number")
    if maximum < 1:
        raise ValueError("Maximum frame count must be at least one")
    count = min(maximum, max(1, math.ceil(duration / interval)))
    if count == 1:
        return [0.0]
    # Evenly distribute samples across the complete clip, including its beginning.
    return [round(i * duration / count, 3) for i in range(count)]



def detect_scene_times(source: Path, threshold: float = 0.35, maximum: int = 120) -> list[float]:
    """Detect approximate scene boundaries with FFmpeg's scene-change filter."""
    if not math.isfinite(threshold) or not 0.05 <= threshold <= 0.95:
        raise ValueError("Scene threshold must be between 0.05 and 0.95")
    if maximum < 1:
        raise ValueError("Maximum scene count must be at least one")
    command = [
        "ffmpeg", "-hide_banner", "-i", str(source), "-an",
        "-vf", f"select='gt(scene,{threshold})',showinfo",
        "-vsync", "vfr", "-f", "null", "-",
    ]
    completed = subprocess.run(command, check=False, capture_output=True, text=True)
    if completed.returncode not in (0, 1):
        raise RuntimeError("FFmpeg scene detection failed: " + completed.stderr[-1200:])
    found = []
    for match in re.finditer(r"pts_time:([0-9]+(?:\.[0-9]+)?)", completed.stderr):
        timestamp = float(match.group(1))
        if math.isfinite(timestamp) and timestamp >= 0:
            found.append(round(timestamp, 3))
    return found[:maximum]


def combine_frame_times(duration: float, interval: float, maximum: int,
                        scene_times: list[float] | None = None) -> list[float]:
    """Combine periodic coverage with scene boundaries under a strict frame cap."""
    regular = sample_times(duration, interval, maximum)
    candidates = sorted(set(regular + [t for t in (scene_times or []) if 0 <= t < duration]))
    if len(candidates) <= maximum:
        return candidates
    if maximum == 1:
        return [candidates[0]]
    indexes = [round(i * (len(candidates) - 1) / (maximum - 1)) for i in range(maximum)]
    return [candidates[i] for i in indexes]


def extract_frames(source: Path, directory: Path, times: list[float]) -> list[dict]:
    directory.mkdir(parents=True, exist_ok=True)
    frames = []
    for index, timestamp in enumerate(times, start=1):
        target = directory / f"frame-{index:04d}-{timestamp:09.3f}s.jpg"
        run([
            "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
            "-ss", f"{timestamp:.3f}", "-i", str(source), "-frames:v", "1",
            "-vf", "scale='min(1280,iw)':-2", "-q:v", "3", str(target),
        ])
        if target.exists() and target.stat().st_size:
            frames.append({"timestamp_seconds": timestamp, "file": str(target)})
    return frames


def extract_audio(source: Path, target: Path) -> dict:
    target.parent.mkdir(parents=True, exist_ok=True)
    run([
        "ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(source),
        "-vn", "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", str(target),
    ])
    return {"file": str(target), "sample_rate": 16000, "channels": 1}


def ocr_frames(frames: list[dict]) -> list[dict]:
    if not shutil.which("tesseract"):
        return []
    results = []
    for frame in frames:
        completed = subprocess.run(
            ["tesseract", frame["file"], "stdout", "--psm", "6"],
            check=False, capture_output=True, text=True,
        )
        if completed.returncode == 0 and completed.stdout.strip():
            results.append({
                "timestamp_seconds": frame["timestamp_seconds"],
                "text": completed.stdout.strip(),
                "source_frame": frame["file"],
            })
    return results


def transcribe_audio(audio_path: Path, model_name: str, device: str) -> dict:
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        return {"status": "skipped", "reason": "Install optional dependencies from requirements-media.txt"}
    model = WhisperModel(model_name, device=device, compute_type="int8" if device == "cpu" else "default")
    segments, info = model.transcribe(str(audio_path), vad_filter=True, beam_size=5)
    rows = [
        {"start_seconds": round(segment.start, 3), "end_seconds": round(segment.end, 3),
         "text": segment.text.strip()}
        for segment in segments
    ]
    return {
        "status": "complete",
        "language": info.language,
        "language_probability": round(info.language_probability, 4),
        "segments": rows,
    }


def inspect(source: Path, output: Path, interval: float, maximum: int,
            do_ocr: bool, do_transcribe: bool, model_name: str, device: str,
            scene_times: list[float] | None = None) -> dict:
    if not source.is_file():
        raise FileNotFoundError(f"Video file does not exist: {source}")
    if shutil.which("ffmpeg") is None or shutil.which("ffprobe") is None:
        raise RuntimeError("ffmpeg and ffprobe must both be installed and available on PATH")
    output.mkdir(parents=True, exist_ok=True)
    metadata = validate_video_metadata(probe_media(source))
    frames = extract_frames(source, output / "frames", combine_frame_times(metadata["duration_seconds"], interval, maximum, scene_times))
    audio_path = output / "audio-16khz-mono.wav"
    audio = extract_audio(source, audio_path) if metadata["audio"] else None
    on_screen_text = ocr_frames(frames) if do_ocr else []
    transcript = (
        transcribe_audio(audio_path, model_name, device)
        if do_transcribe and audio else
        {"status": "not_requested" if not do_transcribe else "no_audio_stream"}
    )
    report = {
        "input_file": str(source.resolve()),
        "metadata": metadata,
        "frames": frames,
        "scene_change_timestamps_seconds": scene_times or [],
        "audio": audio,
        "on_screen_text": on_screen_text,
        "transcript": transcript,
        "notes": [
            "Frames combine periodic samples with scene-change samples when enabled; very brief events can still be missed.",
            "OCR and speech recognition can make mistakes; verify important names and URLs against the source.",
            "No network access or video downloading is performed by this utility.",
        ],
    }
    (output / "media-report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if transcript.get("status") == "complete":
        (output / "transcript.txt").write_text(
            "\n".join(f"[{row['start_seconds']:.3f}s] {row['text']}" for row in transcript["segments"]) + "\n",
            encoding="utf-8",
        )
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("video", type=Path, help="Local video file supplied by the user")
    parser.add_argument("--output", type=Path, default=Path("video-analysis"))
    parser.add_argument("--interval", type=float, default=2.0, help="Seconds between sampled frames")
    parser.add_argument("--max-frames", type=int, default=180)
    parser.add_argument("--scene-threshold", type=float, default=0.35, help="Scene-change sensitivity (0.05-0.95); use 0 to disable")
    parser.add_argument("--no-ocr", action="store_true")
    parser.add_argument("--transcribe", action="store_true", help="Use optional faster-whisper model")
    parser.add_argument("--model", default="small")
    parser.add_argument("--device", choices=("cpu", "cuda"), default="cpu")
    args = parser.parse_args()
    try:
        scene_times = detect_scene_times(args.video, args.scene_threshold, args.max_frames) if args.scene_threshold > 0 else []
        report = inspect(args.video, args.output, args.interval, args.max_frames,
                         not args.no_ocr, args.transcribe, args.model, args.device, scene_times)
    except (OSError, ValueError, RuntimeError, subprocess.CalledProcessError) as exc:
        print(f"Media inspection failed: {exc}", file=sys.stderr)
        return 2
    print(json.dumps({
        "report": str(args.output / "media-report.json"),
        "frames_extracted": len(report["frames"]),
        "audio_extracted": report["audio"] is not None,
        "ocr_items": len(report["on_screen_text"]),
        "transcript_status": report["transcript"]["status"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
