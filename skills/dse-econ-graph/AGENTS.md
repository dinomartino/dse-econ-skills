# dse-econ-graph — working notes for AI agents

This folder is one skill of the **dse-econ-skills** repo. Read the repo's
`AGENTS.md` first (git rules, branches, releases, tests are the spec), then
this, then `docs/ROADMAP.md` (what to do next) and `docs/DECISIONS.md` (why
things are the way they are). At the end of a session, update both. If an
`AGENTS.local.md` sits beside this file, read it too: the maintainer's own
notes, never in git. Every command below runs from this folder.

## Who this is for

- **End user: a Hong Kong secondary-school economics teacher.** Knows
  nothing about code, GitHub, Python or files beyond "download" and
  "copy & paste". Never ask them to install, run, clone or edit anything.
- **The only thing they touch:** the maintainer's own website, which has
  download buttons for the files in `download/`, plus their AI chat.
- **AIs, in the order we recommend them:** Grok (works in Hong Kong),
  then Claude, then ChatGPT (both need a VPN in HK). Gemini handled it
  poorly and is no longer offered to teachers, but don't break it. Keep
  SKILL.md and `instructions.txt` provider-neutral; per-AI setup steps live
  in `teacher/setup.json` (`providers`).
- **One download: `dse-econ-graph.zip`.** It holds SKILL.md,
  instructions.txt, dsegraph.py and every template (the claude.ai skill
  layout). Teachers upload it as-is: a Skill in Grok (Plugins ▸ Skills ▸ Add
  skill ▸ Upload skill file, checked on grok.com 2026-10-03) and in Claude;
  ChatGPT takes its own zip plus the instructions text in a project. The AI unzips it and imports the
  library from the folder (pasting the library is the fallback).
  **ChatGPT needs its own zip**, `dse-econ-graph-chatgpt.zip`: its Upload
  plugin rejects the claude.ai layout and wants `.codex-plugin/plugin.json`
  + `skills/dse-econ-graph/`. Claude needs `dse-econ-graph/SKILL.md` at the
  zip's top, so one zip can't serve both. The build makes both.
- **The maintainer** (repo owner) uses voice typing: "Germany" = Gemini,
  "grog" = Grok, "ship" = skill. They want short answers and few questions.
  They already have the website, so don't propose another one or a hosted
  draw page (declined 2026-10-02).

## The contract with the teacher

**The teacher pastes a question and its marking scheme. The AI replies with
the finished picture only:** no code, no explanation, no questions. The
language follows the question (中文 question → 中文 diagram), with one
picture per part. Every change must keep this true. Code appears only in
the colab.new fallback, when the AI can't show pictures or Chinese.

## How it works

```
teacher ──► Grok Skill / Claude Skill (dse-econ-graph.zip)
            · ChatGPT plugin + Project (instructions text)  · any chat (attach the zip)
              │  the AI writes ONE script = whole dsegraph library + diagram
              ▼  runs it in its offline sandbox ▸ picture shown in chat
           fallback: script for colab.new (no picture / no Chinese font)
```

| Path | What | Edit? |
|---|---|---|
| `dsegraph.py` | The drawing library (matplotlib + pillow). Source of truth. | yes |
| `examples/NN_*.py` | Templates: `diagram(lang)` makes EN and ZH. The docstring's `Topic:` / `Use for:` lines build the guide's index; all template code is pasted into SKILL.md. | yes |
| `SKILL.md` | The guide the AI follows. Prose is hand-written; blocks between `<!-- BEGIN x -->` / `<!-- END x -->` are generated. | prose only |
| `teacher/instructions.txt` | Text the teacher pastes into the Grok / ChatGPT project instructions. Provider-neutral, short (< 1600 chars). Also in the zip, in the manifest (`instructions_text`) and synced into README. | yes |
| `teacher/setup.json` | Setup steps shown on the website, EN + 繁中: one entry per AI in `providers`, plus `use`, `quick`, `updating`. | yes |
| `README.md` | Teacher-first page (EN + 繁中). The block between `<!-- BEGIN INSTRUCTIONS -->` markers is generated. | yes, except that block |
| `CHANGELOG.md` | Top entry = current version + "what's new" (`- en:` / `- zh:` lines). | yes |
| `download/` | Built files for the website + `manifest.json`. | **never by hand** |
| `gallery/` | PNGs rendered from `examples/`; `gallery/chat/` from `chat/variants/`. | built |
| `chat/variants/NNx_*.py` | Chat-only variants for DSEconMentor's chat tutor (e.g. `13b_supply_increase`: 13 with the shift reversed). Same format as the templates plus a `Variant of: NN_name` line. Not in SKILL.md, the zips or the manifest. | yes |
| `chat/meta.json` | Per diagram id (templates and variants): `caption`, `alt`, `shows_zh`, `labels`, en + zh. The build stops if an id lacks an entry. | yes |
| `download/chat-catalogue.json` | Every template and variant with its texts, PNG paths, sizes and sha256. Read by DSEconMentor's chat tutor through a sync pinned to a commit. Not a teacher download (not in `FILES`). | **never by hand** |
| `tools/build.py` | Syncs SKILL.md, renders gallery, runs every template exactly as pasted from SKILL.md under the library (the "pasted test"), writes `download/`. | yes |
| `recipes/schema.json`, `recipes/glossary.json` | The diagram recipe format (v1) and its words (EN + 繁中) for DSEconMentor's chat renderer. See `recipes/README.md`. | yes (add, never rename) |
| `recipes/<id>.json`, `recipes/fit.json` | One recipe per catalogue id with `geom` (the template's own numbers); `fit.json` says which ones the schema covers fully. | yes |
| `recipes/golden/` | Every template's picture as primitives, traced with fixed fonts by `tools/trace.py`. | **never by hand** |
| `tools/trace.py`, `tools/recipes.py` | Write / check the golden scenes; check every recipe against its scene. Both run in `build.py`. | yes |

## Where the diagrams come from

The templates mirror the answer diagrams in the marking schemes of the
maintainer's own teaching materials. Those materials are private: never copy
their text, questions or images into this repo (where they live is in
`AGENTS.local.md`, when present).
- **Scope: supply & demand and AD-AS only** (maintainer, 2026-10-02).
  Monopoly, PPF, trade, exchange rate, money market and Lorenz are out.
  The materials have no AD-AS images, so those templates follow the
  written requirements.

## Tests are the spec

See the repo's `AGENTS.md` → Tests are the spec. Never make a check pass by changing the
check, never regenerate goldens to match the code; if a test looks wrong, stop and say why.

## Rules

1. **Download filenames are a public contract.** `SKILL.md`, `SKILL.txt`,
   `instructions.txt`, `dse-econ-graph.zip`, `dse-econ-graph-chatgpt.zip` and
   `manifest.json`: never rename or remove one. Adding files or manifest
   fields is fine. Links: `raw…/dse-econ-skills/main/skills/dse-econ-graph/download/<name>`
   for reading; `releases/latest/download/<zip>` for the zips (every release
   of the repo carries every skill's zips); `releases/download/graph-vX.Y.Z/<name>`
   for the files whose names other skills share (SKILL.md, SKILL.txt,
   instructions.txt, manifest.json). The old `dinomartino/dse-econ-graph`
   links stay frozen at 1.7.3.
2. **Everything a teacher reads is bilingual** (English + Traditional
   Chinese, HK wording, EDB glossary terms), short, and free of code words.
3. **Diagrams:** black and white, HKEAA marking-scheme look, computed
   geometry (`meet`, `Line.x`, `shift`). Economics rules are in SKILL.md
   ("Economics that is easy to get wrong"). TR diagrams show only the
   change in TR.
4. **SKILL.md must stay self-contained:** Grok's and ChatGPT's sandboxes have no internet,
   so the AI pastes the whole library into its script. Keep the library
   lean, because every extra line is pasted on every request.
5. **Adding a template:** next free number, the docstring format of the
   others (`Topic:` must be one of `TOPICS` in `tools/build.py`; `Use for:`
   with the scheme IDs), under ~2.2 KB, and render and look at both PNGs.
6. **Adding an AI:** add an entry to `providers` in `teacher/setup.json`
   (check the real button names), a row in README's table, and a test in
   `docs/grok-test.md`. Don't put provider-only rules in SKILL.md unless
   that AI needs them; the same file must work everywhere.
7. After any change, run `python tools/build.py` and **look at the changed
   gallery PNGs** (Read them) before committing. Check both `_en` and `_zh`.
   On a machine without Times New Roman (Linux) every PNG re-renders a
   little differently: `git checkout -- gallery/<file>` the ones whose
   template you did not change, then `python tools/build.py --no-render` so
   the catalogue's sha256 describes the committed PNGs.
8. **Chat variants and the catalogue.** `chat/variants/` never goes into
   SKILL.md, the zips, `FILES` or the manifest's `gallery[]` (teachers see
   that list). Catalogue ids (every template and variant id) are a contract:
   DSEconMentor saves them in chat messages, so never rename or remove one.
   A new template or variant needs a complete `chat/meta.json` entry
   (Traditional Chinese, HK wording, the glossary in SKILL.md).

9. **Recipes match their templates.** Every catalogue id has `recipes/<id>.json`
   and a `recipes/fit.json` entry. Changing a template means changing its
   recipe in the same commit (names, levels, `geom`) and re-tracing
   (`python tools/build.py`, or `python tools/trace.py` after a `--no-render`
   build); `tools/recipes.py` must pass. Golden scenes need Liberation Serif and
   Noto Serif CJK TC installed (the trace refuses other fonts). Recipes, the
   schema and the glossary are chat-only: never in SKILL.md, the zips, `FILES`
   or `gallery[]`. Schema fields and glossary keys are a contract like ids.

## Release (only when the maintainer asks)

1. Add a new top entry to `CHANGELOG.md` (`## X.Y.Z — YYYY-MM-DD`, then
   `- en:` / `- zh:` lines written for teachers).
2. `python tools/build.py` → check gallery → commit on a branch, merge to
   `develop`. The maintainer decides when `develop` goes to `main`.
3. From the repo root, on `main`: `python tools/release.py graph "short
   title"` (`--dry-run` first). It checks, tags `graph-vX.Y.Z` and creates
   the GitHub release with every skill's zips and this skill's other
   `download/` files.

The website picks up the new `manifest.json` within about 5 minutes.
