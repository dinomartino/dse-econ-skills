# DSE Economics syllabus coverage · DSE 經濟課程覆蓋分析

**Give your AI a DSE Economics paper (or a whole mock set) and get back how
much of the syllabus it covers, what it leaves out, and a PDF report.**
English or Traditional Chinese. No coding.

**把 DSE 經濟試卷（或整套模擬試卷）交給 AI，就會知道它覆蓋了多少課程、
遺漏了甚麼，並得到一份 PDF 報告。** 中英文皆可，不用識寫程式。

> Version 0.3.1. Teachers download it from the DSE Econ Mentor website. Free to use (MIT; the syllabus data is © HKSAR Government).
> 版本 0.3.1。老師可在 DSE Econ Mentor 網站下載。可免費使用（MIT；課程資料版權屬香港特區政府）。

What you get · 你會得到：

- key points tested, lesson hours touched and points tested, over the
  Compulsory Part and one Elective Part or the part you choose (e.g. "only
  topics A to E") · 已考核的學習要點、涉及的課時和已考核的細項，按必修部分加
  一個選修單元，或你指定的範圍（例如「只計 A 至 E」）
- marks for every topic and key point, by Know / Apply / Evaluate, and what
  every question tests · 每個課題及學習要點的分數（按知識／應用／評鑑），以及
  每題考核的內容
- a summary page first (key figures, the paper at a glance, the skills
  tested, every section as a bar), then the gaps, largest by lesson time
  first, as ideas for the next paper · 首頁為摘要（重要數據、總覽、考核的能力、
  各課題的覆蓋），之後是缺口，按課時由多至少排列，作為下次出題的參考
- several papers of one mock set together, and which topics only one paper
  tests · 同一套模擬試卷的各卷一併分析，並列出只在某一卷出現的課題
- topic names from the EDB 2025 syllabus, in the paper's language, the same
  report as the Econ Worksheet editor's coverage check ·
  課題名稱取自教育局 2025 年課程，語言跟隨試卷，與 Econ Worksheet 編輯器的
  課程覆蓋檢查結果相同
- the report in English or Chinese: the paper's language unless you ask
  for the other ("report in English"); topic names stay in the paper's
  language · 報告可選英文或中文：預設跟隨試卷，也可要求另一種語言（例如「用
  中文出報告」）；課題名稱仍跟隨試卷的語言

Sample reports (papers written for this project, not real exams):
[English](samples/reports/mock-a.pdf) · [中文](samples/reports/mock-b.pdf) ·
[Chinese paper, English report · 中文試卷、英文報告](samples/reports/mock-b-en.pdf)

---

## For teachers and students · 給老師和同學

### 1. Download one file · 下載一個檔案

`dse-econ-coverage.zip` (from `download/`). Don't unzip it.
For **ChatGPT**, use `dse-econ-coverage-chatgpt.zip` instead.

下載 `dse-econ-coverage.zip`（在 `download/`），不用解壓。
**ChatGPT** 請改用 `dse-econ-coverage-chatgpt.zip`。

### 2. Set it up once · 只需設定一次

**Grok** — Plugins ▸ Skills ▸ Add skill ▸ Upload skill file ▸ choose the zip.
**Grok** — 側欄 Plugins ▸ Skills ▸ Add skill ▸ Upload skill file ▸ 選擇 zip。

**Claude** (needs a VPN in Hong Kong) — Settings ▸ Capabilities: turn on
*Code execution and file creation*; under *Skills*, *Upload skill* ▸ the zip.
**Claude**（在香港需要 VPN）— Settings ▸ Capabilities：開啟
*Code execution and file creation*；在 *Skills* 按 *Upload skill* ▸ 選擇 zip。

**ChatGPT** (needs a VPN in Hong Kong) — Plugins ▸ Upload plugin ▸
`dse-econ-coverage-chatgpt.zip`; then make a Project and paste the
instructions text (`teacher/instructions.txt`, also in the zip) into its
Instructions.
**ChatGPT**（在香港需要 VPN）— Plugins ▸ Upload plugin ▸
`dse-econ-coverage-chatgpt.zip`；再新增 Project，把指示文字
（`teacher/instructions.txt`，zip 內亦有）貼到 Instructions。

### 3. Use it · 使用

Attach the paper (PDF, Word or text) or paste it, and send. Several files =
one mock set. Want a different scope? Say so, e.g. "S4 topics only" or
"without the elective".

附上試卷（PDF、Word 或文字檔）或直接貼上，然後送出。一次附上多份 =
同一套模擬試卷。想改範圍就直接說，例如「只計中四課題」或「不計選修」。

Scanned papers work too if your AI can read pictures. Papers stay in your
chat; nothing is uploaded anywhere else.
如 AI 能讀圖片，掃描版試卷亦可。試卷只留在你的對話中，不會上載到其他地方。

---

## For coding agents (Claude Code, Codex, OpenCode)

Unzip `dse-econ-coverage.zip` into your agent's skills folder, e.g.
`~/.claude/skills/` (Claude Code), `~/.codex/skills/` (Codex) or
`~/.config/opencode/skills/` (OpenCode), so you get
`<skills>/dse-econ-coverage/SKILL.md`. Then ask: "check the syllabus
coverage of mock/paper1.pdf and mock/paper2.pdf".

Or run the tool directly (Python 3.9+, matplotlib for the PDF):

```sh
python dsecov.py extract paper1.pdf paper2.docx -o questions.json
python dsecov.py suggest questions.json -o mapping.json   # keyword hints; then set the picks
python dsecov.py report mapping.json --pdf report.pdf --scope A-E
python dsecov.py syllabus --lang zh                       # the codes (C.ped#arc …)
```

## For developers

Read [`AGENTS.md`](AGENTS.md) (setup, rules). Tests: `python -m unittest`
(or `pytest`). Build: `python tools/build.py`. The scoring, syllabus and
report words are ports of the Econ Worksheet editor's coverage check, pinned
by `tests/test_alignment.py`; re-export its answers with
`DSE_EDITOR=<editor checkout> tools/editor-golden/run.sh`.

Licence: MIT ([`LICENSE`](LICENSE)), except the EDB syllabus data in
`syllabus.json`, which is © the HKSAR Government and not covered by it
([`NOTICE.md`](NOTICE.md)).
