# Public URL ingestion

The skill includes a URL-first workflow using `scripts/ingest_public_url.py`. It uses yt-dlp against supported public video pages and then hands the resulting local media file to `inspect_media.py`.

## Supported public hosts

YouTube / Shorts, Instagram public Reels, TikTok public videos, Facebook public Reels, fb.watch, Vimeo, and Dailymotion. Actual extractor support varies by platform and may change.

## Preflight diagnostics

Run the setup checker before attempting an ingestion:

```bash
python scripts/check_setup.py
python scripts/check_setup.py --json
```

The checker is local-only and does not contact video platforms. Python, yt-dlp, FFmpeg, and FFprobe are required. Tesseract OCR and faster-whisper transcription are optional; use `--require-transcription` when transcription is a required output.

## Install dependencies

```bash
python -m pip install -r requirements-ingest.txt
# Install FFmpeg and FFprobe using your operating system's package manager.
# Optional OCR: install Tesseract OCR.
# Optional ASR: python -m pip install -r requirements-media.txt
```

## Analyze a public video URL

```bash
python scripts/ingest_public_url.py "https://www.youtube.com/shorts/VIDEO_ID" --output ./reel-analysis --interval 1.5 --max-frames 240 --scene-threshold 0.35 --subtitle-langs en,hi --transcribe
```

The tool downloads the publicly available video, available subtitle files, description and metadata, extracts audio, samples frames at regular intervals and detected scene changes, runs OCR, and optionally transcribes speech. Subtitle language patterns default to `en.*`; pass `--subtitle-langs en,hi` for selected languages or `--subtitle-langs all` to request all available tracks. Unknown duration metadata is allowed through extraction, then the downloaded file is checked against the 20-minute limit. Outputs include source metadata, sidecar subtitle files, extracted frames, audio, a combined JSON report, a readable Markdown dossier, a standalone HTML dossier, and `evidence-manifest.json` containing SHA-256 hashes and file sizes for the generated evidence. The manifest can be checked later with `python scripts/evidence_manifest.py ./reel-analysis --verify`.

## Access and resource limits

- No cookies, browser sessions, accounts, credentials, or authentication headers are used.
- The URL must use HTTPS or HTTP and match the supported-host allowlist.
- Playlists and live streams are not supported.
- Maximum media duration: 20 minutes. Maximum media size: 250 MB.
- No DRM, sign-in, age-gate, CAPTCHA, paywall, deleted/private content, or other access-control bypass.
- If the platform does not expose a public media stream, the downloader reports the failure; do not try cookie or login workarounds.
- Platform availability and yt-dlp extractor support change over time.
- Downloaded media is saved locally; users are responsible for complying with applicable law, platform terms, and rights.


## Evidence integrity

The evidence manifest inventories the video, subtitle sidecars, sampled frames, extracted audio, and generated reports. It records SHA-256 digests, byte sizes, MIME guesses, and evidence categories. External input files are marked as external rather than exposing their absolute filesystem paths. Run the `--verify` command to detect missing or changed local artifacts.
