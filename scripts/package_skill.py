#!/usr/bin/env python3
"""Validate and package the public-reel-intelligence folder as a Claude skill ZIP."""
from pathlib import Path
import argparse
import zipfile

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "public-reel-intelligence"
REQUIRED = ("SKILL.md", "INSTALL.md", "references/report-schema.md", "references/platform-guidance.md", "references/media-inspection.md", "scripts/inspect_media.py", "scripts/ingest_public_url.py", "scripts/render_report.py", "scripts/evidence_manifest.py", "scripts/check_setup.py", "requirements-media.txt", "requirements-ingest.txt")


def validate():
    missing = [name for name in REQUIRED if not (SKILL / name).is_file()]
    if missing:
        raise SystemExit("Missing required skill files: " + ", ".join(missing))
    text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
    if not text.startswith("---\n") or "\nname: public-reel-intelligence\n" not in text:
        raise SystemExit("SKILL.md is missing valid Claude skill frontmatter")
    if len(text) > 50000:
        raise SystemExit("SKILL.md is unusually large; keep core instructions concise")
    return sorted(p for p in SKILL.rglob("*") if p.is_file())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", default="dist/public-reel-intelligence.zip")
    args = parser.parse_args()
    files = validate()
    target = ROOT / args.output
    target.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in files:
            archive.write(path, Path("public-reel-intelligence") / path.relative_to(SKILL))
    print(f"Packaged {len(files)} files: {target.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
