# Decisions

Why things are the way they are. Newest first: what was decided, why,
what we rejected.

## 2026-12-28 — Released as 0.4.0: a paper's topic scope

- The topic scope below (2026-12-03) goes out as 0.4.0, a new feature; no code
  change since then.

## 2026-12-03 — A paper's topic scope, as the editor stores it

- **Decided:** mirror the Econ Worksheet editor's paper topic scope (develop
  `5acd80bc`, `src/model/topicScope.ts`, `src/coverage/report.ts`). A mapping, or
  one paper in it, may carry `topicScope` (also read as a list under `scope`):
  the editor's codes, `C` = whole topic, `C.ped` = key point. `read_topic_scope`,
  `scope_key_points`, `scope_codes`, `scope_codes_text` and `topic_tally` port
  `normalizeTopicScope`, `scopeKeyPoints`, `scopeFromKeyPoints`, `scopeCodesText`
  and `topicTally`; `build_report(..., scope)` now also returns `scope` (key points
  in guide order) and `outside` (places whose main pick, else first, is outside),
  as the editor's report.
- **Which scope wins:** `--scope` on the command line, then the mapping's
  `topicScope`, then the papers' own (a set counts them together; one paper on
  all topics makes it all, the editor's `unionScope`), then a text `scope` in the
  mapping (this skill's spec), then `auto`. A text value of `topicScope` is read as
  a `--scope` spec. Missing, `[]` or every topic = the usual rule (no `scope` in
  the report). A code in the grammar this syllabus does not list is kept and
  counts nothing (warning), as the editor keeps a later build's codes.
- **Words:** the editor's `partsScope`, `scopeCounted`, `outsideScope` (EN + 中文)
  replace this skill's own `scopeCustom` / `partsCustom`, also for a `--scope`
  spec: the cover's Scope line is now the editor's (whole paper / whole set) and
  the codes read as the editor prints them ("A–C, E (2/3)"), not the raw spec.
  Section and topic tallies count only key points in scope; a topic wholly outside
  shows tested of all its key points, never "0 / 0". Lesson hours print to one
  decimal (a scope's hours add up fractions).
- **Golden:** `editor-cases.json` has seven scoped cases (`topicScope`), and
  `editor-golden.json` carries their reports and insights plus `scopes` (16 stored
  scopes as the editor reads them: kept codes, key points, summary text). The
  editor's own `src/test/coverage/skill-scoped.json` (from its
  `scripts/emit-skill-scoped-coverage.py`) still matches this code exactly on the
  shared fields; it now also gets `scope` and `outside`.
- **Decided (maintainer, 2026-12-03): "count both".** A scope that ticks both
  Elective Parts counts both (hours and key points of each), unlike the usual
  rule (one Elective Part, the one with more marks); `elective.counted` then
  reads EL1. The editor does the same; no code change.
- **Rejected:** a skill-only reading of `topicScope` (ranges like `A-E`, `-J`):
  a list is the editor's stored form only; this skill's spec stays text.

## 2026-11-30 — One public repo for the skills; this skill public whole

- **Decided:** the skill moved into `dinomartino/dse-econ-skills`
  (`skills/dse-econ-coverage/`), beside dse-econ-graph and dse-econ-wording,
  as one fresh import commit (no history). Its own tag (`coverage-vX.Y.Z`),
  zips and CHANGELOG stay; every release of the repo carries every skill's zips.
- **The golden file goes public whole**, with the editor's coverage prompt
  (`system`): the same prompt has been public in the Econ Worksheet editor's
  repo (`src/coverage/promptText.ts`) since 2026-11-05. So the public-copy
  tooling (a strip of `system`, a scrub of names, a second repo) is gone, and
  `test_skill_md_tags_by_the_editors_rules` always runs.
- **Replaces** the 2026-11-23 decision to publish a scrubbed copy to
  `dinomartino/dse-econ-coverage-skill`; that repo and the old private one are
  archived with a pointer here and keep serving their last files.
- **Editor link:** one env var, `DSE_EDITOR` (else a `DSE_ECON_Worksheet-editor`
  checkout beside this folder or beside the repo); without one the live check skips.

## 2026-11-23 — 0.3.0: the editor's redesigned report, released

- **Decided:** redraw the PDF in the editor's design (develop
  `7cf60558`, `CoverageReportSheets.tsx`), which the maintainer approved for
  release: cover (brand line, title, checked / scope / questions /
  syllabus, disclaimer), key figures (one large tile for key points, three
  small), at a glance (the editor's sentences) and the skills bar, by paper,
  every section as a bar, the gaps panel (lead, sections not tested, largest
  gaps by lesson time, every key point not tested, notes), topic by topic,
  the appendix question by question, the denominators; running head from
  sheet 2, "Checked … · AI estimates" and "Page n of N" footers. Colours,
  sizes and grid columns are the editor's (CSS px × 0.75 = pt), on A4.
- **Ported and pinned:** `insights` (the summary facts) and `pack_blocks`
  (the editor's `packBlocks`: table heads repeated on each sheet, headings
  kept with the next block, Topic by topic and the appendix not started in
  the last 40 % of a sheet) against the golden; a PDF test reads every
  section in the editor's order in EN, 中文 and a mixed report.
- **How:** each block is one function that both measures and draws on a
  matplotlib canvas (pt, y down); text widths measured with Agg at 20× (at
  72 dpi hinting and whole-point rounding put spaces wrong). Latin font first,
  Chinese face as fallback per glyph (matplotlib ≥ 3.6, as the editor's
  "Latin first" stack; fixes the full-width ’); older matplotlib keeps the
  Chinese face first.
- **MD / HTML / chat summary** follow the same sections; the summary adds the
  at-a-glance sentences and the three largest gaps by lesson time.
- **Different on purpose:** this skill's custom scopes keep their own words
  (`scopeCustom`, `partsCustom` in the glance sentence; superseded 2026-12-03 by the
  editor's topic-scope words) and skip the elective note; A4 always (the editor follows the paper's size); no letter-spacing
  on English capitals; packing can leave the last sheet with only the
  footnote, as the editor's rule would.
- **Released 0.3.0** with the report language option, merged to `main` on the
  maintainer's word; the repo stays private.

## 2026-11-23 — Report language: the user picks the words, the paper names the topics

- **Decided:** mirror the editor's (develop `21a362cc`). The
  report's own words (headings, labels, summary sentences, notes, dates,
  page numbers, file name, the chat summary) follow `--report-lang en|zh`
  (alias `--lang`; mapping key `reportLang`), default = the paper's
  language. Syllabus names (topics, key points, points) always follow the
  paper's language (`language`, detected as before; `--paper-lang` only to
  correct a wrong detection, which the editor does not offer). The AI's
  `why` notes are printed as written (the paper's language). The coverage
  JSON carries both: `language` (names) and `reportLanguage` (words);
  `langs(r)` returns `(words, names)` like the editor's `ReportLanguages`.
- **File name:** `report_file_name` ports the editor's `reportFileName`
  (unsafe characters → `-`, empty → Paper / 試卷), in the words' language;
  `--pdf <folder>/` uses it.
- **Golden re-exported** at editor `7cf60558`: syllabus, prompt and
  `buildReport` unchanged; the disclaimer changed ("not an
  official HKEAA analysis. The questions themselves were not changed.") and
  the v2 redesign added ~50 words. All are ported into `WORDS` and pinned in
  both languages, with sample arguments for every word function, plus
  `fileNames` for both languages. The v2 *layout* is not drawn yet (ROADMAP
  1), so most v2 words are unused for now.
- **Skill:** SKILL.md and `teacher/instructions.txt`: default the paper's
  language, never ask, add `--report-lang` only when the user asks for the
  other language. Sample `samples/reports/mock-b-en.*` = the Chinese paper
  with English words.
- **Rejected:** a separate names-language option for users (the editor
  keeps names in the paper's language; one rule for both).

## 2026-11-22 — 0.2.0: the editor's rules, ported and pinned

- **Decided:** adopt the worksheet editor's coverage check whole (develop
  `eeaedbd7`), replacing 0.1.0's own reconstruction:
  - **Syllabus:** `syllabus.json` = the editor's `hkdse2025.data.ts`, byte
    for byte (12 topics, 53 key points, 130 points, lesson hours, NOT-required
    limits). 0.1.0's `A.1`-style ids are gone (unpublished, so no migration).
    Keywords moved to `keywords.json` (this project's, per key point).
  - **Picks:** the editor's schema per marked item: code (point preferred),
    main/also, band know/apply/evaluate, conf, why, outside. SKILL.md's
    Tagging carries the editor's prompt rules word for word, plus its LIST
    and EXCLUDED.
  - **Scoring:** a port of `buildReport`: marks split main 2 : also 1;
    breadth by key points, points and lesson hours (topic hours spread over
    key points by point count); the Elective Part counted = the one with
    more marks (EL1 on a tie), the other shown "not counted"; gaps =
    untested key points; whole set = every paper's marks added as printed,
    plus each paper's own report.
  - **Report:** the editor's words (en / zh, `reportText.ts`) and section
    order: header, disclaimer, four tiles, AI confidence, elective note, By
    paper, Coverage by topic (Know / Apply / Evaluate / Marks / % marks /
    % hours / Questions), Gaps, Which questions cover what, denominators.
  - **Language:** the editor's rule (Latin letters ÷ 3 vs Chinese
    characters, a side under 25 % is incidental; both → English).
- **Pinned by tests:** `tools/editor-golden/run.sh` runs the editor's own
  TypeScript (from `git archive`, read-only) on `editor-cases.json` and
  writes `editor-golden.json`; `tests/test_alignment.py` compares syllabus,
  LIST, EXCLUDED, words, prompt version and `build_report` on 11 cases.
- **Different on purpose:** unknown codes are *refused* by `check` (the
  editor silently counts them as untagged marks), so the AI fixes them; a
  `topics` shorthand (first = main, missing band/conf read apply/low as the
  editor's parser does); this skill's own scopes (`compulsory`, `all`,
  `A-E`, key points, `-J`; hours then add up the counted key points); paper
  numbers from the papers' names ("Paper 2", "卷二") instead of the editor's
  set roles; a chat summary; the PDF drawn with matplotlib, not HTML; no
  "part of the paper" scope (a mapping is always whole papers).
- **Licence:** MIT as dse-econ-graph (same text). The syllabus data is
  derived from the EDB/HKEAA C&A Guide and its 2025 supplements, ©
  HKSAR Government: excluded from MIT in `NOTICE.md`, like the editor's
  glossary notice. Fine for a private repo; **before publishing, the
  maintainer decides** whether bundling it with acknowledgement is enough.
- **Edition:** the 2025 guide (first examined in the 2028 HKDSE), as the
  editor. Papers for the 2026 and 2027 exams follow the older guide; their
  reports may show a few gaps that the old syllabus did not have.

## 2026-11-22 — 0.1.0: the AI maps, the script counts

- **Decided:** the model only decides which sub-topic ids each question
  tests; `dsecov.py` validates the ids against `syllabus.json`, counts
  coverage and writes the report. Names in every output come from
  `syllabus.json`, so the model cannot invent a topic.
- **Coverage = sub-topics in scope tested by at least one question.** A
  question's marks are split equally among its (1–3) sub-topics, giving
  marks per topic and "% of marks". "Tested only lightly" = under 2 marks.
- **Default scope `auto`:** compulsory part + any elective the papers test
  (students take one elective, so counting both would understate coverage).
- **One file, no new dependencies:** stdlib + matplotlib for the PDF, so it
  runs offline in Grok / Claude / ChatGPT sandboxes and coding agents. PDF
  text is Type 3 when Chinese is present (Type 42 garbled glyphs from .ttc
  CJK fonts in testing). HTML report as the fallback when no Chinese font.
- **Same packaging as dse-econ-graph:** a claude.ai/Grok-layout zip and a
  ChatGPT plugin zip (`.codex-plugin/plugin.json` + `skills/…`), a manifest
  for the maintainer's website, a CHANGELOG with teacher-facing en/zh lines.
- **Built in an isolated sandbox** without access to the worksheet editor's
  code (DSE_ECON_Worksheet-editor). So the syllabus split,
  ids, keywords, scoring and report sections are reconstructed from the
  task description and the EDB guide's headings, **not copied from the
  editor**. Next step: align with the editor (see ROADMAP).
- **Rejected:** keyword-only mapping (too inaccurate on real questions; kept
  as `suggest`, a hint for the AI), letting the model write the report
  text (names drift, numbers wrong), reportlab / weasyprint (not in every
  sandbox).
