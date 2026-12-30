"""Long questions (HKDSE Paper 2): the model, reading, the guards (marks, part labels, numbers, EDB terms),
the house-style findings, apply and the paper view. Every question here is written for this repo."""
from __future__ import annotations

import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import dseword  # noqa: E402

LQ = dseword.norm_question({"q": "7", "stem": ["Suppose Country A sets a minimum wage of $50 an hour."], "parts": [
    {"label": "a", "text": "With the aid of a diagram, explain how the minimum wage affects the quantity of labour employed.", "marks": 4},
    {"label": "b", "text": "Refer to your answer in (a).", "parts": [
        {"label": "i", "text": "Will the total wage income of workers rise? Explain your answer.", "marks": 2},
        {"label": "ii", "text": "Give one reason why the government may set a minimum wage.", "marks": 2}]}]}, 1)
ZH = dseword.norm_question({"q": "3", "stem": ["假設甲國政府向物品 X 的生產者每單位徵收 $5 的從量稅。"], "parts": [
    {"label": "(a)", "text": "以圖輔助，解釋該稅項對物品 X 的市場價格的影響。", "marks": 4},
    {"label": "(b)", "text": "根據你在 (a) 的答案，消費者盈餘會否下降？解釋你的答案。", "marks": 3}]}, 1)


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

    TABLE = ("1. A farm in Country C grows melons.\n"
             "(a) Define total product. (2 marks)\n"
             "(b) Study the table below.\n"
             "| Workers | Melons |\n| 1 | 40 |\n| 2 | 90 |\n"
             "Calculate the marginal product of the second worker.\nShow your workings. (2 marks)\n"
             "(c) Explain ONE reason why the farm may hire more workers. (2 marks)\n")

    def test_a_table_inside_a_part_stays_in_that_part(self):
        (q,) = dseword.parse_text(self.TABLE)
        self.assertEqual(q["stem"], ["A farm in Country C grows melons."])
        self.assertEqual(q["parts"][1], {"label": "b", "marks": 2, "text": [
            "Study the table below.", {"table": [["Workers", "Melons"], ["1", "40"], ["2", "90"]]},
            "Calculate the marginal product of the second worker. Show your workings."]})
        self.assertEqual([(p["label"], p["marks"]) for p in q["parts"]], [("a", 2), ("b", 2), ("c", 2)])
        self.assertEqual(q["parts"][2]["text"], "Explain ONE reason why the farm may hire more workers.")
        n = dseword.norm_question(q, 1)
        self.assertEqual([f["key"] for f in n["fields"]], ["q1.stem1", "q1.a", "q1.b", "q1.b.2", "q1.c"])
        self.assertEqual(dseword.findings(n), [])

    def test_a_table_inside_a_part_is_printed_in_its_place(self):
        n = dseword.norm_question(dseword.parse_text(self.TABLE)[0], 1)
        paper = dseword.paper_md([n])
        order = [paper.index(x) for x in ("(a) Define", "(b) Study", "| Workers | Melons |", "| 2 | 90 |", "Calculate the marginal", "(c) Explain")]
        self.assertEqual(order, sorted(order), paper)
        self.assertIn("Show your workings. (2 marks)", paper)
        self.assertEqual(dseword.parse_text(paper), dseword.parse_text(self.TABLE))  # read again: the same question
        (c,), ignored = changes(n, [{"id": "q1.b.2", "en": "Calculate the marginal product of the second worker. Show your workings clearly. (2 marks)"}])
        self.assertEqual(ignored, [])
        self.assertNotIn("blocked", c)
        out, applied, _ = dseword.apply_changes([n], [{"changes": [c]}])
        self.assertEqual(applied, 1)
        self.assertEqual(out[0]["parts"][1]["text"][2], "Calculate the marginal product of the second worker. Show your workings clearly.")
        self.assertEqual(out[0]["parts"][1]["text"][1], {"table": [["Workers", "Melons"], ["1", "40"], ["2", "90"]]})

    def test_the_command_after_a_table_is_guarded(self):
        n = dseword.norm_question(dseword.parse_text(self.TABLE)[0], 1)
        (c,), _ = changes(n, [{"id": "q1.b.2", "en": "Explain the marginal product of the second worker. Show your workings."}])
        self.assertEqual(c["blocked"]["reason"], "command")

    def test_a_table_before_the_sub_parts_and_one_after_a_finished_part(self):
        (q,) = dseword.parse_text("4. 甲國只生產稻米。\n(a) 參考下表。\n| 年份 | 產量 |\n| 1 | 50 |\n"
                                  "(i) 計算產量的轉變。（2分）\n(ii) 解釋一個原因。（2分）\n| 年份 | 價格 |\n| 1 | $6 |\n(b) 描述上表顯示的趨勢。（1分）\n")
        self.assertEqual(q["stem"], ["甲國只生產稻米。"])
        self.assertEqual([(p["label"], p.get("marks")) for p in q["parts"]], [("a", None), ("a(i)", 2), ("a(ii)", 2), ("b", 1)])
        self.assertEqual(q["parts"][0]["text"], ["參考下表。", {"table": [["年份", "產量"], ["1", "50"]]}])
        self.assertEqual(q["parts"][2]["text"], ["解釋一個原因。", {"table": [["年份", "價格"], ["1", "$6"]]}])
        paper = dseword.paper_md([dseword.norm_question(q, 1)])
        self.assertLess(paper.index("解釋一個原因。(2分)"), paper.index("價格"))
        self.assertLess(paper.index("價格"), paper.index("(b) 描述"))

    def test_a_table_before_the_parts_stays_in_the_stem(self):
        (q,) = dseword.parse_text("2. The table below shows the output of a farm.\n| Year | Melons |\n| 1 | 40 |\n(a) Explain. (2 marks)\n")
        self.assertEqual(q["stem"], ["The table below shows the output of a farm.", {"table": [["Year", "Melons"], ["1", "40"]]}])
        self.assertEqual(q["parts"], [{"label": "a", "text": "Explain.", "marks": 2}])

    def test_the_first_part_on_the_number_line(self):
        (q1, q2) = dseword.parse_text("1. (a) Define total product. (2 marks)\n\n(b) The wage rises by\n2.5 per cent. Explain why. (2 marks)\n\n"
                                      "2. (a)(i) 寫出機會成本的定義。（2分）\n(ii) 解釋一個原因。（2分）\n")
        self.assertEqual(q1, {"q": "1", "stem": [], "parts": [
            {"label": "a", "text": "Define total product.", "marks": 2},
            {"label": "b", "text": "The wage rises by 2.5 per cent. Explain why.", "marks": 2}]})
        self.assertEqual([(p["label"], p["marks"]) for p in q2["parts"]], [("a(i)", 2), ("a(ii)", 2)])
        for q in (q1, q2):
            self.assertEqual(dseword.findings(dseword.norm_question(q, 1)), [])

    def test_an_mc_question_that_opens_with_a_label_keeps_its_stem(self):
        (q,) = dseword.parse_text("1. (a) Wages rise.\n(b) Rents fall.\n| X | Y |\n| 1 | 2 |\nA. a\nB. b\nC. c\nD. d\nAnswer: A\n")
        self.assertEqual(q["stem"], ["(a) Wages rise.", "(b) Rents fall.", {"table": [["X", "Y"], ["1", "2"]]}])
        self.assertEqual(q["options"], ["a", "b", "c", "d"])


class Guards(unittest.TestCase):
    def test_an_offered_change_drops_its_own_label_and_marks(self):
        (c,), _ = changes(LQ, [{"id": "q7.a", "en": "(a) With the aid of a diagram, explain how the minimum wage would affect the quantity of labour employed. (4 marks)"}])
        self.assertNotIn("blocked", c)
        self.assertEqual(c["after"]["en"], "With the aid of a diagram, explain how the minimum wage would affect the quantity of labour employed.")
        self.assertEqual([n["params"]["label"] for n in c["notes"] if n["id"] == "own.label"], ["(a)", "(4 marks)"])

    def test_marks_never_change(self):
        (c,), _ = changes(LQ, [{"id": "q7.b(i)", "en": "Will the total wage income of workers rise? Explain your answer. (3 marks)"}])
        self.assertEqual(c["blocked"], {"reason": "marks", "detail": "+(3 marks)"})
        (c,), _ = changes(LQ, [{"id": "q7.stem1", "en": "Suppose Country A sets a minimum wage of $50 an hour. (8 marks)"}])
        self.assertEqual(c["blocked"]["reason"], "marks")

    def test_part_labels_never_change(self):
        (c,), _ = changes(LQ, [{"id": "q7.b", "en": "Refer to your answer in (b)."}])
        self.assertEqual(c["blocked"], {"reason": "labels", "detail": "−(a) +(b)"})
        (c,), _ = changes(ZH, [{"id": "q3.b", "zh": "根據你的答案，消費者盈餘會否下降？解釋你的答案。"}])
        self.assertEqual(c["blocked"], {"reason": "labels", "detail": "−(a)"})

    def test_numbers_never_change(self):
        (c,), _ = changes(LQ, [{"id": "q7.stem1", "en": "Suppose Country A sets a minimum wage of $45 an hour."}])
        self.assertEqual(c["blocked"], {"reason": "numbers", "detail": "−50 +45"})

    def test_a_number_word_never_changes_but_may_take_another_form(self):
        q = dseword.norm_question({"q": "7", "stem": ["Suppose two firms share the market."], "parts": [
            {"label": "a", "text": "Give two reasons why three firms may merge.", "marks": 4}]}, 1)
        (c,), _ = changes(q, [{"id": "q7.stem1", "en": "Suppose three firms share the market."}])
        self.assertEqual(c["blocked"], {"reason": "numbers", "detail": "−two +three"})
        (c,), _ = changes(q, [{"id": "q7.a", "en": "Give TWO reasons why 3 firms may merge."}])
        self.assertNotIn("blocked", c)
        q = dseword.norm_question({"q": "7", "stem": ["甲國有兩間廠商。"], "parts": [{"label": "a", "text": "舉出兩個原因。", "marks": 4}]}, 1)
        (c,), _ = changes(q, [{"id": "q7.a", "zh": "舉出二個原因。"}])
        self.assertNotIn("blocked", c)
        (c,), _ = changes(q, [{"id": "q7.a", "zh": "舉出三個原因。"}])
        self.assertEqual(c["blocked"]["reason"], "count")

    def test_edb_terms_never_change(self):
        (c,), _ = changes(LQ, [{"id": "q7.a", "en": "With the aid of a diagram, explain how the minimum wage affects the number of workers hired."}])
        self.assertEqual(c["blocked"]["reason"], "terms")
        self.assertEqual(c["blocked"]["detail"], "labour")
        (c,), _ = changes(ZH, [{"id": "q3.b", "zh": "根據你在 (a) 的答案，消費者的得益會否下降？解釋你的答案。"}])
        self.assertEqual(c["blocked"], {"reason": "terms", "detail": "消費者盈餘"})
        self.assertNotIn("own.termLost", [n["id"] for n in c["notes"]])

    def test_chinese_is_tidied(self):
        (c,), _ = changes(ZH, [{"id": "q3.a", "zh": "以图輔助,解释该税项对物品 X 市场价格的影响。"}])
        self.assertEqual(c["after"]["zh"], "以圖輔助，解釋該稅項對物品 X 市場價格的影響。")
        self.assertNotIn("blocked", c)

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
        q = dseword.norm_question({"q": "1", "stem": ["Suppose the price of eggs rises."], "parts": [
            {"label": "a", "text": "Explain why.", "marks": 2}, {"label": "c", "text": "State one cause."}]}, 1)
        got = dseword.findings(q)
        self.assertEqual([f["id"] for f in got], ["lq.marksMissing", "lq.labelOrder"])
        self.assertEqual(got[0]["params"]["label"], "(c)")
        q = dseword.norm_question({"q": "1", "stem": ["Suppose the price of eggs rises."], "marks": 6, "parts": [
            {"label": "a", "text": "Explain why.", "marks": 2}, {"label": "b", "text": "Explain how.", "marks": 3}]}, 1)
        self.assertEqual(dseword.findings(q), [{"id": "lq.marksTotal", "params": {"total": 6, "sum": 5}}])
        q = dseword.norm_question({"q": "1", "stem": ["Explain why eggs are cheap."], "parts": []}, 1)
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
        self.assertIn("(a) 以圖輔助，解釋該稅項對物品 X 的市場價格的影響。(4分)", md)
        single = dseword.norm_question({"q": "2", "stem": ["Explain one cause of inflation."], "parts": [], "marks": 1}, 1)
        self.assertIn("Explain one cause of inflation.\n   (1 mark)", dseword.paper_md([single]))

    def test_where_and_terms(self):
        self.assertEqual(dseword.where(LQ, "q7.b(i)", "part", "en"), "Question 7 · Part (b)(i)")
        self.assertEqual(dseword.where(ZH, "q3.a", "part", "zh"), "第 3 題 · 分題 (a)")
        self.assertIn("minimum wage", dseword.terms_report([LQ], "en"))


class Commands(unittest.TestCase):
    def test_commands_in_english(self):
        for text, want in [
            ("Is the policy a tax or a subsidy? Explain your answer.", ["question_explain"]),
            ("Is the policy a tax or a subsidy? Explain.", ["question_explain"]),
            ("With the aid of a diagram, explain how the tax affects the price.", ["diagram_explain"]),
            ("With the aid of Figure 2, explain whether the firm gains.", ["diagram_explain"]),
            ("In terms of efficiency, explain why the firm gains.", ["explain_why"]),
            ("Calculate the GDP. Show your workings.", ["calculate"]),
            ("Find the GDP.", ["calculate"]),
            ("'Free trade benefits everyone.' Do you agree? Explain your answer.", ["agree"]),
            ("‘Firms always gain.’ Justify this statement.", ["justify"]),
            ("Suggest ONE policy. Briefly explain your answer.", ["suggest"]),
            ("Refer to Source B. Which phase is the economy in? Explain your answer.", ["question_explain"]),
            ("Indicate the equilibrium price as P1 in Figure 1.", ["indicate"]),
            ("Suppose the price rises.", []),
            ("To what extent will wages rise?", []),
        ]:
            with self.subTest(text):
                self.assertEqual(dseword.commands_of(text, "en"), want)

    def test_commands_in_chinese(self):
        for text, want in [
            ("該政策屬稅項，還是補貼？解釋你的答案。", ["question_explain"]),
            ("該政策屬稅項，還是補貼？試加以解釋。", ["question_explain"]),
            ("以一幅供需圖輔助，解釋該稅項會如何影響價格。", ["diagram_explain"]),
            ("試以圖解釋該稅項的影響。", ["diagram_explain"]),
            ("以效率為依據，解釋為什麼該公司得益。", ["explain_why"]),
            ("在圖 1 以 P1 標示均衡價格。", ["indicate"]),
            ("計算本地生產總值。列示你的計算。", ["calculate"]),
            ("「自由貿易對所有人有利。」你同意嗎？解釋你的答案。", ["agree"]),
            ("（毋須運用圖表，）論證以上陳述。", ["justify"]),
            ("解釋在以下情況，價格會否改變：", ["explain_whether"]),
            ("提出一項政府可採取的政策。簡單解釋你的答案。", ["suggest"]),
            ("假設價格上升。", []),
        ]:
            with self.subTest(text):
                self.assertEqual(dseword.commands_of(text, "zh"), want)

    def test_count_words(self):
        self.assertEqual(dseword.count_words("Give TWO reasons and ONE example.", "en"), ["two", "one"])
        self.assertEqual(dseword.count_words("舉出兩個原因及一項例子。", "zh"), ["兩", "一"])


class CommandGuards(unittest.TestCase):
    def test_the_command_never_changes(self):
        (c,), _ = changes(LQ, [{"id": "q7.a", "en": "With the aid of a diagram, explain why the minimum wage affects the quantity of labour employed."}])
        self.assertEqual(c["blocked"], {"reason": "command", "detail": "With the aid of a diagram, explain how … → With the aid of a diagram, explain why …"})
        (c,), _ = changes(ZH, [{"id": "q3.b", "zh": "根據你在 (a) 的答案，解釋為什麼消費者盈餘會下降。"}])
        self.assertEqual(c["blocked"]["reason"], "command")

    def test_the_same_command_in_other_words_is_offered(self):
        (c,), _ = changes(LQ, [{"id": "q7.b(i)", "en": "Will the total wage income of workers increase? Explain your answer."}])
        self.assertNotIn("blocked", c)
        q = dseword.norm_question({"q": "1", "stem": [], "parts": [{"label": "a", "text": "Find the total revenue of the firm.", "marks": 2}]}, 1)
        (c,), _ = changes(q, [{"id": "q1.a", "en": "Calculate the total revenue of the firm. Show your workings."}])
        self.assertNotIn("blocked", c)

    def test_a_command_where_there_was_none_is_noted(self):
        q = dseword.norm_question({"q": "1", "stem": [], "parts": [{"label": "a", "text": "To what extent will wages rise?", "marks": 3}]}, 1)
        (c,), _ = changes(q, [{"id": "q1.a", "en": "Explain whether wages will rise."}])
        self.assertNotIn("blocked", c)
        note = next(n for n in c["notes"] if n["id"] == "own.commandAdded")
        self.assertIn("Explain whether", dseword.finding_text(note, "en"))
        self.assertIn("解釋…是否", dseword.finding_text(note, "zh"))

    def test_the_number_of_points_never_changes(self):
        (c,), _ = changes(LQ, [{"id": "q7.b(ii)", "en": "Give TWO reasons why the government may set a minimum wage."}])
        self.assertEqual(c["blocked"], {"reason": "count", "detail": "one → two"})
        (c,), _ = changes(LQ, [{"id": "q7.b(ii)", "en": "Give ONE reason why the government may set a minimum wage."}])
        self.assertNotIn("blocked", c)  # the case of a count word may change


class MeasuredStyle(unittest.TestCase):
    def ids(self, q):
        return [f["id"] for f in dseword.findings(q)]

    def lq(self, *parts, stem="Suppose the price of eggs rises.", **kw):
        return dseword.norm_question({"q": "1", "stem": [stem] if stem else [], "parts": [
            {"label": "abcdefgh"[i], "text": t, "marks": m} for i, (t, m) in enumerate(parts)], **kw}, 1)

    def test_marks_outside_the_band_of_the_command(self):
        got = dseword.findings(self.lq(("Calculate the change in revenue.", 6)))
        self.assertEqual(got, [{"id": "lq.commandMarks", "params": {"label": "(a)", "command": "calculate", "marks": 6,
                                                                     "low": 1, "high": 4, "median": 2}}])
        self.assertIn("1–4 marks", dseword.finding_text(got[0], "en"))
        self.assertIn("計算…", dseword.finding_text(got[0], "zh"))
        self.assertEqual(self.ids(self.lq(("Calculate the change in revenue.", 4))), [])
        self.assertEqual(self.ids(self.lq(("Define opportunity cost.", 5))), [])  # 4 parts measured: too few to judge

    def test_fewer_marks_than_points(self):
        got = dseword.findings(self.lq(("Give TWO reasons why the price rises.", 1)))
        self.assertEqual(got, [{"id": "lq.countMarks", "params": {"label": "(a)", "points": 2, "marks": 1}}])
        self.assertEqual(self.ids(self.lq(("舉出兩個價格上升的原因。", 1), stem="假設雞蛋價格上升。")), ["lq.countMarks"])

    def test_the_command_may_sit_in_the_stem_or_the_parent_part(self):
        q = self.lq(("the cost of feed rises.", 2), ("more people keep hens.", 3),
                    stem="Explain whether the price of eggs will change in each of the following cases.")
        self.assertEqual(self.ids(q), [])
        self.assertEqual(self.ids(self.lq(("the cost of feed rises.", 2))), ["lq.noCommand"])
        self.assertEqual(self.ids(LQ), [])  # (b)(i), (b)(ii) carry their own; (b) only leads in

    def test_words_paper_2_never_uses(self):
        self.assertIn("lq.never", self.ids(self.lq(("Assess the effect of the tax.", 4))))
        self.assertIn("lq.never", self.ids(self.lq(("試述該稅項的影響。", 4), stem="假設政府徵稅。")))
        self.assertNotIn("lq.never", self.ids(self.lq(("Explain the effect of the tax on an assessment of risk.", 4))))

    def test_explain_your_answer_and_quotes(self):
        got = dseword.findings(self.lq(("Is it a tax? Explain.", 2)))
        self.assertEqual(got, [{"id": "lq.explainCue", "params": {"side": "en", "example": "Explain.", "paper": "Explain your answer."}}])
        self.assertEqual(self.ids(self.lq(("該措施屬稅項嗎？試加解釋。", 2), stem="假設政府徵稅。")), ["lq.explainCue"])
        self.assertEqual(self.ids(self.lq(('"Taxes always cut output." Do you agree? Explain your answer.', 3))), ["lq.quotes"])
        self.assertEqual(self.ids(self.lq(("‘Taxes always cut output.’ Do you agree? Explain your answer.", 3))), [])
        self.assertEqual(self.ids(self.lq(("“稅項必定減少產量。”你同意嗎？解釋你的答案。", 3), stem="假設政府徵稅。")), ["lq.quotes"])


class Data(unittest.TestCase):
    MEASURE = json.loads((ROOT / "tools/lq-measure.json").read_text(encoding="utf-8"))

    def test_the_lq_section_is_built_from_the_measurements(self):
        lq = dseword.style_data()["lq"]
        m = self.MEASURE
        self.assertEqual((lq["coverage"]["nPapers"], lq["coverage"]["questions"], lq["coverage"]["leafParts"]),
                         (m["coverage"]["nPapers"], m["coverage"]["questions"], m["coverage"]["leafParts"]))
        cols = m["commandsCols"]
        for cid, row in m["commands"].items():
            r = dict(zip(cols, row))
            marks = [int(x.split(":")[0]) for x in r["marks"].split()]
            self.assertEqual(lq["commands"][cid]["range"], [min(marks), max(marks)], cid)
        self.assertEqual(len(lq["templates"]), len(m["templates"]))
        self.assertTrue(all(len(t) == len(m["templatesCols"]) for t in m["templates"]))
        self.assertEqual(set(dseword.CMD_NAMES["en"]), set(lq["commands"]))
        self.assertEqual(set(dseword.CMD_NAMES["zh"]), set(lq["commands"]))
        self.assertEqual({c for c, _ in dseword.CMD_EN}, set(lq["commands"]) - {"question", "question_explain", "diagram_explain"})

    def test_the_public_copy_has_no_private_ids_or_question_numbers(self):
        text = (ROOT / "tools/lq-measure.json").read_text(encoding="utf-8")
        hit = re.search(r"\b[ktu]-\d{4}\b|staging|Outbox|dev DB|\b(?:19|20)\d\d Q\d", text)
        self.assertIsNone(hit, hit and hit.group(0))

    def test_skill_md_states_the_measurements(self):
        skill = " ".join((ROOT / "SKILL.md").read_text(encoding="utf-8").split())
        c = self.MEASURE["coverage"]
        for fact in (f"{c['nPapers']} papers", f"{c['questions']} questions", f"{c['leafParts']} parts", "retyped copy",
                     "no 2026 Paper 2"):
            self.assertIn(fact, skill)
        cols = self.MEASURE["commandsCols"]
        for cid, row in self.MEASURE["commands"].items():
            r = dict(zip(cols, row))
            lq = dseword.style_data()["lq"]["commands"][cid]
            if max(lq["n"]) < 10 or r["nEn"] < 10:
                continue
            med = int(lq["median"]) if lq["median"] == int(lq["median"]) else lq["median"]
            with self.subTest(cid):
                self.assertIn(f"| {r['nEn']} | {med} ({lq['range'][0]}–{lq['range'][1]}) |", skill)
        for phrase in ("Explain your answer.", "解釋你的答案", "Show your workings.", "列示你的計算", "With the aid of a diagram,",
                       "以一幅供需圖輔助", "Refer to Source B.", "(3 marks)", "(1 mark)", "「(3分)」",
                       "With reference to the above sources and your own knowledge in Economics"):
            self.assertIn(phrase, skill)


class Slips021(unittest.TestCase):
    """0.2.1: four slips found while planning the editor's port (docs/DECISIONS.md)."""

    def lq(self, *parts, stem="Suppose the price of eggs rises."):
        return dseword.norm_question({"q": "1", "stem": [stem] if stem else [], "parts": [
            {"label": "abcdefgh"[i], "text": t, "marks": m} for i, (t, m) in enumerate(parts)]}, 1)

    def test_ordinary_one_is_not_a_count(self):
        for text, side in [("Explain why no one would buy the good.", "en"),
                           ("Explain how one of the reasons affects the price.", "en"),
                           ("Explain why two firms would not enter the market.", "en"),
                           ("解釋為什麼一個國家會出口該物品。", "zh"),
                           ("政府推行一項政策。解釋為什麼該國的一個行業會萎縮。", "zh")]:
            with self.subTest(text):
                self.assertEqual(dseword.count_words(text, side), [])
        for text, side, want in [("Give one reason why the price rises.", "en", ["one"]),
                                 ("Explain one of the effects of the tax.", "en", ["one"]),
                                 ("From the viewpoint of firms, explain one advantage and one disadvantage of A over B.", "en", ["one", "one"]),
                                 ("寫出該公司的兩項特點。", "zh", ["兩"]),
                                 ("寫出另一項可能導致價格上升的因素。", "zh", ["一"]),
                                 ("從消費者的角度，解釋一項優點和一項缺點。", "zh", ["一", "一"])]:
            with self.subTest(text):
                self.assertEqual(dseword.count_words(text, side), want)

    def test_ordinary_one_gives_no_note_and_blocks_no_change(self):
        self.assertEqual([f["id"] for f in dseword.findings(self.lq(("Explain why two firms would not enter the market.", 1)))], [])
        q = self.lq(("Explain why no one would buy the good at this price.", 2))
        (c,), _ = changes(q, [{"id": "q1.a", "en": "Explain why consumers would not buy the good at this price."}])
        self.assertNotIn("blocked", c)

    def test_state_owned_is_not_the_command_state(self):
        self.assertEqual(dseword.commands_of("State-owned enterprises dominate the market. Explain why.", "en"), ["explain_why"])
        self.assertEqual(dseword.commands_of("Name-brand goods sell at a higher price.", "en"), [])
        self.assertEqual(dseword.commands_of("State the law of demand.", "en"), ["state"])
        q = self.lq(("Explain why prices are high.", 2), stem="State-owned enterprises dominate the market.")
        (c,), _ = changes(q, [{"id": "q1.stem1", "en": "Enterprises owned by the government dominate the market."}])
        self.assertNotIn("blocked", c)

    def test_marks_are_judged_only_for_commands_with_ten_english_parts(self):
        lq = dseword.lq_data()["commands"]
        self.assertLess(lq["identify"]["n"][0], 10)
        self.assertGreaterEqual(lq["identify"]["n"][1], 10)  # many 中文 parts: still too few marks read to judge
        self.assertEqual([f["id"] for f in dseword.findings(self.lq(("Identify the problem the firm faces.", 5)))], [])
        self.assertEqual([f["id"] for f in dseword.findings(self.lq(("指出該公司面對的問題。", 5), stem="假設雞蛋價格上升。"))], [])
        self.assertEqual([f["id"] for f in dseword.findings(self.lq(("Name the type of market structure.", 6)))], ["lq.commandMarks"])

    def test_unmeasured_chinese_forms_are_said_so(self):
        measure = json.loads((ROOT / "tools/lq-measure.json").read_text(encoding="utf-8"))
        cols = measure["commandsCols"]
        lines = (ROOT / "SKILL.md").read_text(encoding="utf-8").splitlines()
        unmeasured = [dict(zip(cols, row)) for row in measure["commands"].values()]
        unmeasured = [r for r in unmeasured if r["nZh"] == 0 and r["nEn"] >= 10]
        self.assertTrue(unmeasured)
        for r in unmeasured:
            row = next(line for line in lines if line.startswith(f"| {r['en']} |"))
            with self.subTest(r["en"]):
                self.assertIn("not measured", row)
                self.assertNotIn(r["zh"].replace("…", "……"), row)


class Samples(unittest.TestCase):
    def test_reads_the_samples(self):
        for stem in ("mock-lq-en", "mock-lq-zh"):
            got = dseword.read_paper(ROOT / f"samples/{stem}.txt")
            want = json.loads((ROOT / f"samples/{stem}.questions.json").read_text(encoding="utf-8"))["questions"]
            self.assertEqual(got, want, stem)

    def test_the_sample_reviews(self):
        for stem, blocked in (("mock-lq-en", {"q1.a": "terms", "q2.b": "count"}), ("mock-lq-zh", {"q2.b": "count"})):
            qs = dseword.load_questions(ROOT / f"samples/{stem}.questions.json")
            results = dseword.review(qs, dseword.load_changes(ROOT / f"samples/{stem}.changes.json"))
            got = {c["id"]: c["blocked"]["reason"] for r in results for c in r["changes"] if "blocked" in c}
            self.assertEqual(got, blocked, stem)
            out, _, _ = dseword.apply_changes(qs, results)
            for old, new in zip(qs, out):
                self.assertEqual([(p["label"], p["marks"]) for p in old["parts"]], [(p["label"], p.get("marks")) for p in new["parts"]])


if __name__ == "__main__":
    unittest.main()
