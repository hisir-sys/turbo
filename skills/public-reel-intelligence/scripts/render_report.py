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


def _display_values(items) -> list[str]:
    """Accept both legacy string references and timestamped extractor objects."""
    values = []
    for item in items or []:
        if isinstance(item, dict):
            value = item.get("value") or item.get("normalized_url") or item.get("raw_url") or item.get("url")
        else:
            value = item
        if value is not None and str(value).strip():
            values.append(str(value))
    return values


def _link_value(item: dict) -> str:
    return str(item.get("normalized_url") or item.get("url") or item.get("raw_url") or "")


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
            rows.append((float(value), "Link", _link_value(item)))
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
        "- **Frame sampling:** " + str(source.get("frame_sampling", {}).get("sampled_frame_count", len(media.get("frames") or []))) + " frames; interval " + str(source.get("frame_sampling", {}).get("interval_seconds", "not recorded")) + " seconds; scene changes " + str(source.get("frame_sampling", {}).get("scene_change_count", len(media.get("scene_change_timestamps_seconds") or []))),
        "- **Detected language:** " + str(transcript.get("language") or "Not available"),
        "", "## Extracted links", "",
    ]
    links = references.get("links", [])
    lines.extend([
        "- " + _link_value(item) + " — " + str(item.get("context") or "") +
        " (" + str(item.get("source_type") or "source unknown") + "; " +
        timestamp(item.get("timestamp_seconds")) + ")"
        for item in links
    ] or ["No links found in inspected sources."])
    lines.extend(["", "## Hashtags", "", ", ".join(_display_values(references.get("hashtags", []))) or "None found.",
                  "", "## Account mentions", "", ", ".join(_display_values(references.get("account_mentions", []))) or "None found.",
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



def render_html_report(report: dict, report_dir: Path) -> str:
    """Create a self-contained, offline HTML dossier with local frame previews."""
    import html
    import os

    source = report.get("source", {})
    media = report.get("inspection", {})
    metadata = media.get("metadata", {})
    esc = lambda value: html.escape(str(value if value is not None else ""), quote=True)
    title = esc(source.get("title") or "Public Video Intelligence Report")
    cards = []
    for frame in media.get("frames", []):
        if not frame.get("file"):
            continue
        frame_path = Path(str(frame["file"]))
        if not frame_path:
            continue
        try:
            relative = os.path.relpath(frame_path, report_dir)
        except ValueError:
            relative = str(frame_path)
        cards.append(
            '<figure><img loading="lazy" src="' + esc(relative) + '" alt="Frame at '
            + esc(timestamp(frame.get("timestamp_seconds"))) + '"><figcaption>'
            + esc(timestamp(frame.get("timestamp_seconds"))) + ' · ' + esc(frame_path.name)
            + '</figcaption></figure>'
        )
    transcript = media.get("transcript", {}).get("segments", [])
    transcript_html = "".join(
        '<li><time>' + esc(timestamp(row.get("start_seconds"))) + '</time> '
        + esc(row.get("text")) + '</li>' for row in transcript
    ) or "<li>Transcript unavailable.</li>"
    ocr_html = "".join(
        '<li><time>' + esc(timestamp(row.get("timestamp_seconds"))) + '</time> '
        + esc(row.get("text")) + '</li>' for row in media.get("on_screen_text", [])
    ) or "<li>No OCR text returned.</li>"
    timeline_html = "".join(
        '<li><time>' + esc(timestamp(seconds)) + '</time><strong>' + esc(kind)
        + '</strong> ' + esc(detail) + '</li>'
        for seconds, kind, detail in _timeline(report)
    ) or "<li>No timestamped evidence available.</li>"
    references = source.get("extracted_references") or {}
    links_html = []
    for item in references.get("links", []):
        url = _link_value(item)
        safe_link = '<a rel="noreferrer noopener" href="' + esc(url) + '">' + esc(url) + '</a>' if url.startswith(("https://", "http://")) else esc(url)
        links_html.append('<li>' + safe_link + ' — ' + esc(item.get("context") or "") + ' <small>' + esc(item.get("source_type") or "source unknown") + ' · ' + esc(timestamp(item.get("timestamp_seconds"))) + '</small></li>')
    links_html = "".join(links_html) or "<li>No links found.</li>"
    hashtags_html = "".join('<li>' + esc(value) + '</li>' for value in _display_values(references.get("hashtags", []))) or "<li>No hashtags found.</li>"
    mentions_html = "".join('<li>' + esc(value) + '</li>' for value in _display_values(references.get("account_mentions", []))) or "<li>No account mentions found.</li>"
    actions = source.get("commands_and_calls_to_action") or source.get("claims_and_ctas") or []
    actions_html = "".join('<li>' + esc(item.get("summary") or item.get("text") or item) + ((' · ' + esc(timestamp(item.get("timestamp_seconds")))) if isinstance(item, dict) and item.get("timestamp_seconds") is not None else '') + '</li>' for item in actions) or "<li>No separately classified calls to action.</li>"
    comments_html = "".join('<li><strong>' + esc(item.get("author_handle") or "Public commenter") + ':</strong> ' + esc(item.get("text_summary") or item.get("summary") or "Comment summary unavailable") + '</li>' for item in source.get("public_comments", [])) or "<li>No public comments supplied.</li>"
    audio = media.get("audio") or {}
    audio_html = ""
    if audio.get("file"):
        audio_path = Path(str(audio["file"]))
        try:
            audio_src = os.path.relpath(audio_path, report_dir)
        except ValueError:
            audio_src = str(audio_path)
        audio_html = '<section><h2>Extracted audio</h2><audio controls preload="metadata" src="' + esc(audio_src) + '"></audio></section>'
    return """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>""" + title + """</title><style>
:root{color-scheme:light dark;font:16px/1.55 system-ui,sans-serif}body{max-width:1100px;margin:0 auto;padding:28px;background:Canvas;color:CanvasText}
h1,h2{line-height:1.2}section{margin:28px 0;padding:20px;border:1px solid color-mix(in srgb,CanvasText 18%,transparent);border-radius:16px}
ul{padding-left:22px}li{margin:8px 0}time{font-variant-numeric:tabular-nums;color:GrayText;margin-right:10px}
.gallery{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:14px}
figure{margin:0}img{display:block;width:100%;height:auto;aspect-ratio:9/16;object-fit:contain;background:#111;border-radius:10px}
figcaption{font-size:.85rem;color:GrayText;margin-top:6px}audio{width:100%}
</style></head><body><h1>""" + title + """</h1>
<p>""" + esc(source.get("platform") or "Platform unavailable") + " · " + esc(source.get("creator") or "Creator unavailable") + """</p>
<section><h2>Overview</h2><ul>
<li>Duration: """ + esc(source.get("duration_seconds") or "Unavailable") + """ seconds</li>
<li>Resolution: """ + esc(metadata.get("video", {}).get("width", "?")) + " × " + esc(metadata.get("video", {}).get("height", "?")) + """</li>
<li>Frames sampled: """ + str(len(media.get("frames") or [])) + """</li>
<li>Transcript: """ + esc(media.get("transcript", {}).get("status") or "unavailable") + """</li>
<li>Original URL: """ + esc(source.get("original_url") or "Unavailable") + """</li>
</ul></section>
<section><h2>Evidence timeline</h2><ul>""" + timeline_html + """</ul></section>
<section><h2>Frame gallery</h2><div class="gallery">""" + "".join(cards) + """</div></section>
<section><h2>Speech transcript</h2><ul>""" + transcript_html + """</ul></section>
<section><h2>On-screen text</h2><ul>""" + ocr_html + """</ul></section>\n<section><h2>Extracted links</h2><ul>""" + links_html + """</ul></section>\n<section><h2>Hashtags</h2><ul>""" + hashtags_html + """</ul></section>\n<section><h2>Account mentions</h2><ul>""" + mentions_html + """</ul></section>\n<section><h2>Commands and calls to action</h2><ul>""" + actions_html + """</ul></section>\n<section><h2>Public comments</h2><ul>""" + comments_html + """</ul></section>
""" + audio_html + """
<footer><p>Machine-generated OCR and transcription may contain errors. Verify important findings against the source.</p></footer>
</body></html>
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path, help="ingestion-report.json")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    data = json.loads(args.report.read_text(encoding="utf-8"))
    target = args.output or args.report.with_name("report.md")
    target.write_text(render_markdown_report(data), encoding="utf-8")
    html_target = target.with_suffix(".html")
    html_target.write_text(render_html_report(data, target.parent), encoding="utf-8")
    print(target)
    print(html_target)


if __name__ == "__main__":
    main()
