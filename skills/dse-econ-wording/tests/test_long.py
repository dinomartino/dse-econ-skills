"""Long questions (HKDSE Paper 2): the model, reading, the guards (marks, part labels, numbers, EDB terms),
the house-style findings, apply and the paper view. Every question here is written for this repo."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import dseword  # noqa: E402

LQ = dseword.norm_question({"q": "7", "stem": ["Suppose Country A sets a minimum wage of $50 an hour."], "parts": [
    {"label": "a", "text": "With the aid of a diagram, explain how the minimum wage affects the quantity of labour employed.", "marks": 4},
    {"label": "b", "text": "Refer to your answer in (a).", "parts": [
        {"label": "i", "text": "Will the total wage income of workers rise? Explain.", "marks": 2},
        {"label": "ii", "text": "Give one reason why the government may set a minimum wage.", "marks": 2}]}]}, 1)
ZH = dseword.norm_question({"q": "3", "stem": ["假設甲國政府向物品 X 的生產者每單位徵收 $5 的從量稅。"], "parts": [
    {"label": "(a)", "text": "試以圖解釋該稅項對物品 X 的市場價格的影響。", "marks": 4},
    {"label": "(b)", "text": "根據你在 (a) 的答案，消費者盈餘會否下降？試加解釋。", "marks": 3}]}, 1)


def changes(q, fields):
    item = {"q": q["q"], "answer": "", "fields": [{"en": "", "zh": "", "why": {"en": "x", "zh": "x"}, **f} for f in fields]}
    return dseword.changes_of(q, item)


class Model(unittest.TestCase):
    def test_parts_nested_or_flat_read_the_same(self):
        flat = dseword.norm_question({"q": "7", "stem": LQ["blocks"][0]["text"]["en"], "parts": [
            {"label": p["label"], "text": p["text"]["en"], "marks": p["marks"]} for p in LQ["parts"]]}, 1)
        self.assertEqual([p["label"] for p in LQ["parts"]], ["a", "b", "b(i)", "b(ii)"])
        self.assertEqual([f["key"] for f in flat["fields"]], [f["key"] for f in LQ["fields"]])
        self.assertEqual([f["key"] for f in LQ["fields"]], ["q7.stem1", "q7.a", "q7.b", "q7.b(i)", "q7.b(ii)"])
        self.assertEqual([p["label"] for p in dseword.leaf_parts(LQ)], ["a", "b(i)", "b(ii)"])
        self.assertEqual(LQ["type"], "lq")

    def test_labels_in_one_form(self):
        for raw, parent, want in [("(a)", "", "a"), ("（b）", "", "b"), ("b.ii", "", "b(ii)"), ("(b)(iii)", "", "b(iii)"),
                                  ("iv", "c", "c(iv)"), ("(i)", "", "(i)"), ("z", "", ""), ("", "", "")]:
            self.assertEqual(dseword.part_label(raw, parent), want, raw)
        self.assertEqual(dseword.show_label("b(i)"), "(b)(i)")

    def test_mc_questions_are_unchanged(self):
        q = dseword.norm_question({"q": "1", "stem": ["Which of the following is correct?"], "options": ["a", "b", "c", "d"]}, 1)
        self.assertEqual(q["type"], "mc")
        self.assertNotIn("parts", q)


class Read(unittest.TestCase):
    TEXT = ("1. Suppose Country B imposes a tariff on imported beef.\n"
            "(a) With the aid of a diagram, explain the effect of the tariff on the price of beef. (4 marks)\n"
            "(b) Refer to your answer in (a).\n"
            "(i) Will the consumer surplus of local consumers fall?\nExplain. (2 marks)\n"
            "(ii) Who gains from the tariff?\n(1 mark)\n\n"
            "2. Explain why the demand for salt is price inelastic.\n(3 marks)\n\n"
            "3. 假設政府向香煙徵稅。\n(a) 試解釋該稅項對香煙銷量的影響。（2分）\n")

    def test_reads_parts_and_marks(self):
        q1, q2, q3 = dseword.parse_text(self.TEXT)
        self.assertEqual([(p["label"], p.get("marks")) for p in q1["parts"]], [("a", 4), ("b", None), ("b(i)", 2), ("b(ii)", 1)])
        self.assertEqual(q1["parts"][2]["text"], "Will the consumer surplus of local consumers fall? Explain.")
        self.assertEqual(q2, {"q": "2", "stem": ["Explain why the demand for salt is price inelastic."], "parts": [], "marks": 3})
        self.assertEqual(q3["parts"], [{"label": "a", "text": "試解釋該稅項對香煙銷量的影響。", "marks": 2}])

    def test_mc_and_long_questions_in_one_paper(self):
        text = "1. Which of the following is correct?\nA. a\nB. b\nC. c\nD. d\nAnswer: A\n\n" + self.TEXT.replace("1. Sup", "2. Sup", 1)
        qs = dseword.parse_text(text)
        self.assertEqual(qs[0]["options"], ["a", "b", "c", "d"])
        self.assertNotIn("parts", qs[0])
        self.assertIn("parts", qs[1])

    def test_a_decimal_does_not_start_a_question(self):
        (q,) = dseword.parse_text("1. Explain one effect.\n(a) Explain. (2 marks)\n(b) The rate is\n2.5 per cent. Explain. (2 marks)\n")
        self.assertEqual(q["parts"][1]["text"], "The rate is 2.5 per cent. Explain.")


class Guards(unittest.TestCase):
    def test_an_offered_change_drops_its_own_label_and_marks(self):
        (c,), _ = changes(LQ, [{"id": "q7.a", "en": "(a) With the aid of a diagram, explain the effect of the minimum wage on the quantity of labour employed. (4 marks)"}])
        self.assertNotIn("blocked", c)
        self.assertEqual(c["after"]["en"], "With the aid of a diagram, explain the effect of the minimum wage on the quantity of labour employed.")
        self.assertEqual([n["params"]["label"] for n in c["notes"] if n["id"] == "own.label"], ["(a)", "(4 marks)"])

    def test_marks_never_change(self):
        (c,), _ = changes(LQ, [{"id": "q7.b(i)", "en": "Will the total wage income of workers rise? Explain. (3 marks)"}])
        self.assertEqual(c["blocked"], {"reason": "marks", "detail": "+(3 marks)"})
        (c,), _ = changes(LQ, [{"id": "q7.stem1", "en": "Suppose Country A sets a minimum wage of $50 an hour. (8 marks)"}])
        self.assertEqual(c["blocked"]["reason"], "marks")

    def test_part_labels_never_change(self):
        (c,), _ = changes(LQ, [{"id": "q7.b", "en": "Refer to your answer in (b)."}])
        self.assertEqual(c["blocked"], {"reason": "labels", "detail": "−(a) +(b)"})
        (c,), _ = changes(ZH, [{"id": "q3.b", "zh": "根據你的答案，消費者盈餘會否下降？試加解釋。"}])
        self.assertEqual(c["blocked"], {"reason": "labels", "detail": "−(a)"})

    def test_numbers_never_change(self):
        (c,), _ = changes(LQ, [{"id": "q7.stem1", "en": "Suppose Country A sets a minimum wage of $45 an hour."}])
        self.assertEqual(c["blocked"], {"reason": "numbers", "detail": "−50 +45"})

    def test_edb_terms_never_change(self):
        (c,), _ = changes(LQ, [{"id": "q7.a", "en": "With the aid of a diagram, explain how the minimum wage affects the number of workers hired."}])
        self.assertEqual(c["blocked"]["reason"], "terms")
        self.assertEqual(c["blocked"]["detail"], "labour")
        (c,), _ = changes(ZH, [{"id": "q3.b", "zh": "根據你在 (a) 的答案，消費者的得益會否下降？試加解釋。"}])
        self.assertEqual(c["blocked"], {"reason": "terms", "detail": "消費者盈餘"})
        self.assertNotIn("own.termLost", [n["id"] for n in c["notes"]])

    def test_chinese_is_tidied(self):
        (c,), _ = changes(ZH, [{"id": "q3.a", "zh": "试以图解释该税项对物品 X 的市场价格的影响?"}])
        self.assertEqual(c["after"]["zh"], "試以圖解釋該稅項對物品 X 的市場價格的影響？")

    def test_block_words_in_both_languages(self):
        (c,), _ = changes(LQ, [{"id": "q7.b", "en": "Refer to your answer in (b)."}])
        self.assertIn("part labels", dseword.block_text(c, "en"))
        self.assertIn("分題標號", dseword.block_text(c, "zh"))


class Style(unittest.TestCase):
    def ids(self, q):
        return [f["id"] for f in dseword.findings(q)]

    def test_a_clean_question(self):
        self.assertEqual(self.ids(LQ), [])
        self.assertEqual(self.ids(ZH), [])

    def test_general_rules_apply_mc_only_ones_do_not(self):
        q = dseword.norm_question({"q": "1", "stem": ["A firm hires 1,200 workers. Furthermore, the labor market isn't competitive."],
                                   "parts": [{"label": "a", "text": "Explain why wages may rise", "marks": 2}]}, 1)
        got = self.ids(q)
        self.assertEqual(got, ["style.thousandsComma", "style.contraction", "style.spelling"])

    def test_marks_and_labels(self):
        q = dseword.norm_question({"q": "1", "stem": ["Explain."], "parts": [
            {"label": "a", "text": "Explain.", "marks": 2}, {"label": "c", "text": "Explain."}]}, 1)
        got = dseword.findings(q)
        self.assertEqual([f["id"] for f in got], ["lq.marksMissing", "lq.labelOrder"])
        self.assertEqual(got[0]["params"]["label"], "(c)")
        q = dseword.norm_question({"q": "1", "stem": ["Explain."], "marks": 6, "parts": [
            {"label": "a", "text": "Explain.", "marks": 2}, {"label": "b", "text": "Explain.", "marks": 3}]}, 1)
        self.assertEqual(dseword.findings(q), [{"id": "lq.marksTotal", "params": {"total": 6, "sum": 5}}])
        q = dseword.norm_question({"q": "1", "stem": ["Explain."], "parts": []}, 1)
        self.assertEqual(self.ids(q), ["lq.marksMissing"])

    def test_finding_words_in_both_languages(self):
        f = {"id": "lq.marksTotal", "params": {"total": 6, "sum": 5}}
        self.assertIn("add up to 5", dseword.finding_text(f, "en"))
        self.assertIn("合共 5 分", dseword.finding_text(f, "zh"))


class ApplyAndPaper(unittest.TestCase):
    def test_apply_keeps_labels_and_marks(self):
        results = dseword.review([LQ], [{"q": "7", "answer": "", "fields": [
            {"id": "q7.b(ii)", "en": "Give one reason why the government may set a minimum wage", "zh": "", "why": {"en": "x", "zh": ""}},
            {"id": "q7.b", "en": "Refer to your answer in (b).", "zh": "", "why": {"en": "x", "zh": ""}}]}])
        (out,), applied, skipped = dseword.apply_changes([LQ], results)
        self.assertEqual((applied, skipped), (1, 1))
        self.assertEqual([(p["label"], p.get("marks")) for p in out["parts"]], [("a", 4), ("b", None), ("b(i)", 2), ("b(ii)", 2)])
        self.assertEqual(out["parts"][1]["text"], "Refer to your answer in (a).")
        again = dseword.norm_question(out, 1)
        self.assertEqual([f["key"] for f in again["fields"]], [f["key"] for f in LQ["fields"]])

    def test_paper_view(self):
        md = dseword.paper_md([LQ, ZH])
        self.assertIn("   (a) With the aid of a diagram,", md)
        self.assertIn("employed. (4 marks)\n   (b) Refer to your answer in (a).\n      (i) Will", md)
        self.assertIn("(a) 試以圖解釋該稅項對物品 X 的市場價格的影響。 (4分)", md)
        single = dseword.norm_question({"q": "2", "stem": ["Explain one cause of inflation."], "parts": [], "marks": 1}, 1)
        self.assertIn("Explain one cause of inflation.\n   (1 mark)", dseword.paper_md([single]))

    def test_where_and_terms(self):
        self.assertEqual(dseword.where(LQ, "q7.b(i)", "part", "en"), "Question 7 · Part (b)(i)")
        self.assertEqual(dseword.where(ZH, "q3.a", "part", "zh"), "第 3 題 · 分題 (a)")
        self.assertIn("minimum wage", dseword.terms_report([LQ], "en"))


if __name__ == "__main__":
    unittest.main()
