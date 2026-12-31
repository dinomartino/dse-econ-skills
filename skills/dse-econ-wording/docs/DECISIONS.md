# Decisions

## 2026-12-31: options lettered past D stay apart when a paper is read (not released yet)

- **`read` keeps options E, F, G … apart**, so the warning for more than four options
  (`own.tooManyOptions`) is shown. They were joined into option D before, and the question looked
  normal. "Answer: E" is read as the answer when the question has an option E.
- **A letter past D is an option only** after the letter before it and printed the same way as the last
  option, or as an E that opens a second column at least three spaces away. So option D's own text may wrap at
  "E.U.", "(E)" or "J. K. Lee". Columns read across (A, E, B, F …) go back in letter order.
- **Known limits.** Split though it is one option, with the warning: option D wrapped just before
  "E. Chan"; "E. Chan" or "(E)" inside an option after three or more spaces (two in option D). Still joined, with no warning: a
  letter after a missing one (D, then F); an E printed another way than the option before it ("D." then
  "(E)", or "E." alone on its line); and a second column whose E is two spaces or one tab away, has no
  space after its letter, or stands on a line of its own before D. With the warning, but to be compared
  with the paper: an E split off twice in one question (the answer's letter may then name another
  option), and three columns or two columns of five (some stay joined, the answer line too).

## 2026-12-30: numbers in words, and tables inside parts in the port's cases (released as 0.2.3)

- **The numbers guard also reads numbers written as words** (`numbers_changed`): "two firms" → "three
  firms", 兩間 → 三間, half → a quarter, 雙倍 → 三倍, "$3 million" → "$3 billion" are not offered.
  Numbers are compared by value and kind: the same number in another form (two → 2, 兩 → 二, half → 50%,
  三百萬 → 3 百萬, doubles → rises by 100%) is fine, but ten per cent is not $10, and 增加一倍 is not 增加兩倍.
  Two numbers in digits are compared as the editor does. A number word may be said once more or once less
  of the same thing ("Two firms merge. The two firms …" → "… The firms …").
- **What is a note or passes.** A "two" / 兩 that only comes or goes ("Country A and Country B" ↔ 甲、乙兩國)
  is a note (`own.twoMoved`): on real questions that was nearly every harmless change the guard stopped at
  first. "one", 一間, "both", 兩者 and "first" may stand for a number (one unit → 1 unit, one firm → two
  firms, one → zero) but their going or coming alone is no change. Words that only look like numbers
  (no one, second-hand, third party, 一般, 一些, 統一, 第三級生產, 五星級) are left out.
- **Known limits.** Passes: two numbers that change places ("three firms sell two goods" → "two firms sell
  three goods"), in words as in digits; a dropped "zero"; 兩者 → 一者. Only the note: "two firms" → "a
  firm", 一間 → 兩家. Stopped although harmless: a repeated number dropped before another word ("Three Asian
  countries … The three countries …" → "They …"), 增加一倍 → 增至兩倍, "ten-dollar note" → "$10 note".
- **Measured** on 1 056 harmless rewordings of 528 real question texts in both languages, written without
  sight of the guard (some were then used to tune it): 6 newly stopped (平均分擔 → 各付一半). Of 1 220 number words swapped for another in
  real texts, none passed.
- **`numbers_moved` stays the exact port** the golden pins. The editor does not read number words yet.
- **The count guard of a long question compares values**, so 兩個 → 二個 is fine there too. TWO → "2" is
  still stopped: papers print the number of points in words.
- **`tools/lq-cases.json` left out tables inside a part**, so a port that skipped them still agreed. A
  part with a table now has `blocks` (texts and tables in paper order) beside its `text`; two cases
  added, every earlier answer the same.

## 2026-12-28: a table inside a part, and "1. (a) …" on one line (released as 0.2.2 on 2026-12-30)

- **A table under a part belongs to that part**, with the lines after it. It went to the stem before,
  so the improved paper had the table and the rest of the part above (a). A part's `text` may now be a
  list of texts and tables, as a stem is; the part's later texts have the ids `q7.b.2`, `q7.b.3`. A part
  with one text reads and prints exactly as before. A table after a finished part stays after it too.
  Its marks are printed at the end of its last text.
- **"1. (a) …" opens part (a)**: the question has no stem. It was read as a stem that starts with "(a)",
  so the labels seemed to start at (b), and a question with (a) alone was not found. The paper prints the
  first part on the number's line again.

## 2026-12-28: released as 0.2.1

- **0.2.0 and the first 0.2.1 (2026-12-11) were never published**, so 0.2.1 keeps its number and
  takes in the two 中文 changes made after it (whole amounts written with 元, blanks written as
  spaces). The website and the release page show only the top CHANGELOG entry, so 0.2.1's entry
  now says what a teacher on 0.1.1 gets (long questions); its four fixes are listed below.
- **A version bump alone changes `tools/lq-cases.json`** (it carries the version), and the editor
  keeps an exact copy of that file: after the next bump, the editor runs its
  `scripts/sync-lq-style.mjs`, or `test_the_editors_copy_is_the_skills` fails.
- **Golden re-recorded** from the editor's `develop`: only how much room its AI request leaves
  for thinking changed in `src/polish/prompt.ts`, no wording rule; every recorded answer is
  the same.

## 2026-12-14: golden re-recorded; a blank written as spaces stays a blank

- **The editor's Improve wording reads a blank an AI wrote as spaces as the blank it meant**
  (four or more spaces, no-break ones too; English keeps a space between a word and the
  blank, 中文 none). The skill does the same before its tidy (`spaces_as_blanks`), so such a
  change keeps its `________` and no longer shows a "blanks changed" note.
  `editor-cases.json` → `spacedBlanks` holds cases written here; the golden records the
  editor's own answers and `test_alignment.py` pins the port to them.
- **Golden re-recorded** from the editor's current `develop`. The style, guard and diff answers
  on the existing cases did not change; only the source hash of the editor's wording run did.
- **萬元 stays as it is (the maintainer's decision).** `style.zhMoney` keeps 萬 beside 百萬 and
  億 ("$300萬元" → "300萬元"), and the skill's lost-"$" note never reads 300萬元 as a lost "$".

## 2026-12-11: the editor takes the long-question rules from here

The Econ Worksheet editor now uses this skill's long-question house style in its own AI actions. For
long questions the direction is the reverse of MC: **the skill owns the data** (it measured Paper 2)
and the editor copies it, with a port of `commands_of`, `count_words` and `check_lq`.

- `tools/lq-cases.json` (built by `tools/build.py` from `tests/fixtures/lq-case-inputs.json`, cases
  written here): dseword's answers on commands, point counts and findings, with the finding words. The
  editor copies it beside `house-style.json` → `lq` and its port must give the same answers.
- `tests/test_alignment.py` `LongQuestionCopy`: with an editor checkout, the editor's copies
  (`src/dseStyle/lq/lqStyle.json`, `lqCases.json` at `origin/develop`) must equal the skill's. A
  re-measure or a rule change here turns it red until the editor syncs (its
  `scripts/sync-lq-style.mjs`), on purpose.
- Not a user-facing change: no new version.

## 2026-12-11: four slips in the long-question reading, version 0.2.1

Found while planning the editor's port of the long-question rules; each has a test in
`tests/test_long.py` (`Slips021`).

1. **A count is what an instruction asks for.** `count_words` took "one / two" in any case
   anywhere, so "no one", "how one of the reasons …" and 「為什麼一個國家……」 counted as points:
   a wrong "fewer marks than points" note, and the count guard blocked a reword that dropped
   "no one". Now: capitals (ONE, TWO) anywhere in an instruction, as the papers print counts;
   lower case only right after a command word ("Give one reason", "explain one of the
   effects") or after "and" / "or" following such a count ("one advantage and one
   disadvantage"). 中文: right after a command word (舉出兩個, 寫出另一項; older 試述 and
   簡述 count too, so replacing one keeps the count), after 及 / 和 / 、 following such a
   count, or after 的 when no question word (為什麼, 如何, 是否 …) stands between the command
   and it (寫出該公司的兩項特點). Quoted claims never count. A lower-case "Give one reason" still
   counts and may become "Give ONE reason" (0.2.0's behaviour, kept).
2. **"State-owned …" is not the command State.** Every English command now refuses a hyphen
   after it (State-owned, Name-brand), so such a sentence reads as no instruction.
3. **The "at least 10 parts" rule is on English parts.** Each command's marks in
   `lq-measure.json` were read from its English parts (Identify: 6 marks for 6 English parts,
   27 中文), so a band is judged only when `n[0]` (English) is 10 or more, as SKILL.md said.
   0.2.0's code took the larger of the two counts and judged Identify on 6 examples.
4. **No guessed 中文 form.** Name has 0 中文 parts (`n` = [10, 0]); SKILL.md's table now says
   "not measured" instead of offering 「寫出……名稱」 as if it were measured. The script's
   display name for the command (`CMD_NAMES`) keeps that wording as a label only.

## 2026-12-11: long questions (Paper 2), version 0.2.0

- **Measured, not ported.** The editor's "Improve wording" covers MC only, so the long-question
  rules are the skill's own. They come from a measurement of every HKDSE Economics Paper 2
  long question the maintainer holds: 16 papers (Sample, Practice, 2012–2025), English and
  中文, 219 questions, 665 parts that carry marks (646 with their marks readable). It was made
  by a separate task from the HKEAA papers (OCR copies), read per question and part, with a
  second copy of the same papers as a cross-check (its marks are a teacher's, so not used).
  The 725-question MC profile is still the editor's (`src/dseStyle/profile.ts`, v4).
- **`tools/lq-measure.json` is the built input**, and `tools/build.py` makes the `lq` section of
  `house-style.json` from it (command words with the marks each carried, marks per part,
  set phrasings with counts, part lengths, words never used, 29 generic templates). It holds
  counts and generic templates only: no question text. The file as delivered (17 665 bytes,
  sha256 `84cc2dfa74525139922cba0e2f8a71272f686516e7728bbf4288953907d203c7`) named the
  maintainer's tracker ids, a private folder and the paper and number of a few questions; the
  public copy rewords exactly `task`, `source`, `coverage.missing` and two `coverage.caveats`
  (no ids, paths, internal stores or question numbers) and says so in its `note`. Every count and template is as measured.
- **Caveats carried into SKILL.md**: the 2016 paper is a retyped copy (no section labels,
  marks unreliable, left out of the question totals); OCR mark slips in 9 questions (the
  section totals decided); 19 parts without readable marks (mostly 2012–2014); 3 parts of
  one 2025 question without 中文; no 2026 Paper 2 yet.
- **Model.** A question with `parts` is a long question: stem blocks, then parts with a label
  (`a`, `b(i)`, `(i)`) and marks; ids `q7.a`, `q7.b(i)`. The reply format is the editor's.
- **Guards** (block): marks written into a text, the part labels a text names, the command
  words of each instruction (the measured command ids: `commands_of`), the number of points
  asked (ONE / TWO …; 一項 / 兩個 …), the numbers (the editor's guard) and the EDB terms.
  For long questions a dropped EDB term **blocks** (the task's rule: terms never change); MC
  keeps the editor's behaviour, a note, so a teacher can still fix a slip in an MC term.
  A part's own label at the start of a new text, and its own marks at the end, are dropped
  with a note (as the editor drops "A.").
- **Checks** (notes, never a block): marks missing / not adding up to the printed total;
  labels out of order; no instruction; marks outside the measured range of the part's command
  (only commands seen in at least 10 English parts, the parts their marks were read from: the rare ones have 4–9 examples; see 0.2.1); fewer marks than
  points asked (every count word was measured with at least a mark a point); words Paper 2
  never uses (count 0); "? Explain." / 「試加解釋」 where recent papers write "Explain your
  answer." / 「解釋你的答案」; a claim in double quotes (papers: ‘…’, 「…」). Of the editor's MC
  checks only the ones that hold for any HKDSE text run on long questions (thousands comma,
  中文 punctuation, Simplified characters, "$" before 百萬元／億元, contractions, spelling);
  the MC-measured ones (question line, 45-word sentences, filler, paper words) do not.
- **Not checked by code** (SKILL.md gives the measured figures instead): part and stem
  length (the 90th percentile would flag one real part in ten), the order of marks within a
  question, section totals, stimulus openers.
- **For the editor (later task):** `house-style.json` → `lq` is the data; `commands_of`, the
  guards in `lq_guards` and the findings in `check_lq` are small and stdlib-only, easy to port.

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
   the skill on any 中文 text), a blank or a bold word that disappears, and a whole-number
   amount written with 元 where HKDSE 中文 papers keep "$" (3 000 000元 → $3 000 000; the
   editor's translation check asks the same of a translation against its English, the skill
   on any 中文 text). Amounts in millions or billions keep the house style's 百萬元／億元
   with no "$" (`style.zhMoney`). 萬元 is left alone: `style.zhMoney` treats "$300萬元" →
   "300萬元" as right (kept on purpose, see 2026-12-14).
3. **A lighter 中文 tidy.** The editor tidies a reply with its translator's normaliser (Hong
   Kong forms, full-width punctuation). The skill converts the editor's Simplified-only
   characters and half-width ，？：；！ beside Chinese; the style check flags the rest.
4. **Reading papers.** The editor works on its own documents. The skill reads .docx (stdlib),
   text, Markdown, HTML and JSON, and PDF where a reader is installed; the AI writes
   `questions.json` itself when that fails. An MC question with more than four options was
   probably read wrongly (two columns, two questions run together): `read` and `check` say
   so (`own.tooManyOptions`), and every option is kept. A warning, never a refusal.
5. **Numbers in words** are guarded too (`numbers_changed`); the editor compares digits only.
