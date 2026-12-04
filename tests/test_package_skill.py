import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).parents[1]


class SkillPackageTests(unittest.TestCase):
    def test_package_script_creates_installable_archive(self):
        output = ROOT / "dist" / "test-skill.zip"
        try:
            run = subprocess.run(
                [sys.executable, str(ROOT / "scripts" / "package_skill.py"),
                 "--output", "dist/test-skill.zip"],
                cwd=ROOT, text=True, capture_output=True, check=False,
            )
            self.assertEqual(run.returncode, 0, run.stderr)
            self.assertTrue(output.is_file())
            import zipfile
            with zipfile.ZipFile(output) as archive:
                names = set(archive.namelist())
            self.assertIn("public-reel-intelligence/SKILL.md", names)
            self.assertIn("public-reel-intelligence/references/report-schema.md", names)
            self.assertIn("public-reel-intelligence/scripts/ingest_public_url.py", names)
            self.assertIn("public-reel-intelligence/scripts/inspect_media.py", names)
            self.assertIn("public-reel-intelligence/scripts/evidence_manifest.py", names)
            self.assertIn("public-reel-intelligence/requirements-ingest.txt", names)
        finally:
            output.unlink(missing_ok=True)
            try:
                output.parent.rmdir()
            except OSError:
                pass


if __name__ == "__main__":
    unittest.main()
