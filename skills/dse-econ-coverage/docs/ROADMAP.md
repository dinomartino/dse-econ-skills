# Roadmap

## Next

0. **Topic scope (unreleased, on `develop`).** At the next release, its
   CHANGELOG lines:
   - en: Papers with their own topics: if the Econ Worksheet editor (or you) says which topics a paper covers, the report counts and lists gaps only within them, and names the questions that fall outside.
   - zh: 試卷可設定自己的課題範圍：如 Econ Worksheet 編輯器（或你）指明試卷涵蓋哪些課題，報告只會在這些課題內計算覆蓋及列出缺口，並指出哪些題目在範圍以外。
   Open for the maintainer: a scope ticking both Elective Parts counts both
   (`docs/DECISIONS.md` 2026-12-03).
1. **First release from dse-econ-skills** (`coverage-v0.3.1`, "new home"),
   when the maintainer asks: `python tools/release.py coverage "…"` from the
   repo root. Keep the download file names stable (AGENTS.md rule 4).
2. **Read the editor's worksheet files exactly** in `extract` (now a
   generic JSON `{"questions": [{"q", "text", "marks", "parts"}]}`), using
   the editor's marked units (sub-parts with their own marks).
3. **One shared syllabus file.** `syllabus.json` is a copy of the editor's,
   pinned by tests; a later step could publish it once for both.
4. **Try it in each AI** with the sample papers (`docs/agent-test.md`):
   Grok skill upload, Claude skill upload, ChatGPT plugin, Claude Code /
   Codex / OpenCode.

## Later

- The Mentor website: an in-site check beside the download.
- Compare two mock sets, or a set against the DSE weighting of past years.
- The older (pre-2025) guide as a second edition for the 2026–27 exams, if
  teachers ask.
