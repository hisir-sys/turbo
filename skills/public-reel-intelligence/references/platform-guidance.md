# Platform guidance

This document describes safe analysis expectations, not guaranteed platform capabilities. Interfaces and public access policies change.

## Instagram Reels

- Use the public Reel page and any metadata/caption exposed to an unauthenticated visitor.
- Public account status does not guarantee every Reel is viewable without sign-in.
- If Instagram presents a login wall, age gate, challenge, or access restriction, stop and report it. Do not use cookies, alternate accounts, private APIs, scraping proxies, or browser-session extraction.
- Links in a creator bio are separate from links in the Reel caption. Do not claim to have inspected the bio unless it was separately opened.

## YouTube Shorts

- Treat Shorts as YouTube videos for metadata and transcript analysis.
- Use captions/transcripts exposed through permitted public interfaces or available browsing tools.
- Distinguish creator-supplied captions from automatically generated captions when the source labels them.
- A transcript may omit music, sound effects, visual text, or speech not recognized by the caption system.

## TikTok

- Use only content and metadata available on a public page without authentication or restriction.
- If a page requires login or blocks access, stop. Do not use unofficial endpoints or session tokens to get around it.
- Distinguish the post caption from the creator profile and linked destinations.

## Facebook Reels

- Analyze only pages and media available publicly without a login.
- If visibility depends on a group membership, friend relationship, or login, stop.
- Public post text and public video content may expose different information; report what was actually inspected.

## Other video hosts

- Identify the host and inspect its public page using available tools.
- Do not assume that a short-link domain is trustworthy. Resolve only safe ordinary redirects and record the destination.
- Do not download or execute files from unknown hosts.

## When direct playback is unavailable

Ask the user to provide a video file, screenshots, or a transcript they are authorized to share. Analyze only the supplied material. Do not recommend bypassing restrictions or downloading from a page that blocks access.
