#!/usr/bin/env python3
"""Build dse-econ-coverage.

  python tools/build.py           sync SKILL.md, write download/ and samples/reports/
  python tools/build.py --check   fail if SKILL.md or download/ is out of date (tests use this)

download/ (never edit by hand; filenames are a public contract once published):
  dse-econ-coverage.zip          dse-econ-coverage/{SKILL.md, dsecov.py, syllabus.json, keywords.json,
                                 instructions.txt, LICENSE, NOTICE.md}
                                 (claude.ai / Grok skill layout; also for Claude Code, Codex, OpenCode)
  dse-econ-coverage-chatgpt.zip  .codex-plugin/plugin.json + skills/dse-econ-coverage/...
  SKILL.md, instructions.txt     the guide and the project-instructions text on their own
  manifest.json                  version, what's new, files with size + sha256
"""
from __future__ import annotations

import hashlib
import io
import json
import os
import re
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import dsecov  # noqa: E402

NAME = "dse-econ-coverage"
SKILL_FILES = ["SKILL.md", "dsecov.py", "syllabus.json", "keywords.json", "teacher/instructions.txt",
               "LICENSE", "NOTICE.md"]
FILES = {
    f"{NAME}.zip": ("dse-econ-coverage (everything, .zip)", "dse-econ-coverage（完整版，.zip）",
                    "The file to download for Grok, Claude or a coding agent. Do not unzip it.",
                    "Grok、Claude 或編程 AI 用這個檔案，毋須解壓。"),
    f"{NAME}-chatgpt.zip": ("dse-econ-coverage for ChatGPT (.zip)", "dse-econ-coverage（ChatGPT 版，.zip）",
                            "The ChatGPT version: upload it with Plugins ▸ Upload plugin. Do not unzip it.",
                            "ChatGPT 專用版本，在 Plugins ▸ Upload plugin 上載。毋須解壓。"),
    "SKILL.md": ("Guide (SKILL.md)", "指南（SKILL.md）",
                 "Only if your AI cannot open the .zip: the guide on its own (also inside the zip).",
                 "AI 打不開 .zip 時才需要：單獨的指南（.zip 內已附）。"),
    "instructions.txt": ("Instructions text", "指示文字",
                         "The text to paste into your ChatGPT or Grok project's Instructions (also inside the zip).",
                         "貼到 ChatGPT 或 Grok 專案 Instructions（指示）一欄的文字（.zip 內已附）。"),
}
STAMP = (2026, 1, 1, 0, 0, 0)
REPORT_DATE = "2026-01-01"          # sample reports are dated, so pin it


def syllabus_block(syl: dict) -> str:
    """The editor's LIST and EXCLUDED (dsecov.syllabus_list / excluded_list), as code blocks."""
    return ("LIST\n\n```\n" + dsecov.syllabus_list(syl) + "\n```\n\n"
            "EXCLUDED (the guide says these are NOT required)\n\n```\n" + dsecov.excluded_list(syl) + "\n```")


def synced_skill(syl: dict) -> str:
    text = (ROOT / "SKILL.md").read_text(encoding="utf-8")
    new, n = re.subn(r"(<!-- BEGIN SYLLABUS -->\n).*?(\n<!-- END SYLLABUS -->)",
                     lambda m: m.group(1) + syllabus_block(syl) + m.group(2), text, flags=re.S)
    if n != 1:
        raise SystemExit("build: SKILL.md lost its <!-- BEGIN/END SYLLABUS --> markers")
    return new


def version() -> tuple[str, dict]:
    """Top CHANGELOG entry: '## X.Y.Z — date' then '- en:' / '- zh:' lines."""
    text = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    m = re.search(r"^## (\d+\.\d+\.\d+) — (\S+)\n(.*?)(?=^## |\Z)", text, re.M | re.S)
    if not m:
        raise SystemExit("build: CHANGELOG.md needs a '## X.Y.Z — YYYY-MM-DD' entry")
    news = {"en": re.findall(r"^- en: (.+)$", m.group(3), re.M), "zh": re.findall(r"^- zh: (.+)$", m.group(3), re.M)}
    if m.group(1) != dsecov.__version__:
        raise SystemExit(f"build: CHANGELOG {m.group(1)} != dsecov.__version__ {dsecov.__version__}")
    return m.group(1), {"date": m.group(2), **news}


def _zip(entries: dict[str, bytes]) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in entries.items():
            info = zipfile.ZipInfo(name, STAMP)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            z.writestr(info, data)
    return buf.getvalue()


def skill_entries(skill: str) -> dict[str, bytes]:
    out = {}
    for rel in SKILL_FILES:
        data = skill.encode("utf-8") if rel == "SKILL.md" else (ROOT / rel).read_bytes()
        out[Path(rel).name] = data
    return out


def plugin_json(ver: str) -> dict:
    return {"name": NAME, "version": ver,
            "description": "HKDSE Economics syllabus coverage: map every question of a paper or mock set to the "
                           "EDB syllabus and get the coverage %, gaps and a PDF report (English / 繁體中文).",
            "author": {"name": "dinomartino"}, "keywords": ["HKDSE", "economics", "syllabus", "coverage"],
            "skills": "./skills/"}


def build() -> dict[str, bytes]:
    syl = dsecov.load_syllabus()
    skill = synced_skill(syl)
    ver, news = version()
    files = skill_entries(skill)
    out = {
        f"{NAME}.zip": _zip({f"{NAME}/{k}": v for k, v in files.items()}),
        f"{NAME}-chatgpt.zip": _zip({".codex-plugin/plugin.json":
                                     (json.dumps(plugin_json(ver), ensure_ascii=False, indent=2) + "\n").encode(),
                                     **{f"skills/{NAME}/{k}": v for k, v in files.items()}}),
        "SKILL.md": skill.encode("utf-8"),
        "instructions.txt": (ROOT / "teacher/instructions.txt").read_bytes(),
    }
    manifest = {
        "name": NAME, "version": ver, "date": news["date"], "whats_new": {"en": news["en"], "zh": news["zh"]},
        "syllabus": syl["id"],
        "instructions_text": (ROOT / "teacher/instructions.txt").read_text(encoding="utf-8"),
        "files": [{"name": n, "title": t, "title_zh": tz, "description": d, "description_zh": dz,
                   "size": len(out[n]), "sha256": hashlib.sha256(out[n]).hexdigest()}
                  for n, (t, tz, d, dz) in FILES.items()],
    }
    out["manifest.json"] = (json.dumps(manifest, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    return {"SKILL.md": skill, "download": out}


def sample_reports() -> None:
    """samples/reports/: what a teacher gets back for the sample papers."""
    rep = ROOT / "samples" / "reports"
    rep.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, DSECOV_DATE=REPORT_DATE)
    # mock-b-en: the Chinese paper with the report's words in English (names stay Chinese)
    for out, stem, extra in (("mock-a", "mock-a", []), ("mock-b", "mock-b", []),
                             ("mock-b-en", "mock-b", ["--report-lang", "en"])):
        subprocess.run([sys.executable, str(ROOT / "dsecov.py"), "report", str(ROOT / f"samples/{stem}.mapping.json"),
                        "--pdf", str(rep / f"{out}.pdf"), "--md", str(rep / f"{out}.md"), *extra],
                       check=True, env=env, stdout=subprocess.DEVNULL)


def main() -> int:
    check = "--check" in sys.argv
    built = build()
    stale = []
    if (ROOT / "SKILL.md").read_text(encoding="utf-8") != built["SKILL.md"]:
        stale.append("SKILL.md")
    for name, data in built["download"].items():
        p = ROOT / "download" / name
        if not p.exists() or p.read_bytes() != data:
            stale.append(f"download/{name}")
    if check:
        if stale:
            print("build --check: out of date, run python tools/build.py:\n  " + "\n  ".join(stale))
            return 1
        print("build --check: OK")
        return 0
    (ROOT / "SKILL.md").write_text(built["SKILL.md"], encoding="utf-8")
    (ROOT / "download").mkdir(exist_ok=True)
    for name, data in built["download"].items():
        (ROOT / "download" / name).write_bytes(data)
    if "--no-samples" not in sys.argv:
        sample_reports()
    print("build: wrote SKILL.md, download/ (" + ", ".join(built["download"]) + ") and samples/reports/")
    return 0


if __name__ == "__main__":
    sys.exit(main())
