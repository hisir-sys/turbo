import importlib.util
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT_DIR = Path(__file__).parents[1] / "skills" / "public-reel-intelligence" / "scripts"
sys.path.insert(0, str(SCRIPT_DIR))
FILE = SCRIPT_DIR / "ingest_public_url.py"
spec = importlib.util.spec_from_file_location("ingest_public_url", FILE)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class PublicURLValidationTests(unittest.TestCase):
    def test_cli_exposes_optional_ocr_and_scene_sampling_controls(self):
        result = subprocess.run([sys.executable, str(FILE), "--help"], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("--no-ocr", result.stdout)
        self.assertIn("--scene-threshold", result.stdout)

    def test_supported_public_video_hosts(self):
        for url in (
            "https://www.youtube.com/shorts/abc123",
            "https://youtu.be/abc123",
            "https://www.instagram.com/reel/abc123/",
            "https://www.tiktok.com/@creator/video/123",
            "https://www.facebook.com/reel/123",
            "https://fb.watch/abc123",
            "https://vimeo.com/123456",
        ):
            with self.subTest(url=url):
                self.assertEqual(module.validate_public_url(url), url)

    def test_rejects_non_video_or_unknown_hosts(self):
        for url in (
            "https://example.com/reel/1", "file:///tmp/video.mp4",
            "javascript:alert(1)", "https://youtube.com.evil.example/shorts/abc",
            "https://user:pass@youtube.com/shorts/abc", "https://youtube.com:8443/shorts/abc",
            "https://youtube.com/", "https://youtube.com/shorts/a b", "https://youtube.com/shorts/a\n",
        ):
            with self.subTest(url=url):
                with self.assertRaises(ValueError):
                    module.validate_public_url(url)

    def test_download_size_guard_rejects_empty_and_oversized_files(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "video.mp4"
            path.write_bytes(b"")
            with self.assertRaises(RuntimeError):
                module.validate_downloaded_video(path)
            path.write_bytes(b"123456789")
            original = module.MAX_FILESIZE_BYTES
            try:
                module.MAX_FILESIZE_BYTES = 8
                with self.assertRaises(RuntimeError):
                    module.validate_downloaded_video(path)
            finally:
                module.MAX_FILESIZE_BYTES = original
            self.assertEqual(module.validate_downloaded_video(path), 9)

    def test_combines_description_subtitle_and_transcript_references(self):
        sources = [
            {"source_type": "description", "segments": [{"start_seconds": None, "text": "See https://example.com @Creator #Demo"}]},
            {"source_type": "subtitle", "segments": [{"start_seconds": 3.0, "text": "Visit www.example.org"}]},
            {"source_type": "speech", "segments": [{"start_seconds": 8.0, "text": "Follow @Another #Launch"}]},
        ]
        combined = [segment for source in sources for segment in source["segments"]]
        refs = module.extract_references(combined)
        self.assertEqual(len(refs["links"]), 2)
        self.assertEqual(len(refs["account_mentions"]), 2)
        self.assertEqual(len(refs["hashtags"]), 2)


if __name__ == "__main__":
    unittest.main()
