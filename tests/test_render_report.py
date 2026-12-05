import unittest
import sys
from pathlib import Path

SCRIPTS = Path(__file__).parents[1] / "skills" / "public-reel-intelligence" / "scripts"
sys.path.insert(0, str(SCRIPTS))
from render_report import render_markdown_report, render_html_report, timestamp


class MarkdownReportTests(unittest.TestCase):
    def test_report_contains_timestamped_evidence_sections(self):
        report = {
            "source": {
                "title": "Demo Reel", "platform": "Instagram", "creator": "Creator",
                "creator_handle": "@creator", "duration_seconds": 10,
                "original_url": "https://example.com/reel",
                "reference_sources": [{"source_type": "subtitle", "segments": [{"text": "visit"}]}],
                "commands_and_calls_to_action": [{"summary": "Visit the site", "timestamp_seconds": 4}],
                "public_comments": [{"author_handle": "@viewer", "text_summary": "Asked about details"}],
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
                         "#demo", "@demo", "00:04", "SALE", "Speech transcript",
                         "Combined evidence timeline", "Commands and calls to action",
                         "Visit the site", "Public comments", "Asked about details",
                         "Source inventory", "subtitle"):
            self.assertIn(expected, output)

    def test_timestamped_reference_objects_render_without_type_errors(self):
        report = {
            "source": {
                "extracted_references": {
                    "links": [{"raw_url": "www.example.org", "normalized_url": "https://example.org", "context": "visit"}],
                    "hashtags": [{"value": "#Launch", "timestamp_seconds": 2}],
                    "account_mentions": [{"value": "@Creator", "timestamp_seconds": 3}],
                }
            },
            "inspection": {"transcript": {"segments": []}, "frames": [], "on_screen_text": []},
        }
        markdown = render_markdown_report(report)
        self.assertIn("https://example.org", markdown)
        self.assertIn("#Launch", markdown)
        self.assertIn("@Creator", markdown)
        html = render_html_report(report, Path("/tmp/report"))
        self.assertIn('href="https://example.org"', html)
        self.assertIn("#Launch", html)
        self.assertIn("@Creator", html)

    def test_timestamp_formats_hours_and_minutes(self):
        self.assertEqual(timestamp(4), "00:04")
        self.assertEqual(timestamp(3672), "01:01:12")
        self.assertEqual(timestamp(None), "timestamp unavailable")

    def test_combined_timeline_is_chronological(self):
        report = {
            "source": {"extracted_references": {"links": [{"url": "https://example.org", "timestamp_seconds": 7}]}},
            "inspection": {
                "transcript": {"segments": [{"start_seconds": 3, "text": "speech"}]},
                "on_screen_text": [{"timestamp_seconds": 5, "text": "overlay"}],
                "frames": [{"timestamp_seconds": 1, "file": "frame.jpg"}],
            },
        }
        output = render_markdown_report(report)
        self.assertLess(output.index("00:01 · Frame"), output.index("00:03 · Speech"))
        self.assertLess(output.index("00:03 · Speech"), output.index("00:05 · On-screen text"))
        self.assertLess(output.index("00:05 · On-screen text"), output.index("00:07 · Link"))


    def test_html_report_escapes_source_text_and_links_local_frames(self):
        report = {
            "source": {"title": "<script>alert(1)</script>", "platform": "Video", "creator": "A&B",
                       "original_url": "https://example.com",
                       "extracted_references": {"links": [
                           {"url": "javascript:alert(1)", "context": "<script>bad</script>"},
                           {"url": "https://example.org/?q=\"><script>", "context": "safe URL"}
                       ]}},
            "inspection": {
                "metadata": {"video": {"width": 720, "height": 1280}},
                "frames": [{"timestamp_seconds": 8, "file": "/tmp/inspection/frame-0001.jpg"}],
                "transcript": {"status": "complete", "segments": [{"start_seconds": 2, "text": "<img onerror=bad>"}]},
                "on_screen_text": [{"timestamp_seconds": 3, "text": "SALE & SAVE"}],
                "audio": {"file": "/tmp/inspection/audio.wav"},
            },
        }
        output = render_html_report(report, Path("/tmp/report"))
        self.assertIn("&lt;script&gt;", output)
        self.assertNotIn("<script>alert(1)</script>", output)
        self.assertIn("&lt;img onerror=bad&gt;", output)
        self.assertIn("inspection/frame-0001.jpg", output)
        self.assertIn("controls", output)
        self.assertIn("Evidence timeline", output)
        self.assertIn("javascript:alert(1)", output)
        self.assertNotIn('href="javascript:alert(1)"', output)
        self.assertNotIn("<script>bad</script>", output)
        self.assertIn("Extracted links", output)
        self.assertIn("https://example.com", output)
        self.assertIn("Extracted audio", output)


if __name__ == "__main__":
    unittest.main()
