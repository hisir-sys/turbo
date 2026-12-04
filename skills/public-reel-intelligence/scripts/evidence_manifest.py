#!/usr/bin/env python3
"""Create a SHA-256 inventory for the files produced by a video analysis."""
from __future__ import annotations

import argparse
import hashlib
import json
import mimetypes
from datetime import datetime, timezone
from pathlib import Path

MANIFEST_NAME = "evidence-manifest.json"
CHUNK_SIZE = 1024 * 1024


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(CHUNK_SIZE), b""):
            digest.update(chunk)
    return digest.hexdigest()


def evidence_kind(path: Path) -> str:
    name = path.name.lower()
    suffix = path.suffix.lower()
    if name.startswith("frame-"):
        return "video_frame"
    if suffix in {".mp4", ".mov", ".mkv", ".webm"}:
        return "source_video"
    if suffix in {".wav", ".mp3", ".m4a", ".aac"}:
        return "audio"
    if suffix in {".vtt", ".srt"}:
        return "subtitle"
    if suffix in {".json", ".md", ".html", ".txt"}:
        return "report_or_metadata"
    return "supporting_file"


def _display_path(path: Path, root: Path) -> str:
    try:
        return path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return "external/" + path.name


def build_manifest(root: Path, additional_files=()) -> dict:
    root = root.resolve()
    candidates = set()
    if root.exists():
        candidates.update(path for path in root.rglob("*") if path.is_file() and not path.is_symlink())
    candidates.update(Path(path).resolve() for path in additional_files if Path(path).is_file())
    rows = []
    for path in sorted(candidates, key=lambda item: _display_path(item, root)):
        if path.name == MANIFEST_NAME:
            continue
        rows.append({
            "path": _display_path(path, root),
            "kind": evidence_kind(path),
            "size_bytes": path.stat().st_size,
            "sha256": sha256_file(path),
            "media_type": mimetypes.guess_type(path.name)[0] or "application/octet-stream",
        })
    return {
        "schema_version": 1,
        "algorithm": "sha256",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "file_count": len(rows),
        "total_bytes": sum(row["size_bytes"] for row in rows),
        "files": rows,
    }


def write_manifest(root: Path, additional_files=()) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    target = root / MANIFEST_NAME
    payload = build_manifest(root, additional_files)
    target.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return target


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    target = write_manifest(args.directory)
    print(target)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
