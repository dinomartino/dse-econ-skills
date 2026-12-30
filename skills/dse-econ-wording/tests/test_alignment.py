"""The skill follows the Econ Worksheet editor's "Improve wording" and HKDSE house style.

tests/fixtures/editor-golden.json is written by tools/editor-golden/run.sh from the editor's
own code (house-style check, wording rules, guards, diff, glossary data) run on
tests/fixtures/editor-cases.json. Never edit it by hand: when the editor changes, re-export it,
then make these tests pass again (and re-read SKILL.md against the editor's rules).
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))
import dseword  # noqa: E402
from editor_sources import SOURCES  # noqa: E402

FIX = ROOT / "tests" / "fixtures"
GOLDEN = json.loads((FIX / "editor-golden.json").read_text(encoding="utf-8"))
CASES = json.loads((FIX / "editor-cases.json").read_text(encoding="utf-8"))
FACTS = json.loads((FIX / "facts.json").read_text(encoding="utf-8"))
SKILL = (ROOT / "SKILL.md").read_text(encoding="utf-8")
SKILL_FLAT = " ".join(SKILL.split())  # markdown line wraps do not count

# The editor's house-style block and wording rules SKILL.md was last checked against. When the
# editor changes either, the golden's hash changes and these fail: re-read the editor's text,
# bring SKILL.md (and facts.json) in line, then update the pins.
PROFILE_VERSION, PROFILE_SHA = 4, (
    "94cee3bff1cf724456f25f8a7adfb2c6b31e8f671b12d0b825bd5f4bb6288fc1")
POLISH_VERSION, POLISH_SHA = "p1", (
    "092ae44eeb2cab9bfdc3419f4cbd592af6516d190acccc0a6fb3bcf35c2f002b")


def same(test, want, got, path="value"):
    if isinstance(want, dict):
        test.assertIsInstance(got, dict, path)
        test.assertEqual(set(want), set(got), path)
        for k in want:
            same(test, want[k], got[k], f"{path}.{k}")
    elif isinstance(want, list):
        test.assertIsInstance(got, list, path)
        test.assertEqual(len(want), len(got), f"{path}: {want} != {got}")
        for i, (w, g) in enumerate(zip(want, got)):
            same(test, w, g, f"{path}[{i}]")
    elif isinstance(want, (int, float)) and not isinstance(want, bool) and isinstance(got, (int, float)):
        test.assertTrue(math.isclose(want, got, rel_tol=1e-9, abs_tol=1e-9), f"{path}: {want} != {got}")
    else:
        test.assertEqual(want, got, path)


class HouseStyleCheck(unittest.TestCase):
    def test_every_case_gives_the_editors_findings(self):
        for case in CASES["style"]:
            with self.subTest(case["name"]):
                same(self, GOLDEN["results"]["style"][case["name"]], dseword.check_style(case["item"], case["sides"]), case["name"])

    def test_finding_ids_and_order(self):
        self.assertEqual(GOLDEN["findingIds"], dseword.style_data()["findingIds"])

    def test_option_numbers(self):
        same(self, GOLDEN["results"]["optionNumbers"], [dseword.option_number(s) for s in CASES["optionNumbers"]])

    def test_simplified_characters(self):
        same(self, GOLDEN["results"]["simplified"], [dseword.simplified_chars(s) for s in CASES["simplified"]])

    def test_every_finding_has_words_in_both_languages(self):
        for fid in GOLDEN["findingIds"]:
            for lang in ("en", "zh"):
                text = dseword.finding_text({"id": fid, "params": {"side": "en", "example": "x", "paper": "y",
                                                                   "british": "z", "length": 50}}, lang)
                self.assertNotIn("{", text, f"{fid} {lang}")


class Guards(unittest.TestCase):
    def test_numbers(self):
        same(self, GOLDEN["results"]["numbers"], [dseword.numbers_moved(a, b) for a, b in CASES["numbers"]])

    def test_digit_groups(self):
        same(self, GOLDEN["results"]["digitGroups"], [dseword.digit_groups(s) for s in CASES["digitGroups"]])

    def test_order(self):
        bi = lambda p: {"en": p[0], "zh": p[1]}
        got = [dseword.order_moved([bi(x) for x in c["before"]], [bi(x) for x in c["after"]], c.get("sides", ["en", "zh"]))
               for c in CASES["order"]]
        same(self, GOLDEN["results"]["order"], got)

    def test_labels_the_paper_prints_are_stripped(self):
        same(self, GOLDEN["results"]["strips"], [dseword.STRIP[k].sub("", s, count=1) for k, s in CASES["strips"]])

    def test_blanks_written_as_spaces_are_blanks(self):
        same(self, GOLDEN["results"]["spacedBlanks"], [dseword.spaces_as_blanks(s, "<blank/>") for s in CASES["spacedBlanks"]])

    def test_diff(self):
        same(self, GOLDEN["results"]["diffs"], [dseword.diff_text(a, b) for a, b in CASES["diffs"]])

    def test_reply_shape_is_the_editors(self):
        keys = GOLDEN["polish"]["replyKeys"]
        self.assertEqual(keys, {"item": ["q", "answer", "fields"], "field": ["id", "en", "zh", "why"], "why": ["en", "zh"]})


class Rules(unittest.TestCase):
    def test_profile_pin(self):
        p = GOLDEN["profile"]
        self.assertEqual((p["version"], p["sha256"]), (PROFILE_VERSION, PROFILE_SHA),
                         "the editor's house-style block changed: re-read it, update SKILL.md, then the pin")
        self.assertEqual(p["sections"], list("ABCDEFG"))

    def test_polish_pin(self):
        p = GOLDEN["polish"]
        self.assertEqual((p["version"], p["sha256"]), (POLISH_VERSION, POLISH_SHA),
                         "the editor's wording rules changed: re-read them, update SKILL.md, then the pin")
        self.assertEqual(p["rules"], 10)

    def test_facts_are_in_the_editor_and_in_skill_md(self):
        for group in ("profile", "polish"):
            for fact in FACTS[group]:
                with self.subTest(fact):
                    self.assertTrue(GOLDEN[group]["facts"].get(fact), f"no longer in the editor's {group}: {fact}")
                    self.assertIn(" ".join(fact.split()), SKILL_FLAT, f"SKILL.md lost: {fact}")

    def test_skill_md_has_a_section_per_profile_section(self):
        for s in GOLDEN["profile"]["sections"]:
            self.assertRegex(SKILL, rf"(?m)^### {s}\. ", f"house-style section {s}")


def editor_checkout():
    """The Econ Worksheet editor's checkout: DSE_EDITOR, else a DSE_ECON_Worksheet-editor
    folder beside this skill's folder or beside the repo it sits in (skills/<name>/)."""
    env = os.environ.get("DSE_EDITOR")
    places = [Path(env)] if env else [ROOT.parent / "DSE_ECON_Worksheet-editor",
                                      ROOT.parent.parent.parent / "DSE_ECON_Worksheet-editor"]
    return next((p for p in places if (p / ".git").exists()), None)


class Data(unittest.TestCase):
    def test_data_files_are_built_from_the_golden(self):
        sys.path.insert(0, str(ROOT / "tools"))
        import build
        for name, text in build.data_files().items():
            self.assertEqual((ROOT / name).read_text(encoding="utf-8"), text, f"{name}: run python tools/build.py")

    def test_live_editor_still_agrees(self):
        """With an editor checkout (DSE_EDITOR, or beside this folder or the repo), its sources
        must be the ones the golden came from."""
        editor = editor_checkout()
        if editor is None:
            self.skipTest("set DSE_EDITOR to an editor checkout to compare with it")
        editor = str(editor)
        ref = os.environ.get("DSE_EDITOR_REF", "origin/develop")
        for path in SOURCES:
            r = subprocess.run(["git", "-C", editor, "show", f"{ref}:{path}"], capture_output=True)
            if r.returncode != 0:
                self.fail(f"{path} is gone from the editor's {ref}")
            with self.subTest(path):
                self.assertEqual(GOLDEN["sources"][path], hashlib.sha256(r.stdout).hexdigest(),
                                 f"the editor changed {path} since the golden ({GOLDEN['editorCommit']}): "
                                 "run tools/editor-golden/run.sh and make the tests pass")


class LongQuestionCopy(unittest.TestCase):
    """For long questions the direction is the other way: the skill measured Paper 2 and owns that data, and
    the editor keeps a copy (src/dseStyle/lq/, written by its scripts/sync-lq-style.mjs) of house-style.json's
    "lq" section and of tools/lq-cases.json. With an editor checkout, its copy must still be the skill's."""

    COPIES = {"src/dseStyle/lq/lqStyle.json": lambda: dseword.style_data()["lq"],
              "src/dseStyle/lq/lqCases.json": lambda: json.loads((ROOT / "tools/lq-cases.json").read_text(encoding="utf-8"))}

    def test_the_editors_copy_is_the_skills(self):
        editor = editor_checkout()
        if editor is None:
            self.skipTest("set DSE_EDITOR to an editor checkout to compare with it")
        ref = os.environ.get("DSE_EDITOR_REF", "origin/develop")
        found = 0
        for path, ours in self.COPIES.items():
            r = subprocess.run(["git", "-C", str(editor), "show", f"{ref}:{path}"], capture_output=True)
            if r.returncode != 0:
                continue  # the editor has not taken this file yet
            found += 1
            with self.subTest(path):
                self.assertEqual(json.loads(r.stdout.decode("utf-8")), ours(),
                                 f"the editor's {path} ({ref}) is not this skill's: run node scripts/sync-lq-style.mjs there")
        if not found:
            self.skipTest(f"the editor's {ref} has no copy of the long-question style yet")


class LongQuestionCases(unittest.TestCase):
    def test_the_case_file_is_current(self):
        sys.path.insert(0, str(ROOT / "tools"))
        import build
        self.assertEqual((ROOT / "tools/lq-cases.json").read_text(encoding="utf-8"), build.lq_cases(),
                         "tools/lq-cases.json: run python tools/build.py")

    def test_a_table_inside_a_part_is_in_its_case(self):
        """Every word the check reads must be in the case's model, or a port that skips it would still agree."""
        inputs = json.loads((ROOT / "tests/fixtures/lq-case-inputs.json").read_text(encoding="utf-8"))["findings"]
        cases = json.loads((ROOT / "tools/lq-cases.json").read_text(encoding="utf-8"))["findings"]
        self.assertEqual(len(inputs), len(cases))
        tables = 0
        for i, (raw, case) in enumerate(zip(inputs, cases)):
            q, model = dseword.norm_question(raw, i + 1), case["model"]
            for part, p in zip(q["parts"], model["parts"]):
                has_table = any("table" in b for b in part["blocks"])
                self.assertEqual("blocks" in p, has_table, (i, part["label"]))
                tables += has_table
            for side in dseword.SIDES:
                texts = []
                for b in model["blocks"] + [b for p in model["parts"] for b in p.get("blocks", [{"text": p["text"]}])]:
                    texts += [b["text"][side]] if "text" in b else b["lines"][side]
                self.assertEqual([t for t in texts if t], dseword.all_texts(q, None, side), (i, side))
        self.assertGreaterEqual(tables, 2)

    def test_the_case_file_has_no_simplified_characters(self):
        """The editor copies tools/lq-cases.json into its source, where no Simplified character may appear."""
        self.assertEqual(dseword.simplified_chars((ROOT / "tools/lq-cases.json").read_text(encoding="utf-8")), [])


if __name__ == "__main__":
    unittest.main()
