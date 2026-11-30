#!/usr/bin/env python3
"""Audit the whole tree for content that must never be public.

    python tools/audit.py            # exit 1 and list every hit
    python tools/audit.py --list     # also print the files it read

Reads every file git would track (tracked + untracked, not ignored), and every member
of every .zip. PNG/PDF/fonts are skipped (binary); their zips' text members are read.
A hit stops tools/check.py, so nothing private reaches `develop` or `main`.

What it looks for: task and decision ids of the maintainer's own tracker, private
folder and machine names, the private teaching-materials folder, personal e-mail
addresses, and key / secret patterns. Add a pattern here, never an exception per file.
"""
from __future__ import annotations

import re
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# Split so this file does not match itself.
FORBIDDEN = {
    "task or decision id": r"\b[ktu]-\d{4}\b|\bu-[a-z0-9]{4}\b",
    "private teaching materials": "K" + r"P_ECON|\bK" + r"P\b|Mobile " + "Documents|Cloud" + "Docs",
    "private server path": "/home/" + "workspace|/ro" + r"ot/|\bOut" + r"box/|\bIn" + r"box/|zo\.(?:space|computer)",
    "private server name": r"\bHe" + r"lm\b|helm\.invalid|\bzo" + r"computer\b",
    "private repo": "DSE_" + r"Mentor\b",
    "e-mail address": r"[\w.+-]+@(?!users\.noreply\.github\.com)[\w-]+\.[a-z]{2,}",
    "key or secret": r"(?i:api[_-]?key\s*[:=]\s*['\"]?[A-Za-z0-9_\-]{12,})|\bsk-[A-Za-z0-9_\-]{20,}|\bgh[pousr]_[A-Za-z0-9]{20,}"
                     r"|BEGIN [A-Z ]*PRIVATE KEY|(?i:\b(?:password|passwd|secret)\s*[:=]\s*['\"][^'\"]{6,})",
}
PATTERNS = {name: re.compile(p) for name, p in FORBIDDEN.items()}
BINARY = {".png", ".pdf", ".jpg", ".jpeg", ".gif", ".ttf", ".otf", ".ttc", ".woff", ".woff2", ".ico"}


def files() -> list[str]:
    r = subprocess.run(["git", "-C", str(ROOT), "ls-files", "--cached", "--others", "--exclude-standard", "-z"],
                       capture_output=True, text=True)
    if r.returncode:
        raise SystemExit(f"audit: git ls-files failed: {r.stderr.strip()}")
    return sorted(n for n in r.stdout.split("\0") if n and (ROOT / n).is_file())


def scan(label: str, text: str, out: list[str]) -> None:
    for n, line in enumerate(text.splitlines(), 1):
        for name, pat in PATTERNS.items():
            m = pat.search(line)
            if m:
                out.append(f"{label}:{n}: {name}: {m.group(0)!r} in {line.strip()[:120]!r}")


def main() -> int:
    hits: list[str] = []
    names = files()
    for name in names:
        p = ROOT / name
        if p.suffix.lower() in BINARY:
            continue
        if p.suffix.lower() == ".zip":
            with zipfile.ZipFile(p) as zf:
                for member in zf.namelist():
                    if Path(member).suffix.lower() in BINARY or member.endswith("/"):
                        continue
                    scan(f"{name}!{member}", zf.read(member).decode("utf-8", errors="replace"), hits)
            continue
        scan(name, p.read_text(encoding="utf-8", errors="replace"), hits)
    if "--list" in sys.argv:
        print("\n".join(names))
    if hits:
        print(f"audit: {len(hits)} hit(s):\n  " + "\n  ".join(hits))
        return 1
    print(f"audit: clean ({len(names)} files)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
