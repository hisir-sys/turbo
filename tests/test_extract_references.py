import importlib.util
import unittest
from pathlib import Path

FILE = Path(__file__).parents[1] / "scripts" / "extract_references.py"
spec = importlib.util.spec_from_file_location("extract_references", FILE)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


class ExtractorTests(unittest.TestCase):
    def test_srt_timestamp_and_markup(self):
        rows = mod.segments("1\n00:00:01,500 --> 00:00:03,000\nVisit <i>example.com</i>\n")
        self.assertEqual(rows[0]["start_seconds"], 1.5)
        self.assertEqual(rows[0]["text"], "Visit example.com")

    def test_vtt_and_plain_text(self):
        rows = mod.segments("WEBVTT\n\n00:00:02.000 --> 00:00:04.250\nHello\n")
        self.assertEqual(rows[0]["end_seconds"], 4.25)
        self.assertIsNone(mod.segments("plain caption")[0]["start_seconds"])

    def test_extract_deduplicates_case_insensitively(self):
        rows = [{"start_seconds": 2.0, "text": "https://Example.com/a. @Creator #Travel"},
                {"start_seconds": 8.0, "text": "https://example.com/a @creator #travel"}]
        got = mod.extract(rows)
        self.assertEqual(len(got["links"]), 1)
        self.assertEqual(got["links"][0]["normalized_url"], "https://example.com/a")
        self.assertEqual(len(got["account_mentions"]), 1)
        self.assertEqual(len(got["hashtags"]), 1)

    def test_only_http_links_are_accepted(self):
        self.assertIsNone(mod.normalize("javascript:alert(1)"))
        self.assertIsNone(mod.normalize("file:///etc/passwd"))
        self.assertEqual(mod.normalize("www.example.org"), "https://www.example.org/")


if __name__ == "__main__":
    unittest.main()
