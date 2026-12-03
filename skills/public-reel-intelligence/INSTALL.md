# Install the Public Reel Intelligence skill

1. Download `public-reel-intelligence.zip` from the GitHub Releases page.
2. In Claude, open **Settings → Capabilities → Skills** (the exact menu may vary by account or workspace).
3. Choose **Upload skill** and select the ZIP. Keep the ZIP structure intact; the archive contains a top-level `public-reel-intelligence/` folder with `SKILL.md` and its supporting files.
4. Enable the skill for the conversation or workspace.
5. Paste a publicly accessible Reel/video URL and ask for a full analysis.

## Optional local media tools

The skill instructions can guide analysis with Claude's available browsing and file tools. For deeper local media inspection, install Python 3.11+, FFmpeg/FFprobe, and the optional packages described in `requirements-ingest.txt` and `requirements-media.txt`, then run the bundled scripts in a local Python environment.

Platform extractors can change and may not expose every post. The helper does not use cookies, login sessions, private APIs, or access-control workarounds. If a public platform does not expose its media, provide a video file or transcript you are authorized to share.


URL-ingestion output includes `report.html`, an offline-friendly visual dossier with local frame previews, a timestamped evidence timeline, transcript, OCR, and extracted audio playback when available.
