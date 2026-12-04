import importlib.util
import shutil
import sys
import subprocess
import tempfile
import unittest
from pathlib import Path

FILE = Path(__file__).parents[1] / "skills" / "public-reel-intelligence" / "scripts" / "inspect_media.py"
sys.path.insert(0, str(FILE.parent))
spec = importlib.util.spec_from_file_location("inspect_media", FILE)
media = importlib.util.module_from_spec(spec)
spec.loader.exec_module(media)


class FrameSamplingTests(unittest.TestCase):
    def test_rejects_audio_only_or_invalid_video_metadata(self):
        with self.assertRaises(ValueError):
            media.validate_video_metadata({"video": {}, "duration_seconds": 10})
        with self.assertRaises(ValueError):
            media.validate_video_metadata({"video": {"width": 0, "height": 720}, "duration_seconds": 10})
        with self.assertRaises(ValueError):
            media.validate_video_metadata({"video": {"width": 720, "height": 1280}, "duration_seconds": float("nan")})

    def test_accepts_valid_video_metadata(self):
        value = {"video": {"width": 720, "height": 1280}, "duration_seconds": 9.5}
        self.assertIs(media.validate_video_metadata(value), value)

    def test_samples_cover_clip_without_exceeding_limit(self):
        self.assertEqual(media.sample_times(10.0, 2.0, 20), [0.0, 2.0, 4.0, 6.0, 8.0])

    def test_long_video_is_capped(self):
        values = media.sample_times(3600.0, 0.1, 12)
        self.assertEqual(len(values), 12)
        self.assertEqual(values[0], 0.0)
        self.assertLess(values[-1], 3600.0)

    def test_short_video_gets_one_frame(self):
        self.assertEqual(media.sample_times(0.2, 2.0, 180), [0.0])

    def test_invalid_parameters_are_rejected(self):
        with self.assertRaises(ValueError):
            media.sample_times(10.0, 0.0, 10)
        with self.assertRaises(ValueError):
            media.sample_times(10.0, 1.0, 0)

    def test_invalid_duration_returns_no_frames(self):
        self.assertEqual(media.sample_times(float("nan"), 1.0, 10), [])

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "FFmpeg tools unavailable")
    def test_end_to_end_extracts_metadata_frames_and_audio(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / "sample.mp4"
            subprocess.run([
                "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                "-f", "lavfi", "-i", "testsrc=size=160x120:rate=10:duration=2",
                "-f", "lavfi", "-i", "sine=frequency=440:duration=2",
                "-shortest", "-pix_fmt", "yuv420p", str(source),
            ], check=True, capture_output=True)
            report = media.inspect(source, root / "out", 1.0, 10, False, False, "tiny", "cpu")
            self.assertGreaterEqual(len(report["frames"]), 1)
            self.assertIsNotNone(report["audio"])
            self.assertTrue((root / "out" / "media-report.json").is_file())
            self.assertTrue((root / "out" / "audio-16khz-mono.wav").is_file())\n            self.assertTrue((root / "out" / "evidence-manifest.json").is_file())


if __name__ == "__main__":
    unittest.main()
