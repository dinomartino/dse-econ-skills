# Decisions

## 2026-11-29: first version, a port of the editor's "Improve wording"

- **Pinned to the editor by results, not by copies.** `tools/editor-golden/run.sh` runs the
  editor's own code on `tests/fixtures/editor-cases.json` (cases written here) and records
  the results, the data the checks need (finding words as templates, Simplified-character
  list, deny list, parsed glossary) and the sha256 of the house-style block, of the wording
  rules and of the editor files listed in `tests/editor_sources.py`. No editor code or prompt
  text is in this repo, so it can be public.
- **SKILL.md states the house style in its own words.** The editor's block is the measured
  profile (v4, 725 HKDSE Paper 1 questions); SKILL.md keeps its sections A–G, counts and
  forms. `facts.json` lists phrases that must be in both the editor's block (checked at
  export) and SKILL.md; the profile and rules hashes are pinned in `test_alignment.py`, so a
  changed editor rule fails a test until SKILL.md is re-read.
- **Chat, not a review panel.** The editor offers each change as a card with Accept /
  Accept all / Discard. Here the AI lists numbered changes and applies the ones the teacher
  accepts (`apply --only/--skip`). Same per-change reason, same diff (`diff_text`).
- **Field ids and reply format as the editor's** (`q3.stem1`, `q3.s1`, `q3.A`;
  `{"items":[{"q","answer","fields":[{"id","en","zh","why"}]}]}`), keyed by the question's
  printed number rather than its position.
- **Guards as the editor's**: numbers (digit groups, thousands separators ignored), order
  (bigram similarity, margin 0.15), key (a different answer letter blocks every change of
  that question); a label the paper prints is dropped unless the teacher's text starts that
  way; a language the text did not have is ignored.

### Where the skill differs on purpose

1. **Combination options: an exact order guard (the editor now does the same).** A
   similarity guard reads "(1) & (2)" → "(1) and (2) only" as moved, because the new text is
   closer to option B "(1) and (3) only" than to its own old text, which would block the fix
   the style check asks for. The editor fixed this (golden: the last order case is now
   `false`); the skill had done it first. When every option names statements, both compare the
   statement numbers each option names, in order: moved only if they change, so "(2) and (1)"
   → "(1) and (2) only" still counts as moved. Other lists use the similarity guard.
2. **Notes the editor does not give** (shown, never a block): an EDB term a change drops
   (the editor's rule 5 says keep them; the editor does not check it in code), a non-Hong-Kong
   form of an EDB term in 中文 (the editor's deny list, 'wrong' rows only, never inside a
   longer glossary term; the editor's Check terms runs these only against an English source,
   the skill on any 中文 text), a blank or a bold word that disappears.
3. **A lighter 中文 tidy.** The editor tidies a reply with its translator's normaliser (Hong
   Kong forms, full-width punctuation). The skill converts the editor's Simplified-only
   characters and half-width ，？：；！ beside Chinese; the style check flags the rest.
4. **Reading papers.** The editor works on its own documents. The skill reads .docx (stdlib),
   text, Markdown, HTML and JSON, and PDF where a reader is installed; the AI writes
   `questions.json` itself when that fails.
