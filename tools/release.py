#!/usr/bin/env python3
"""Release one skill as a GitHub release. Only on the maintainer's word.

    python tools/release.py <graph|coverage|wording> "short title" --dry-run
    python tools/release.py <graph|coverage|wording> "short title"

Run from an up-to-date `main` (clean, equal to origin/main). The version and notes come from
the skill's download/manifest.json and the top entry of its CHANGELOG.md, which must agree.
It runs tools/check.py, tags `<skill>-vX.Y.Z` (annotated), pushes the tag, and creates the
GitHub release, marked latest, with:

  - every skill's zips (release assets belong to one release, and teachers' links use
    `releases/latest/download/<zip>`, so the latest release must hold all of them);
  - this skill's other download files (SKILL.md, instructions.txt, manifest.json, …), whose
    names other skills share, so they are read from this tag or from raw `main`.

It never pushes a branch and never moves or deletes a tag.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from check import skills  # noqa: E402


def git(*args: str, check: bool = True) -> str:
    r = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True)
    if check and r.returncode:
        raise SystemExit(f"git {' '.join(args)} failed:\n{r.stdout}{r.stderr}")
    return r.stdout.strip()


def top_entry(changelog: Path) -> tuple[str, list[str]]:
    """(version, notes) of the first `## X.Y.Z — date` entry: its `- en:` / `- zh:` lines."""
    text = changelog.read_text(encoding="utf-8")
    m = re.search(r"^## (\d+\.\d+\.\d+)\b.*?$(.*?)(?=^## |\Z)", text, re.M | re.S)
    if not m:
        raise SystemExit(f"{changelog}: no '## X.Y.Z' entry")
    lines = [ln.strip() for ln in m.group(2).splitlines()]
    en = [ln[len("- en:"):].strip() for ln in lines if ln.startswith("- en:")]
    zh = [ln[len("- zh:"):].strip() for ln in lines if ln.startswith("- zh:")]
    if not en or not zh:
        raise SystemExit(f"{changelog}: the top entry needs '- en:' and '- zh:' lines")
    return m.group(1), [f"- {s}" for s in en + zh]


def main() -> int:
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    dry = "--dry-run" in sys.argv
    known = skills()
    if len(args) != 2 or args[0] not in known:
        raise SystemExit(__doc__)
    short, title = args
    folder = known[short]
    manifest = json.loads((folder / "download/manifest.json").read_text(encoding="utf-8"))
    version, notes = top_entry(folder / "CHANGELOG.md")
    if manifest["version"] != version:
        raise SystemExit(f"{short}: CHANGELOG says {version}, download/manifest.json says "
                         f"{manifest['version']}: run its tools/build.py")
    tag = f"{short}-v{version}"

    problems = []
    if git("branch", "--show-current") != "main":
        problems.append("not on main")
    if git("status", "--porcelain"):
        problems.append("uncommitted changes")
    git("fetch", "--quiet", "origin", "--tags")
    if git("rev-parse", "HEAD") != git("rev-parse", "origin/main", check=False):
        problems.append("HEAD is not origin/main (pull, or push main on the maintainer's word first)")
    if git("tag", "--list", tag):
        problems.append(f"{tag} already exists: add a new top entry to {short}'s CHANGELOG.md")
    if problems and not dry:
        raise SystemExit("release: " + "; ".join(problems))

    zips = [f"{p.relative_to(ROOT).as_posix()}/download/{f['name']}"
            for p in known.values()
            for f in json.loads((p / "download/manifest.json").read_text(encoding="utf-8"))["files"]
            if f["name"].endswith(".zip")]
    own = [f"{folder.relative_to(ROOT).as_posix()}/download/{f['name']}"
           for f in manifest["files"] if not f["name"].endswith(".zip")]
    own.append(f"{folder.relative_to(ROOT).as_posix()}/download/manifest.json")
    assets = zips + own
    missing = [a for a in assets if not (ROOT / a).is_file()]
    if missing:
        raise SystemExit(f"release: missing files {missing}")

    print(f"tag      {tag}\ntitle    {tag} — {title}\nnotes\n  " + "\n  ".join(notes))
    print("assets\n  " + "\n  ".join(assets))
    if dry:
        if problems:
            print("would stop: " + "; ".join(problems))
        print("dry run: nothing tagged, pushed or released")
        return 0

    if subprocess.run([sys.executable, "tools/check.py"], cwd=ROOT).returncode:
        raise SystemExit("release: tools/check.py failed")
    git("tag", "-a", tag, "-m", f"{tag} — {title}")
    git("push", "origin", f"refs/tags/{tag}")
    r = subprocess.run(["gh", "release", "create", tag, "--verify-tag", "--latest",
                        "--title", f"{tag} — {title}", "--notes", "\n".join(notes), *assets], cwd=ROOT)
    if r.returncode:
        raise SystemExit(f"release: gh release create failed; the tag {tag} is pushed, "
                         "re-run gh release create by hand (never move the tag)")
    print(f"released {tag}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
