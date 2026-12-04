import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

FILE = Path(__file__).parents[1] / "skills" / "public-reel-intelligence" / "scripts" / "evidence_manifest.py"
spec = importlib.util.spec_from_file_location("evidence_manifest", FILE)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class EvidenceManifestTests(unittest.TestCase):
    def test_manifest_hashes_frames_audio_and_metadata(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "frames").mkdir()
            (root / "frames" / "frame-0001-000.000s.jpg").write_bytes(b"frame-bytes")
            (root / "audio.wav").write_bytes(b"audio-bytes")
            (root / "source-metadata.json").write_text("{}", encoding="utf-8")
            manifest = module.build_manifest(root)
            self.assertEqual(manifest["algorithm"], "sha256")
            self.assertEqual(manifest["file_count"], 3)
            self.assertEqual(manifest["total_bytes"], 11 + 11 + 2)
            kinds = {row["kind"] for row in manifest["files"]}
            self.assertEqual(kinds, {"video_frame", "audio", "report_or_metadata"})
            self.assertTrue(all(len(row["sha256"]) == 64 for row in manifest["files"]))

    def test_write_manifest_is_machine_readable_and_excludes_itself(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "report.md").write_text("# report", encoding="utf-8")
            target = module.write_manifest(root)
            payload = json.loads(target.read_text(encoding="utf-8"))
            self.assertEqual(payload["file_count"], 1)
            self.assertEqual(payload["files"][0]["path"], "report.md")
            self.assertFalse(any(row["path"] == target.name for row in payload["files"]))

    def test_verifier_detects_tampering_and_skips_external_inputs(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "out"
            root.mkdir()
            item = root / "frame.jpg"
            item.write_bytes(b"original")
            outside = Path(temp) / "source.mp4"
            outside.write_bytes(b"source")
            module.write_manifest(root, [outside])
            self.assertTrue(module.verify_manifest(root)["ok"])
            item.write_bytes(b"changed")
            result = module.verify_manifest(root)
            self.assertFalse(result["ok"])
            self.assertEqual(result["checked"], 1)
            self.assertEqual(result["skipped_external"], 1)
            self.assertEqual(result["failures"][0]["reason"], "size mismatch")

    def test_verifier_rejects_manifest_path_traversal(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "out"
            root.mkdir()
            outside = Path(temp) / "outside.txt"
            outside.write_text("outside", encoding="utf-8")
            payload = {
                "files": [{
                    "path": "../outside.txt", "external": False,
                    "size_bytes": outside.stat().st_size,
                    "sha256": module.sha256_file(outside),
                }]
            }
            (root / module.MANIFEST_NAME).write_text(json.dumps(payload), encoding="utf-8")
            result = module.verify_manifest(root)
            self.assertFalse(result["ok"])
            self.assertEqual(result["failures"][0]["reason"], "unsafe manifest path")

    def test_external_input_files_are_referenced_without_absolute_paths(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "output"
            source = Path(temp) / "private-source.mp4"
            source.parent.mkdir(parents=True, exist_ok=True)
            source.write_bytes(b"video")
            manifest = module.build_manifest(root, [source])
            self.assertEqual(manifest["files"][0]["path"], "external/private-source.mp4")
            self.assertNotIn(str(Path(temp)), manifest["files"][0]["path"])


if __name__ == "__main__":
    unittest.main()
