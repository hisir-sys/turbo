# Packaging the Claude skill

Run from the repository root:

```bash
python3 scripts/package_skill.py
```

The command validates the required skill files and Claude frontmatter, then creates `dist/public-reel-intelligence.zip`. The archive has a top-level `public-reel-intelligence/` folder and can be uploaded as a skill bundle. Use `--output` to choose another path.

The GitHub Actions workflow runs the unit tests and package validation on pushes and pull requests.
