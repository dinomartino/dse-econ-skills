"""The editor files whose rules this skill follows. tools/editor-golden/run.sh records their
sha256 in the golden file; tests/test_alignment.py compares them with a live editor checkout
(DSE_EDITOR, or a checkout beside it), so any change there fails a test until the golden is re-exported and the
skill re-checked."""
SOURCES = [
    "src/dseStyle/profile.ts",
    "src/dseStyle/check.ts",
    "src/dseStyle/words.ts",
    "src/polish/prompt.ts",
    "src/polish/guard.ts",
    "src/polish/diff.ts",
    "src/polish/run.ts",
    "src/translate/simplified.ts",
    "src/glossary/deny.ts",
    "src/glossary/data/edb-economics-2020.json",
]
