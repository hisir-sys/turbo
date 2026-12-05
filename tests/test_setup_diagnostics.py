import importlib.util
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

SCRIPT = Path(__file__).parents[1] / "skills" / "public-reel-intelligence" / "scripts" / "check_setup.py"
SPEC = importlib.util.spec_from_file_location("check_setup", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class SetupDiagnosticsTests(unittest.TestCase):
    @patch.object(MODULE.shutil, "which", side_effect=lambda name: f"/usr/bin/{name}")
    @patch.object(MODULE.importlib.metadata, "version", return_value="2026.1")
    def test_all_required_tools_report_ready(self, _version, _which):
        result = MODULE.inspect_setup()
        self.assertTrue(result["ready"])
        self.assertTrue(all(item["status"] == "ok" for item in result["checks"] if item["required"]))

    @patch.object(MODULE.shutil, "which", side_effect=lambda name: None if name == "ffprobe" else f"/usr/bin/{name}")
    @patch.object(MODULE.importlib.metadata, "version", return_value="2026.1")
    def test_missing_ffprobe_blocks_ingestion_readiness(self, _version, _which):
        result = MODULE.inspect_setup()
        self.assertFalse(result["ready"])
        ffprobe = next(item for item in result["checks"] if item["name"] == "ffprobe")
        self.assertEqual(ffprobe["status"], "missing")

    @patch.object(MODULE.shutil, "which", side_effect=lambda name: None if name == "tesseract" else f"/usr/bin/{name}")
    @patch.object(MODULE.importlib.metadata, "version", return_value="2026.1")
    def test_optional_ocr_tool_does_not_block_readiness(self, _version, _which):
        result = MODULE.inspect_setup()
        self.assertTrue(result["ready"])
        tesseract = next(item for item in result["checks"] if item["name"] == "Tesseract")
        self.assertEqual(tesseract["status"], "optional_missing")

    @patch.object(MODULE.shutil, "which", side_effect=lambda name: f"/usr/bin/{name}")
    @patch.object(MODULE.importlib.metadata, "version", side_effect=lambda name: "2026.1" if name == "yt-dlp" else (_ for _ in ()).throw(MODULE.importlib.metadata.PackageNotFoundError(name)))
    def test_transcription_can_be_made_required(self, _version, _which):
        result = MODULE.inspect_setup(require_transcription=True)
        self.assertFalse(result["ready"])
        whisper = next(item for item in result["checks"] if item["name"] == "faster-whisper")
        self.assertEqual(whisper["status"], "missing")


if __name__ == "__main__":
    unittest.main()
