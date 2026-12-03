import importlib.util
import unittest
from pathlib import Path

FILE = Path(__file__).parents[1] / "skills" / "public-reel-intelligence" / "scripts" / "ingest_public_url.py"
sys.path.insert(0, str(FILE.parent))\nspec = importlib.util.spec_from_file_location("ingest_public_url", FILE)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class PublicURLValidationTests(unittest.TestCase):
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
            "https://example.com/reel/1",
            "file:///tmp/video.mp4",
            "javascript:alert(1)",
            "https://youtube.com.evil.example/shorts/abc",
            "https://user:pass@youtube.com/shorts/abc",
            "https://youtube.com:8443/shorts/abc",
            "https://youtube.com/",
        ):
            with self.subTest(url=url):
                with self.assertRaises(ValueError):
                    module.validate_public_url(url)


if __name__ == "__main__":
    unittest.main()
