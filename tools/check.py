#!/usr/bin/env python3
"""Run every check that must pass before a push.

    python tools/check.py                  # every skill, the audit, the index
    python tools/check.py graph coverage   # only these skills (audit and index always run)
    python tools/check.py --write          # also rewrite manifest.json (after a version bump)

Per skill, from its folder: `python -m unittest` (when it has tests/) and
`python tools/build.py --check`. Then tools/audit.py on the whole tree, then the index
(manifest.json at the root) must match the skills' own manifests.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILLS = ROOT / "skills"
REPO = "dinomartino/dse-econ-skills"
RAW = f"https://raw.githubusercontent.com/{REPO}/main"


def skills() -> dict[str, Path]:
    """Short name (graph) -> folder (skills/dse-econ-graph), for every folder with a SKILL.md."""
    return {p.name.removeprefix("dse-econ-"): p for p in sorted(SKILLS.iterdir())
            if (p / "SKILL.md").is_file()}


def index() -> str:
    out = {"repo": REPO, "skills": []}
    for short, folder in skills().items():
        m = json.loads((folder / "download/manifest.json").read_text(encoding="utf-8"))
        rel = folder.relative_to(ROOT).as_posix()
        out["skills"].append({
            "name": m["name"], "short": short, "version": m["version"],
            "tag": f"{short}-v{m['version']}", "folder": rel,
            "manifest": f"{RAW}/{rel}/download/manifest.json",
            "zips": sorted(f["name"] for f in m["files"] if f["name"].endswith(".zip")),
        })
    return json.dumps(out, ensure_ascii=False, indent=2) + "\n"


def run(label: str, cmd: list[str], cwd: Path) -> bool:
    print(f"== {label}: {' '.join(cmd[1:]) if cmd[0] == sys.executable else ' '.join(cmd)}", flush=True)
    r = subprocess.run(cmd, cwd=cwd)
    if r.returncode:
        print(f"!! {label} failed (exit {r.returncode})", flush=True)
    return r.returncode == 0


def main() -> int:
    args = [a for a in sys.argv[1:] if not a.startswith("-")]
    known = skills()
    unknown = [a for a in args if a not in known]
    if unknown:
        raise SystemExit(f"unknown skill(s) {unknown}; known: {list(known)}")
    ok = True
    for short, folder in known.items():
        if args and short not in args:
            continue
        if (folder / "tests").is_dir():
            ok &= run(f"{short} tests", [sys.executable, "-m", "unittest"], folder)
        ok &= run(f"{short} build", [sys.executable, "tools/build.py", "--check"], folder)
    ok &= run("audit", [sys.executable, "tools/audit.py"], ROOT)

    want, path = index(), ROOT / "manifest.json"
    if "--write" in sys.argv:
        path.write_text(want, encoding="utf-8")
        print("== index: wrote manifest.json")
    elif not path.is_file() or path.read_text(encoding="utf-8") != want:
        print("!! index: manifest.json is out of date: python tools/check.py --write")
        ok = False
    else:
        print("== index: manifest.json is up to date")
    print("check: OK" if ok else "check: FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
