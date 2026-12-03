#!/usr/bin/env python3
"""Render a machine-readable ingestion report as a readable Markdown dossier."""
from __future__ import annotations
import argparse
import json
from pathlib import Path


def timestamp(value):
    if value is None:
        return "timestamp unavailable"
    seconds = max(0, int(float(value)))
    hours, remainder = divmod(seconds, 3600)
    minutes, secs = divmod(remainder, 60)
    return f"{hours:02d}:{minutes:02d}:{secs:02d}" if hours else f"{minutes:02d}:{secs:02d}"


def _timeline(report: dict) -> list[tuple[float, str, str]]:
    """Merge timestamped transcript, OCR, links, and frame evidence."""
    source = report.get("source", {})
    media = report.get("inspection", {})
    rows = []
    transcript = media.get("transcript", {}).get("segments", [])
    for item in transcript:
        value = item.get("start_seconds")
        if value is not None:
            rows.append((float(value), "Speech", str(item.get("text") or "")))
    for item in media.get("on_screen_text", []):
        value = item.get("timestamp_seconds")
        if value is not None:
            rows.append((float(value), "On-screen text", str(item.get("text") or "")))
    for item in media.get("frames", []):
        value = item.get("timestamp_seconds")
        if value is not None:
            rows.append((float(value), "Frame", str(item.get("file") or "Frame sampled")))
    references = source.get("extracted_references") or {}
    for item in references.get("links", []):
        value = item.get("timestamp_seconds")
        if value is not None:
            rows.append((float(value), "Link", str(item.get("url") or "")))
    return sorted(rows, key=lambda row: (row[0], row[1]))


def render_markdown_report(report: dict) -> str:
    source = report.get("source", {})
    media = report.get("inspection", {})
    metadata = media.get("metadata", {})
    transcript = media.get("transcript", {})
    references = source.get("extracted_references") or {}
    lines = [
        "# Public Video Intelligence Report", "",
        "## Executive summary", "",
        "- **Title:** " + str(source.get("title") or "Not available"),
        "- **Platform:** " + str(source.get("platform") or "Not available"),
        "- **Creator:** " + str(source.get("creator") or "Not available"),
        "- **Handle:** " + str(source.get("creator_handle") or "Not available"),
        "- **Duration:** " + str(source.get("duration_seconds") or "Not available") + " seconds",
        "- **Original URL:** " + str(source.get("original_url") or "Not available"),
        "- **Canonical URL:** " + str(source.get("canonical_url") or "Not available"),
        "", "## Source metadata", "",
        "- **Published:** " + str(source.get("upload_date") or "Not available"),
        "- **Views / likes / comments:** " + " / ".join(str(source.get(k)) for k in ("view_count", "like_count", "comment_count")),
        "- **Description:** " + str(source.get("description") or "Not available"),
        "- **Platform tags:** " + (", ".join(source.get("platform_tags") or []) or "None exposed"),
        "", "## Media inspection", "",
        "- **Resolution:** " + str(metadata.get("video", {}).get("width", "?")) + " × " + str(metadata.get("video", {}).get("height", "?")),
        "- **Frames sampled:** " + str(len(media.get("frames") or [])),
        "- **Audio extracted:** " + ("Yes" if media.get("audio") else "No audio stream"),
        "- **Transcript status:** " + str(transcript.get("status") or "unavailable"),
        "- **Detected language:** " + str(transcript.get("language") or "Not available"),
        "", "## Extracted links", "",
    ]
    links = references.get("links", [])
    lines.extend([
        "- " + str(item.get("url")) + " — " + str(item.get("context") or "") +
        " (" + str(item.get("source_type") or "source unknown") + "; " +
        timestamp(item.get("timestamp_seconds")) + ")"
        for item in links
    ] or ["No links found in inspected sources."])
    lines.extend(["", "## Hashtags", "", ", ".join(references.get("hashtags", [])) or "None found.",
                  "", "## Account mentions", "", ", ".join(references.get("account_mentions", [])) or "None found.",
                  "", "## On-screen text (OCR)", ""])
    ocr = media.get("on_screen_text", [])
    lines.extend([
        "- **" + timestamp(item.get("timestamp_seconds")) + ":** " + str(item.get("text"))
        for item in ocr
    ] or ["No OCR text returned."])
    lines.extend(["", "## Speech transcript", ""])
    segments = transcript.get("segments", [])
    lines.extend([
        "- **" + timestamp(item.get("start_seconds")) + ":** " + str(item.get("text"))
        for item in segments
    ] or ["Transcript unavailable: " + str(transcript.get("reason") or transcript.get("status") or "not supplied") + "."])
    lines.extend(["", "## Timestamped frame index", ""])
    lines.extend([
        "- **" + timestamp(item.get("timestamp_seconds")) + ":** " + str(item.get("file"))
        for item in media.get("frames", [])
    ] or ["No frames extracted."])

    lines.extend(["", "## Combined evidence timeline", ""])
    timeline = _timeline(report)
    lines.extend([
        "- **" + timestamp(seconds) + " · " + kind + ":** " + detail
        for seconds, kind, detail in timeline
    ] or ["No timestamped transcript, OCR, link, or frame evidence was available."])

    lines.extend(["", "## Commands and calls to action", ""])
    actions = source.get("commands_and_calls_to_action") or source.get("claims_and_ctas") or []
    lines.extend([
        "- " + str(item.get("summary") or item.get("text") or item)
        + (" — " + timestamp(item.get("timestamp_seconds")) if isinstance(item, dict) and item.get("timestamp_seconds") is not None else "")
        for item in actions
    ] or ["No separately classified commands or calls to action were supplied."])

    lines.extend(["", "## Public comments", ""])
    comments = source.get("public_comments") or []
    lines.extend([
        "- " + str(item.get("author_handle") or "Public commenter") + ": "
        + str(item.get("text_summary") or item.get("summary") or "Comment summary unavailable")
        for item in comments
    ] or ["No public comments were supplied for analysis."])

    lines.extend(["", "## Source inventory", ""])
    source_inventory = source.get("reference_sources") or []
    lines.extend([
        "- **" + str(item.get("source_type") or "Source") + ":** "
        + str(len(item.get("segments") or [])) + " segment(s)"
        + (" — " + str(item.get("file")) if item.get("file") else "")
        for item in source_inventory
    ] or ["No detailed source inventory was supplied."])

    lines.extend(["", "## Limitations and verification", ""])
    lines.extend(["- " + str(note) for note in media.get("notes", [])])
    lines.extend([
        "- A detected URL is mentioned content, not an endorsement or proof that the destination is safe.",
        "- OCR and speech recognition are machine-generated and may contain errors; verify important details against the source.",
        "- Only information actually exposed by the public page and downloaded media is included.", ""
    ])
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path, help="ingestion-report.json")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    data = json.loads(args.report.read_text(encoding="utf-8"))
    target = args.output or args.report.with_name("report.md")
    target.write_text(render_markdown_report(data), encoding="utf-8")
    print(target)


if __name__ == "__main__":
    main()
