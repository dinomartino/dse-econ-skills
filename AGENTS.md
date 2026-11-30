# dse-econ-skills: working notes for AI agents

One public repo for the maintainer's HKDSE Economics skills. Read this first, then the
`AGENTS.md` of the skill you work on (`skills/<name>/AGENTS.md`). If an `AGENTS.local.md`
sits beside either file, read it too: the maintainer's own notes, git-ignored and never
published.

## Layout

```
README.md            teacher-first index (EN + 繁中), one row per skill
AGENTS.md            this file: rules for every skill
LICENSE (MIT)        NOTICE.md (the EDB data some skills carry; not MIT)
manifest.json        built index: each skill's version, tag, folder and manifest (tools/check.py --write)
skills/dse-econ-graph/      HKEAA-style diagrams          tag graph-vX.Y.Z
skills/dse-econ-coverage/   syllabus coverage of a paper  tag coverage-vX.Y.Z
skills/dse-econ-wording/    HKDSE Paper 1 MC wording      tag wording-vX.Y.Z
tools/check.py       every skill's checks + the audit + the index; what must pass before a push
tools/audit.py       nothing private in the tree or the zips
tools/release.py     `release.py <skill> "title"`: tags and releases one skill
```

Each skill folder is **self-contained**: its `SKILL.md` at the top, its own tests,
`tools/build.py`, `download/`, `CHANGELOG.md`, version and zips. Every command in a skill's
`AGENTS.md` runs from that skill's folder. Don't share code between skills until it clearly
pays off; a skill must keep working if its folder is copied out alone.

## Who this is for

- **Users: Hong Kong secondary-school economics teachers and their students.** They know
  nothing about code. Never ask them to install, run, clone or edit anything. They download
  a zip (from the DSE Econ Mentor website or a release here) and talk to their AI.
- **AIs:** Grok, Claude, ChatGPT (chat skills / plugins) and coding agents (Claude Code,
  Codex, OpenCode). One `SKILL.md` per skill for all of them: keep it provider-neutral.

## Rules for every skill

1. **Everything a user reads is bilingual** (English + Hong Kong Traditional Chinese, EDB
   glossary terms), short, and free of code words.
2. **Download file names are a public contract**: a skill's two zips, `SKILL.md`,
   `instructions.txt`, `manifest.json` (and graph's `SKILL.txt`). Never rename or remove one.
   Zip names differ per skill, so every release carries every skill's zips and
   `releases/latest/download/<zip>` always works. The shared names (`SKILL.md`,
   `instructions.txt`, `manifest.json`) are read from raw
   `main/skills/<name>/download/` or from that skill's own release tag.
3. **No past-paper text.** No question text, stems, options or images from HKDSE (or other)
   papers, in code, docs, tests or samples. Samples are written for this repo.
4. **Nothing private.** No task or decision ids of the maintainer's tracker, private folder,
   server or repo names, personal e-mail addresses or keys. Private notes go in
   `AGENTS.local.md` (git-ignored). `tools/audit.py` enforces this on every check; add a
   pattern there, never an exception for one file.
5. **Self-contained and offline at run time:** a skill's script runs in an AI's sandbox with
   no network (graph and coverage may fetch a Chinese font as a fallback only).
6. **The Econ Worksheet editor is the reference** for coverage and wording: their golden
   files (`tests/fixtures/editor-golden.json`) are written only by
   `tools/editor-golden/run.sh`, read-only on the editor. The editor checkout is
   `DSE_EDITOR`, else a `DSE_ECON_Worksheet-editor` folder beside the skill's folder or
   beside this repo; without one the live checks skip.

## Git

- **`develop`** is where work lands: a short branch (`feature/<name>`) from `develop`,
  merged back (`--no-ff`) once `python tools/check.py` passes. Agents push `develop` and
  their own branches themselves.
- **`main` is what is published** (the Mentor site reads `main`; releases are cut from it).
  Merge `develop` into `main`, tag, or release **only on the maintainer's word**.
- **Never force-push**, never rewrite pushed history, never delete `main` or `develop`.
  Delete your own branch only once merged (`git branch -d`, never `-D`).
- Commits on this public repo use the GitHub no-reply e-mail address, never a personal one.

## Checks

```sh
python tools/check.py                 # all skills + audit + index (what CI runs)
python tools/check.py graph wording   # some skills (the audit and index always run)
python tools/check.py --write         # rewrite manifest.json after a version bump
```

Per skill it runs `python -m unittest` (when the skill has `tests/`) and
`python tools/build.py --check`, from the skill's folder. Graph's golden scenes need
Liberation Serif and Noto Serif CJK TC installed; coverage's PDF tests need matplotlib.

## Tests are the spec

**Never make a check pass by changing the check.** Don't delete, skip (`@unittest.skip`,
`@pytest.mark.skip`, `self.skipTest`, an early `return`) or loosen a check
(`assertEqual(a, b)` → `assertTrue(a)`, a wider tolerance), and don't rewrite its expected
values or regenerate goldens to match what the code now does. Don't special-case test inputs
or detect the test runner. Don't add `# type: ignore`, `# noqa` or `except …: pass` to get
green. Don't loosen the test runner's settings, golden tolerances or CI's. Changing a test is
right only when the task changes the behaviour it pins: say so in the commit message (a
`Test-Change: <reason>` line). **If a test looks wrong, or the job can't be done cleanly, stop
and say why.** That is a good result, better than a green check that lies. A person reviews
every diff. End your report with **Tests changed:** added / edited / removed / skipped, each
with one reason.

## Release (only when the maintainer asks)

1. In the skill: new top `CHANGELOG.md` entry, bump its version, `python tools/build.py`,
   look at what changed, commit on a branch, merge to `develop`, `python tools/check.py --write`.
2. The maintainer decides when `develop` goes to `main`.
3. From the repo root, on an up-to-date `main`:
   `python tools/release.py <graph|coverage|wording> "short title" --dry-run`, then without
   `--dry-run`. It runs the checks, tags `<skill>-vX.Y.Z` and creates the GitHub release,
   marked latest, with **every** skill's zips plus this skill's `SKILL.md`,
   `instructions.txt`, `manifest.json` (and graph's `SKILL.txt`).
