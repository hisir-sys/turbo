# Offline reference extractor

The helper processes a transcript or caption already supplied by the user. It is offline and never fetches links, downloads media, or verifies destinations.

```bash
python3 scripts/extract_references.py captions.vtt
python3 scripts/extract_references.py transcript.srt --output extracted.json
cat caption.txt | python3 scripts/extract_references.py --format text
python3 -m unittest discover -s tests -v
```

It preserves SRT/WebVTT timestamps and extracts unique HTTP(S) URLs, account mentions, and hashtags with nearby context. URLs are labeled `mentioned_not_checked`; opening and verifying links is a separate, deliberate browsing step.
