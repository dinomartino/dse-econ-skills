---
name: dse-econ-wording
description: Improve the wording of a teacher's HKDSE Economics questions so they read like real HKDSE papers, in English and/or Traditional Chinese - Paper 1 multiple-choice questions (house style measured on 725 HKDSE Paper 1 questions) and Paper 2 long questions (measured on 665 parts of 219 HKDSE Paper 2 questions). Suggests one change at a time with its reason; a script checks every suggestion so numbers, the order of options and statements, the answer key, marks, part labels, command words and the economics terms never change, and gives a before/after diff, house-style notes and the EDB glossary terms. Use whenever someone shares DSE Economics MC or long / structured questions (a worksheet, test, mock, Word file, PDF or pasted text) and asks to improve, polish, proofread or tidy them, to "make it sound like DSE", or whether they follow the HKDSE style. Not for writing new questions or marking schemes.
---

# DSE Economics question wording · 題目字眼修飾

Make a teacher's own questions read like HKDSE Economics: multiple-choice
questions like Paper 1, long questions like Paper 2. You reword; the script
`dseword.py` (next to this file, with `house-style.json` and
`edb-terms.json`) checks what code can check: the house-style rules, the
guards (numbers, order, the key; for long questions also marks, part
labels and command words), the EDB terms, and a before/after diff. The MC
rules are those of the Econ Worksheet editor's "Improve wording", so an MC
question gets the same advice here as in the editor. The long-question
rules are this skill's own, measured on HKDSE Paper 2 (see "Long
questions").

## What you give the user

Users are teachers (sometimes students) in a chat. They do not code.

1. **Never ask before the first answer.** Work on every question you are
   given, multiple-choice and long (or the ones the user names). Answers
   and marking schemes are left alone: say so in one line if the paper
   has them.
2. **Language.** Reply in the language the user writes in (English or
   Chinese), else the paper's. Reword each question only in the languages
   it has: an English question stays English, a 中文 question stays 中文,
   a bilingual one has both sides changed together.
3. **Reply with the suggestions**, numbered, one change per item: where
   (Question 3 · Option B; Question 7 · Part (b)(i)), before → after, and the reason in one short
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
   (1)–(9), options A–D and "Answer: C" / 「答案：C」 lines; a question
   with no options but parts (a), (b)(i), (ii) and marks "(3 marks)" /
   「(3分)」 is read as a long question. **Check the
   result against the paper.** If questions are missing or merged, the
   paper was pasted into the chat, it is a scan, or it has both languages,
   write `questions.json` yourself (format below). With no answer key in
   the paper, leave `answer` out (the key guard then has nothing to
   compare).
2. **What to improve.** `python dseword.py check questions.json` lists the
   house-style notes per question (`--lang en|zh` for their language).
   `python dseword.py terms questions.json` lists the EDB terms in each
   question: keep them as written.
3. **Write your changes** by "Rewording" and "The house style" below (for
   long questions also "Long questions"), in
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

A long question has `parts` instead of `options`: each part has its
`label`, its `text` and its `marks` (a part that only leads into (i), (ii)
has no marks). Sub-parts may be nested or written flat (`"label": "b(i)"`).
`marks` on the question is its printed total, or the marks of a question
with no parts. Never put labels or marks in the texts. A table inside a
part stays in that part: its `text` is then a list, as a stem is
(`["Study the table below.", {"table": [...]}, "Calculate …"]`).

```json
{"q": "7",
 "stem": ["Suppose Country A sets a minimum wage of $50 an hour."],
 "parts": [
  {"label": "a", "text": "With the aid of a diagram, explain how the minimum wage affects the quantity of labour employed.", "marks": 4},
  {"label": "b", "text": "Refer to your answer in (a).", "parts": [
    {"label": "i", "text": "Will the total wage income of workers rise? Explain your answer.", "marks": 2},
    {"label": "ii", "text": "Give ONE reason why the government may set a minimum wage.", "marks": 2}]}]}
```

### changes.json

The editor's reply format. Text ids: `q3.stem1`, `q3.stem2` (stem
paragraphs), `q3.s1` (statement (1)), `q3.A` (option A); in a long
question `q7.a` (part (a)), `q7.b(i)` (part (b)(i)), and for a part with
a table inside, `q7.b.2` (its second text). A long question has
no answer: leave `answer` as `""`.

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
   (5% → "5 per cent" counts as a changed number). Numbers in words count
   too: two firms, half, doubled, $3 million; 兩間, 一半, 雙倍. Writing the
   same number another way (two → 2, 兩 → 二) is allowed.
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
11. **Long questions:** keep every part, in its order, with its label and
    its marks ✔; keep the part labels a text names ("Refer to your answer
    in (a)") ✔; keep the command word ✔ ("Explain why …" stays "Explain
    why …", "Calculate" stays "Calculate", a question plus "Explain your
    answer." stays a question plus a cue) and the number of points asked
    ✔ (ONE, TWO, THREE; 一項、兩個). A count is a number the instruction
    asks for ("Give one reason", 「舉出兩個原因」); "no one" or 「一個國家」
    is not a count. The command and the count set what the answer must do
    and its marks: changing them writes a new question.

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
  「2020 年」. An amount written as a number keeps its "$", never 元:
  $3 000 000, not 3 000 000元; $5, not 5 元. Only an amount in millions
  or billions drops the "$" (百萬元、億元).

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

## Long questions (Paper 2) · 長題目（卷二）

The HKDSE Economics Paper 2 style, measured on 16 papers (the Sample and
Practice Papers, 2012–2025), English and 中文: 219 questions, 665 parts
that carry marks. Counts are of those parts. The 2016 paper was read
from a retyped copy, so its marks are not counted; no 2026 Paper 2 was
measured. As for MC: a style guide only, take no wording, scene or
numbers from past papers, and where the papers changed follow the recent
ones.

### L1. The paper and the marks

- Section A: short questions of 3–12 marks (mostly 4–6), 1–4 parts each
  (two is the most common; 34% have one part). Section B: longer
  questions of 9–22 marks (mostly 13–17), 3–5 parts, (i) (ii) under a
  part in about half. Since 2019 the last Section B question is a
  data-based question (22–30 marks). Section C, when a paper has one: an
  elective of 16 marks, 4–9 short parts round a figure.
- The marks stand after each part: "(3 marks)", "(1 mark)"; 中文
  「(3分)」. A part that only leads into (i), (ii) has no marks of its own.
- Parts are short: 2 marks is the most common (222 parts), then 3 (157)
  and 4 (129); 87% carry 4 marks or fewer. About 2 marks for each point
  asked: "ONE …" → 2 marks, "TWO …" → 4 marks. A calculation 1–4,
  "Indicate … in Figure N" 1–2, a diagram with an explanation 4–8, the
  data-based essay 13–14.
- Order: lighter parts first; the last part carries the most marks in
  60% of questions. A question opens with a question, a calculation or a
  question plus "Explain your answer."; it ends with a question plus
  "Explain your answer.", a calculation, "Suggest …" or "Explain how …".

### L2. The stem

- Section A: 41% have no stem (the parts carry everything); otherwise a
  short text, a table or a figure: median 34 words, 90% at most 53
  (中文 40 / 79 characters), one sentence (at most three). Section B:
  median 37 words.
- The same habits as MC: present tense, "Suppose …" / 「假設……」 for a
  change (55 parts), generic names (Country A, Firm X, Mr Chan; 甲國、
  陳先生) or a Hong Kong setting (47% of Section B stems). A table or
  figure has a lead-in: "The table below shows …" / 「下表顯示……」.
- The data-based question: 4–6 sources (Source A–F: tables, charts and
  short texts, 224–380 words; 中文 330–474 characters), short
  source-based parts first ("Refer to Source B." / 「參考資料 B。」,
  2–4 marks), then a 13–14 mark essay comparing two strategies set out
  in a small table: "With reference to the above sources and your own
  knowledge in Economics, discuss …" / 「參考以上各項資料並就你對經濟學的
  認識，討論……」.

### L3. Command words and their marks

Each part has one instruction, at its start (after a lead-in such as
"With the aid of a diagram," or "In terms of efficiency,"). The usual
marks are the median; the range is what the papers gave. Parts and
marks are counted on the English papers; the 中文 column is the form the
中文 papers use for the same instruction.

| Command | 中文 | Parts | Marks: usual (range) |
|---|---|---|---|
| a question + "Explain your answer." | 「……？解釋你的答案。」 | 82 | 3 (2–8) |
| Explain whether … | 解釋……是否／會否…… | 72 | 3 (2–5) |
| a question (What …? Which …? How would …?) | ……是什麼／哪……／如何……？ | 63 | 2 (1–8) |
| Explain … / Explain ONE … | 解釋…… | 60 | 3 (2–9) |
| Calculate … Show your workings. | 計算……。列示你的計算。 | 51 | 2 (1–4) |
| With the aid of a diagram / Figure N, explain … | 以一幅供需圖輔助／以圖 N 輔助，解釋…… | 46 | 5 (2–10) |
| Indicate … as X in Figure N. | 在圖 N 以 X 標示…… | 37 | 2 (1–5) |
| State … | 寫出…… | 35 | 2 (1–6) |
| Explain how … | 解釋……會如何…… | 29 | 3 (2–5) |
| Give ONE / TWO … | 舉出…… | 28 | 3 (1–6) |
| Discuss … | 討論…… | 27 | 5 (2–14) |
| Suggest ONE … | 提出…… | 27 | 2 (1–6) |
| Explain why … | 解釋為什麼…… | 25 | 2 (1–4) |
| Justify / Defend … | 論證……／為……辯護 | 13 | 3 (2–6) |
| Explain which … | 解釋哪…… | 10 | 3 (2–5) |
| Name … | — (not measured: no 中文 part was read as Name) | 10 | 3 (1–4) |

Rare (under 10 parts): List … 8, "Do you agree …?" 7, Evaluate … in
terms of … 7, Draw … in Figure N 6, Identify … 6, Describe … 5, Define … 4.
Never used (0 of 665): outline, examine, assess, comment on, to what
extent, elaborate, critically, in detail, ceteris paribus; 中文 闡述、
評述、簡述、試述、何謂. "Analyse" / 「分析」 only twice.

### L4. Set phrasings

- **"Explain your answer."** / **「解釋你的答案。」** after a question: the
  form of recent papers (none of the bare "? Explain." in 2023 and 2025);
  older papers wrote "? Explain." / 「試加解釋。」 「試加以解釋。」.
  "Briefly explain your answer." / 「簡單解釋你的答案。」 after "Suggest …".
- **"With the aid of a diagram,"** / **「以一幅供需圖輔助，」**, "With the
  aid of Figure 2," / 「以圖 2 輔助，」 (60 parts); "WITHOUT using a
  diagram" / 「毋須運用圖表」 when none is wanted.
- **"Show your workings."** / **「列示你的計算。」** after "Calculate …".
- **"Refer to Source B."** / 「參考資料 B。」 and "Based on the above
  information," / 「根據以上資料，」, more often since 2019.
- A quoted claim, in single quotes ‘…’ (中文 「…」), then "Do you agree?
  Explain your answer." / 「你同意嗎？解釋你的答案。」, or "Justify this
  statement." / 「論證以上陳述。」.
- Lead-ins: "In terms of [concept], …" / 「以[概念]為依據，……」; "From
  the viewpoint of [stakeholder], …" / 「從[持份者]的角度，……」; "Apart
  from [factor], …" / 「除了[因素]外，……」; "With reference to your
  answer in (a), …" / 「參考題 (a) 的答案，……」; "(Hint: …)" / 「（提示：……）」.
- Counts in capitals: ONE, TWO, THREE (**bold** in some years only);
  "ONE argument FOR and ONE argument AGAINST" / 「正反論點各一」; "ONE
  advantage and ONE disadvantage" / 「優點和缺點各一」; "EACH"; **NOT**.
- Modality: "would" (105 parts), "may" (72), "will" (69), "possible"
  (31); "should" and "could" are rare.

### L5. Templates

Generic shapes the papers use (placeholders in brackets; write the scene
and the economics yourself):

| Shape | English | 中文 | Marks |
|---|---|---|---|
| closed choice | Is [X] a [category 1] or a [category 2]? Explain your answer. | [X] 屬[類別一]，還是[類別二]？解釋你的答案。 | 2–3 |
| which one | Which [type / function] of [concept] is illustrated by the above [situation]? Explain your answer. | 上述[情況]說明了[概念]的哪一[種類]？解釋你的答案。 | 2–3 |
| whether | Explain whether [the change] is [concept]. | 解釋[轉變]是否構成[概念]。 | 2–3 |
| how | Explain how [event] would affect [variable] (in the short run). | 解釋[事件]會如何影響[變量]（短期而言）。 | 2–4 |
| why | Explain why [outcome]. | 解釋為什麼[現象]。 | 2–4 |
| two reasons | Give TWO reasons to explain why [outcome]. | 舉出兩個原因解釋為什麼[現象]。 | 4 |
| diagram | With the aid of a supply-demand diagram, explain how [event] would affect [price and quantity transacted]. | 以一幅供需圖輔助，解釋[事件]會如何影響[價格和交易量]。 | 4–8 |
| figure | With the aid of Figure [N], explain whether [outcome]. | 以圖 [N] 輔助，解釋[結果]是否……。 | 4–7 |
| indicate | Indicate [the equilibrium price] as [P1] in Figure [N]. | 在圖 [N] 以 [P1] 標示[均衡價格]。 | 1–2 |
| calculate | Calculate [quantity]. Show your workings. | 計算[數值]。列示你的計算。 | 1–4 |
| state | State TWO [features] of [concept]. | 寫出[概念]的兩項[特點]。 | 2 |
| apart from | Apart from [given factor], state ONE other [factor] that [may cause the outcome]. | 除了[已知因素]外，寫出另一項可能[導致結果]的[因素]。 | 2 |
| suggest | Suggest ONE [policy] that [the government] may adopt to [objective]. Briefly explain your answer. | 提出一項[政府]可採取以[目標]的[政策]。簡單解釋你的答案。 | 2–4 |
| claim | ‘[Claim].’ Do you agree? Explain your answer. | 「[論述]。」你同意嗎？解釋你的答案。 | 2–4 |
| for and against | Discuss [the suggestion] by giving ONE argument FOR and ONE argument AGAINST it. | 提出正反論點各一以討論該建議。 | 4 |
| evaluate | Evaluate [the change] in terms of ONE [principle]. | 依據一項[原則]，評價[轉變]。 | 4 |
| advantage | From the viewpoint of [stakeholder], explain ONE advantage and ONE disadvantage of [A] over [B]. | 從[持份者]的角度，解釋[甲]相對於[乙]的一項優點和一項缺點。 | 2 or 4 |
| earlier part | With reference to your answer in (a)(i), explain why [outcome]. | 參考題 (a)(i) 的答案，解釋為什麼[結果]。 | 2–4 |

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
- **Money in 中文** (this skill's own note): a number written with 元
  where the papers keep "$" (3 000 000元 → $3 000 000).
- **Long questions** (this skill's own check, from the Paper 2
  measurements): marks missing on a part, or parts that do not add up to
  the printed total; parts out of order; a part with no instruction; marks
  outside the range the papers gave its command (for commands seen in at
  least 10 English parts, the parts their marks were read from); fewer marks than points asked; words Paper 2 never uses;
  "? Explain." / 「試加解釋」 where recent papers write "Explain your
  answer." / 「解釋你的答案」; a claim in double quotes. Of the MC style
  notes, only those for any HKDSE text apply (thousands comma, 中文
  punctuation and characters, "$" before 百萬元／億元, contractions,
  spelling).
- **Guards** (a change that breaks one is shown but not offered): a number,
  in figures or in words, added, dropped or changed; options or statements that read as moved
  (combination options: a different statement set); a different answer.
  Long questions: marks written into a text, a part label a text names, the
  command word or the number of points asked changed, or an EDB term
  dropped (for MC a dropped term is a note). A "two" / 兩 that only comes
  or goes ("Country A and Country B" → "the two countries") is a note.
  The script also tidies 中文 a little (Simplified → Traditional,
  half-width ，？：；！ → full-width) and drops labels such as "A.",
  "(1)" or "(b)(i)" at the start of a new text, and a part's own marks
  at its end.

The notes are advice, never a block: a teacher may keep a style on
purpose. Only the guards stop a change.

## If you cannot run code

Follow "Rewording" and "The house style" by hand, and check each change
yourself before replying: every number still there, in figures or in words
(thousands separator aside), the same options and statements in the same order, the same
answer, every economics term still there, no labels added; in a long
question the same parts, labels and marks, the same command word and the
same number of points asked. Say in one
line that the changes were checked by hand.
