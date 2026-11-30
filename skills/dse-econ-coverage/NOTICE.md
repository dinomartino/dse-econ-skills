# Notice: the syllabus data

`syllabus.json` is the HKDSE Economics syllabus as the Econ Worksheet editor's coverage
check reads it (DSE_ECON_Worksheet-editor, `src/syllabus/hkdse2025.data.ts`, generated from
its `docs/research/syllabus-2025.json`). It is copied unchanged so that both tools use the
same codes and names; `tests/test_alignment.py` fails if they drift.

Its topic, key point and point names, the "NOT required" limits and the suggested lesson
hours are taken from:

> *Economics Curriculum and Assessment Guide (Secondary 4 - 6)*, with updates in 2025.
> Curriculum Development Council and Hong Kong Examinations and Assessment Authority.
>
> *Supplementary Document* (with updates in 2025), English, and
> 《經濟課程及評估指引（中四至中六）補充文件（2025年更新版）》. Education Bureau.

© The Government of the Hong Kong Special Administrative Region (and the HKEAA). All rights
in the guide and its supplements belong to them.

**The syllabus data is not covered by this project's MIT licence.** It is included for
reference, so a teacher's AI can name the syllabus the way Hong Kong schools do. The MIT
grant in `LICENSE` covers this project's own code and text only (`dsecov.py`, `SKILL.md`,
`keywords.json`, the sample papers, the tools and tests). The codes (`C.ped#arc`) are this
project's and the editor's own.

Comments on the guide itself go to the Education Bureau.
