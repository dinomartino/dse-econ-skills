# dse-econ-coverage — working notes for AI agents

This folder is one skill of the **dse-econ-skills** repo. Read the repo's
`AGENTS.md` first (git rules, branches, releases, tests are the spec), then
this, then `docs/ROADMAP.md` (what to do next) and `docs/DECISIONS.md` (why
things are the way they are); at the end of a session, update both. If an
`AGENTS.local.md` sits beside this file, read it too: the maintainer's own
notes, never in git. Sister skills: dse-econ-graph and dse-econ-wording
(same owner, same conventions).

## Setup

```sh
git clone https://github.com/dinomartino/dse-econ-skills.git
cd dse-econ-skills/skills/dse-econ-coverage
python -m unittest            # Python 3.9+; matplotlib for the PDF tests
python tools/build.py --check
```

Every command runs from this folder; nothing outside it is needed.
Optional: PyMuPDF and python-docx (their extract tests skip without them).
With a checkout of the Econ Worksheet editor (`DSE_EDITOR`, else a
`DSE_ECON_Worksheet-editor` folder beside this one or beside the repo),
`tests/test_alignment.py` also checks the editor's live `origin/develop`
syllabus, and `tools/editor-golden/run.sh` can re-export the golden file
(it needs the editor's `node_modules`; it never changes the editor).

## Who this is for

- **Users: Hong Kong secondary-school economics teachers and their
  students.** They know nothing about code. Never ask them to install,
  run, clone or edit anything. They share a paper with their AI and get a
  coverage report back.
- **The maintainer** uses voice typing ("Germany" = Gemini, "grog" = Grok,
  "ship" = skill), wants short answers and few questions.
- **AIs:** Grok, Claude, ChatGPT (chat skills / plugins) and coding agents
  (Claude Code, Codex, OpenCode). One SKILL.md for all; keep it
  provider-neutral.

## The contract with the user

**The user shares a paper (or several papers of one mock set). The AI
replies with the short coverage summary and the PDF report only:** no
code, no questions. Topic names follow the paper's language; the rest of
the report follows the paper's language too unless the user asks for the
other (English / Chinese, `--report-lang`). Topic names come only
from `syllabus.json`; the model gives ids, the script refuses unknown ids.
Every change must keep this true.

## How it works

```
paper(s) ─► dsecov.py extract ─► questions.json ─► (AI sets picks: code, main/also, band, conf, why; `suggest` gives hints)
        ─► mapping.json ─► dsecov.py report ─► summary (chat) + PDF / HTML / MD / JSON
```

| Path | What | Edit? |
|---|---|---|
| `dsecov.py` | The whole tool, one file, stdlib + matplotlib (PDF) + optional PyMuPDF/pypdf/python-docx. Runs offline in every AI sandbox. | yes |
| `syllabus.json` | The worksheet editor's EDB 2025 syllabus, byte for byte (topics A–J, EL1, EL2 → key points `C.ped` → points `C.ped#arc`, EN + 繁中 names, lesson hours, NOT-required limits). Not MIT: see `NOTICE.md`. | **never by hand**: copy the editor's (`tests/fixtures/editor-golden.json` → `syllabus`) |
| `keywords.json` | This project's keyword hints per key point, for `suggest` only. | yes |
| `tests/fixtures/editor-golden.json` | The editor's own answers (syllabus, LIST/EXCLUDED, prompt, report words, `buildReport` on `editor-cases.json`), written by `tools/editor-golden/run.sh`. | **never by hand** |
| `LICENSE`, `NOTICE.md` | MIT (as dse-econ-graph); the EDB data notice. | rarely |
| `SKILL.md` | The guide the AI follows. Prose hand-written; the block between `<!-- BEGIN SYLLABUS -->` markers is generated from `syllabus.json`. | prose only |
| `teacher/instructions.txt` | Text pasted into a ChatGPT / Grok project. Provider-neutral, < 1600 chars. | yes |
| `samples/` | Papers written for this repo (never real past papers or copyrighted text), their mappings (the expected answer) and `reports/` (built). | yes, except `reports/` |
| `tests/` | `python -m unittest` (also runs under pytest). | yes |
| `tools/build.py` | Syncs SKILL.md, writes `download/` and `samples/reports/`; `--check` for tests. | yes |
| `download/` | Built files + `manifest.json`. | **never by hand** |
| `CHANGELOG.md` | Top entry = `dsecov.__version__` + teacher-facing `- en:` / `- zh:` lines. | yes |

## Tests are the spec

See the repo's `AGENTS.md` → Tests are the spec. Never make a check pass by changing the
check; if a test looks wrong, stop and say why.

## Rules

1. **Never let the model invent topics.** Reports print names from
   `syllabus.json` only; `check` rejects ids that are not in it.
2. **Everything a user reads is bilingual** (English + Traditional
   Chinese, HK wording, EDB glossary terms as in dse-econ-graph:
   效率損失, 界外效應, 通脹差距, 津貼, 勞力) and free of code words.
3. **Self-contained and offline:** no network at run time except the
   optional Chinese-font download fallback. No new dependencies; the PDF
   uses matplotlib only.
4. **Download filenames** (`dse-econ-coverage.zip`,
   `dse-econ-coverage-chatgpt.zip`, `SKILL.md`, `instructions.txt`,
   `manifest.json`) become a public contract once published: never rename
   or remove one after that.
5. **Mirror the worksheet editor.** The coverage check of
   DSE_ECON_Worksheet-editor (`src/syllabus/`, `src/coverage/`) is the reference: its syllabus data, prompt rules,
   scoring (`buildReport`), report words and sections, paper-language rule,
   report-language choice and whole-set totals. `build_report`, `WORDS`,
   `syllabus_list`, `report_language`, `report_file_name` are ports of it,
   pinned by `tests/test_alignment.py` against
   `tests/fixtures/editor-golden.json`. When the editor changes:
   `tools/editor-golden/run.sh` (read-only on the editor), copy a changed
   syllabus into `syllabus.json`, make the tests pass, note it in
   `docs/DECISIONS.md`. Never edit the editor from here. Where the skill
   differs on purpose, it is listed in `docs/DECISIONS.md`.
6. After any change: `python tools/build.py`, `python -m unittest`, and
   look at the changed sample PDFs (`samples/reports/*.pdf`, EN and 中文).
   PDFs render a little differently per machine (fonts): if you did not
   change the report, `git checkout -- samples/reports/`.

## Release (only when the maintainer asks)

1. New top entry in `CHANGELOG.md` and bump `dsecov.__version__`.
2. `python tools/build.py`, tests, look at the PDFs, commit on a feature
   branch, merge to `develop`.
3. The maintainer decides when `develop` goes to `main`.
4. From the repo root, on `main`: `python tools/release.py coverage "short
   title"` (`--dry-run` first). It tags `coverage-vX.Y.Z` and makes a GitHub
   release marked latest with every skill's zips, plus this skill's
   `SKILL.md`, `instructions.txt` and `manifest.json`. The Mentor site reads
   `skills/dse-econ-coverage/download/manifest.json` from `main` and links
   `releases/latest/download/<zip>`.
