"""Tests for dsecov.  Run: python -m unittest   (or: pytest)"""
from __future__ import annotations

import io
import json
import re
import subprocess
import sys
import tempfile
import unittest
import zipfile
from contextlib import redirect_stdout, redirect_stderr
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import dsecov  # noqa: E402

SYL = dsecov.load_syllabus()
SAMPLES = ROOT / "samples"


def sample_mapping(name):
    return dsecov.load_mappings([str(SAMPLES / f"{name}.mapping.json")])


def have(mod):
    try:
        __import__(mod)
        return True
    except ImportError:
        return False


class Syllabus(unittest.TestCase):
    def test_ids_unique_and_well_formed(self):
        codes = []
        for t in SYL["topics"]:
            self.assertIn(t["part"], ("compulsory", "elective"))
            for kp in t["keyPoints"]:
                self.assertRegex(kp["code"], rf"^{t['code']}\.[a-z][a-z0-9-]*$")
                codes.append(kp["code"])
                for pt in kp["points"]:
                    self.assertRegex(pt["code"], rf"^{re.escape(kp['code'])}#[a-z][a-z0-9-]*$")
                    codes.append(pt["code"])
        self.assertEqual(len(codes), len(set(codes)))
        self.assertEqual(len(codes), len(SYL["_index"]))

    def test_compulsory_strands_a_to_j(self):
        comp = [t["code"] for t in SYL["topics"] if t["part"] == "compulsory"]
        self.assertEqual(comp, list("ABCDEFGHIJ"))
        self.assertEqual([t["code"] for t in SYL["topics"] if t["part"] == "elective"], ["EL1", "EL2"])
        self.assertEqual(sum(t["hours"] for t in SYL["topics"] if t["part"] == "compulsory"), SYL["hours"]["compulsory"])

    def test_names_and_keywords_bilingual(self):
        for t in SYL["topics"]:
            self.assertTrue(t["en"] and t["zh"])
            for kp in t["keyPoints"]:
                self.assertTrue(kp["en"] and kp["zh"], kp["code"])
                kw = SYL["_keywords"][kp["code"]]
                self.assertTrue(kw["en"] and kw["zh"], kp["code"])
                for pt in kp["points"]:
                    self.assertTrue(pt["en"] and pt["zh"], pt["code"])
        kp_codes = [kp["code"] for t in SYL["topics"] for kp in t["keyPoints"]]
        self.assertEqual(list(SYL["_keywords"]), kp_codes)        # keywords.json: key points only, in order

    def test_traditional_chinese_and_edb_wording(self):
        text = json.dumps(SYL, ensure_ascii=False)
        simplified = set("经济国货币汇贸产价场际资税业广发区")
        self.assertFalse(simplified & set(text), f"simplified characters: {simplified & set(text)}")
        for old in ("無謂損失", "外部效應", "通脹缺口", "通縮缺口", "補貼", "勞工供應"):
            self.assertNotIn(old, text)


class Extract(unittest.TestCase):
    def test_mc_paper(self):
        items = dsecov.split_questions((SAMPLES / "mock-a-paper1.txt").read_text(encoding="utf-8"))
        self.assertEqual([q["q"] for q in items], [str(i) for i in range(1, 13)])
        self.assertTrue(all(q["type"] == "mc" and q["marks"] == 1 for q in items))

    def test_structured_paper_parts_and_marks(self):
        items = dsecov.split_questions((SAMPLES / "mock-a-paper2.txt").read_text(encoding="utf-8"))
        got = {q["q"]: q["marks"] for q in items}
        self.assertEqual(got, {"1(a)": 4, "1(b)": 3, "2(a)": 2, "2(b)": 2, "3(a)": 2, "3(b)": 1,
                               "4(a)": 3, "4(b)": 2, "5(a)": 4, "5(b)": 2, "5(c)": 3})
        self.assertIn("minimum wage", items[0]["stem"])

    def test_chinese_paper(self):
        text = (SAMPLES / "mock-b-paper2-zh.txt").read_text(encoding="utf-8")
        self.assertEqual(dsecov.detect_lang(text), "zh")
        items = dsecov.split_questions(text)
        self.assertEqual(len(items), 8)
        self.assertEqual(sum(q["marks"] for q in items), 24)

    def test_numbers_must_run_in_order(self):
        text = "1. First question (2 marks)\nYear  2024\n3. not a question\n2. Second (3 marks)\n"
        self.assertEqual([(q["q"], q["marks"]) for q in dsecov.split_questions(text)], [("1", 2), ("2", 3)])

    def test_json_worksheet_export(self):
        data = {"questions": [{"q": 1, "text": "Define opportunity cost.", "marks": 2},
                              {"q": 2, "text": "A tax on sugar.", "parts": [{"text": "Explain.", "marks": 3},
                                                                          {"text": "Draw.", "marks": 4}]}]}
        with tempfile.TemporaryDirectory() as d:
            p = Path(d, "ws.json")
            p.write_text(json.dumps(data), encoding="utf-8")
            items = dsecov.extract([str(p)])["papers"][0]["questions"]
        self.assertEqual([(q["q"], q["marks"]) for q in items], [("1", 2), ("2(a)", 3), ("2(b)", 4)])

    @unittest.skipUnless(have("docx"), "python-docx not installed")
    def test_docx(self):
        import docx
        doc = docx.Document()
        for line in (SAMPLES / "mock-a-paper2.txt").read_text(encoding="utf-8").splitlines():
            doc.add_paragraph(line)
        with tempfile.TemporaryDirectory() as d:
            p = Path(d, "paper2.docx")
            doc.save(str(p))
            items = dsecov.extract([str(p)])["papers"][0]["questions"]
            # the plain-zip reader (no python-docx) gives the same questions
            self.assertEqual(len(dsecov.split_questions(dsecov._docx_xml_text(p))), 11)
        self.assertEqual(len(items), 11)

    @unittest.skipUnless(have("pymupdf") or have("fitz"), "PyMuPDF not installed")
    def test_pdf(self):
        try:
            import pymupdf as fitz
        except ImportError:
            import fitz
        doc = fitz.open()
        page = doc.new_page()
        y = 50
        for line in (SAMPLES / "mock-a-paper2.txt").read_text(encoding="utf-8").splitlines():
            page.insert_text((40, y), line, fontsize=9)
            y += 13
        with tempfile.TemporaryDirectory() as d:
            p = Path(d, "paper2.pdf")
            doc.save(str(p))
            items = dsecov.extract([str(p)])["papers"][0]["questions"]
        self.assertEqual([q["q"] for q in items][:3], ["1(a)", "1(b)", "2(a)"])
        self.assertEqual(len(items), 11)


class Suggest(unittest.TestCase):
    def test_hints_mostly_right_on_samples(self):
        """Keyword hints are only a start, but should hit the main topic often."""
        hits = total = 0
        for name in ("mock-a", "mock-b"):
            gold = sample_mapping(name)
            draft = dsecov.suggest(gold, SYL)
            for gp, dp in zip(gold["papers"], draft["papers"]):
                for gq, dq in zip(gp["questions"], dp["questions"]):
                    total += 1
                    gold_kps = {dsecov.lookup(SYL, p["code"])[1]["code"] for p in gq["picks"]}
                    hits += bool(gold_kps & {p["code"] for p in dq["picks"]})
        self.assertGreaterEqual(hits / total, 0.7, f"{hits}/{total}")


class Check(unittest.TestCase):
    def m(self, topics, marks=2):
        return {"papers": [{"name": "P", "questions": [{"q": "1", "marks": marks, "topics": topics}]}]}

    def test_invented_topic_rejected(self):
        _, errors, _ = dsecov.check(self.m(["Behavioural economics"]), SYL)
        self.assertTrue(errors and "not a syllabus code" in errors[0])

    def test_unknown_id_rejected_with_hint(self):
        _, errors, _ = dsecov.check(self.m(["C.pedd#arc"]), SYL)
        self.assertTrue(errors and "did you mean C.ped#arc" in errors[0], errors)
        _, errors, _ = dsecov.check(self.m(["A.1"]), SYL)          # 0.1.0 ids are gone
        self.assertTrue(errors)

    def test_ids_normalised_and_exact_names_accepted(self):
        clean, errors, _ = dsecov.check(self.m(["c.PED # arc", "Price elasticity of demand", "弧彈性",
                                                "Law of Demand"]), SYL)
        self.assertEqual(errors, [])
        picks = clean["papers"][0]["questions"][0]["picks"]
        self.assertEqual([p["code"] for p in picks], ["C.ped#arc", "C.ped", "C.ped#arc", "C.law-of-demand"])
        self.assertEqual([p["weight"] for p in picks], ["main", "also", "also", "also"])
        bad = {"papers": [{"name": "P", "questions": [{"q": "1", "marks": 2, "picks": [
            {"code": "C.ped#arc", "weight": "primary", "band": "analyse", "conf": "sure"}]}]}]}
        self.assertEqual(len(dsecov.check(bad, SYL)[1]), 3)

    def test_no_topics_and_bad_marks(self):
        _, errors, _ = dsecov.check(self.m([], marks="four"), SYL)
        self.assertEqual(len(errors), 2)

    def test_report_refuses_bad_mapping(self):
        with self.assertRaises(dsecov.MappingError):
            dsecov.coverage(self.m(["Made-up topic"]), SYL)


class Scope(unittest.TestCase):
    def test_parts(self):
        n_comp = sum(len(t["keyPoints"]) for t in SYL["topics"] if t["part"] == "compulsory")
        self.assertEqual(n_comp, 49)
        self.assertEqual(len(dsecov.parse_scope("compulsory", SYL)[1]), n_comp)
        self.assertEqual(len(dsecov.parse_scope("all", SYL)[1]), n_comp + 4)
        self.assertEqual(dsecov.parse_scope("auto", SYL), ("auto", None))      # the editor's rule
        self.assertEqual(dsecov.parse_scope("el2", SYL), ("EL2", None))

    def test_strands_subtopics_and_minus(self):
        self.assertEqual(dsecov.parse_scope("C.ped, A.scarcity#choice-cost", SYL)[1], {"C.ped", "A.scarcity"})
        self.assertEqual(len(dsecov.parse_scope("A,B", SYL)[1]), 13)
        self.assertEqual(dsecov.parse_scope("A-C", SYL)[1], dsecov.parse_scope("A,B,C", SYL)[1])
        self.assertNotIn("J.trade", dsecov.parse_scope("compulsory,-J", SYL)[1])

    def test_bad_scope(self):
        with self.assertRaises(dsecov.MappingError):
            dsecov.parse_scope("Z", SYL)


class TopicScope(unittest.TestCase):
    """A paper's topic scope as the Econ Worksheet editor stores it (`topicScope`: `C` = the
    whole topic, `C.ped` = one key point); the counts and gaps stay within it."""

    @staticmethod
    def paper(**extra):
        return dict({"name": "P", "questions": [
            {"q": "1", "marks": 2, "topics": ["A.scarcity#choice-cost"]},
            {"q": "2", "marks": 4, "topics": ["C.ped#arc"]},
            {"q": "3", "marks": 3, "topics": ["E.efficiency#externalities"]}]}, **extra)

    def test_counts_within_the_stored_scope(self):
        r = dsecov.coverage({"topicScope": ["C"], "papers": [self.paper()]}, SYL)
        rep = r["report"]
        c = [kp["code"] for kp in SYL["_topics"]["C"]["keyPoints"]]
        self.assertEqual((r["topics"], r["scopeSpec"], rep["scope"]), (["C"], "C", c))
        self.assertEqual(rep["breadth"]["keyPoints"], {"hit": 1, "of": 11})
        self.assertEqual(rep["outside"], [{"at": "1"}, {"at": "3"}])
        self.assertEqual([(t["code"], t["counted"]) for t in rep["topics"]], [("A", False), ("C", True), ("E", False)])

    def test_scope_as_a_list_and_on_the_paper(self):
        want = dsecov.coverage({"topicScope": ["C"], "papers": [self.paper()]}, SYL)["report"]
        for m in ({"scope": ["C"], "papers": [self.paper()]}, {"papers": [self.paper(topicScope=["C"])]},
                  {"papers": [self.paper(scope=["C"])]}):
            with self.subTest(m):
                self.assertEqual(dsecov.coverage(m, SYL)["report"], want)

    def test_command_line_scope_wins(self):
        r = dsecov.coverage({"topicScope": ["C"], "papers": [self.paper()]}, SYL, scope="A")
        self.assertEqual(r["report"]["breadth"]["keyPoints"], {"hit": 1, "of": 6})
        self.assertTrue(any("--scope A" in w for w in r["warnings"]), r["warnings"])
        r = dsecov.coverage({"topicScope": ["C"], "papers": [self.paper()]}, SYL, scope="auto")
        self.assertNotIn("scope", r["report"])

    def test_empty_missing_or_every_topic_is_all_topics(self):
        every = [t["code"] for t in SYL["topics"]]
        for stored in ([], None, ["junk"], every):
            with self.subTest(stored):
                m = {"papers": [self.paper()]} if stored is None else {"topicScope": stored, "papers": [self.paper()]}
                r = dsecov.coverage(m, SYL)
                self.assertNotIn("scope", r["report"])
                self.assertNotIn("topics", r)
                self.assertEqual(r["report"]["breadth"]["keyPoints"]["of"], 49)

    def test_a_set_counts_its_papers_scopes_together(self):
        p2 = {"name": "Paper 2", "questions": [{"q": "1", "marks": 6, "topics": ["E.policy"]}]}
        r = dsecov.coverage({"papers": [self.paper(name="Paper 1", topicScope=["C"]), dict(p2, topicScope=["E.policy"])]}, SYL)
        self.assertEqual(r["topics"], ["C", "E.policy"])
        self.assertEqual(r["report"]["breadth"]["keyPoints"], {"hit": 2, "of": 12})
        self.assertEqual([p["report"]["breadth"]["keyPoints"]["of"] for p in r["papers"]], [12, 12])
        self.assertEqual(r["report"]["outside"], [{"paper": 1, "at": "1"}, {"paper": 1, "at": "3"}])
        # one paper on all topics makes the whole set all topics, as the editor's whole-set report
        r = dsecov.coverage({"papers": [self.paper(name="Paper 1", topicScope=["C"]), p2]}, SYL)
        self.assertNotIn("scope", r["report"])
        self.assertTrue(any("different topic scopes" in w for w in r["warnings"]), r["warnings"])

    def test_files_given_together_keep_their_own_scopes(self):
        with tempfile.TemporaryDirectory() as d:
            Path(d, "p1.json").write_text(json.dumps({"topicScope": ["C"], "papers": [self.paper(name="Paper 1")]}), encoding="utf-8")
            Path(d, "p2.json").write_text(json.dumps(self.paper(name="Paper 2", topicScope=["A"])), encoding="utf-8")
            m = dsecov.load_mappings([f"{d}/p1.json", f"{d}/p2.json"])
            self.assertEqual([p["topicScope"] for p in m["papers"]], [["C"], ["A"]])
            self.assertEqual(dsecov.coverage(m, SYL)["topics"], ["A", "C"])

    def test_report_words_en_and_zh(self):
        m = {"topicScope": ["C"], "papers": [self.paper()]}
        r = dsecov.coverage(m, SYL, report_lang="en")
        notes, glance = dsecov.report_notes(r), " ".join(dsecov.glance(r))
        self.assertEqual(notes[:2], ["Counted within this paper’s topics: C.", "Outside this paper’s topics: Q1, Q3."])
        self.assertIn("in this paper’s topics (C).", glance)
        self.assertNotIn(dsecov.WORDS["en"]["electiveNone"], dsecov.report_md(r, SYL))
        zh = dsecov.coverage(m, SYL, report_lang="zh")
        self.assertEqual(dsecov.report_notes(zh)[:2], ["只計算這份試卷的課題範圍：C。", "在這份試卷的課題範圍以外：第 1 題、第 3 題。"])
        self.assertIn("這份試卷的課題範圍（C）", "".join(dsecov.glance(zh)))
        self.assertIn("Counted within this paper’s topics: C (2/11).",
                      dsecov.summary_md(dsecov.coverage(dict(m, topicScope=["C.ped", "C.pes"]), SYL)))

    def test_a_topic_outside_shows_its_full_count(self):
        """Section lines count only the key points in scope; a topic wholly outside reads like an
        Elective Part not counted (tested of all its key points), never "0 / 0"."""
        r = dsecov.coverage({"topicScope": ["C.ped", "C.pes"], "papers": [self.paper()]}, SYL)
        lines = {s["topic"]["code"]: (s["hit"], s["of"]) for s in dsecov.insights(r["report"])["sections"]}
        self.assertEqual(lines, {"A": (1, 6), "C": (1, 2), "E": (1, 3)})
        md = dsecov.report_md(r, SYL)
        self.assertIn("| A | ", md)
        self.assertIn(" | 1 / 6 | ", md)
        self.assertNotIn("0 / 0", md)

    def test_hours_are_rounded(self):
        r = dsecov.coverage({"topicScope": ["C.ped", "C.pes"], "papers": [self.paper()]}, SYL)
        self.assertAlmostEqual(r["report"]["breadth"]["hours"]["of"], 32 * 5 / 28)    # 5.714…
        self.assertEqual(dsecov._figures(r["report"], "en")[1]["detail"], "3.4 of 5.7 hours")
        for text in (dsecov.report_md(r, SYL), dsecov.summary_md(r)):
            self.assertIsNone(re.search(r"\d\.\d{3,}", text))

    def test_check_warns_about_codes_it_leaves_out(self):
        _, errors, warnings = dsecov.check({"topicScope": ["C", "junk"], "papers": [self.paper(topicScope=5)]}, SYL)
        self.assertEqual(errors, [])
        self.assertTrue(any("junk" in w for w in warnings), warnings)
        self.assertTrue(any("P: topicScope must be a list" in w for w in warnings), warnings)
        r = dsecov.coverage({"topicScope": ["C", "K.later"], "papers": [self.paper()]}, SYL)
        self.assertEqual(r["topics"], ["C", "K.later"])           # a later syllabus's code is kept, counts nothing
        self.assertEqual(r["report"]["breadth"]["keyPoints"]["of"], 11)
        self.assertTrue(any("K.later" in w for w in r["warnings"]), r["warnings"])

    def test_cli_reads_the_stored_scope(self):
        with tempfile.TemporaryDirectory() as d:
            Path(d, "m.json").write_text(json.dumps(self.paper(topicScope=["C"])), encoding="utf-8")
            out, err = io.StringIO(), io.StringIO()
            with redirect_stdout(out), redirect_stderr(err):
                code = dsecov.main(["report", f"{d}/m.json", "--json", f"{d}/r.json", "--lang", "en"])
            self.assertEqual(code, 0, err.getvalue())
            self.assertIn("Counted within this paper’s topics: C.", out.getvalue())
            data = json.loads(Path(d, "r.json").read_text(encoding="utf-8"))
            self.assertEqual((data["topics"], len(data["report"]["scope"])), (["C"], 11))
            with redirect_stdout(io.StringIO()), redirect_stderr(err):
                self.assertEqual(dsecov.main(["report", f"{d}/m.json", "--scope", "A"]), 0)
            self.assertIn("--scope A is used", err.getvalue())


class Coverage(unittest.TestCase):
    def test_counts_and_mark_split(self):
        m = {"papers": [{"name": "P1", "questions": [
            {"q": "1", "marks": 3, "picks": [{"code": "A.scarcity#choice-cost", "weight": "main"},
                                             {"code": "A.specialization", "weight": "also"}]},
            {"q": "2", "marks": 2, "topics": ["A.scarcity#scarcity"]},
            {"q": "3", "marks": 3, "topics": ["EL1.pricing"]}]}]}
        r = dsecov.coverage(m, SYL, scope="A")["report"]
        self.assertEqual(r["breadth"]["keyPoints"], {"hit": 2, "of": 6})
        self.assertEqual(r["breadth"]["points"], {"hit": 2, "of": 10})     # a key-point code counts no point
        self.assertAlmostEqual(r["breadth"]["hours"]["of"], 12)
        a = r["topics"][0]
        self.assertEqual((a["code"], a["marks"], a["counted"]), ("A", 5, True))
        kp = {k["code"]: k for k in a["keyPoints"]}
        self.assertEqual((kp["A.scarcity"]["marks"], kp["A.specialization"]["marks"]), (4, 1))   # main 2 : also 1
        el1 = next(t for t in r["topics"] if t["code"] == "EL1")
        self.assertEqual((el1["counted"], el1["marks"]), (False, 3))
        self.assertEqual([k["code"] for t, miss in dsecov.gaps(r) for k in miss],
                         ["A.social-science", "A.basic-problems", "A.circular-flow", "A.positive-normative"])

    def test_mock_set_combined_and_per_paper(self):
        r = dsecov.coverage(sample_mapping("mock-a"), SYL)
        rep = r["report"]
        self.assertEqual((r["scope"], rep["questions"], rep["analysed"], rep["marks"]["total"]), ("set", 17, 17, 40))
        self.assertEqual(rep["breadth"]["keyPoints"], {"hit": 16, "of": 49})
        p1, p2 = r["papers"]
        self.assertEqual((p1["paper"], p2["paper"]), (1, 2))
        self.assertEqual((p1["report"]["marks"]["total"], p2["report"]["marks"]["total"]), (12, 28))  # added as printed
        self.assertEqual([u["where"] for u in rep["units"]][-1], {"paper": 2, "at": "5(c)"})
        self.assertEqual([t["code"] for t in rep["topics"] if not any(k["hit"] for k in t["keyPoints"])], ["H", "J"])

    def test_language_follows_the_paper(self):
        r_zh = dsecov.coverage(sample_mapping("mock-b"), SYL)
        self.assertEqual(r_zh["language"], "zh")
        md = dsecov.report_md(r_zh, SYL)
        self.assertIn("基本經濟概念", md)
        self.assertIn("第 1(a) 題", md)
        m = sample_mapping("mock-b")
        m.pop("lang")
        for p in m["papers"]:
            p.pop("lang", None)
        self.assertEqual(dsecov.coverage(m, SYL)["language"], "zh")      # from the question text
        self.assertIn("Basic Economic Concepts", dsecov.report_md(dsecov.coverage(m, SYL, lang="en"), SYL))

    def test_names_only_from_syllabus(self):
        m = sample_mapping("mock-a")
        m["papers"][0]["questions"][0]["picks"][0]["name"] = "Invented Topic"
        r = dsecov.coverage(m, SYL)
        self.assertNotIn("Invented Topic", json.dumps(r) + dsecov.report_md(r, SYL))
        valid = {n for t in SYL["topics"] for n in [t["en"]] + [k["en"] for k in t["keyPoints"]]}
        self.assertTrue({t["en"] for t in r["report"]["topics"]} <= valid)

    def test_marks_missing(self):
        m = {"papers": [{"name": "P", "questions": [{"q": "1", "topics": ["C.law-of-demand#whole"]}]}]}
        r = dsecov.coverage(m, SYL)
        self.assertEqual(r["report"]["marks"]["total"], 0)
        self.assertIsNone(r["report"]["topics"][2]["marksShare"])
        self.assertIn("Law of Demand", dsecov.report_md(r, SYL))


class Reports(unittest.TestCase):
    def run_cli(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = dsecov.main(list(args))
        return code, out.getvalue(), err.getvalue()

    def test_cli_report_all_formats(self):
        with tempfile.TemporaryDirectory() as d:
            code, out, _ = self.run_cli("report", str(SAMPLES / "mock-a.mapping.json"),
                                        "--md", f"{d}/r.md", "--html", f"{d}/r.html", "--json", f"{d}/r.json")
            self.assertEqual(code, 0)
            self.assertIn("33%", out)
            md = Path(d, "r.md").read_text(encoding="utf-8")
            for section in ("Key figures", "At a glance", "By paper", "Coverage by section", "Gaps and suggestions",
                            "Topic by topic", "Appendix: question by question"):
                self.assertIn(section, md)
            self.assertIn("<table>", Path(d, "r.html").read_text(encoding="utf-8"))
            self.assertEqual(json.loads(Path(d, "r.json").read_text(encoding="utf-8"))["report"]["breadth"]["keyPoints"]["hit"], 16)

    def test_cli_rejects_invented_topics(self):
        with tempfile.TemporaryDirectory() as d:
            bad = Path(d, "bad.json")
            bad.write_text(json.dumps({"papers": [{"name": "P", "questions": [
                {"q": "1", "marks": 2, "topics": ["Game theory"]}]}]}), encoding="utf-8")
            code, _, err = self.run_cli("report", str(bad), "--md", f"{d}/r.md")
            self.assertEqual(code, 2)
            self.assertIn("not a syllabus code", err)
            self.assertFalse(Path(d, "r.md").exists())
            self.assertEqual(self.run_cli("check", str(bad))[0], 2)

    def test_cli_multiple_files_are_one_set(self):
        code, out, _ = self.run_cli("report", str(SAMPLES / "mock-a.mapping.json"),
                                    str(SAMPLES / "mock-b.mapping.json"), "--scope", "all", "--lang", "en")
        self.assertEqual(code, 0)
        self.assertIn("Paper 1, Paper 2, Paper 3", out)

    def test_cli_report_language_and_file_name(self):
        with tempfile.TemporaryDirectory() as d:
            code, out, _ = self.run_cli("report", str(SAMPLES / "mock-b.mapping.json"), "--report-lang", "en",
                                        "--set", "Mock B", "--html", f"{d}/r.html", "--md", f"{d}/r.md")
            self.assertEqual(code, 0)
            self.assertIn("Key points tested", out)
            md = Path(d, "r.md").read_text(encoding="utf-8")
            self.assertIn("Coverage by section", md)
            self.assertIn("市場與價格", md)              # names stay in the paper's language
            self.assertNotIn("各課題的覆蓋", md)
            self.assertIn("<html lang='en'>", Path(d, "r.html").read_text(encoding="utf-8"))
            if have("matplotlib"):
                code, out, _ = self.run_cli("report", str(SAMPLES / "mock-b.mapping.json"), "--set", "Mock B",
                                            "--pdf", f"{d}/out/")
                self.assertTrue(Path(d, "out", "Mock B 課程覆蓋報告.pdf").exists()
                                or Path(d, "out", "Mock B 課程覆蓋報告.html").exists(), out)

    def test_cli_syllabus(self):
        code, out, _ = self.run_cli("syllabus", "--lang", "zh")
        self.assertEqual(code, 0)
        self.assertIn("J.exchange-rate#linked-rate", out)
        self.assertIn("聯繫匯率", out)
        code, out, _ = self.run_cli("syllabus", "--excluded")
        self.assertIn("C.ped:", out)

    @unittest.skipUnless(have("matplotlib"), "matplotlib not installed")
    def test_pdf_english_and_chinese(self):
        with tempfile.TemporaryDirectory() as d:
            for name, must in (("mock-a", ["Syllabus coverage report", "Market and Price", "33%"]),
                               ("mock-b", ["課程覆蓋報告", "市場與價格", "匯率"])):
                pdf = Path(d, f"{name}.pdf")
                with redirect_stdout(io.StringIO()):
                    ok = dsecov.report_pdf(dsecov.coverage(sample_mapping(name), SYL), str(pdf), SYL)
                if not ok:      # no Chinese font on this machine: HTML is the fallback
                    self.assertEqual(name, "mock-b")
                    continue
                self.assertTrue(pdf.read_bytes().startswith(b"%PDF"))
                if have("pymupdf") or have("fitz"):
                    try:
                        import pymupdf as fitz
                    except ImportError:
                        import fitz
                    text = "".join(p.get_text() for p in fitz.open(str(pdf)))
                    for word in must:
                        self.assertIn(word, text, name)


class Package(unittest.TestCase):
    def test_build_is_up_to_date(self):
        r = subprocess.run([sys.executable, str(ROOT / "tools" / "build.py"), "--check"], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_zip_layouts(self):
        with zipfile.ZipFile(ROOT / "download" / "dse-econ-coverage.zip") as z:
            self.assertEqual(sorted(z.namelist()), [f"dse-econ-coverage/{n}" for n in (
                "LICENSE", "NOTICE.md", "SKILL.md", "dsecov.py", "instructions.txt", "keywords.json", "syllabus.json")])
        with zipfile.ZipFile(ROOT / "download" / "dse-econ-coverage-chatgpt.zip") as z:
            names = z.namelist()
            self.assertIn(".codex-plugin/plugin.json", names)
            self.assertIn("skills/dse-econ-coverage/SKILL.md", names)

    def test_unzipped_skill_runs_on_its_own(self):
        """What an AI sandbox does: unzip, run the script from the folder."""
        with tempfile.TemporaryDirectory() as d:
            zipfile.ZipFile(ROOT / "download" / "dse-econ-coverage.zip").extractall(d)
            folder = Path(d, "dse-econ-coverage")
            q = Path(d, "q.json")
            r = subprocess.run([sys.executable, str(folder / "dsecov.py"), "extract",
                                str(SAMPLES / "mock-b-paper2-zh.txt"), "-o", str(q)], capture_output=True, text=True, cwd=d)
            self.assertEqual(r.returncode, 0, r.stderr)
            data = json.loads(q.read_text(encoding="utf-8"))
            for qq, gold in zip(data["papers"][0]["questions"], sample_mapping("mock-b")["papers"][0]["questions"]):
                qq["picks"] = gold["picks"]
            q.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
            r = subprocess.run([sys.executable, str(folder / "dsecov.py"), "report", str(q), "--md", "r.md"],
                               capture_output=True, text=True, cwd=d)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn("已考核的學習要點", r.stdout)

    def test_skill_md_frontmatter_and_ids(self):
        text = (ROOT / "SKILL.md").read_text(encoding="utf-8")
        m = re.match(r"---\nname: dse-econ-coverage\ndescription: (.+?)\n---\n", text, re.S)
        self.assertTrue(m)
        self.assertLess(len(m.group(1)), 1024)
        for code in re.findall(r"`((?:EL\d|[A-J])\.[a-z][a-z0-9-]*(?:#[a-z0-9-]+)?)", text):
            self.assertIn(code, SYL["_index"], f"SKILL.md mentions unknown code {code}")
        self.assertNotRegex(text, r"\b(?:EL\d|[A-J])\.\d+\b")        # no 0.1.0 ids left

    def test_instructions_short_and_neutral(self):
        text = (ROOT / "teacher" / "instructions.txt").read_text(encoding="utf-8")
        self.assertLess(len(text), 1600)

    def test_no_real_papers_in_samples(self):
        for p in SAMPLES.glob("*.txt"):
            self.assertIn("not a real", p.read_text(encoding="utf-8").splitlines()[0].replace("並非真實", "not a real"))


if __name__ == "__main__":
    unittest.main()
