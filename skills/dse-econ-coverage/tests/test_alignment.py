"""The skill gives the same answers as the worksheet editor's coverage check.

`tests/fixtures/editor-golden.json` is written by `tools/editor-golden/run.sh` from the
editor's own code (DSE_ECON_Worksheet-editor: src/syllabus, src/coverage/report.ts,
reportText.ts, promptText.ts) run on `tests/fixtures/editor-cases.json`. Never edit it by
hand: when the editor changes, re-export it, then make these tests pass again.
"""
from __future__ import annotations

import json
import math
import os
import re
import subprocess
import sys
import unittest
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import dsecov  # noqa: E402

SYL = dsecov.load_syllabus()
FIX = ROOT / "tests" / "fixtures"
GOLDEN = json.loads((FIX / "editor-golden.json").read_text(encoding="utf-8"))
CASES = json.loads((FIX / "editor-cases.json").read_text(encoding="utf-8"))["cases"]

# The editor's prompt this skill's SKILL.md was last checked against (src/coverage/prompt.ts).
EDITOR_PROMPT_VERSION = "k0317.1"

# Sample arguments for the editor's word functions: the same as tools/editor-golden/export.test.ts.
CALLS = {
    "scopePart": [[1], [3]], "scopeSet": [["Paper 1, Paper 2"]], "analysed": [[1, 1], [3, 5]],
    "ofN": [["3", "10"]], "hoursOf": [["12.5", "218"]], "confidence": [["60%", "30%", "10%"]],
    "electiveCounted": [["Elective Part 1"]], "untagged": [["2.5"]], "notAnalysed": [[1], [2]],
    "paper": [[1], [2], [3]], "keyPointsOf": [[2, 6]], "pointsLine": [["A; B"]], "unitMarks": [["1"], ["4"]],
    "where": [[{"at": "3"}], [{"paper": 2, "at": "12(b)(ii)"}]], "page": [[1, 3]], "fileName": [["Mock A"]],
    "headline": [[16, 49]], "partsWith": [["Elective Part 1"]],
    "glanceCoverage": [["This paper", 16, 49, "33%", "the Compulsory Part"]], "glanceBest": [["A, B"]],
    "sectionCount": [["C", "Market and Price", 2, 6]], "glanceUntested": [["H, J"]],
    "glanceSkill": [["Apply", "55%"]], "gapsLead": [[1], [3]], "aboutHours": [["6.5"]], "checkLow": [["12%"]],
    "runningHead": [["Mock A"]], "sure": [["high"]],
    "partsScope": [["A–E"]], "scopeCounted": [["C"]], "outsideScope": [["P2 Q1, Q3(b)(ii)"]],
}
FILE_TITLES = ["Mock A", "Mock 2026: P1/P2", "  ", '卷二 "模擬"?']


def same(test, want, got, path="report"):
    """Deep equality, floats to 1e-9 (JS and Python add in the same order, but be safe)."""
    if isinstance(want, dict):
        test.assertIsInstance(got, dict, path)
        test.assertEqual(set(want), set(got), path)
        for k in want:
            same(test, want[k], got[k], f"{path}.{k}")
    elif isinstance(want, list):
        test.assertIsInstance(got, list, path)
        test.assertEqual(len(want), len(got), path)
        for i, (w, g) in enumerate(zip(want, got)):
            same(test, w, g, f"{path}[{i}]")
    elif isinstance(want, (int, float)) and not isinstance(want, bool) and isinstance(got, (int, float)):
        test.assertTrue(math.isclose(want, got, rel_tol=1e-9, abs_tol=1e-9), f"{path}: {want} != {got}")
    else:
        test.assertEqual(want, got, path)


def case_report(case):
    """The editor's report for a shared case, within the case's stored topic scope if it has one."""
    return dsecov.build_report(case["results"], case["sent"], SYL, case.get("choice", "auto"),
                               dsecov.scope_key_points(case.get("topicScope"), SYL))


def editor_checkout():
    """The Econ Worksheet editor's checkout: DSE_EDITOR, else a DSE_ECON_Worksheet-editor
    folder beside this skill's folder or beside the repo it sits in (skills/<name>/)."""
    env = os.environ.get("DSE_EDITOR")
    places = [Path(env)] if env else [ROOT.parent / "DSE_ECON_Worksheet-editor",
                                      ROOT.parent.parent.parent / "DSE_ECON_Worksheet-editor"]
    return next((p for p in places if (p / ".git").exists()), None)


class SyllabusData(unittest.TestCase):
    def test_syllabus_is_the_editors(self):
        bundled = json.loads((ROOT / "syllabus.json").read_text(encoding="utf-8"))
        self.assertEqual(bundled, GOLDEN["syllabus"])

    def test_live_editor_still_agrees(self):
        """With an editor checkout (DSE_EDITOR, or beside this folder or the repo), its develop must still match."""
        editor = editor_checkout()
        if editor is None:
            self.skipTest("worksheet editor checkout not found (set DSE_EDITOR)")
        ref = os.environ.get("DSE_EDITOR_REF", "origin/develop")
        r = subprocess.run(["git", "-C", str(editor), "show", f"{ref}:src/syllabus/hkdse2025.data.ts"],
                           capture_output=True, text=True)
        if r.returncode != 0:
            self.skipTest(f"no {ref} in the editor checkout")
        body = r.stdout[r.stdout.index("= {") + 2:].rstrip().rstrip(";")
        self.assertEqual(json.loads(body), GOLDEN["syllabus"],
                         "the editor's syllabus changed: run tools/editor-golden/run.sh and copy it to syllabus.json")

    def test_code_list_and_limits_word_for_word(self):
        self.assertEqual(dsecov.syllabus_list(SYL), GOLDEN["syllabusList"])
        self.assertEqual(dsecov.excluded_list(SYL), GOLDEN["excludedList"])

    def test_skill_md_carries_the_editors_list(self):
        text = (ROOT / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("```\n" + GOLDEN["syllabusList"] + "\n```", text)
        self.assertIn("```\n" + GOLDEN["excludedList"] + "\n```", text)


class Prompt(unittest.TestCase):
    def test_prompt_version_checked(self):
        self.assertEqual(GOLDEN["promptVersion"], EDITOR_PROMPT_VERSION,
                         "the editor's coverage prompt changed: bring SKILL.md's Tagging in line, then bump this")

    def test_skill_md_tags_by_the_editors_rules(self):
        """The rule lines of the editor's prompt appear in SKILL.md word for word."""
        text = (ROOT / "SKILL.md").read_text(encoding="utf-8")
        if "system" not in GOLDEN:
            self.skipTest("this checkout's fixture does not carry the editor's prompt text")
        system = GOLDEN["system"]["en"]
        rules = [ln for ln in system.splitlines() if re.match(r'- "(weight|band|conf)":', ln)]
        rules += ["Prefer a point code; use a key-point code only when no single point inside it fits.",
                  "Give every unit at least one item. Do not tag a unit that has no words.",
                  "what a student must know or do to earn the marks, not words that merely appear in the text"]
        self.assertEqual(len(rules), 6)
        for rule in rules:
            self.assertIn(rule.replace("TESTS: ", ""), text.replace("\n", " ").replace("  ", " "), rule)


class Scoring(unittest.TestCase):
    def test_build_report_matches_the_editor(self):
        self.assertEqual({c["name"] for c in CASES}, set(GOLDEN["reports"]))
        for case in CASES:
            with self.subTest(case["name"]):
                same(self, GOLDEN["reports"][case["name"]], case_report(case), case["name"])

    def test_whole_set_marks_are_added_as_printed(self):
        g = GOLDEN["reports"]
        self.assertEqual(g["set-combined"]["marks"]["total"],
                         g["set-paper-1"]["marks"]["total"] + g["set-paper-2"]["marks"]["total"])
        m = {"set": "S", "papers": [
            {"name": "Paper 1", "questions": [{"q": "1", "marks": 1, "topics": ["H.money#functions"]}]},
            {"name": "Paper 2", "questions": [{"q": "1(a)", "marks": 6, "topics": ["H.interest"]},
                                              {"q": "1(b)", "marks": 4, "topics": ["I.monetary#effects"]}]}]}
        r = dsecov.coverage(m, SYL)
        self.assertEqual(r["report"]["marks"]["total"], 11)
        self.assertEqual([p["report"]["marks"]["total"] for p in r["papers"]], [1, 10])
        self.assertEqual((r["report"]["questions"], r["papers"][1]["report"]["questions"]), (2, 1))

    def test_mapping_items_become_the_editors_units(self):
        paper = {"name": "P", "questions": [
            {"q": "3(a)", "marks": 2, "picks": [{"code": "C.ped#arc", "weight": "main", "band": "apply",
                                                 "conf": "high", "why": ""}]},
            {"q": "3(b)(ii)", "marks": 4, "picks": []}, {"q": "4", "marks": None, "picks": []}]}
        results, sent = dsecov.to_results(paper, 2)
        self.assertEqual(sent, 2)
        self.assertEqual([(r["number"], [u["label"] for u in r["units"]]) for r in results],
                         [("3", ["(a)", "(b)(ii)"]), ("4", [""])])
        self.assertEqual(results[0]["paper"], 2)
        self.assertEqual(results[0]["units"][0]["picks"][0]["w"], 2)
        self.assertEqual(dsecov.split_ref("第12題(b)(ii)"), ("12", "(b)(ii)"))

    def test_paper_numbers(self):
        self.assertEqual(dsecov.paper_numbers(["Paper 2", "Paper 1"]), [2, 1])
        self.assertEqual(dsecov.paper_numbers(["卷一", "試卷二"]), [1, 2])
        self.assertEqual(dsecov.paper_numbers(["Paper 1", "Paper 1"]), [1, 2])
        self.assertEqual(dsecov.paper_numbers(["Mock A", "Mock B", "Mock C"]), [1, 2, 3])

    def test_numbers_print_as_in_the_editor(self):
        self.assertEqual([dsecov.percent(x) for x in (0.634, 0.125, 0.005, None)], ["63%", "13%", "1%", "—"])
        self.assertEqual([dsecov.marks_text(x) for x in (2, 0.6667, 2.25, 0.05)], ["2", "0.7", "2.3", "0.1"])


class TopicScope(unittest.TestCase):
    """A paper's topic scope as the editor stores and reads it (src/model/topicScope.ts)."""

    def test_stored_scopes_read_as_the_editor(self):
        self.assertGreaterEqual(len(GOLDEN["scopes"]), 10)
        for s in GOLDEN["scopes"]:
            with self.subTest(repr(s["given"])):
                kept = dsecov.read_topic_scope(s["given"], SYL)
                self.assertEqual(kept, s["kept"])
                kps = dsecov.scope_key_points(s["given"], SYL)
                self.assertEqual(None if kps is None else sorted(kps), None if s["keyPoints"] is None else sorted(s["keyPoints"]))
                text = None if kept is None else dsecov.scope_codes_text(kps, SYL, kept)
                self.assertEqual(text, s["text"])
                if kps:
                    self.assertEqual(dsecov.read_topic_scope(dsecov.scope_codes(kps, SYL), SYL),
                                     dsecov.scope_codes(set(s["keyPoints"]), SYL))

    def test_scoped_cases_are_shared_with_the_editor(self):
        scoped = [c for c in CASES if "topicScope" in c]
        self.assertGreaterEqual(len(scoped), 5)
        for case in scoped:
            with self.subTest(case["name"]):
                g = GOLDEN["reports"][case["name"]]
                self.assertIn("scope", g)
                self.assertIn("outside", g)
                for t in g["topics"]:
                    if not t["counted"]:   # a topic wholly outside the scope: its full count, never 0/0
                        tally = dsecov.topic_tally(t)
                        self.assertEqual(tally[1], len(t["keyPoints"]), t["code"])

    def test_scoped_case_through_a_mapping(self):
        """A mapping with the editor's stored scope gives the same report as the editor."""
        case = next(c for c in CASES if c["name"] == "scope-topics")
        m = {"topicScope": case["topicScope"], "papers": [{"name": "P", "questions": [
            {"q": r["number"] + u["label"], "marks": u["marks"],
             "picks": [{"code": p["code"], "weight": "main" if p["w"] == 2 else "also", "band": p["band"],
                        "conf": p["conf"], "why": p["why"]} for p in u["picks"] if dsecov.lookup(SYL, p["code"])]}
            for r in case["results"] for u in r["units"]
            if any(dsecov.lookup(SYL, p["code"]) for p in u["picks"])]}]}
        r = dsecov.coverage(m, SYL)
        g = GOLDEN["reports"]["scope-topics"]
        self.assertEqual(r["topics"], ["A", "B", "C", "D", "E"])
        self.assertEqual(r["report"]["scope"], g["scope"])
        self.assertEqual(r["report"]["outside"], g["outside"])
        self.assertEqual(r["report"]["breadth"]["keyPoints"], g["breadth"]["keyPoints"])


class Language(unittest.TestCase):
    """The editor's rule (src/coverage/language.ts): the paper's language, not the app's."""

    def test_one_language_written(self):
        self.assertEqual(dsecov.report_language(["Explain the effect of a price ceiling (4 marks)"]), "en")
        self.assertEqual(dsecov.report_language(["解釋最高價格對市場的影響。(4 marks)"]), "zh")

    def test_a_few_terms_of_the_other_language_are_incidental(self):
        self.assertEqual(dsecov.report_language(["Explain why 聯繫匯率 limits monetary policy in Hong Kong."]), "en")
        self.assertEqual(dsecov.report_language(["以 AD-AS 圖解釋政府增加開支對總產出和物價水平的影響。"]), "zh")

    def test_bilingual_paper_reads_english_and_no_words_falls_back(self):
        self.assertEqual(dsecov.report_language(["Define money.", "解釋貨幣的定義和功能。"]), "en")
        self.assertEqual(dsecov.report_language(["1. (2)  3 + 4"], "zh"), "zh")

    def test_topic_names_follow_the_report_language(self):
        m = {"papers": [{"name": "P", "questions": [{"q": "1", "marks": 2, "text": "解釋需求定律。",
                                                     "topics": ["C.law-of-demand#whole"]}]}]}
        r = dsecov.coverage(m, SYL)
        self.assertEqual(r["language"], "zh")
        self.assertIn(SYL["_topics"]["C"]["zh"], dsecov.summary_md(r) + dsecov.report_md(r, SYL))


class ReportLanguage(unittest.TestCase):
    """The report's words in the language the user picks, the syllabus
    names in the paper's, the AI's notes as written; default = the paper's language."""

    def check(self, stem, words, names):
        m = dsecov.load_mappings([str(ROOT / "samples" / f"{stem}.mapping.json")])
        r = dsecov.coverage(m, SYL, report_lang=words)
        self.assertEqual((r["reportLanguage"], r["language"]), (words, names))
        t, other = dsecov.WORDS[words], dsecov.WORDS["zh" if words == "en" else "en"]
        md, summary = dsecov.report_md(r, SYL), dsecov.summary_md(r)
        for key in ("reportTitle", "disclaimer", "keyFigures", "atAGlance", "bySection", "gapsTitle", "topicByTopic",
                    "appendix", "denominators", "checked"):
            self.assertIn(t[key], md, key)
            self.assertNotIn(other[key], md, key)
        self.assertIn(t["date"](r["at"]), md)
        self.assertIn(t["reportTitle"], summary)
        topic = SYL["_topics"]["C"]
        self.assertIn(topic[names], md + summary)
        self.assertNotIn(f"C {topic['zh' if names == 'en' else 'en']}", md)
        why = next(p["why"] for p0 in m["papers"] for q in p0["questions"] for p in q.get("picks", []) if p.get("why"))
        self.assertIn(why, md)
        return r

    def test_default_is_the_papers_language(self):
        for stem, lang in (("mock-a", "en"), ("mock-b", "zh")):
            r = dsecov.coverage(dsecov.load_mappings([str(ROOT / "samples" / f"{stem}.mapping.json")]), SYL)
            self.assertEqual((r["reportLanguage"], r["language"]), (lang, lang))

    def test_english_words_chinese_names(self):
        r = self.check("mock-b", "en", "zh")
        self.assertIn("Key points tested", dsecov.summary_md(r))
        self.assertEqual(dsecov.report_file_name("Mock B", dsecov.langs(r)[0]), "Mock B - Syllabus coverage.pdf")

    def test_chinese_words_english_names(self):
        r = self.check("mock-a", "zh", "en")
        self.assertIn("已考核的學習要點", dsecov.summary_md(r))


class Words(unittest.TestCase):
    def test_report_words_are_the_editors(self):
        for lang in ("en", "zh"):
            mine = dsecov.WORDS[lang]
            self.assertEqual(set(GOLDEN["words"][lang]), set(mine) - set(dsecov.SKILL_ONLY_KEYS), lang)
            for key, want in GOLDEN["words"][lang].items():
                w = mine[key]
                if isinstance(w, str):
                    got = w
                elif key == "date":
                    got = [w(date(2026, 1, 5))]
                else:
                    got = [w(*args) for args in CALLS.get(key, [[]])]
                self.assertEqual(got, want, f"{lang}.{key}")

    def test_file_names_are_the_editors(self):
        for lang in ("en", "zh"):
            self.assertEqual([dsecov.report_file_name(t, lang) for t in FILE_TITLES], GOLDEN["fileNames"][lang], lang)

    def test_report_sections_in_the_editors_order(self):
        r = dsecov.coverage(dsecov.load_mappings([str(ROOT / "samples" / "mock-a.mapping.json")]), SYL)
        md = dsecov.report_md(r, SYL)
        found = [md.find(x) for x in SECTIONS(dsecov.WORDS["en"])]
        self.assertTrue(all(i >= 0 for i in found), list(zip(SECTIONS(dsecov.WORDS["en"]), found)))
        self.assertEqual(found, sorted(found))


def SECTIONS(t):
    """The editor's redesigned report (CoverageReportSheets.tsx), in reading order."""
    return [t["checked"], t["disclaimer"], t["keyFigures"], t["keyPoints"], t["atAGlance"],
            t["skillsTitle"], t["byPaper"], t["bySection"], t["gapsTitle"], t["biggestGaps"], t["allGaps"],
            t["topicByTopic"], t["appendix"], t["denominators"]]


class Design(unittest.TestCase):
    """The redesigned report's facts and sheet packing are the editor's own."""

    def test_insights_match_the_editor(self):
        for case in CASES:
            with self.subTest(case["name"]):
                f = dsecov.insights(case_report(case))
                line = lambda s: [s["topic"]["code"], s["hit"], s["of"], s["share"]]  # noqa: E731
                got = {"sections": [line(s) for s in f["sections"]], "best": [line(s) for s in f["best"]],
                       "untested": [line(s) for s in f["untested"]], "skills": f["skills"], "topSkill": f["topSkill"],
                       "biggestGaps": [[tp["code"], kp["code"]] for tp, kp in f["biggestGaps"]],
                       "gapCount": f["gapCount"], "lowConfidence": f["lowConfidence"]}
                same(self, GOLDEN["insights"][case["name"]], got, case["name"])

    def test_sheets_are_packed_as_in_the_editor(self):
        for i, case in enumerate(GOLDEN["packs"]):
            with self.subTest(i):
                self.assertEqual(dsecov.pack_blocks(case["blocks"], case["heights"], case["heads"], case["room"]),
                                 case["pages"])

    def test_pdf_reads_in_the_editors_order(self):
        """Every sheet's words in the picked language and the sections in the editor's order,
        running head from sheet 2, 'Page n of N' footers - for EN, 中文 and a mixed report."""
        try:
            import matplotlib  # noqa: F401
            import pymupdf
        except ImportError:
            self.skipTest("matplotlib or PyMuPDF not installed")
        import tempfile
        for stem, words in (("mock-a", None), ("mock-b", None), ("mock-b", "en")):
            with self.subTest(f"{stem} {words}"), tempfile.TemporaryDirectory() as d:
                r = dsecov.coverage(dsecov.load_mappings([str(ROOT / "samples" / f"{stem}.mapping.json")]), SYL,
                                    report_lang=words)
                if not dsecov.report_pdf(r, f"{d}/r.pdf", SYL):
                    self.skipTest("no Chinese font")
                pages = [p.get_text() for p in pymupdf.open(f"{d}/r.pdf")]
                flat = lambda x: re.sub(r"\s+", "", x)  # noqa: E731  (wrapped lines)
                text = flat("".join(pages))
                t = dsecov.WORDS[dsecov.langs(r)[0]]
                order = [x for x in SECTIONS(t) if x != t["byPaper"] or r.get("papers")]
                found = [text.find(flat(x)) for x in order]
                self.assertTrue(all(i >= 0 for i in found), [x for x, i in zip(order, found) if i < 0])
                self.assertEqual(found, sorted(found))
                head = flat(f"{t['brand']} · {t['reportTitle']}")
                self.assertIn(head.upper(), flat(pages[0]).upper())
                for n, page in enumerate(pages, 1):
                    self.assertIn(flat(t["page"](n, len(pages))), flat(page))
                    self.assertIn(flat(t["footNote"]), flat(page))
                    if n > 1:
                        self.assertIn(head, flat(page))
                self.assertIn(flat(SYL["_topics"]["C"][r["language"]]), text)


if __name__ == "__main__":
    unittest.main()
