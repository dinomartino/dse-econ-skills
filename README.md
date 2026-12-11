# DSE Economics skills for AI · DSE 經濟科 AI Skills

Three free skills that a Hong Kong economics teacher (or student) adds to their AI chat:
Grok, Claude, ChatGPT, or a coding agent. English or Traditional Chinese. No coding.

三個免費的 AI Skills，香港經濟科老師（或同學）可加到自己的 AI 對話：Grok、Claude、
ChatGPT 或編程 AI。中英文均可，毋須編程。

| Skill · 技能 | What it does · 用途 | Download · 下載 |
|---|---|---|
| [**dse-econ-graph**](skills/dse-econ-graph/) | Paste a question and its marking scheme, get the diagram in the HKEAA marking-scheme style. · DSE 經濟圖繪製：貼上題目和評卷參考，就能得到考評局評卷參考風格的經濟圖。 | [dse-econ-graph.zip](https://github.com/dinomartino/dse-econ-skills/releases/latest/download/dse-econ-graph.zip) · [ChatGPT](https://github.com/dinomartino/dse-econ-skills/releases/latest/download/dse-econ-graph-chatgpt.zip) |
| [**dse-econ-coverage**](skills/dse-econ-coverage/) | Share a paper or a mock set, get how much of the syllabus it covers, the gaps and a PDF report. · 試卷課題分佈分析：交上試卷或整套模擬試卷，就能知道涵蓋了多少課程、有哪些遺漏，並得到 PDF 報告。 | [dse-econ-coverage.zip](https://github.com/dinomartino/dse-econ-skills/releases/latest/download/dse-econ-coverage.zip) · [ChatGPT](https://github.com/dinomartino/dse-econ-skills/releases/latest/download/dse-econ-coverage-chatgpt.zip) |
| [**dse-econ-wording**](skills/dse-econ-wording/) | Share your own MC or long questions, get the wording improved to the HKDSE style (Paper 1 MC, Paper 2 long questions), one change at a time. · MC 題字眼修飾：交上自擬的選擇題或長題目，AI 會按 HKDSE 卷一、卷二的風格逐項修飾字眼，並說明原因。 | [dse-econ-wording.zip](https://github.com/dinomartino/dse-econ-skills/releases/latest/download/dse-econ-wording.zip) · [ChatGPT](https://github.com/dinomartino/dse-econ-skills/releases/latest/download/dse-econ-wording-chatgpt.zip) |

Download the zip and don't unzip it. Each skill's page says how to add it to your AI, step by
step. Teachers can also get them from the DSE Econ Mentor website.

下載 .zip，毋須解壓。每個技能的頁面都有逐步說明，教你把它加到 AI。老師亦可在 DSE Econ
Mentor 網站下載。

> **Moved here · 已搬到這裏：** dse-econ-graph and dse-econ-coverage used to have repos of
> their own (`dinomartino/dse-econ-graph`, `dinomartino/dse-econ-coverage-skill`). New
> versions are only here; zips you already use keep working.
> dse-econ-graph 及 dse-econ-coverage 以前各有自己的程式庫；新版本只在這裏發佈，已在用的
> .zip 照常可用。

---

## For developers

Each skill is one self-contained folder under `skills/` (`SKILL.md` at its top, so a coding
agent can also use the folder directly). Read [`AGENTS.md`](AGENTS.md) first.

```sh
python tools/check.py              # every skill's tests and build check, plus the audit
python tools/check.py coverage     # one skill
```

Licence: MIT ([`LICENSE`](LICENSE)), except the EDB data some skills carry, which is © the
HKSAR Government and not covered by it ([`NOTICE.md`](NOTICE.md)).
