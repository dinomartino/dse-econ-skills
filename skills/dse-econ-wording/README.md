# DSE Economics question wording · 題目字眼修飾

**Give your AI your own DSE Economics questions, multiple-choice or long,
and get the wording improved to the HKDSE style, one change at a time with
its reason.** English or Traditional Chinese. No coding.

**把自擬的 DSE 經濟科選擇題或長題目交給 AI，就能按 HKDSE 試卷的風格逐項修飾
字眼，每項修改都附上原因。** 中英文均可，毋須編程。

> Version 0.2.0. · 版本 0.2.0。

What you get · 你會得到：

- numbered suggestions: where, before → after, and why, for the question
  line, the stem, the statements and the options · 逐項列出的建議：位置、
  原文 → 建議、原因，涵蓋問句、題幹、陳述及選項
- the HKDSE house style, measured on 725 HKDSE Paper 1 questions: question
  lines, short sentences, bold **NOT**, combination options like "(1) and
  (2) only", numbers like 10 000, Hong Kong Chinese and EDB terms ·
  HKDSE 試卷風格（分析 725 道卷一題目得出）：問句寫法、短句、粗體 **NOT**、
  「只有 (1)、(2)」等組合選項寫法、10 000 等數字寫法、香港中文及教育局詞彙
- long questions too: the HKDSE Paper 2 style, measured on 665 parts of
  219 HKDSE Paper 2 questions: command words and their marks ("Explain
  why …", "With the aid of a diagram, …"), "Explain your answer.", marks
  like "(3 marks)" · 長題目亦可：HKDSE 卷二風格（分析 219 道卷二題目、共
  665 個分題得出）：指示用語及其分數（「解釋為什麼……」、「以一幅供需圖輔助，
  ……」）、「解釋你的答案。」、「(3分)」等分數寫法
- a check on every suggestion: the numbers, the order of the options and
  statements, the answer and the economics terms never change; in long
  questions also the parts, labels, marks and command words · 每項建議都
  經過檢查：數字、選項及陳述的次序、答案和經濟學用語都不會改變；長題目的
  分題、標號、分數及指示用語亦不會改變
- you choose: accept all, or only the ones you like, and get the improved
  questions back to paste · 由你決定：全部接受或只選部分，再取回改好的題目
- for MC, the same advice as the Econ Worksheet editor's "Improve wording" ·
  選擇題的建議與 Econ Worksheet 編輯器的「改善措辭」相同

Sample (questions written for this project, not real exams):
MC [English](samples/reports/mock-en.review.md) · [中文](samples/reports/mock-zh.review.md);
long questions [English](samples/reports/mock-lq-en.review.md) · [中文](samples/reports/mock-lq-zh.review.md)

---

## For teachers and students · 給老師和同學

### 1. Download one file · 下載一個檔案

`dse-econ-wording.zip` (from `download/`). Don't unzip it.
For **ChatGPT**, use `dse-econ-wording-chatgpt.zip` instead.

下載 `dse-econ-wording.zip`（在 `download/`），不用解壓。
**ChatGPT** 請改用 `dse-econ-wording-chatgpt.zip`。

### 2. Set it up once · 只需設定一次

**Grok** — Plugins ▸ Skills ▸ Add skill ▸ Upload skill file ▸ choose the zip.
**Grok** — 側欄 Plugins ▸ Skills ▸ Add skill ▸ Upload skill file ▸ 選擇 zip。

**Claude** (needs a VPN in Hong Kong) — Settings ▸ Capabilities: turn on
*Code execution and file creation*; under *Skills*, *Upload skill* ▸ the zip.
**Claude**（在香港需要 VPN）— Settings ▸ Capabilities：開啟
*Code execution and file creation*；在 *Skills* 按 *Upload skill* ▸ 選擇 zip。

**ChatGPT** (needs a VPN in Hong Kong) — Plugins ▸ Upload plugin ▸
`dse-econ-wording-chatgpt.zip`; then make a Project and paste the
instructions text (`teacher/instructions.txt`, also in the zip) into its
Instructions.
**ChatGPT**（在香港需要 VPN）— Plugins ▸ Upload plugin ▸
`dse-econ-wording-chatgpt.zip`；再新增 Project，把指示文字
（`teacher/instructions.txt`，zip 內亦有）貼到 Instructions。

### 3. Use it · 使用

Attach your MC or long questions (Word, PDF or text) or paste them and say
"improve the wording". Then reply "accept all" or "accept 1, 3 and 5".

附上選擇題或長題目（Word、PDF 或文字檔）或直接貼上，並說「改善措辭」。之後
回覆「全部接受」或「接受 1、3、5」。

Your questions stay in your chat; nothing is uploaded anywhere else.
題目只留在你的對話中，不會上載到其他地方。

---

## For coding agents (Claude Code, Codex, OpenCode)

Unzip `dse-econ-wording.zip` into your agent's skills folder (e.g.
`~/.claude/skills/`), so you get `<skills>/dse-econ-wording/SKILL.md`. Then
ask: "improve the wording of the questions in test1.docx".

Or run the tool directly (Python 3.9+, stdlib only):

```sh
python dseword.py read test1.docx -o questions.json
python dseword.py check questions.json          # house-style notes
python dseword.py terms questions.json          # EDB terms to keep
python dseword.py review questions.json changes.json --html review.html
python dseword.py apply questions.json changes.json --only q1.stem1,q3.A --md improved.md
```

## For developers

Read [`AGENTS.md`](AGENTS.md). Tests: `python -m unittest`. Build:
`python tools/build.py`. The MC style check, guards and diff are ports of the
Econ Worksheet editor's, pinned by `tests/test_alignment.py`; re-export the
editor's answers with `DSE_EDITOR=<editor checkout> tools/editor-golden/run.sh`.
The long-question style is the skill's own, built from the Paper 2
measurements in `tools/lq-measure.json` (counts and generic templates only).

Licence: MIT ([`LICENSE`](LICENSE)), except the EDB glossary data in
`edb-terms.json`, which is © the HKSAR Government and not covered by it
([`NOTICE.md`](NOTICE.md)).
