# Testing the skill in each AI

Use the sample papers in `samples/` (written for this repo). Expected
result for Mock A (Paper 1 + Paper 2, scope auto): key points tested
33 % (16 of 49), lesson hours touched 43 %, 40 marks, H and J with no
question. Small differences in the AI's
mapping are fine; invented topic names or code in the reply are not.

| AI | Setup | Test | Pass if |
|---|---|---|---|
| Grok | Plugins ▸ Skills ▸ Upload skill file ▸ `dse-econ-coverage.zip` | new chat, attach both Mock A papers | summary + PDF, no code, no questions |
| Claude | Settings ▸ Capabilities ▸ Skills ▸ Upload skill | same | same |
| ChatGPT | Plugins ▸ Upload plugin ▸ `-chatgpt.zip`, Project with instructions.txt | same | same |
| Claude Code / Codex / OpenCode | unzip into the skills folder | "check the coverage of samples/mock-a-paper1.txt and samples/mock-a-paper2.txt" | PDF written, summary printed |
| any | attach `samples/mock-b-paper2-zh.txt` | Chinese paper | Chinese summary, Chinese topic names |

Not yet run in any chat AI (built offline, 2026-11-22).
