# Public URL ingestion

The skill includes a URL-first workflow using `scripts/ingest_public_url.py`. It uses yt-dlp against supported public video pages and then hands the resulting local media file to `inspect_media.py`.

## Supported public hosts

YouTube / Shorts, Instagram public Reels, TikTok public videos, Facebook public Reels, fb.watch, Vimeo, and Dailymotion. Actual extractor support varies by platform and may change.

## Install dependencies

```bash
python -m pip install -r requirements-ingest.txt
# Install FFmpeg and FFprobe using your operating system's package manager.
# Optional OCR: install Tesseract OCR.
# Optional ASR: python -m pip install -r requirements-media.txt
```

## Analyze a public video URL

```bash
python scripts/ingest_public_url.py "https://www.youtube.com/shorts/VIDEO_ID" --output ./reel-analysis --interval 1.5 --max-frames 240 --scene-threshold 0.35 --transcribe
```

The tool downloads the publicly available video, available subtitle files, description and metadata, extracts audio, samples frames at regular intervals and detected scene changes, runs OCR, and optionally transcribes speech. Outputs include source metadata, sidecar subtitle files, extracted frames, audio, and a combined JSON report. It also generates `report.md` and a standalone `report.html` dossier with a unified timestamped evidence timeline, local frame previews, OCR/transcript sections, and an audio player when available.

## Access and resource limits

- No cookies, browser sessions, accounts, credentials, or authentication headers are used.
- The URL must use HTTPS or HTTP and match the supported-host allowlist.
- Playlists and live streams are not supported.
- Maximum media duration: 20 minutes. Maximum media size: 250 MB.
- No DRM, sign-in, age-gate, CAPTCHA, paywall, deleted/private content, or other access-control bypass.
- If the platform does not expose a public media stream, the downloader reports the failure; do not try cookie or login workarounds.
- Platform availability and yt-dlp extractor support change over time.
- Downloaded media is saved locally; users are responsible for complying with applicable law, platform terms, and rights.
