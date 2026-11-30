# Notice: the EDB glossary data and the house style

## edb-terms.json

`edb-terms.json` is the EDB Economics glossary as the Econ Worksheet editor reads it: each
entry's English key and forms, its Hong Kong Chinese renderings and the preferred one. It is
made from a transcription of:

> *An English-Chinese Glossary of Terms Commonly Used in the Teaching of Economics in
> Secondary Schools* (2020). Curriculum Development Institute, Education Bureau, Hong Kong
> Special Administrative Region.

© The Government of the Hong Kong Special Administrative Region. All rights in the glossary
belong to it.

**The glossary data is not covered by this project's MIT licence.** It is included for
reference, so a teacher's AI can keep the Chinese terms Hong Kong schools use. The MIT grant
in `LICENSE` covers this project's own code and text only (`dseword.py`, `SKILL.md`,
`house-style.json`, the samples, the tools and tests). Comments on the glossary itself go to
the Education Bureau.

## The house style

The house-style rules in `SKILL.md` and the checks in `dseword.py` describe how HKDSE
Economics Paper 1 multiple-choice questions are written, measured on the public HKDSE papers
(Hong Kong Examinations and Assessment Authority). The skill carries the measured rules and
counts only: no question text, no question numbers or ids, no quoted stems from any past
paper. HKDSE papers are © HKEAA. The sample questions in `samples/` were written for this
project.
