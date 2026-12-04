# Turbo — Public Reel Intelligence skill

A Claude skill for thorough, evidence-based analysis of **publicly accessible** short-form video links.

It is designed to extract all information exposed by the material actually inspected: post metadata, available captions/transcripts, spoken and on-screen mentions, hashtags, named entities, outbound URLs, claims, calls to action, and timestamped context.

## Install in Claude

1. Download or clone this repository.
2. Copy the `skills/public-reel-intelligence` folder into your Claude skills directory, preserving the folder structure.
3. Ensure the folder contains `SKILL.md` and the `references/` directory.
4. Start a new Claude conversation and share a public Reel/video URL with a request such as: “Analyze this public Reel and extract every mention, link, entity, claim, and timestamp you can verify.”

Claude's available browsing and media tools determine what can actually be inspected. The skill does not itself grant network, platform, or video-decoding access.

## Actual media inspection

The URL-first pipeline uses yt-dlp for supported public video URLs, saves available subtitles and metadata, then samples real frames, extracts the audio track, runs OCR on sampled frames when Tesseract is installed, and optionally transcribes speech with faster-whisper. It writes JSON and HTML/Markdown dossiers, timestamped frame files, audio, and a SHA-256 evidence manifest that can detect missing or modified outputs. See [media inspection guide](skills/public-reel-intelligence/references/media-inspection.md). It supports public URL ingestion without cookies or sign-in; see the [URL ingestion guide](skills/public-reel-intelligence/references/url-ingestion.md) for supported hosts and limits. The local inspector remains available for user-provided media.

## What it extracts

- Platform, canonical URL, public creator and post metadata
- Available captions and transcripts, with timestamps
- Readable on-screen text from inspected frames
- People, accounts, organizations, products, places, and events mentioned
- URLs and link context, with verification status
- Hashtags and account mentions
- Claims, promotions, calls to action, and a timeline
- Evidence, confidence, and explicit limitations

## Public-access boundary

Turbo is not an account scraper. It does not bypass sign-in walls, private profiles, age gates, CAPTCHAs, rate limits, deleted content, or other access restrictions. If content cannot be inspected publicly, provide the limitation and ask for material the user is authorized to share.

## Repository layout

```text
skills/
  public-reel-intelligence/
    SKILL.md
    references/
      platform-guidance.md
      report-schema.md
```

## Output format

The skill follows the JSON-oriented structure in [report-schema.md](skills/public-reel-intelligence/references/report-schema.md), then presents a readable report with evidence and citations.

## License

MIT. See [LICENSE](LICENSE).
