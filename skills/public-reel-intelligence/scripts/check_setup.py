#!/usr/bin/env python3
"""Check local prerequisites for public video ingestion without contacting platforms."""
from __future__ import annotations

import argparse
import importlib.metadata
import json
import shutil
import sys


def inspect_setup(require_transcription: bool = False) -> dict:
    checks = []

    def add(name: str, available: bool, detail: str, required: bool) -> None:
        checks.append({
            "name": name,
            "status": "ok" if available else ("missing" if required else "optional_missing"),
            "required": required,
            "detail": detail,
        })

    add("Python", sys.version_info >= (3, 10), sys.version.split()[0] + " (requires 3.10+)", True)

    try:
        version = importlib.metadata.version("yt-dlp")
        add("yt-dlp", True, version, True)
    except importlib.metadata.PackageNotFoundError:
        add("yt-dlp", False, "Install with: python -m pip install -r requirements-ingest.txt", True)

    for command in ("ffmpeg", "ffprobe"):
        path = shutil.which(command)
        add(command, path is not None, path or "Install FFmpeg and ensure this command is on PATH.", True)

    tesseract = shutil.which("tesseract")
    add("Tesseract", tesseract is not None, tesseract or "Optional: install Tesseract for OCR.", False)

    try:
        version = importlib.metadata.version("faster-whisper")
        add("faster-whisper", True, version, require_transcription)
    except importlib.metadata.PackageNotFoundError:
        add(
            "faster-whisper",
            False,
            "Optional: install with: python -m pip install -r requirements-media.txt",
            require_transcription,
        )

    required_missing = any(item["required"] and item["status"] != "ok" for item in checks)
    return {"ready": not required_missing, "checks": checks}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true", help="Print machine-readable JSON.")
    parser.add_argument(
        "--require-transcription",
        action="store_true",
        help="Treat faster-whisper as a required dependency.",
    )
    args = parser.parse_args()
    result = inspect_setup(args.require_transcription)

    if args.json:
        print(json.dumps(result, indent=2))
    else:
        for item in result["checks"]:
            label = item["status"].upper().replace("_", " ")
            print(f"[{label}] {item['name']}: {item['detail']}")
        print("Setup ready." if result["ready"] else "Setup incomplete: install the missing required dependencies.")

    return 0 if result["ready"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
