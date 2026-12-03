import unittest
import sys
from pathlib import Path

SCRIPTS = Path(__file__).parents[1] / "skills" / "public-reel-intelligence" / "scripts"
sys.path.insert(0, str(SCRIPTS))
from render_report import render_markdown_report


class MarkdownReportTests(unittest.TestCase):
    def test_report_contains_timestamped_evidence_sections(self):
        report = {
            "source": {
                "title": "Demo Reel", "platform": "Instagram", "creator": "Creator",
                "creator_handle": "@creator", "duration_seconds": 10,
                "original_url": "https://example.com/reel",
                "extracted_references": {
                    "links": [{"url": "https://example.org", "context": "visit", "source_type": "subtitle", "timestamp_seconds": 4}],
                    "hashtags": ["#demo"], "account_mentions": ["@demo"],
                },
            },
            "inspection": {
                "metadata": {"video": {"width": 720, "height": 1280}},
                "audio": {"file": "audio.wav"},
                "frames": [{"timestamp_seconds": 4, "file": "frame.jpg"}],
                "on_screen_text": [{"timestamp_seconds": 4, "text": "SALE"}],
                "transcript": {"status": "complete", "language": "en", "segments": [{"start_seconds": 2, "text": "Hello"}]},
                "notes": ["Periodic sampling may miss brief events."],
            },
        }
        output = render_markdown_report(report)
        for expected in ("Executive summary", "Extracted links", "https://example.org",
                         "#demo", "@demo", "00:04", "SALE", "Speech transcript"):
            self.assertIn(expected, output)


if __name__ == "__main__":
    unittest.main()
