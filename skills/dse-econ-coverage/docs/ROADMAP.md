# Roadmap

## Next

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
