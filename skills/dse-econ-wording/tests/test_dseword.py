"""dseword.py: reading papers, the review (guards, notes), apply, terms, the build and the public-tree audit."""
from __future__ import annotations

import io
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import dseword  # noqa: E402

Q = lambda **kw: dseword.norm_question({"q": "1", **kw}, 1)


def item(fields, answer="A", q="q1"):
    return {"q": q, "answer": answer, "fields": [{"en": "", "zh": "", "why": {"en": "x", "zh": "x"}, **f} for f in fields]}


PRICE = Q(stem=["Suppose the price of Good X rises by $5. Which one of the following will happen."],
          options=["Its quantity demanded falls.", "Its demand falls.", "Its supply rises.", "Its supply falls."], answer="A")
COMBO = Q(stem=["Which of the following statements are correct?"], statements=["A rises.", "B rises.", "C rises."],
          options=["(1) & (2)", "(1) and (3) only", "(2) and (3) only", "(1), (2) and (3) only"], answer="D")


class Review(unittest.TestCase):
    def changes(self, q, fields, answer=None):
        return dseword.changes_of(q, item(fields, answer or q["answer"]))

    def test_an_offered_change_with_its_diff(self):
        (c,), ignored = self.changes(PRICE, [{"id": "q1.stem1", "en": "Suppose the price of Good X rises by $5. Which of the following will happen?"}])
        self.assertNotIn("blocked", c)
        self.assertEqual(ignored, [])
        self.assertEqual(dseword.diff_line(c["before"]["en"], c["after"]["en"]), "~~one~~; ~~happen.~~ → happen?")

    def test_a_changed_number_is_not_offered(self):
        (c,), _ = self.changes(PRICE, [{"id": "q1.stem1", "en": "Suppose the price of Good X rises by $6. Which of the following will happen?"}])
        self.assertEqual(c["blocked"], {"reason": "numbers", "detail": "−5 +6"})

    def test_thousands_separator_may_change(self):
        q = Q(stem=["A firm sells 1,200 units. What is its revenue?"], options=["$1", "$2", "$3", "$4"], answer="A")
        (c,), _ = self.changes(q, [{"id": "q1.stem1", "en": "A firm sells 1 200 units. What is its revenue?"}])
        self.assertNotIn("blocked", c)

    def test_moved_options_are_not_offered(self):
        cs, _ = self.changes(PRICE, [{"id": "q1.A", "en": "Its demand falls."}, {"id": "q1.B", "en": "Its quantity demanded falls."}])
        self.assertEqual([c["blocked"]["reason"] for c in cs], ["order", "order"])

    def test_a_different_answer_blocks_every_change(self):
        cs, _ = self.changes(PRICE, [{"id": "q1.stem1", "en": "Which of the following will happen?  "}, {"id": "q1.D", "en": "Its supply will fall."}], answer="B")
        self.assertEqual({c["blocked"]["reason"] for c in cs}, {"key"})
        self.assertEqual(cs[0]["blocked"]["detail"], "A → B")

    def test_combination_options_put_in_the_usual_form_are_offered(self):
        cs, _ = self.changes(COMBO, [{"id": "q1.A", "en": "(1) and (2) only"}, {"id": "q1.D", "en": "(1), (2) and (3)"}])
        self.assertEqual([c.get("blocked") for c in cs], [None, None])
        # the editor no longer blocks this either: it compares the statement numbers of combination options
        before = [f["text"] for f in COMBO["fields"] if f["kind"] == "option"]
        after = [dict(t) for t in before]
        after[0]["en"], after[3]["en"] = "(1) and (2) only", "(1), (2) and (3)"
        self.assertFalse(dseword.order_moved(before, after, ["en"]))

    def test_combination_options_naming_other_statements_are_not_offered(self):
        (c,), _ = self.changes(COMBO, [{"id": "q1.A", "en": "(2) and (1) only"}])  # same digits, another set order
        self.assertEqual(c["blocked"]["reason"], "order")
        (c,), _ = self.changes(COMBO, [{"id": "q1.A", "en": "(1) and (3) only"}])  # another statement: the numbers guard
        self.assertEqual(c["blocked"]["reason"], "numbers")

    def test_labels_are_dropped_unless_the_teacher_wrote_them(self):
        (c,), _ = self.changes(PRICE, [{"id": "q1.B", "en": "B. Its demand will fall."}])
        self.assertEqual(c["after"]["en"], "Its demand will fall.")
        self.assertEqual(c["notes"][0]["id"], "own.label")

    def test_a_missing_language_is_never_filled_and_unknown_ids_are_ignored(self):
        cs, ignored = self.changes(PRICE, [{"id": "q1.B", "zh": "其需求下降。"}, {"id": "q1.E", "en": "Nothing."}])
        self.assertEqual(cs, [])
        self.assertEqual(sorted(i["id"] for i in ignored), ["own.sideAdded", "own.unknownField"])

    def test_the_same_text_is_no_change(self):
        cs, _ = self.changes(PRICE, [{"id": "q1.B", "en": " Its demand falls. "}])
        self.assertEqual(cs, [])

    def test_a_dropped_term_is_noted_but_a_term_inside_a_longer_one_is_kept(self):
        (c,), _ = self.changes(PRICE, [{"id": "q1.A", "en": "It falls."}])
        self.assertIn({"id": "own.termLost", "params": {"side": "en", "term": "quantity demanded"}}, c["notes"])
        q = Q(stem=["下列哪項正確？"], options=["消費者剩餘增加。", "價格上升。", "產量下降。", "價格下降。"], answer="A")
        (c,), _ = self.changes(q, [{"id": "q1.A", "zh": "消費者盈餘增加。"}])
        self.assertEqual(c["notes"], [])

    def test_a_non_hk_term_brought_in_is_noted(self):
        q = Q(stem=["下列哪項正確？"], options=["供應增加。", "價格上升。", "產量下降。", "價格下降。"], answer="A")
        (c,), _ = self.changes(q, [{"id": "q1.A", "zh": "供給增加。"}])
        self.assertIn("own.termHK", [n["id"] for n in c["notes"]])

    def test_a_dollar_lost_by_a_change_is_noted(self):
        q = Q(stem=["每支筆的價格由 $5 上升至 $8。下列哪項正確？"], options=["需求量下降。", "需求下降。", "供應增加。", "供應減少。"], answer="A")
        (c,), _ = self.changes(q, [{"id": "q1.stem1", "zh": "每支筆的價格由 5 元上升至 $8。下列哪項正確？"}])
        self.assertIn({"id": "own.dollarLost", "params": {"form": "5 元", "fix": "$5"}}, c["notes"])
        self.assertIn("“$5”, not “5 元”", dseword.finding_text(c["notes"][0], "en"))
        self.assertIn("寫「$5」，而非「5 元」", dseword.finding_text(c["notes"][0], "zh"))
        # Kept "$", or millions / billions in 百萬元／億元: no note.
        (c,), _ = self.changes(q, [{"id": "q1.stem1", "zh": "每支筆的價格由 $5 升至 $8。下列哪項正確？"}])
        self.assertEqual(c["notes"], [])

    def test_a_blank_written_as_spaces_stays_a_blank(self):
        q = Q(stem=["The demand for the product is ________. Which of the following is correct?"], options=["a", "b", "c", "d"], answer="A")
        (c,), _ = self.changes(q, [{"id": "q1.stem1", "en": "The demand for this product is            . Which of the following is correct?"}])
        self.assertEqual(c["after"]["en"], "The demand for this product is ________. Which of the following is correct?")
        self.assertNotIn("own.blanks", [n["id"] for n in c["notes"]])

    def test_lost_blanks_and_bold_are_noted(self):
        q = Q(stem=["Which of the following is **NOT** correct? The price will ________."], options=["a", "b", "c", "d"], answer="A")
        (c,), _ = self.changes(q, [{"id": "q1.stem1", "en": "Which of the following is not correct? The price will change."}])
        self.assertEqual(sorted(n["id"] for n in c["notes"]), ["own.blanks", "own.bold"])

    def test_chinese_is_tidied(self):
        q = Q(stem=["下列哪項正確？"], options=["價格上升。", "b", "c", "d"], answer="A")
        (c,), _ = self.changes(q, [{"id": "q1.stem1", "zh": "假设价格上升,下列哪项正确?"}])
        self.assertEqual(c["after"]["zh"], "假設價格上升，下列哪項正確？")


class ReadAndApply(unittest.TestCase):
    def test_reads_the_samples(self):
        for stem in ("mock-en", "mock-zh"):
            got = dseword.read_paper(ROOT / f"samples/{stem}.txt")
            want = json.loads((ROOT / f"samples/{stem}.questions.json").read_text(encoding="utf-8"))["questions"]
            self.assertEqual(got, want, stem)

    def test_reads_wrapped_lines_inline_options_and_tables(self):
        text = ("1. The table below shows the output\nof a firm.\n| Labour | Output |\n|---|---|\n| 1 | 10 |\n"
                "Based on the above information, what is the output?\nA. 5    B. 10\nC. 15    D. 20\nAnswer: B\n")
        (q,) = dseword.parse_text(text)
        self.assertEqual(q["stem"][0], "The table below shows the output of a firm.")
        self.assertEqual(q["stem"][1], {"table": [["Labour", "Output"], ["1", "10"]]})
        self.assertEqual(q["options"], ["5", "10", "15", "20"])
        self.assertEqual(q["answer"], "B")

    def test_reads_a_docx_with_bold_and_automatic_numbering(self):
        W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
        p = lambda text, num=None, bold=False: (
            "<w:p>" + (f'<w:pPr><w:numPr><w:ilvl w:val="0"/><w:numId w:val="{num}"/></w:numPr></w:pPr>' if num else "")
            + "<w:r>" + ("<w:rPr><w:b/></w:rPr>" if bold else "") + f'<w:t xml:space="preserve">{text}</w:t></w:r></w:p>')
        doc = (f"<w:document {W}><w:body>" + p("Which of the following is ", "1")[:-6]
               + '<w:r><w:rPr><w:b/></w:rPr><w:t>NOT</w:t></w:r><w:r><w:t xml:space="preserve"> correct?</w:t></w:r></w:p>'
               + "".join(p(t, "2") for t in ("a rise", "a fall", "no change", "a doubling")) + "</w:body></w:document>")
        numbering = (f"<w:numbering {W}>"
                     '<w:abstractNum w:abstractNumId="0"><w:lvl w:ilvl="0"><w:start w:val="1"/><w:numFmt w:val="decimal"/><w:lvlText w:val="%1."/></w:lvl></w:abstractNum>'
                     '<w:abstractNum w:abstractNumId="1"><w:lvl w:ilvl="0"><w:start w:val="1"/><w:numFmt w:val="upperLetter"/><w:lvlText w:val="%1."/></w:lvl></w:abstractNum>'
                     '<w:num w:numId="1"><w:abstractNumId w:val="0"/></w:num><w:num w:numId="2"><w:abstractNumId w:val="1"/></w:num></w:numbering>')
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "t.docx"
            with zipfile.ZipFile(path, "w") as z:
                z.writestr("word/document.xml", doc)
                z.writestr("word/numbering.xml", numbering)
            (q,) = dseword.read_paper(path)
        self.assertEqual(q["stem"], ["Which of the following is **NOT** correct?"])
        self.assertEqual(q["options"], ["a rise", "a fall", "no change", "a doubling"])

    def test_apply_only_offered_and_picked_changes(self):
        qs = dseword.load_questions(ROOT / "samples/mock-en.questions.json")
        results = dseword.review(qs, dseword.load_changes(ROOT / "samples/mock-en.changes.json"))
        offered = [c["id"] for r in results for c in r["changes"] if "blocked" not in c]
        blocked = [c["id"] for r in results for c in r["changes"] if "blocked" in c]
        self.assertTrue(offered and blocked)
        out, applied, skipped = dseword.apply_changes(qs, results)
        self.assertEqual((applied, skipped), (len(offered), len(blocked)))
        self.assertEqual(out[0]["stem"], ["Which of the following is **NOT** a function of money?"])
        self.assertEqual(out[3]["stem"], qs[3]["blocks"][0]["text"]["en"].split("\n") and [qs[3]["blocks"][0]["text"]["en"]])
        out, applied, _ = dseword.apply_changes(qs, results, only=["q1.B"])
        self.assertEqual(applied, 1)
        self.assertEqual(out[0]["options"][1], "a store of value")
        self.assertEqual(out[0]["stem"], [qs[0]["blocks"][0]["text"]["en"]])
        _, applied, _ = dseword.apply_changes(qs, results, only=blocked)
        self.assertEqual(applied, 0)

    def test_answers_and_numbers_survive_apply(self):
        for stem in ("mock-en", "mock-zh"):
            qs = dseword.load_questions(ROOT / f"samples/{stem}.questions.json")
            out, _, _ = dseword.apply_changes(qs, dseword.review(qs, dseword.load_changes(ROOT / f"samples/{stem}.changes.json")))
            for old, new in zip(qs, (dseword.norm_question(x, i + 1) for i, x in enumerate(out))):
                self.assertEqual(old["answer"], new["answer"])
                self.assertEqual(len(old["fields"]), len(new["fields"]))
                for a, b in zip(old["fields"], new["fields"]):
                    for side in dseword.SIDES:
                        self.assertIsNone(dseword.numbers_moved(a["text"][side], b["text"][side]), (stem, a["key"]))

    def test_a_garbled_two_column_question_is_flagged_not_a_crash(self):
        # two columns read across: the next question's number is lost and its options join this one
        text = "1. Which of the following is a free good?\n" + \
            "A. sea water at a beach    B. tap water at home\nC. a library book    D. a school lunch\n" * 3
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            (d / "p.txt").write_text(text, encoding="utf-8")
            (d / "c.json").write_text('{"items": []}', encoding="utf-8")

            def run(*args):
                r = subprocess.run([sys.executable, str(ROOT / "dseword.py"), *args], cwd=tmp, capture_output=True,
                                   encoding="utf-8", env={**os.environ, "PYTHONIOENCODING": "utf-8"})
                self.assertEqual(r.returncode, 0, r.stderr)
                return r

            read = run("read", "p.txt", "-o", "q.json")
            run("apply", "q.json", "c.json", "-o", "i.json", "--md", "i.md")
            self.assertIn("12 options", read.stderr)
            self.assertIn("12 options", run("check", "q.json").stdout)
            self.assertIn("12 個選項", run("check", "q.json", "--lang", "zh").stdout)
            paper = (d / "i.md").read_text(encoding="utf-8")
            self.assertIn("I. sea water at a beach", paper)  # every option kept, lettered on past H
            self.assertIn("L. a school lunch", paper)
        q = Q(stem=["Which one?"], options=[str(i) for i in range(30)])
        self.assertEqual(len({f["key"] for f in q["fields"]}), 31)

    def test_more_than_four_options_is_a_warning_that_keeps_them_all(self):
        flagged = lambda q: [f["params"]["n"] for f in dseword.findings(q) if f["id"] == "own.tooManyOptions"]
        options = ["an apple", "a pear", "a plum", "a fig", "a lime", "a melon", "a peach", "a mango", "a kiwi"]
        for n in range(2, 10):
            q = Q(stem=["Which one is a free good?"], options=options[:n])
            self.assertEqual(flagged(q), [n] if n > 4 else [], n)
            paper = dseword.paper_md([q])
            for letter, text in zip("ABCDEFGHI", options[:n]):
                self.assertIn(f"   {letter}. {text}\n", paper)
        for path in sorted((ROOT / "samples").glob("*.questions.json")):
            for q in dseword.load_questions(path):
                if not dseword.is_lq(q):
                    self.assertEqual(flagged(q), [], (path.name, q["q"]))

    def test_cli(self):
        run = lambda *a: subprocess.run([sys.executable, str(ROOT / "dseword.py"), *a], capture_output=True, text=True, encoding="utf-8")
        r = run("check", str(ROOT / "samples/mock-zh.questions.json"), "--lang", "en")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("Question 1", r.stdout)
        with tempfile.TemporaryDirectory() as d:
            r = run("apply", str(ROOT / "samples/mock-en.questions.json"), str(ROOT / "samples/mock-en.changes.json"),
                    "--skip", "q2.stem1", "-o", f"{d}/out.json", "--md", f"{d}/out.md", "--html", f"{d}/r.html")
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn("8 change(s) applied · 4 not applied", r.stderr)
            self.assertIn("1. Which of the following is **NOT** a function of money?", Path(f"{d}/out.md").read_text(encoding="utf-8"))
            self.assertIn("<del>", Path(f"{d}/r.html").read_text(encoding="utf-8"))


class Terms(unittest.TestCase):
    def test_english_and_chinese_terms(self):
        self.assertEqual([t["en"] for t in dseword.terms_en("The quantity demanded falls and consumer surplus falls.")],
                         ["quantity demanded", "consumer surplus"])
        self.assertEqual([t["zh"] for t in dseword.terms_zh("需求量減少，消費者盈餘下降。")], ["需求量", "消費者盈餘"])

    def test_a_whole_number_with_yuan_keeps_its_dollar(self):
        lost = dseword.dollars_lost
        self.assertEqual(lost("該單位價值 3 000 000元。"), [{"form": "3 000 000元", "fix": "$3 000 000"}])
        self.assertEqual(lost("每支筆 5 元，每本書 12.5元"), [{"form": "5 元", "fix": "$5"}, {"form": "12.5元", "fix": "$12.5"}])
        self.assertEqual(lost("每支筆 ＄5 元"), [])
        # The papers' own forms: "$" kept, millions and billions, other currencies.
        for text in ["每支筆 $5", "$3 000 000", "1 500 百萬元", "30 億元", "500港元", "20美元", "人民幣 500 元", "2020 年", "10%"]:
            self.assertEqual(lost(text), [], text)

    def test_check_lists_a_lost_dollar_in_both_languages(self):
        q = Q(stem=["該單位價值 3 000 000元。下列哪項正確？"], options=["甲", "乙", "丙", "丁"], answer="A")
        self.assertIn("“$3 000 000”, not “3 000 000元”", dseword.check_report([q], "en"))
        self.assertIn("寫「$3 000 000」，而非「3 000 000元」", dseword.check_report([q], "zh"))
        en = Q(stem=["The flat is worth 3 000 000 dollars. Which of the following is correct?"], options=["a", "b", "c", "d"], answer="A")
        self.assertEqual(dseword.dollars_lost_of(en, None), [])

    def test_hk_forms_skip_longer_terms_and_reversals(self):
        self.assertEqual([h["fix"] for h in dseword.hk_forms("消費者剩餘下降，市場失靈")], ["消費者盈餘", "市場失效"])
        self.assertEqual(dseword.hk_forms("公共財產"), [])
        self.assertEqual(dseword.hk_forms("需求缺乏彈性"), [])


class Build(unittest.TestCase):
    def test_build_is_up_to_date(self):
        r = subprocess.run([sys.executable, str(ROOT / "tools/build.py"), "--check"], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_zips_hold_the_skill(self):
        names = {"SKILL.md", "dseword.py", "house-style.json", "edb-terms.json", "instructions.txt", "LICENSE", "NOTICE.md"}
        with zipfile.ZipFile(ROOT / "download/dse-econ-wording.zip") as z:
            self.assertEqual({n.split("/", 1)[1] for n in z.namelist()}, names)
            self.assertTrue(all(n.startswith("dse-econ-wording/") for n in z.namelist()))
        with zipfile.ZipFile(ROOT / "download/dse-econ-wording-chatgpt.zip") as z:
            self.assertIn(".codex-plugin/plugin.json", z.namelist())
            self.assertIn("skills/dse-econ-wording/SKILL.md", z.namelist())

    def test_the_zipped_script_runs_on_its_own(self):
        with tempfile.TemporaryDirectory() as d:
            with zipfile.ZipFile(ROOT / "download/dse-econ-wording.zip") as z:
                z.extractall(d)
            r = subprocess.run([sys.executable, "-I", f"{d}/dse-econ-wording/dseword.py", "check",
                                str(ROOT / "samples/mock-en.questions.json")], capture_output=True, text=True, cwd=d)
            self.assertEqual(r.returncode, 0, r.stderr)

    def test_instructions_fit_a_project(self):
        self.assertLess(len((ROOT / "teacher/instructions.txt").read_text(encoding="utf-8")), 1600)

    def test_skill_frontmatter(self):
        head = (ROOT / "SKILL.md").read_text(encoding="utf-8").split("---")[1]
        self.assertIn("name: dse-econ-wording", head)
        self.assertLess(len(re.search(r"description: (.*)", head).group(1)), 1024)


class PublicTree(unittest.TestCase):
    """Nothing private in the tree: it is meant to be public from its first commit."""

    def files(self):
        r = subprocess.run(["git", "-C", str(ROOT), "ls-files", "--cached", "--others", "--exclude-standard"],
                           capture_output=True, text=True)
        names = r.stdout.split() if r.returncode == 0 and r.stdout.strip() else [
            str(p.relative_to(ROOT)) for p in ROOT.rglob("*") if p.is_file() and ".git" not in p.parts]
        return [n for n in names if not n.endswith((".zip", ".pyc"))]

    def test_no_private_paths_ids_or_secrets(self):
        bad = re.compile("/home/" + "workspace|/ro" + "ot/|Out" + r"box/|\bHe" + r"lm\b|\bk-\d{4}\b|\bu-[a-z0-9]{4}\b|"
                         r"api[_-]?key\s*[:=]|sk-[A-Za-z0-9]{20}|BEGIN (?:RSA )?PRIVATE KEY")
        for name in self.files():
            text = (ROOT / name).read_text(encoding="utf-8", errors="replace")
            self.assertIsNone(bad.search(text), f"{name}: {bad.search(text) and bad.search(text).group(0)}")

    def test_no_editor_source_or_prompt_copied(self):
        golden = json.loads((ROOT / "tests/fixtures/editor-golden.json").read_text(encoding="utf-8"))
        self.assertNotIn("system", golden)
        for name in self.files():
            self.assertFalse(name.endswith((".tsx",)) or (name.endswith(".ts") and "editor-golden" not in name), name)
        text = "\n".join((ROOT / n).read_text(encoding="utf-8", errors="replace") for n in self.files())
        self.assertNotIn("HKDSE ECONOMICS PAPER 1 MC HOUSE " + "STYLE (v", text)   # the editor's block opens so
        self.assertNotIn("Task: question-" + "polish.", text)                       # the editor's wording rules open so


if __name__ == "__main__":
    unittest.main()
