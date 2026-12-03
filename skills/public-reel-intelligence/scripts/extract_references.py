#!/usr/bin/env python3
"""Offline extraction of URLs, @mentions and hashtags from supplied captions/transcripts."""
import argparse
import json
import re
import sys
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

TIME = re.compile(r"(\d{2}:\d{2}:\d{2}[,.]\d{3})\s*-->\s*(\d{2}:\d{2}:\d{2}[,.]\d{3})")
URL = re.compile(r"(?i)\b(?:https?://|www\.)[^\s<>\"']+")
MENTION = re.compile(r"(?<![\w.])@[A-Za-z0-9_.]{1,50}")
TAG = re.compile(r"(?<!\w)#[\w]{1,100}", re.UNICODE)
TRAIL = ".,!?;:)]}»”’"


def seconds(value):
    h, m, s = value.replace(",", ".").split(":")
    return int(h) * 3600 + int(m) * 60 + float(s)


def segments(source):
    lines = source.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    out, start, end, body = [], None, None, []

    def flush():
        nonlocal start, end, body
        text = re.sub(r"<[^>]+>", "", " ".join(x.strip() for x in body if x.strip())).strip()
        if text:
            out.append({"start_seconds": seconds(start) if start else None,
                        "end_seconds": seconds(end) if end else None, "text": text})
        start = end = None
        body = []

    for line in lines:
        match = TIME.search(line)
        if match:
            flush()
            start, end = match.groups()
        elif not line.strip():
            flush()
        elif line.strip().upper() == "WEBVTT" or line.strip().isdigit():
            continue
        elif "-->" not in line:
            body.append(line)
    flush()
    if not out and source.strip():
        out.append({"start_seconds": None, "end_seconds": None,
                    "text": re.sub(r"<[^>]+>", "", source).strip()})
    return out


def normalize(raw):
    value = raw.rstrip(TRAIL)
    if value.lower().startswith("www."):
        value = "https://" + value
    try:
        p = urlsplit(value)
        if p.scheme.lower() not in {"http", "https"} or not p.hostname:
            return None
        host = p.hostname.lower() + (f":{p.port}" if p.port else "")
        return urlunsplit((p.scheme.lower(), host, p.path or "/", p.query, p.fragment))
    except ValueError:
        return None


def extract(items):
    result = {"links": [], "account_mentions": [], "hashtags": []}
    seen = {key: set() for key in result}
    for item in items:
        text, stamp = item["text"], item["start_seconds"]
        for match in URL.finditer(text):
            raw = match.group().rstrip(TRAIL)
            target = normalize(raw)
            if target and target.casefold() not in seen["links"]:
                seen["links"].add(target.casefold())
                result["links"].append({"raw_url": raw, "normalized_url": target,
                    "context": text[max(0, match.start()-80):min(len(text), match.end()+80)],
                    "timestamp_seconds": stamp, "verification": "mentioned_not_checked"})
        for regex, key in ((MENTION, "account_mentions"), (TAG, "hashtags")):
            for match in regex.finditer(text):
                value = match.group()
                if value.casefold() not in seen[key]:
                    seen[key].add(value.casefold())
                    result[key].append({"value": value, "timestamp_seconds": stamp})
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", nargs="?", help="Text, SRT, or VTT file; defaults to stdin")
    parser.add_argument("--format", choices=("auto", "text", "srt", "vtt"), default="auto")
    parser.add_argument("--output", help="JSON output path")
    args = parser.parse_args()
    try:
        source = Path(args.input).read_text(encoding="utf-8") if args.input else sys.stdin.read()
    except (OSError, UnicodeError) as exc:
        print(f"Input error: {exc}", file=sys.stderr)
        return 2
    items = segments(source) if args.format != "text" else (
        [{"start_seconds": None, "end_seconds": None, "text": source.strip()}] if source.strip() else [])
    rendered = json.dumps({"segments": items, **extract(items)}, ensure_ascii=False, indent=2) + "\n"
    try:
        if args.output:
            Path(args.output).write_text(rendered, encoding="utf-8")
        else:
            sys.stdout.write(rendered)
    except OSError as exc:
        print(f"Output error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
