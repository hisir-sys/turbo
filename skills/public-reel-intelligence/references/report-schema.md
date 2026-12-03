# Report schema

Use this structure for a detailed analysis. Omit empty arrays only when the user requests a compact report; otherwise retain the field and use an empty array to make clear that nothing was found in inspected material.

```json
{
  "input_url": "original URL exactly as supplied",
  "canonical_url": "resolved public URL or null",
  "platform": "instagram | youtube | tiktok | facebook | other | unknown",
  "content_type": "reel | short | video | unknown",
  "access": {
    "status": "public_accessible | partially_accessible | blocked | unavailable",
    "checked_at": "ISO-8601 timestamp",
    "sign_in_required": false,
    "limitations": []
  },
  "post": {
    "title": null,
    "creator_handle": null,
    "creator_display_name": null,
    "published_at": null,
    "duration_seconds": null,
    "description": null,
    "visible_engagement": {}
  },
  "materials_inspected": [
    {
      "type": "page_metadata | caption | transcript | video_frame | user_upload | comment | external_page",
      "status": "inspected | partial | unavailable",
      "reference": "URL, timestamp, or attachment reference",
      "notes": ""
    }
  ],
  "transcript": {
    "availability": "full | partial | unavailable",
    "segments": [
      { "start_seconds": 0.0, "end_seconds": 3.5, "text": "short segment" }
    ]
  },
  "on_screen_text": [
    { "timestamp_seconds": 4.2, "text": "readable text", "confidence": "high" }
  ],
  "entities": [
    {
      "name": "Entity name as stated",
      "type": "person | organization | product | place | event | account | other",
      "role_or_context": "How it appears in the source",
      "evidence": "Short supporting excerpt or faithful paraphrase",
      "source_type": "caption | transcript | frame | metadata",
      "timestamp_seconds": null,
      "confidence": "high | medium | low"
    }
  ],
  "links": [
    {
      "raw_url": "URL as found",
      "normalized_url": "normalized URL or null",
      "context": "Nearby text or why it is mentioned",
      "source_type": "caption | transcript | frame | metadata | user_supplied",
      "timestamp_seconds": null,
      "verification": "mentioned_not_checked | opened_public_page | unsafe_not_opened | inaccessible"
    }
  ],
  "hashtags": [],\n  "public_comments": [\n    { "author_handle": null, "text_summary": "Brief paraphrase, not a full copied comment", "timestamp_or_position": null, "source_url": null }\n  ],
  "account_mentions": [],\n  "commands_and_calls_to_action": [],
  "claims_and_ctas": [
    {
      "type": "claim | promotion | call_to_action | opinion",
      "summary": "Concise summary",
      "evidence": "Short supporting excerpt or paraphrase",
      "timestamp_seconds": null,
      "verification_status": "unverified | corroborated | contradicted | not_checkable"
    }
  ],
  "timeline": [
    { "timestamp_seconds": 0.0, "event": "What happens or is said" }
  ],
  "limitations": [],
  "overall_confidence": "high | medium | low"
}
```

## Evidence labels

- **Observed:** directly present in an inspected page, caption, transcript, or frame.
- **Externally verified:** independently checked against a cited public source.
- **Inferred:** a cautious interpretation; explain the evidence and uncertainty.
- **Unavailable:** not exposed by the public page or inspected materials.

## Confidence

- **High:** directly visible or clearly stated in a reliable inspected source.
- **Medium:** partially visible, ambiguous, or supported by one indirect source.
- **Low:** uncertain transcription, unclear visual text, or weak contextual inference.

Never upgrade an item to “verified” merely because a URL or name appears in the video.
