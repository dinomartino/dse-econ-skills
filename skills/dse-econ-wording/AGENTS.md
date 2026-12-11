# dse-econ-wording: working notes for AI agents

This folder is one skill of the **dse-econ-skills** repo. Read the repo's `AGENTS.md` first
(git rules, branches, releases, tests are the spec), then this, then `docs/DECISIONS.md` (why
things are the way they are). If an `AGENTS.local.md` sits beside this file, read it too: the
maintainer's own notes, never in git. Sister skills (same owner, same layout): dse-econ-graph
and dse-econ-coverage. This folder is self-contained: every command below runs from this
folder and nothing outside it is required.

## Setup

```sh
python -m unittest          # Python 3.9+, stdlib only
python tools/build.py --check
```

## Who this is for

- **Users: Hong Kong secondary-school economics teachers and their students.** They know
  nothing about code. Never ask them to install, run or edit anything. They share MC
  or long questions with their AI and get suggested changes back.
- **AIs:** Claude, ChatGPT, Grok (chat skills / plugins) and coding agents. One SKILL.md
  for all; keep it provider-neutral.

## The contract with the user

The user shares MC or long questions. The AI replies with numbered changes (where, before →
after, one reason), applies only the ones the user accepts, and gives back the improved
questions. Numbers, the order of options and statements, the key and the economics terms
never change; in a long question neither do its parts, labels, marks, command words and
the number of points asked: the script's guards stop any change that breaks one (for MC a
dropped term is a note, as in the editor). Every change to this repo must keep that true.

## How it works

```
paper ─► dseword.py read ─► questions.json ─► dseword.py check / terms ─► (AI writes changes.json)
      ─► dseword.py review ─► guarded changes + diff + notes ─► (user picks) ─► dseword.py apply ─► improved paper
```

| Path | What | Edit? |
|---|---|---|
| `dseword.py` | The whole tool, one file, stdlib only, offline. | yes |
| `SKILL.md` | The guide the AI follows (hand-written). Phrases in `tests/fixtures/facts.json` must stay in it; its "Long questions" part states the counts of `tools/lq-measure.json`. | yes |
| `house-style.json` | The editor's finding ids, words, Simplified-character list and deny list; `lq`: the long-question profile. | **never by hand**: `tools/build.py` |
| `tools/lq-measure.json` | The Paper 2 measurements (16 papers, 219 questions, 665 parts): counts and generic templates, no question text. The `lq` section of `house-style.json` is built from it. | only with a new measurement (see `docs/DECISIONS.md`) |
| `edb-terms.json` | The EDB glossary as the editor reads it. Not MIT: see `NOTICE.md`. | **never by hand**: `tools/build.py` |
| `tests/fixtures/editor-golden.json` | The editor's own answers on `editor-cases.json`, its data, and hashes of its rules. | **never by hand**: `tools/editor-golden/run.sh` |
| `tests/fixtures/editor-cases.json`, `facts.json` | Cases and phrases written for this repo. | yes |
| `tests/fixtures/lq-case-inputs.json` | Long-question cases written for this repo (commands, counts, findings). | yes |
| `tools/lq-cases.json` | dseword's answers on them, for the editor's port of the long-question rules (it copies this file). | **never by hand**: `tools/build.py` |
| `teacher/instructions.txt` | Text pasted into a ChatGPT / Grok project, < 1600 characters. | yes |
| `samples/` | Questions written for this repo (never real past papers), the changes an AI might send, and `reports/` (built). | yes, except `reports/` |
| `tools/build.py` | Writes the data files, `download/` and `samples/reports/`; `--check` for tests. | yes |
| `download/` | Built files + `manifest.json`. | **never by hand** |
| `CHANGELOG.md` | Top entry = `dseword.__version__` + teacher-facing `- en:` / `- zh:` lines. | yes |

## Rules

1. **Mirror the Econ Worksheet editor** for MC. Its "Improve wording" and HKDSE house style are the
   reference: the style check, the finding words, the guards (numbers, order, key), the diff,
   the label strip, the reply format and the glossary data. `check_style`, `numbers_moved`,
   `order_moved`, `digit_groups`, `diff_text`, `option_number`, `STRIP` are ports, pinned by
   `tests/test_alignment.py` against the golden file. When the editor changes:
   `DSE_EDITOR=<editor checkout> tools/editor-golden/run.sh` (read-only on the editor),
   `python tools/build.py`, make the tests pass, re-read SKILL.md against the editor's rules
   and update the pins in `test_alignment.py`; note it in `docs/DECISIONS.md`. With
   an editor checkout (`DSE_EDITOR`, else a `DSE_ECON_Worksheet-editor` folder beside this
   one or beside the repo), `test_live_editor_still_agrees` fails as soon as the editor's
   sources differ from the golden's. Where the skill differs on purpose, it is listed in
   `docs/DECISIONS.md`.
2. **Never copy the editor's source or prompt text into this repo.** The golden holds
   results, data and sha256 hashes only; SKILL.md says the rules in its own words.
3. **No past-paper text.** Rules and counts only: no question text, numbers or ids from any
   HKDSE (or other) paper, in code, docs, tests or samples.
4. **Everything a user reads is bilingual** (English + Hong Kong Traditional Chinese, EDB
   terms) and free of code words.
5. **Self-contained and offline:** stdlib only, no network, no absolute paths or repo URLs.
6. **Download file names** (`dse-econ-wording.zip`, `dse-econ-wording-chatgpt.zip`,
   `SKILL.md`, `instructions.txt`, `manifest.json`) become a public contract once published.
7. **Tests are the spec.** Never make a check pass by changing the check or the golden.
8. After any change: `python tools/build.py`, `python -m unittest`, and read the changed
   `samples/reports/*.md`.
9. **Long questions are measured, not mirrored.** The editor has no long-question wording yet;
   the skill's long-question check (`check_lq`, `commands_of`, `lq_guards`) reads the `lq`
   section of `house-style.json`, built from `tools/lq-measure.json`. A new measurement
   replaces that file whole (counts and generic templates only; no private ids, paths or
   question numbers: `tools/audit.py` and rule 3), then `python tools/build.py`, re-read
   SKILL.md's "Long questions" against it, and note it in `docs/DECISIONS.md`.

## Release (only when the maintainer asks)

New top entry in `CHANGELOG.md`, bump `dseword.__version__`, `python tools/build.py`, tests,
commit on a branch, merge to `develop`. The maintainer decides when `develop` goes to `main`;
then, from the repo root on `main`: `python tools/release.py wording "short title"`
(`--dry-run` first). It tags `wording-vX.Y.Z` and makes a GitHub release with every skill's
zips plus this skill's `SKILL.md`, `instructions.txt` and `manifest.json`.
