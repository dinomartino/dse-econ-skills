---
name: dse-econ-wording
description: Improve the wording of a teacher's HKDSE Economics Paper 1 multiple-choice questions so they read like real HKDSE papers (the HKEAA house style, measured on 725 HKDSE Paper 1 questions), in English and/or Traditional Chinese. Suggests one change at a time with its reason; a script checks every suggestion so numbers, the order of options and statements, the answer key and the economics terms never change, and gives a before/after diff, house-style notes and the EDB glossary terms. Use whenever someone shares DSE Economics MC questions (a worksheet, test, mock, Word file, PDF or pasted text) and asks to improve, polish, proofread or tidy them, to "make it sound like DSE", or whether they follow the HKDSE style. Not for writing new questions or for long questions.
---

# DSE Economics MC wording · DSE 經濟選擇題措辭

Make a teacher's own multiple-choice questions read like HKDSE Economics
Paper 1. You reword; the script `dseword.py` (next to this file, with
`house-style.json` and `edb-terms.json`) checks what code can check: the
house-style rules, the guards (numbers, order, the key), the EDB terms,
and a before/after diff. The rules are those of the Econ Worksheet
editor's "Improve wording", so a question gets the same advice here as in
the editor.

## What you give the user

Users are teachers (sometimes students) in a chat. They do not code.

1. **Never ask before the first answer.** Work on every multiple-choice
   question you are given (or the ones the user names). Long questions,
   answers and marking schemes are left alone: say so in one line if the
   paper has them.
2. **Language.** Reply in the language the user writes in (English or
   Chinese), else the paper's. Reword each question only in the languages
   it has: an English question stays English, a 中文 question stays 中文,
   a bilingual one has both sides changed together.
3. **Reply with the suggestions**, numbered, one change per item: where
   (Question 3 · Option B), before → after, and the reason in one short
   sentence. Then a one-line summary ("7 changes in 4 questions; HKDSE
   style notes 13 → 5"). Mention each change the script did not offer and
   why, in one line (it stays out of the improved paper). Mention
   house-style notes left on purpose ("the number options are not in
   ascending order; reordering them would move the answer, so that is
   your call"). No code, no file paths, no JSON.
4. **The teacher decides.** "Accept all", "accept 1, 3, 5", "not 4": apply
   exactly those (`apply --only` / `--skip`) and give back the improved
   questions as text ready to paste (and the `.md` file if the chat can
   attach files). If they ask for something else ("make Q2 shorter"),
   handle it the same way: suggest, check, then apply.
5. **Students:** the same, with each reason explained a little more, as
   advice on writing like the papers.

### In a coding tool (Claude Code, Codex, OpenCode …)

Same steps in the terminal. Write the improved paper next to the user's
file (or where they say) and give its path.

## Workflow

Run everything from this folder (or call `python <folder>/dseword.py`).
Never `pip install` or download anything.

1. **Questions out of the paper.**
   `python dseword.py read paper.docx -o questions.json`
   Reads .docx (bold kept as `**…**`, Word's automatic numbering written
   out, tables as rows), .txt, .md, .html and .json; .pdf only where
   PyMuPDF or pypdf is installed. It finds numbered questions, statements
   (1)–(9), options A–D and "Answer: C" / 「答案：C」 lines. **Check the
   result against the paper.** If questions are missing or merged, the
   paper was pasted into the chat, it is a scan, or it has both languages,
   write `questions.json` yourself (format below). With no answer key in
   the paper, leave `answer` out (the key guard then has nothing to
   compare).
2. **What to improve.** `python dseword.py check questions.json` lists the
   house-style notes per question (`--lang en|zh` for their language).
   `python dseword.py terms questions.json` lists the EDB terms in each
   question: keep them as written.
3. **Write your changes** by "Rewording" and "The house style" below, in
   `changes.json` (format below). Change only what the house style or
   plain grammar asks for; many texts need nothing.
4. **Check them.** `python dseword.py review questions.json changes.json`
   prints every change with before, after, the changed words, your
   reason, whether it is offered, and notes; `--html review.html` writes
   the same as a page with the words taken out in red and put in in
   green. A change marked **Not offered** broke a guard: fix it in
   `changes.json` and run again, or drop it. Read every note (a term
   gone, a blank or bold word lost) and fix your change unless the note
   is wrong.
5. **Reply** as in "What you give the user". After the teacher's choice:
   `python dseword.py apply questions.json changes.json --only q1.stem1,q3.A --md improved.md`
   (without `--only`: every offered change). Blocked changes are never
   applied.

### questions.json

```json
{"questions": [
  {"q": "3", "answer": "D",
   "stem": ["Suppose the government sets a price ceiling below the equilibrium price of rice.",
            "Which of the following statements are correct?"],
   "statements": ["There will be a shortage of rice.", "..."],
   "options": ["(1) and (2) only", "(1) and (3) only", "(2) and (3) only", "(1), (2) and (3)"]},
  {"q": "4", "answer": "B",
   "stem": [{"en": "The table below shows ...", "zh": "下表顯示……"},
            {"table": [["Output (units)", "Total cost ($)"], ["1", "20"]]},
            {"en": "Based on the above information, ...", "zh": "根據以上資料，……"}],
   "options": [{"en": "...", "zh": "..."}, "..."]}]}
```

`stem` is a list of paragraphs (and `{"table": rows}` blocks, read-only
context). A plain string goes to English or 中文 by its letters; a
bilingual text is `{"en": …, "zh": …}`. Markup: `**bold**`, `________`
for a blank, `P_{1}` / `x^{2}` for sub- and superscripts. Never put the
question number, option letters or statement numbers in the texts.

### changes.json

The editor's reply format. Text ids: `q3.stem1`, `q3.stem2` (stem
paragraphs), `q3.s1` (statement (1)), `q3.A` (option A).

```json
{"items": [
  {"q": "q3", "answer": "D", "fields": [
    {"id": "q3.A", "en": "(1) and (2) only", "zh": "",
     "why": {"en": "The usual form of a combination option.", "zh": "採用組合題選項的慣常寫法。"}}]}]}
```

One item per question, with `answer` exactly as given. In `fields`,
**Return only the texts you changed**, each whole, in every language the
text has (`""` for a language it does not have), with `why` in English
and 中文. A question that needs nothing has `"fields": []`.

## Rewording

The rules the editor gives its AI. The script checks those marked ✔.

1. **Do not write new questions.** Improve the wording, grammar and
   sentence structure towards the house style: wording, sentence length
   and order, the question line and its punctuation, parallel options.
   **Leave a text that is already in the house style as it is.**
2. **Keep the economics**: the same concept, situation, assumptions and
   conclusion. The correct answer stays the same option ✔ (return
   `answer` exactly as given).
3. **Keep every number**, amount, percentage, year and unit ✔. Only the
   thousands separator may change: 10 000, never 10,000. Keep "%" as "%"
   (5% → "5 per cent" counts as a changed number).
4. **Keep the statements and the options in their order, one for one** ✔.
   Never add, drop, merge, split or move one, and never turn the options
   into a different set. If the house style wants another order (number
   options ascending), tell the teacher instead: moving an option moves
   the key.
5. **Keep the economics terms**, and in 中文 the EDB terms, as written;
   **never swap a term for a synonym** ✔ (a term that disappears is
   noted). The one exception: a non-Hong-Kong form of an EDB term
   (消費者剩餘, 供給, 市場失靈) becomes the EDB one (消費者盈餘, 供應,
   市場失效) ✔.
6. **Never fill a missing language.** Work only in the languages a text
   has ✔; where it has both, keep the two saying the same thing.
7. Keep bold, blanks and sub/superscripts around the same words ✔ (a
   bold word or a blank that disappears is noted). Putting a negative in
   bold capitals (**NOT**) is fine.
8. Never write question numbers, option letters or statement numbers ✔
   (the script drops them and notes it).
9. Tables are context only: never return them.
10. One short reason per change, in English and 中文 ("Question line as a
    direct question." / 「改為直接問句。」).

## The house style

The HKDSE Economics Paper 1 multiple-choice style, measured on 725 HKDSE
Paper 1 questions (2012–2026 papers, the Practice Paper and the Sample
Paper; English and 中文 apart). Counts are of those questions. It is a
style guide only: take no wording, scene or numbers from past papers.
Where the papers changed, follow 2021–2026.

### A. The question line

The last sentence of the stem takes one of three forms.

1. **A direct question ending "?"** (53%). The default opener is "Which of
   the following …?" (42% of stems): "Which of the following is most
   likely to …?", "Which of the following statements about X is
   correct?", "Which of the following best explains …?", "Which of the
   following will lead to …?". Also "What will be the …?", "In which of
   the following cases …?". Never "How ...?" or "Why ...?" (0 of 725).
   中文: 「下列哪項……？」 (one answer), 「下列哪些……？」 (a combination
   item), 「下列哪項陳述是正確的？」, 「下列哪項最可能……？」,
   「下列哪項最能解釋……？」, 「在下列哪種情況下，……？」, 「……是多少？」.
2. **A sentence with blanks ending "."** (28%; 35% in 2021–2026): one
   blank `________`, or two whose options read "X ... Y" (中文 「X …… Y」),
   usually a 2×2 grid (rise ... rise / rise ... fall / fall ... rise /
   fall ... fall; 中文 「上升 …… 上升」).
3. **An open stem the options finish** (19%, now rare: 8% in 2021–2026):
   no final punctuation; each option starts in lower case and ends ".".
   Prefer forms 1 and 2.

### B. The stem

- One paragraph, or a set-up paragraph and then the question line.
  Sentences are short: median 13 words, 90% at most 22, never over 45
  (中文 median 19 characters, 90% at most 35, never over 90). A whole stem
  is about 26–30 words (中文 about 39 characters).
- Present tense, plain statements. Bring in a change with "Suppose …"
  or "If …" (中文 「假設……」, 「若……」). Local setting: "In Hong Kong, …",
  "the Hong Kong government".
- Scenes: where a short everyday Hong Kong scene helps the student see
  the change (a shop, a firm, a household, a government policy), one or
  two sentences are fine; no real brands or statistics. Abstract or
  numerical items keep generic names: Good X, Good Y, Country A, Country
  B, Firm A, Mr Chan, Mr Wong; 中文 物品 X、物品 Y、甲國、乙國、A 公司、
  陳先生、王先生.
- A table or diagram has its own lead-in sentence ending "." (or ":"):
  "The table below shows …", "The diagram below shows …"; 中文
  「下表顯示……。」 「下圖顯示……。」. The question line then refers back:
  "Based on the above information, …" (the usual form since 2021),
  "According to the above …", "In the above diagram, …"; 中文
  「根據以上資料，……」 「根據上表，……」.
- Modality: "will" (and "would" for a hypothetical) for effects, "can"
  for what is possible, "most likely", "best explains". Not used:
  "probably", "definitely", "necessarily", "ceteris paribus", "other
  things being equal" (0 of 725): state an assumption with "Suppose …".
- A negative in the question line is in bold capitals: **NOT**,
  **LEAST**, **INCORRECT**, **INCONSISTENT**, **CANNOT** ("EXCEPT" is not
  used). 中文 bolds the negative words: 「下列哪項陳述是**不正確**的？」,
  「下列哪項**最不**可能……？」. Ask a negative only when the topic needs it
  (5% of questions).
- No contractions, no "you", no filler ("furthermore", "moreover",
  "additionally", "notably", "it is worth noting", "imagine", "scenario":
  0 of 725). British spelling (labour, behaviour, favour, centre).

### C. Combination items

About a third of recent questions. Usually three statements, sometimes
four, numbered (1) (2) (3), all parallel: all full sentences ending ".",
or all phrases without a full stop. Question line: "Which of the
following statements are correct?" (中文 「下列哪些陳述是正確的？」).

Options in exactly these forms, in order (fewer statements first, then by
number). The usual set: "(1) and (2) only" / "(1) and (3) only" / "(2)
and (3) only" / "(1), (2) and (3)"; 中文 「只有 (1)、(2)」 / 「只有 (1)、(3)」
/ 「只有 (2)、(3)」 / 「(1)、(2) 及 (3)」. Other sets: "(1) only" / "(2)
only" / "(3) only" / "(1), (2) and (3)"; four statements: "(1) and (3)
only" / "(1) and (4) only" / "(2) and (3) only" / "(2) and (4) only".
"only" (「只有」) on every set smaller than all the statements, never on
the full set. 中文 joins two statements with 「、」, not 「及」.

### D. Options

- Four options, parallel in grammar and similar in length (median 7
  words). Either all complete sentences (capital letter, ending ".") or
  all noun phrases (lower case, no full stop), never mixed in one
  question.
- Number options in ascending order, the same unit in each ("$350" /
  "$400" / "$450" / "$500"; "-70" / "-10" / "+10" / "+70").
- No "all of the above" or "none of the above".

### E. Numbers and units

- "$" before the number ($120; $1 500 million). Thousands separated by a
  space (10 000; 1 500), never a comma. "%" for percentages. A table
  heading carries the unit ("$ million", "Price ($)", "(units)").
- 中文: $120、1 500 百萬元、30 億元 (no "$" before 百萬元 or 億元)、10%、
  「2020 年」.

### F. 中文 text

- Hong Kong Traditional Chinese with the EDB terms; full-width
  punctuation ，。？：；、「」（）; statement numbers stay half-width
  (1) (2) (3).
- A half-width space between Chinese and Latin letters or numbers
  (物品 X、2020 年、每單位 $30).

### G. Grammar and sentence patterns

- Active voice: "The government raises X." / 「政府提高 X。」, not "X is
  raised by the government." / 「X 被政府提高。」.
- An effect takes "will" (中文 「會」): 「X 會上升。」, not 「將會」 (keep
  「將」 for putting or moving something).
- Conditions: "Suppose …" for the set-up, "If …, …" opening the question
  line, "When …". Not "Assume" (gone since 2021), "Given that", "Unless".
  中文 「假設……」, 「若……，……」, 「當……」; not 「如果」, 「倘若」, 「要是」.
- Cause and effect: "X will lead to Y", "because", "result in", "As a
  result, …", "due to". Not "give rise to", "bring about", "therefore",
  "thus", "hence". 中文 「……會令 X 上升」, 「因為」, 「導致」, 「結果，……」,
  「引致」, 「由於」.
- Statements and options end on the change: "X increases." / "X will
  decrease." / "X remains unchanged."; "X may increase." for a
  possibility. 中文 ends on the change word: 「……上升。」 「……下降。」
  「……不變。」.
- Comparisons: "higher / more … than", not "compared with". 中文 「較……」,
  「更……」, 「高於／低於」.

## What the script checks

`check` and `review` give these notes, in English or 中文:

- **House style** (the editor's check): a negative not in bold capitals;
  a question without "?"; combination options not in the usual form, the
  wrong "only", or out of order; number options not ascending; a
  thousands comma; options or statements mixing full stops; two blanks
  without "X ... Y" options; 中文 half-width punctuation, Simplified
  characters, "$" before 百萬元／億元; contractions; filler; words the
  papers do not use (with the form they do); a sentence over 45 words
  (中文 90 characters); American spelling.
- **EDB terms**: a non-Hong-Kong form of an EDB term in 中文, with the EDB
  form; a term that a change drops.
- **Guards** (a change that breaks one is shown but not offered): a number
  added, dropped or changed; options or statements that read as moved
  (combination options: a different statement set); a different answer.
  The script also tidies 中文 a little (Simplified → Traditional,
  half-width ，？：；！ → full-width) and drops labels such as "A." or
  "(1)" at the start of a new text.

The notes are advice, never a block: a teacher may keep a style on
purpose. Only the guards stop a change.

## If you cannot run code

Follow "Rewording" and "The house style" by hand, and check each change
yourself before replying: every number still there (thousands separator
aside), the same options and statements in the same order, the same
answer, every economics term still there, no labels added. Say in one
line that the changes were checked by hand.
