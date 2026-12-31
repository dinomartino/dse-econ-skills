#!/usr/bin/env python3
"""dse-econ-wording: improve the wording of HKDSE Economics questions: Paper 1 multiple-choice
and Paper 2 long questions.

The AI rewords; this script does what code can check, the same way as the Econ Worksheet
editor's "Improve wording": the HKDSE house-style check, the guards (numbers, order of the
options and statements, the answer key), the EDB terms, and a before/after diff with reasons.
Long questions (parts with labels and marks) get the skill's own check, measured on HKDSE Paper 2,
and guards for their marks, part labels, command words and points asked.

  python dseword.py read paper.docx -o questions.json     questions out of a paper (.docx .txt .md .json; .pdf if pypdf/PyMuPDF)
  python dseword.py check questions.json                  house-style notes per question (what to improve)
  python dseword.py terms questions.json                  EDB terms in each question (keep them as written)
  python dseword.py review questions.json changes.json    the guards + diff + style before/after, per change
  python dseword.py apply questions.json changes.json -o improved.json --md improved.md

Stdlib only, Python 3.9+, offline. Data: house-style.json (generated from the editor, and its "lq"
section from the Paper 2 measurements) and
edb-terms.json (the EDB glossary, see NOTICE.md), next to this file.
"""
from __future__ import annotations

import argparse
import html
import json
import re
import sys
import zipfile
from fractions import Fraction
from pathlib import Path
from xml.etree import ElementTree as ET

__version__ = "0.2.3"

HERE = Path(__file__).resolve().parent
LETTERS = "ABCDEFGH"
HKDSE_OPTIONS = 4  # an HKDSE MC question has four options, A to D
SIDES = ("en", "zh")


# ---------------------------------------------------------------- data

_DATA: dict = {}


def data(name: str) -> dict:
    if name not in _DATA:
        _DATA[name] = json.loads((HERE / name).read_text(encoding="utf-8"))
    return _DATA[name]


def style_data() -> dict:
    return data("house-style.json")


# ---------------------------------------------------------------- questions

CJK = re.compile(r"[㐀-鿿豈-﫿]")


def side_of(text: str) -> str:
    """'zh' when a text has Chinese characters, else 'en'."""
    return "zh" if CJK.search(text or "") else "en"


def bi(value) -> dict:
    """A text as {"en": ..., "zh": ...}: a plain string goes to the side its letters say."""
    if isinstance(value, dict):
        return {"en": str(value.get("en") or ""), "zh": str(value.get("zh") or "")}
    text = "" if value is None else str(value)
    out = {"en": "", "zh": ""}
    out[side_of(text)] = text
    return out


def _cells(row) -> list:
    return row.get("cells", []) if isinstance(row, dict) else list(row)


def option_letter(i: int) -> str:
    """A, B, C …: on past H for a question that was read with too many options, then numbers past Z."""
    return chr(ord("A") + i) if i < 26 else str(i + 1)


def norm_question(q: dict, n: int) -> dict:
    """One question in the shape the rest of the script reads (fields keyed like the editor's).
    A question with "parts" (or "type": "lq") is a long question: see norm_lq."""
    if q.get("parts") is not None or str(q.get("type") or "").lower() == "lq":
        return norm_lq(q, n)
    num, key, blocks, fields = _head(q, n)
    statements = [bi(s) for s in q.get("statements", []) or []]
    for i, s in enumerate(statements):
        fields.append({"key": f"{key}.s{i + 1}", "kind": "statement", "text": s})
    options = [bi(o) for o in q.get("options", []) or []]
    for i, o in enumerate(options):
        fields.append({"key": f"{key}.{option_letter(i)}", "kind": "option", "text": o})
    answer = str(q.get("answer") or "").strip().upper()[:1]
    if answer.isdigit():
        answer = LETTERS[int(answer)] if int(answer) < len(LETTERS) else ""
    sides = [s for s in SIDES if any(f["text"][s].strip() for f in fields)]
    return {"q": num, "key": key, "type": "mc", "answer": answer, "blocks": blocks, "statements": statements,
            "options": options, "fields": fields, "sides": sides}


def _head(q: dict, n: int):
    """The question's printed number, field-key prefix, stem blocks (texts and tables) and stem fields."""
    num = str(q.get("q", n)).strip() or str(n)
    key = "q" + re.sub(r"\s+", "", num).lstrip("qQ")
    stem_in = q.get("stem", [])
    if isinstance(stem_in, (str, dict)) and not (isinstance(stem_in, dict) and "table" in stem_in):
        stem_in = [stem_in]
    blocks = []
    for b in stem_in:
        if isinstance(b, dict) and "table" in b:
            blocks.append({"table": [[bi(c) for c in _cells(r)] for r in b["table"]]})
        else:
            blocks.append({"text": bi(b)})
    if q.get("table"):
        blocks.append({"table": [[bi(c) for c in _cells(r)] for r in q["table"]]})
    fields = []
    stems = 0
    for b in blocks:
        if "text" in b:
            stems += 1
            fields.append({"key": f"{key}.stem{stems}", "kind": "stem", "text": b["text"]})
    return num, key, blocks, fields


def load_questions(path) -> list[dict]:
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    qs = raw.get("questions", raw) if isinstance(raw, dict) else raw
    return [norm_question(q, i + 1) for i, q in enumerate(qs)]


def table_lines(rows, side: str) -> list[str]:
    return [" | ".join(c[side].replace("|", "/") for c in row) for row in rows]


def style_item(q: dict, fields: dict | None = None) -> dict:
    """The question as the house-style check reads it (texts per side, table rows as "a | b").
    `fields`: key -> text overrides (a change in place)."""
    over = fields or {}
    f_by = {f["key"]: over.get(f["key"], f["text"]) for f in q["fields"]}
    stem = {s: [] for s in SIDES}
    n = 0
    for b in q["blocks"]:
        if "text" in b:
            n += 1
            t = f_by[f"{q['key']}.stem{n}"]
            for s in SIDES:
                stem[s].append(t[s])
        else:
            for s in SIDES:
                stem[s].extend(table_lines(b["table"], s))
    keys = [f["key"] for f in q["fields"]]
    return {"stem": {s: "\n".join(stem[s]) for s in SIDES},
            "statements": [f_by[k] for k in keys if f_kind(q, k) == "statement"],
            "options": [f_by[k] for k in keys if f_kind(q, k) == "option"]}


def f_kind(q: dict, key: str) -> str:
    return next(f["kind"] for f in q["fields"] if f["key"] == key)


# ---------------------------------------------------------------- long questions (Paper 2): the model

ROMAN = ("i", "ii", "iii", "iv", "v", "vi", "vii", "viii")
_ROMAN_RX = r"(?:viii|vii|vi|iv|v|iii|ii|i)"
PART_REF = re.compile(r"[(（]\s*([a-h]|" + _ROMAN_RX + r")\s*[)）]")
MARKS_RX = re.compile(r"[(（]\s*([0-9]{1,2})\s*(?:marks?|分)\s*[)）]", re.I)
MARKS_END = re.compile(r"\s*" + MARKS_RX.pattern + r"\s*$", re.I)


def part_label(raw, parent: str = "") -> str:
    """A part label in one form: "a", "b(i)", "(i)" (from "(a)", "b.i", "(b)(i)", "（a）", "ii" under "b" ...)."""
    t = re.sub(r"[\s().（）．]", "", str(raw or "")).lower()
    letter = t[0] if t[:1] in tuple("abcdefgh") and t[:1] else ""
    roman = t[len(letter):]
    if not t or (roman and roman not in ROMAN):
        return ""
    if not letter and parent:
        letter = parent[0] if parent[:1] in tuple("abcdefgh") and parent[:1] else ""
    return letter + (f"({roman})" if roman else "")


def show_label(label: str) -> str:
    """"b(i)" → "(b)(i)"; "a" → "(a)"; "(i)" → "(i)"."""
    return re.sub(r"^([a-h])", r"(\1)", label)


def _marks(v):
    try:
        n = int(str(v).strip())
    except (TypeError, ValueError):
        return None
    return n if n >= 0 else None


def norm_lq(q: dict, n: int) -> dict:
    """A long question: stem blocks (scenario, tables), then parts, each with a label and its marks.
    Parts may be nested ({"label": "b", "parts": [{"label": "i", ...}]}) or flat ("b(i)").
    A part's "text" may be a list, as a stem is: texts and {"table": rows} in paper order.
    Field keys: q9.stem1, q9.a, q9.b(i); a part's later texts q9.a.2, q9.a.3. "marks" on the question: its printed total (or the marks of a
    question with no parts)."""
    num, key, blocks, fields = _head(q, n)
    parts = []

    def walk(lst, parent):
        for i, raw in enumerate(lst or []):
            p = raw if isinstance(raw, dict) else {"text": raw}
            label = part_label(p.get("label"), parent) or (
                f"{parent[:1]}({ROMAN[i]})" if parent and i < len(ROMAN) else (LETTERS[i].lower() if i < len(LETTERS) else str(i + 1)))
            part = {"label": label, "key": f"{key}.{label}", "marks": _marks(p.get("marks")), "blocks": _part_blocks(p.get("text"), f"{key}.{label}")}
            texts = [b for b in part["blocks"] if "text" in b]
            part["text"] = {s: " ".join(b["text"][s] for b in texts if b["text"][s]) for s in SIDES}
            parts.append(part)
            fields.extend({"key": b["key"], "kind": "part", "label": label, "marks": part["marks"], "text": b["text"]} for b in texts)
            walk(p.get("parts"), label)
    walk(q.get("parts"), "")
    sides = [s for s in SIDES if any(f["text"][s].strip() for f in fields)]
    return {"q": num, "key": key, "type": "lq", "answer": "", "blocks": blocks, "statements": [], "options": [],
            "parts": parts, "marks": _marks(q.get("marks")), "fields": fields, "sides": sides}


def _part_blocks(raw, key: str) -> list[dict]:
    """A part's texts (each with its field key) and tables, in paper order; always at least one text."""
    blocks, n = [], 0
    for b in raw if isinstance(raw, list) else [raw]:
        if isinstance(b, dict) and "table" in b:
            blocks.append({"table": [[bi(c) for c in _cells(r)] for r in b["table"]]})
        else:
            n += 1
            blocks.append({"text": bi(b), "key": key if n == 1 else f"{key}.{n}"})
    return blocks if n else [{"text": bi(""), "key": key}, *blocks]


def part_text(p: dict, over: dict | None, side: str) -> str:
    """A part's words in one language, its texts joined (tables left out)."""
    over = over or {}
    return " ".join(t for t in (over.get(b["key"], b["text"])[side] for b in p["blocks"] if "text" in b) if t)


def is_lq(q: dict) -> bool:
    return q.get("type") == "lq"


def leaf_parts(q: dict) -> list[dict]:
    """The parts that carry marks: those with no sub-part under them."""
    labels = [p["label"] for p in q["parts"]]
    return [p for p in q["parts"] if not any(o != p["label"] and o.startswith(p["label"] + "(") for o in labels)]


def all_texts(q: dict, over: dict | None, side: str) -> list[str]:
    """Every text of a question in one language, in paper order (table rows as "a | b")."""
    if not is_lq(q):
        item = style_item(q, over)
        return [t for t in [item["stem"][side], *(x[side] for x in item["statements"]), *(o[side] for o in item["options"])] if t]
    over = over or {}
    by = {f["key"]: over.get(f["key"], f["text"]) for f in q["fields"]}
    out, n = [], 0
    for b in q["blocks"]:
        if "text" in b:
            n += 1
            out.append(by[f"{q['key']}.stem{n}"][side])
        else:
            out.extend(table_lines(b["table"], side))
    for p in q["parts"]:
        for b in p["blocks"]:
            out.extend([by[b["key"]][side]] if "text" in b else table_lines(b["table"], side))
    return [t for t in out if t]


# ---------------------------------------------------------------- long questions: command words

def lq_data() -> dict:
    return style_data()["lq"]


# An instruction may open with a lead-in clause ("With the aid of a diagram, explain …"); the command
# word comes after it. The command ids are the measured ones (house-style.json lq.commands).
LEAD_EN = re.compile(r"^(?:with the aid of|with reference to|in terms of|apart from|from the (?:viewpoint|perspective|point of view) of|"
                     r"based on|without using|using|under|given|according to|for each of|in each of|briefly)\b[^,]*,\s*", re.I)
CUE_EN = re.compile(r"^(?:briefly\s+)?explain(?:\s+your\s+answers?)?\s*\.?$", re.I)
# (?!-): "State-owned …", "Name-brand …" are words of a sentence, not the commands State, Name.
CMD_EN = [(c, re.compile(p + r"(?![-\u2010\u2011])", re.I)) for c, p in [
    ("agree", r"(?:do you agree|explain whether you agree)\b"), ("explain_whether", r"(?:briefly )?explain whether\b"),
    ("explain_how", r"(?:briefly )?explain how\b"), ("explain_why", r"(?:briefly )?explain why\b"),
    ("explain_which", r"(?:briefly )?explain which\b"), ("explain", r"(?:briefly )?explain\b"),
    ("calculate", r"(?:calculate|find|compute)\b"), ("indicate", r"indicate\b"), ("draw", r"(?:draw|construct|sketch)\b"),
    ("state", r"state\b"), ("give", r"give\b"), ("discuss", r"discuss\b"), ("suggest", r"suggest\b"),
    ("justify", r"(?:justify|defend)\b"), ("name", r"name\b"), ("list", r"list\b"), ("evaluate", r"evaluate\b"),
    ("identify", r"identify\b"), ("describe", r"describe\b"), ("define", r"define\b")]]
ASK_EN = re.compile(r"^(?:what|which|how|why|who|whose|when|where|is|are|was|were|will|would|can|could|should|does|do|did|has|have|had|may|might)\b", re.I)
LEAD_ZH = re.compile(r"^(?:以[^，,。？]*輔助|以[^，,。？]*為依據|依據[^，,。？]*|參考[^，,。？]*|根據[^，,。？]*|從[^，,。？]*角度|"
                     r"除了[^，,。？]*外|毋須[^，,。？]*|不(?:須|需)[^，,。？]*|就[^，,。？]*)[，,]\s*")
CUE_ZH = re.compile(r"^(?:試加以?解釋|(?:簡單)?解釋你的答案)[。.]?$")
CMD_ZH = [(c, re.compile(p)) for c, p in [
    ("agree", r"你(?:是否)?同意"), ("explain_why", r"(?:簡單)?解釋(?:為什麼|為甚麼|為何)"),
    ("explain_whether", r"(?:簡單)?解釋[^。？]*?(?:是否|會否|能否|可否)"), ("explain_how", r"(?:簡單)?解釋[^。？]*?如何"),
    ("explain_which", r"(?:簡單)?解釋[^。？]*?哪"), ("explain", r"(?:簡單)?解釋"),
    ("calculate", r"(?:計算|找出)"), ("indicate", r"在圖[^。？]*?標示"), ("draw", r"在圖[^。？]*?(?:畫出|繪畫|繪出)"),
    ("name", r"寫出[^。？]*?名稱"), ("define", r"(?:寫出[^。？]*?定義|定義)"), ("state", r"寫出"), ("give", r"舉出"),
    ("identify", r"指出"), ("discuss", r"(?:討論|提出正反論點)"), ("suggest", r"提出"), ("justify", r"(?:論證|為[^。？]*?辯護)"),
    ("list", r"列出"), ("evaluate", r"評價"), ("describe", r"描述")]]
QUOTED = re.compile(r"‘[^’]*’|“[^”]*”|「[^」]*」|(?<![A-Za-z])'[^'\n]{8,}'(?![A-Za-z])|\"[^\"\n]*\"")


def _instructions(text: str, side: str) -> list[str]:
    t = QUOTED.sub("[claim]", plain_of(text or "")).replace("\n", " ")
    if side == "zh":
        return [x.strip() for x in re.split(r"(?<=[。？！?])", t) if x.strip()]
    return [x.strip() for x in re.split(r"(?<=[.?!])\s+", t) if x.strip()]


def commands_of(text: str, side: str, fine: bool = False) -> list[str]:
    """The command of each instruction in a text, in order ("diagram_explain", "question_explain", "calculate" …).
    "? Explain your answer." after a question makes it "question_explain"; after another command it adds nothing.
    fine: a diagram-aided explanation keeps its kind ("diagram_explain/explain_why"), for the guard."""
    out: list[str] = []
    for sent in _instructions(text, side):
        core, aided = re.sub(r"^\[claim\][\s.。]*", "", sent), False
        if side == "zh":
            core = re.sub(r"^[（(]([^）)]*)[）)]\s*", r"\1", core)
            core = re.sub(r"^試(?!加)", "", core)  # 試解釋… / 試以圖解釋…: older papers
        if side == "zh" and re.match(r"^以[^，,。？]*圖解釋", core):  # 以圖解釋… = 以圖輔助，解釋…
            core, aided = core[core.index("圖解釋") + 1:], True
        for _ in range(3):
            m = (LEAD_ZH if side == "zh" else LEAD_EN).match(core)
            if not m:
                break
            aided = aided or bool(re.search(r"輔助" if side == "zh" else r"^with the aid of|^using", m.group(0), re.I))
            core = core[m.end():]
        if (CUE_ZH if side == "zh" else CUE_EN).match(core):
            if out and out[-1] == "question":
                out[-1] = "question_explain"
            continue
        found = next((c for c, rx in (CMD_ZH if side == "zh" else CMD_EN) if rx.match(core)), None)
        if found is None and side == "zh":  # 「在圖 N 以 X 標示…」: the command word is not first
            found = next((c for c, rx in CMD_ZH if c in ("indicate", "draw") and rx.search(core)), None)
        if found and found.startswith("explain") and aided:
            found = f"diagram_explain/{found}" if fine else "diagram_explain"
        if found is None and re.search(r"[?？]\s*$", core) and (side == "zh" or ASK_EN.match(core)):
            found = "question"
        if found:
            out.append(found)
    return out


def command_name(command: str, lang: str) -> str:
    """A command as a teacher reads it; "diagram_explain/explain_why" → "With the aid of a diagram, explain why …"."""
    if "/" not in command:
        return CMD_NAMES[lang][command]
    sub = CMD_NAMES[lang][command.split("/")[1]]
    return "With the aid of a diagram, " + sub[0].lower() + sub[1:] if lang == "en" else "以圖輔助，" + sub


# A count word asks for points only where it is the object of a command: "Give one reason", "State TWO
# features", "explain one advantage and one disadvantage"; 「舉出兩個原因及一項例子」「寫出該公司的兩項特點」.
# Elsewhere it is ordinary prose: "no one", "how one of the reasons …", 「為什麼一個國家……」.
COUNT_VERB_EN = re.compile(r"\b(?:give|giving|state|name|list|identify|suggest|explain|describe|discuss|evaluate|define|justify|"
                           r"provide|outline|draw|indicate)\s+$", re.I)
COUNT_AND_EN = re.compile(r"(?:\band|\bor|,)\s+$", re.I)
COUNT_EN = re.compile(r"\b(one|two|three|four)\b(?![-\u2010\u2011])", re.I)
# Older and never-used verbs too (試述, 簡述 …): a reword that replaces one must keep its count.
COUNT_VERB_ZH = r"(?:舉出|寫出|提出|指出|列出|列舉|說出|解釋|討論|描述|說明|評價|論證|試述|簡述|闡述|評述)"
COUNT_ZH = re.compile(r"[一兩二三四](?=[項個種點])")
ASK_ZH = re.compile(r"為什麼|為甚麼|為何|如何|是否|會否|能否|可否|哪")


def count_words(text: str, side: str) -> list[str]:
    """The number of points a part asks for: ONE / TWO / THREE in capitals anywhere in an instruction; in lower
    case only right after a command word ("Give one reason") or after "and" / "or" following such a count;
    中文 一項 / 兩個 … right after a command word (舉出兩個, 寫出另一項), after 及 / 和 / 、 following such a
    count, or after 的 when nothing asks a question between the command and it (寫出該公司的兩項特點)."""
    out: list[str] = []
    for sent in _instructions(text, side):
        counted = False
        if side == "zh":
            for m in COUNT_ZH.finditer(sent):
                before = sent[:m.start()]
                verb = list(re.finditer(COUNT_VERB_ZH, before))
                ok = bool(re.search(COUNT_VERB_ZH + r"(?:另|其中)?$", before)) \
                    or (counted and bool(re.search(r"(?:及|和|與|或|、)$", before))) \
                    or (before.endswith("的") and bool(verb) and not ASK_ZH.search(before[verb[-1].end():]))
                if ok:
                    out.append(m.group(0))
                    counted = True
            continue
        for m in COUNT_EN.finditer(sent):
            before = sent[:m.start()]
            if m.group(1).isupper() or COUNT_VERB_EN.search(before) or (counted and COUNT_AND_EN.search(before)):
                out.append(m.group(1).lower())
                counted = True
    return out


POINTS = {"one": 1, "two": 2, "three": 3, "four": 4}


# ---------------------------------------------------------------- house-style check (port of the editor's checkDseStyle)

def _t(t, side):
    return ((t or {}).get(side) or "").strip()


def plain_of(s: str) -> str:
    """Plain words: bold marks and sub/superscript marks dropped."""
    return re.sub(r"[_^]\{([^}]*)\}", r"\1", s.replace("**", ""))


def is_table_line(line: str) -> bool:
    return line.count("|") >= 1 and len([c for c in line.split("|") if c.strip()]) >= 2


BLANK = re.compile(r"_{3,}")


def paragraphs(stem: str) -> list[str]:
    return [l.strip() for l in stem.split("\n") if l.strip() and not is_table_line(l.strip())]


def sentences(paragraph: str, side: str) -> list[str]:
    parts = re.split(r"(?<=[.?!])\s+(?=[A-Z(“\"])", paragraph) if side == "en" else re.split(r"(?<=[。？！])", paragraph)
    return [p.strip() for p in parts if p.strip()]


def asking_sentence(stem: str, side: str) -> str:
    paras = paragraphs(stem)
    last = paras[-1] if paras else ""
    ss = sentences(last, side)
    return ss[-1] if ss else ""


def _words(s: str) -> int:
    return len(re.findall(r"[A-Za-z0-9$%'’.,-]+", s))


def _zh_length(s: str) -> int:
    return len(re.sub(r"[\s，。？！：；、（）「」()]", "", s))


NEGATIVE_EN = re.compile(r"\b(not|least|except|incorrect|inconsistent|cannot|false)\b", re.I | re.A)


def _negative_case(stem: str) -> bool:
    ask = plain_of(asking_sentence(stem, "en"))
    if not re.match(r"(?:.*?\b)?(?:which|what)\b", ask, re.I | re.A):
        return False
    return any(m.group(1) != m.group(1).upper() for m in NEGATIVE_EN.finditer(ask))


ASKS_EN = re.compile(r"(?:in\s+)?(?:which|what|how|who|why|whose)\b", re.I | re.A)
ASKS_ZH = re.compile(r"哪|甚麼|什麼|多少|何者|為何|為甚麼")


def _question_mark(stem: str, side: str) -> bool:
    ask = plain_of(asking_sentence(stem, side)).strip()
    if not ask or BLANK.search(ask):
        return False
    if side == "en":
        return bool(ASKS_EN.match(ask)) and not re.search(r"[?,:]\Z", ask)
    clause = re.split(r"[，,]", ask)[-1]
    return bool(ASKS_ZH.search(clause)) and not re.search(r"[？?：:]\Z", ask)


def set_of(option: str) -> list[int]:
    return [int(m) for m in re.findall(r"[(（]\s*([1-9])\s*[)）]", option)]


COMBO_EN = re.compile(r"\([0-9]\)(?:(?:, \([0-9]\))* and \([0-9]\))?(?: only)?\.?")
COMBO_ZH = re.compile(r"(?:只有\s*)?\([0-9]\)(?:\s*、\s*\([0-9]\))*(?:\s*及\s*\([0-9]\))?。?")


def _cmp(a, b):
    for x, y in zip(a, b):
        if x != y:
            return x - y
    return len(a) - len(b)


def _combo_findings(item, side):
    n = len(item["statements"])
    if n < 2:
        return []
    opts = [re.sub(r"\s+", " ", plain_of(_t(o, side))).strip() for o in item["options"]]
    sets = [set_of(o) for o in opts]
    if not all(sets):
        return []
    out = []
    form = COMBO_EN if side == "en" else COMBO_ZH
    asc = lambda s: all(i == 0 or v > s[i - 1] for i, v in enumerate(s))
    zh_pair = lambda o, s: side == "zh" and len(s) == 2 and "及" in o
    if any(not form.fullmatch(o) or not asc(sets[i]) or zh_pair(o, sets[i]) for i, o in enumerate(opts)):
        out.append({"id": "style.comboForm", "params": {"side": side}})
    only = re.compile(r"\bonly\b", re.A) if side == "en" else re.compile("只有")
    if any((len(sets[i]) < n) != bool(only.search(o)) for i, o in enumerate(opts)):
        out.append({"id": "style.comboOnly", "params": {"side": side}})
    by_size = lambda a, b: (len(a) - len(b)) or _cmp(a, b)
    in_order = lambda f: all(i == 0 or f(sets[i - 1], s) < 0 for i, s in enumerate(sets))
    if not in_order(by_size) and not in_order(_cmp):
        out.append({"id": "style.comboOrder", "params": {"side": side}})
    return out


OPTION_NUMBER = re.compile(r"([+\-−]?)\s*(?:HK|US)?\$?\s*([+\-−]?)([0-9]{1,3}(?:[ ,][0-9]{3})+|[0-9]+)(\.[0-9]+)?\s*"
                           r"(%|million|billion|units?|百萬元|億元|萬元|元|個單位|單位)?")


def option_number(option: str):
    """An option that is one number (with its sign, $, %, unit), as a value; None when it is words."""
    t = re.sub(r"[.。]\Z", "", plain_of(option).strip())
    m = OPTION_NUMBER.fullmatch(t)
    if not m:
        return None
    sign = -1 if re.search(r"[-−]", m.group(1) + m.group(2)) else 1
    v = float(re.sub(r"[ ,]", "", m.group(3)) + (m.group(4) or ""))
    v = sign * v
    return int(v) if v == int(v) else v


def _number_order(item, side):
    if len(item["statements"]) >= 2:
        return False
    values = [option_number(_t(o, side)) for o in item["options"]]
    if len(values) < 2 or any(v is None for v in values):
        return False
    return not all(i == 0 or v >= values[i - 1] for i, v in enumerate(values))


THOUSANDS_COMMA = re.compile(r"(?<![0-9.])[0-9]{1,3}(?:,[0-9]{3})+(?![0-9,])")


def _ends_with_stop(s):
    return bool(re.search(r"[.。]\Z", plain_of(s).strip()))


def _mixed_stops(lst, side):
    ends = [_ends_with_stop(t) for t in (_t(x, side) for x in lst) if t and option_number(t) is None]
    return len(ends) >= 2 and any(ends) and not all(ends)


def _blank_separator(item, side):
    blanks = len(re.findall(r"_{3,}", plain_of(_t(item["stem"], side))))
    if blanks != 2 or len(item["statements"]) >= 2:
        return False
    seps = [bool(re.search(r"\.{2,}|…", _t(o, side))) for o in item["options"]]
    return any(seps) and not all(seps)


ZH_HALF = re.compile(r"[㐀-鿿][,?:;!]|[,?:;!](?=[㐀-鿿])|[㐀-鿿]\.(?![0-9])(?=\s|\Z)")
CONTRACTION = re.compile(r"\b\w+n['’]t\b|\b(?:it|that|there|what|let)['’]s\b|\b\w+['’](?:re|ll|ve|d)\b", re.I | re.A)
_EN = re.I | re.A
FILLER_EN = [(re.compile(p, _EN), w) for p, w in [
    (r"\bfurthermore\b", "furthermore"), (r"\bmoreover\b", "moreover"), (r"\badditionally\b", "additionally"),
    (r"\bnotably\b", "notably"), (r"\bit is worth noting\b", "it is worth noting"), (r"\bit should be noted\b", "it should be noted"),
    (r"\bimagine\b", "imagine"), (r"\bscenario\b", "scenario"), (r"\bin today['’]s\b", "in today's"),
    (r"\bceteris paribus\b", "ceteris paribus"), (r"\bother things (?:being )?(?:equal|unchanged)\b", "other things being equal")]]
FILLER_ZH = [(re.compile(p), w) for p, w in [
    ("此外", "此外"), ("值得注意", "值得注意"), ("試想", "試想"), ("情境", "情境"), ("情景", "情景"), ("場景", "場景"),
    ("其他(?:條件|因素|情況)不變", "其他條件不變")]]
PAPER_WORDS_EN = [(re.compile(p, _EN), w) for p, w in [
    (r"\bWhich one of the following\b", "Which of the following"),
    (r"\b(?:give|gives|gave|giving) rise to\b", "lead to"),
    (r"\b(?:bring|brings|brought|bringing) about\b", "lead to"),
    (r"\b(?:therefore|thus|hence|consequently)\b", "As a result,")]]
PAPER_WORDS_ZH = [(re.compile(p), w) for p, w in [("如果", "若"), ("倘若|要是", "若"), ("將會", "會")]]
AMERICAN = [(re.compile(p, _EN), w) for p, w in [
    (r"\blabor\b", "labour"), (r"\bbehaviors?\b", "behaviour"), (r"\bfavor(?:s|ed|ing|able)?\b", "favour"),
    (r"\bcent(?:er|ers)\b", "centre"), (r"\bcolors?\b", "colour"), (r"\bneighbors?\b", "neighbour"), (r"\banalyzed?\b", "analyse")]]
LONG_EN, LONG_ZH = 45, 90
ZH_MONEY = re.compile(r"\$\s?[0-9][0-9 ,.]*\s?(?:百萬|億|萬)元")


def simplified_chars(text: str) -> list[str]:
    pairs = style_data()["simplifiedPairs"]
    simp = set(pairs[0::2])
    out = []
    for ch in text:
        if ch in simp and ch not in out:
            out.append(ch)
    return out


def to_traditional(text: str) -> str:
    pairs = style_data()["simplifiedPairs"]
    table = {pairs[i]: pairs[i + 1] for i in range(0, len(pairs), 2)}
    return "".join(table.get(ch, ch) for ch in text)


def check_style(item: dict, sides) -> list[dict]:
    """Every house-style finding for one question, for the sides written (the editor's rules)."""
    found: dict = {}

    def add(f):
        found.setdefault(f["id"], f)

    for side in sides:
        stem = _t(item["stem"], side)
        if not stem:
            continue
        fields = [x for x in [stem, *(_t(s, side) for s in item["statements"]), *(_t(o, side) for o in item["options"])] if x]
        alltext = "\n".join(plain_of(f) for f in fields)
        if side == "en" and _negative_case(stem):
            add({"id": "style.negativeCase"})
        if _question_mark(stem, side):
            add({"id": "style.questionMark", "params": {"side": side}})
        for f in _combo_findings(item, side):
            add(f)
        if _number_order(item, side):
            add({"id": "style.numberOrder", "params": {"side": side}})
        m = THOUSANDS_COMMA.search(alltext)
        if m:
            add({"id": "style.thousandsComma", "params": {"side": side, "example": m.group(0)}})
        if _mixed_stops(item["options"], side):
            add({"id": "style.optionStops", "params": {"side": side}})
        if _mixed_stops(item["statements"], side):
            add({"id": "style.statementStops", "params": {"side": side}})
        if _blank_separator(item, side):
            add({"id": "style.blankSeparator", "params": {"side": side}})
        if side == "zh":
            half = next((plain_of(f) for f in fields if ZH_HALF.search(plain_of(f))), None)
            if half:
                add({"id": "style.zhPunctuation", "params": {"example": ZH_HALF.search(half).group(0)}})
            simp = simplified_chars(alltext)
            if simp:
                add({"id": "style.zhSimplified", "params": {"example": "".join(simp[:3])}})
            money = ZH_MONEY.search(alltext)
            if money:
                add({"id": "style.zhMoney", "params": {"example": money.group(0).strip()}})
        else:
            c = CONTRACTION.search(alltext)
            if c:
                add({"id": "style.contraction", "params": {"example": c.group(0)}})
            us = next(((rx, w) for rx, w in AMERICAN if rx.search(alltext)), None)
            if us:
                add({"id": "style.spelling", "params": {"example": us[0].search(alltext).group(0), "british": us[1]}})
        filler = next(((rx, w) for rx, w in (FILLER_EN if side == "en" else FILLER_ZH) if rx.search(alltext)), None)
        if filler:
            add({"id": "style.filler", "params": {"side": side, "example": filler[1]}})
        for rx, paper in (PAPER_WORDS_EN if side == "en" else PAPER_WORDS_ZH):
            m = rx.search(alltext)
            if m:
                add({"id": "style.paperWord", "params": {"side": side, "example": m.group(0), "paper": paper}})
                break
        lengths = [(_words(s) if side == "en" else _zh_length(s)) for p in paragraphs(stem) for s in sentences(plain_of(p), side)]
        longest = max([0, *lengths])
        if longest > (LONG_EN if side == "en" else LONG_ZH):
            add({"id": "style.longSentence", "params": {"side": side, "length": longest}})
    return [found[i] for i in style_data()["findingIds"] if i in found]


# ---------------------------------------------------------------- long questions: the house-style check

# The editor's rules that hold for any HKDSE text (not only Paper 1 MC); the rest are measured on MC.
LQ_FROM_MC = ("style.thousandsComma", "style.zhPunctuation", "style.zhSimplified", "style.zhMoney", "style.contraction",
              "style.spelling")


def _label_key(label: str):
    m = re.fullmatch(r"([a-h]?)(?:\(([ivx]+)\))?", label)
    if not m:
        return None
    return (m.group(1), ROMAN.index(m.group(2)) + 1 if m.group(2) in ROMAN else 0)


def _labels_in_order(labels: list[str]) -> bool:
    """(a), (b), (c) … and under each (i), (ii) … with nothing skipped."""
    last_letter, last_roman = "", 0
    for label in labels:
        k = _label_key(label)
        if k is None:
            return False
        letter, roman = k
        if letter != last_letter:
            want = chr(ord(last_letter) + 1) if last_letter else "a"
            if letter and letter != want:
                return False
            last_letter, last_roman = letter, 0
        if roman:
            if roman != last_roman + 1:
                return False
            last_roman = roman
        elif letter == last_letter and last_roman and label == letter:
            return False
    return True


def check_lq(q: dict, over: dict | None = None) -> list[dict]:
    """House-style findings for one long question: the editor's general rules, then the long-question ones."""
    item = {"stem": {s: "\n".join(all_texts(q, over, s)) for s in SIDES}, "statements": [], "options": []}
    found = [f for f in check_style(item, q["sides"]) if f["id"] in LQ_FROM_MC]
    leaves = leaf_parts(q)
    if not q["parts"] and q["marks"] is None:
        found.append({"id": "lq.marksMissing", "params": {"label": "—"}})
    missing = [show_label(p["label"]) for p in leaves if p["marks"] is None]
    if missing:
        found.append({"id": "lq.marksMissing", "params": {"label": " ".join(missing)}})
    if q["parts"] and q["marks"] is not None and not missing and sum(p["marks"] for p in leaves) != q["marks"]:
        found.append({"id": "lq.marksTotal", "params": {"total": q["marks"], "sum": sum(p["marks"] for p in leaves)}})
    if q["parts"] and not _labels_in_order([p["label"] for p in q["parts"]]):
        found.append({"id": "lq.labelOrder", "params": {"labels": " ".join(show_label(p["label"]) for p in q["parts"])}})
    found += _command_findings(q, over)
    texts = {s: "\n".join(all_texts(q, over, s)) for s in q["sides"]}
    data_lq = lq_data()
    for side, text in texts.items():
        flat = plain_of(text)
        hit = next((w for w in data_lq["neverEn"] if re.search(rf"\b{re.escape(w)}\b", flat, re.I | re.A)), None) if side == "en" \
            else next((w for w in data_lq["neverZh"] if w in flat), None)
        if hit:
            found.append({"id": "lq.never", "params": {"side": side, "example": hit}})
            break
    for side, text in texts.items():
        m = re.search(r"\?\s*(Explain\s*\.)", plain_of(text)) if side == "en" else re.search(r"試加以?解釋", plain_of(text))
        if m:
            found.append({"id": "lq.explainCue", "params": {"side": side, "example": m.group(1) if side == "en" else m.group(0),
                                                             "paper": "Explain your answer." if side == "en" else "解釋你的答案"}})
            break
    for side, text in texts.items():
        if re.search(r"“[^”\n]{8,}”|\"[^\"\n]{8,}\"" if side == "en" else r"“[^”\n]+”|\"[^\"\n]+\"", plain_of(text)):
            found.append({"id": "lq.quotes", "params": {"side": side, "quotes": side}})
            break
    return found


def _stem_texts(q: dict, over: dict | None, side: str) -> list[str]:
    over = over or {}
    return [over.get(f["key"], f["text"])[side] for f in q["fields"] if f["kind"] == "stem"]


def part_command(q: dict, part: dict | None, over: dict | None, side: str):
    """The command a leaf part carries out: its own first instruction, else its parent part's, else the stem's last."""
    over = over or {}
    if part is not None:
        own = commands_of(part_text(part, over, side), side)
        if own:
            return own[0]
        parent = next((p for p in q["parts"] if "(" in part["label"] and p["label"] == part["label"][:1]), None)
        if parent:
            up = commands_of(part_text(parent, over, side), side)
            if up:
                return up[0]
    stem = [c for t in _stem_texts(q, over, side) for c in commands_of(t, side)]
    return stem[-1] if stem else None


ZH_POINTS = {"一": 1, "兩": 2, "二": 2, "三": 3, "四": 4}


def _command_findings(q: dict, over: dict | None) -> list[dict]:
    """Each leaf part (or a question with no parts): an instruction, marks in the measured band of its command,
    at least a mark per point asked."""
    out, cmds = [], lq_data()["commands"]
    leaves = [(p, p["marks"], show_label(p["label"])) for p in leaf_parts(q)] or [(None, q["marks"], "—")]
    side_of_q = "en" if "en" in q["sides"] else (q["sides"][0] if q["sides"] else "en")
    nocmd, bands, points = [], [], []
    for part, marks, label in leaves:
        side = side_of_q if part is None or part["text"][side_of_q].strip() else next((s for s in q["sides"] if part["text"][s].strip()), side_of_q)
        c = part_command(q, part, over, side)
        if c is None:
            nocmd.append(label)
            continue
        info = cmds.get(c)
        # The marks of each command were read from its English parts (n[0]); judge only those seen in 10 or more.
        if marks is not None and info and info["n"][0] >= 10 and not info["range"][0] <= marks <= info["range"][1]:
            bands.append({"label": label, "command": c, "marks": marks, "low": info["range"][0], "high": info["range"][1],
                          "median": info["median"] if info["median"] % 1 else int(info["median"])})
        text = part_text(part, over, side) if part else " ".join(_stem_texts(q, over, side))
        n = sum(POINTS[w] for w in count_words(text, "en")) if side == "en" else sum(ZH_POINTS[w] for w in count_words(text, "zh"))
        if marks is not None and n > marks:
            points.append({"label": label, "points": n, "marks": marks})
    if nocmd:
        out.append({"id": "lq.noCommand", "params": {"label": " ".join(nocmd)}})
    out += [{"id": "lq.commandMarks", "params": b} for b in bands[:1]]
    out += [{"id": "lq.countMarks", "params": x} for x in points[:1]]
    return out


def findings(q: dict, over: dict | None = None) -> list[dict]:
    """Every house-style finding for one question (MC: the editor's check; long question: check_lq).
    An MC question with more than four options was probably read wrongly: the skill's own note first."""
    if is_lq(q):
        return check_lq(q, over)
    return misread(q) + check_style(style_item(q, over), q["sides"])


def misread(q: dict) -> list[dict]:
    n = len(q["options"])
    return [{"id": "own.tooManyOptions", "params": {"n": n}}] if n > HKDSE_OPTIONS else []


# ---------------------------------------------------------------- words

# The skill's own notes (terms, labels, blanks, bold): not in the editor's catalogue.
OWN_WORDS = {
    "en": {
        "termLost": "An EDB term is gone from the {side}: “{term}”. Keep the economics terms as written (unless this was a slip).",
        "termHK": "Hong Kong schools write “{fix}” (EDB glossary), not “{form}”.",
        "dollarLost": "HKDSE papers keep “$” before an amount written as a number: “{fix}”, not “{form}” (an amount in millions or billions is written 百萬元 or 億元, with no “$”).",
        "blanks": "The number of blanks (________) in the {side} changed: {before} → {after}.",
        "bold": "The bold words in the {side} changed: {before} → {after}.",
        "label": "A label the paper prints (“{label}”) was dropped from the new text.",
        "sideAdded": "The {side} was left out: this text had no {side} to reword.",
        "unknownField": "No such text in the question: {id}.",
        "commandAdded": "The instruction now reads “{command}”: check that it asks what the old one asked (and fits the marks).",
        "sameText": "No change.",
        "tooManyOptions": "This question has {n} options, but HKDSE questions have four, so it was probably read wrongly (text in two columns, or two questions run together). Compare it with your paper, or send this question again as plain text.",
        "twoMoved": "A number word came or went in the {side} ({detail}): check that the question still says how many.",
        "blockedNumbers": "Not offered: the numbers changed ({detail}).",
        "blockedOrder": "Not offered: the options or statements read as moved.",
        "blockedKey": "Not offered: the answer changed ({detail}).",
        "blockedMarks": "Not offered: the marks changed ({detail}).",
        "blockedLabels": "Not offered: the part labels changed ({detail}).",
        "blockedTerms": "Not offered: an EDB term is gone ({detail}). Keep the economics terms as written.",
        "blockedCommand": "Not offered: the command word changed ({detail}); it sets what the answer must do and the marks.",
        "blockedCount": "Not offered: the number of points asked changed ({detail}).",
    },
    "zh": {
        "termLost": "{side}少了一個教育局詞彙：「{term}」。請保留原有的經濟學用語（除非原文是筆誤）。",
        "termHK": "香港學校用「{fix}」（教育局詞彙），而非「{form}」。",
        "dollarLost": "HKDSE 試卷以數字寫出的金額前保留「$」：寫「{fix}」，而非「{form}」（以百萬或十億計的金額則寫作百萬元或億元，前面不加「$」）。",
        "blanks": "{side}的空格（________）數目改變了：{before} → {after}。",
        "bold": "{side}的粗體字改變了：{before} → {after}。",
        "label": "新文字刪去了試卷印出的標號（「{label}」）。",
        "sideAdded": "沒有採用{side}：此段原文沒有{side}。",
        "unknownField": "題目中沒有此段文字：{id}。",
        "commandAdded": "指示現為「{command}」：請確認它與原來的要求相同（並與分數相符）。",
        "sameText": "沒有改動。",
        "tooManyOptions": "此題有 {n} 個選項，但 HKDSE 選擇題只有四個，很可能讀取有誤（兩欄排版，或兩題連在一起）。請與原卷核對，或以純文字重新傳送此題。",
        "twoMoved": "{side}增加或刪去了數目字眼（{detail}）：請確認題目仍清楚說明數目。",
        "blockedNumbers": "不建議採用：數字改變了（{detail}）。",
        "blockedOrder": "不建議採用：選項或陳述的次序似乎改變了。",
        "blockedKey": "不建議採用：答案改變了（{detail}）。",
        "blockedMarks": "不建議採用：分數改變了（{detail}）。",
        "blockedLabels": "不建議採用：分題標號改變了（{detail}）。",
        "blockedTerms": "不建議採用：少了教育局詞彙（{detail}）。請保留原有的經濟學用語。",
        "blockedCommand": "不建議採用：指示用語改變了（{detail}）；它決定答案要做甚麼及分數。",
        "blockedCount": "不建議採用：要求的要點數目改變了（{detail}）。",
    },
}
# The measured command words (house-style.json lq.commands), as a teacher reads them.
CMD_NAMES = {
    "en": {"question_explain": "a question + “Explain your answer.”", "explain_whether": "Explain whether …", "question": "a question",
           "explain": "Explain …", "calculate": "Calculate …", "diagram_explain": "With the aid of a diagram, explain …",
           "indicate": "Indicate … in Figure N", "state": "State …", "explain_how": "Explain how …", "give": "Give …",
           "discuss": "Discuss …", "suggest": "Suggest …", "explain_why": "Explain why …", "justify": "Justify …",
           "explain_which": "Explain which …", "name": "Name …", "list": "List …", "agree": "Do you agree?",
           "evaluate": "Evaluate …", "draw": "Draw … in Figure N", "identify": "Identify …", "describe": "Describe …",
           "define": "Define …"},
    "zh": {"question_explain": "問句＋「解釋你的答案。」", "explain_whether": "解釋…是否／會否…", "question": "問句",
           "explain": "解釋…", "calculate": "計算…", "diagram_explain": "以圖輔助，解釋…", "indicate": "在圖 N 標示…",
           "state": "寫出…", "explain_how": "解釋…如何…", "give": "舉出…", "discuss": "討論…", "suggest": "提出…",
           "explain_why": "解釋為什麼…", "justify": "論證…", "explain_which": "解釋哪…", "name": "寫出…名稱", "list": "列出…",
           "agree": "你同意嗎？", "evaluate": "評價…", "draw": "在圖 N 畫出…", "identify": "指出…", "describe": "描述…",
           "define": "寫出…的定義"},
}
# The skill's long-question findings (HKDSE Paper 2, measured by the skill, not the editor's).
LQ_WORDS = {
    "en": {
        "marksMissing": "Give the marks of every part, as HKDSE papers do: “(3 marks)”, “(1 mark)” (missing: {label}).",
        "marksTotal": "The marks of the parts add up to {sum}, not the {total} printed for the question.",
        "labelOrder": "The parts should run (a), (b), (c) … and (i), (ii) … under a part, nothing skipped ({labels}).",
        "noCommand": "Part {label} has no instruction (Explain …, Calculate …, a question): every HKDSE part has one.",
        "commandMarks": "Part {label}: HKDSE parts that ask “{command}” carry {low}–{high} marks (usually {median}); this one has {marks}.",
        "countMarks": "Part {label} asks for {points} points but carries only {marks}: HKDSE papers give at least 1 mark a point (about 2).",
        "never": "“{example}” does not appear in HKDSE Paper 2 ({side}); use the paper's words: Explain …, Explain whether …, Discuss …, Evaluate ….",
        "explainCue": "Recent HKDSE papers end a question with “{paper}”, not “{example}”.",
        "quotes": "HKDSE papers put a quoted claim in {quotes} ({side}).",
    },
    "zh": {
        "marksMissing": "請如 HKDSE 試卷般列出每個分題的分數：「(3分)」（缺少：{label}）。",
        "marksTotal": "各分題分數合共 {sum} 分，與題目印出的 {total} 分不符。",
        "labelOrder": "分題應順序排列：(a)、(b)、(c)……，分題之下為 (i)、(ii)……，不可跳號（{labels}）。",
        "noCommand": "分題 {label} 沒有指示（解釋…、計算…、問句）：HKDSE 每個分題都有。",
        "commandMarks": "分題 {label}：HKDSE 要求「{command}」的分題佔 {low}–{high} 分（一般 {median} 分）；此分題佔 {marks} 分。",
        "countMarks": "分題 {label} 要求 {points} 個要點，但只佔 {marks} 分：HKDSE 每個要點最少 1 分（約 2 分）。",
        "never": "HKDSE 卷二不用「{example}」（{side}）；請用試卷的字眼：解釋…、解釋…是否…、討論…、評價…。",
        "explainCue": "近年 HKDSE 試卷問句後寫「{paper}」，而非「{example}」。",
        "quotes": "HKDSE 試卷以 {quotes} 標示引述的論述（{side}）。",
    },
}
UI = {
    "en": {"question": "Question {q}", "stem": "Question text", "statement": "Statement ({n})", "option": "Option {letter}", "part": "Part {label}", "partText": "text {n}",
           "en": "English", "zh": "中文", "before": "Before", "after": "After", "why": "Why", "changed": "Changed",
           "notes": "Notes", "clean": "In the house style: nothing to improve.", "summary": "{changes} suggested change(s) in {questions} question(s)",
           "styleNotes": "HKDSE style notes {before} → {after}", "blockedCount": "{n} not offered (a guard stopped it)",
           "terms": "EDB terms", "none": "none", "styleTitle": "HKDSE house style", "statementWord": "statement", "optionWord": "option",
           "answer": "Answer", "offered": "Offered", "blocked": "Not offered", "accepted": "{n} change(s) applied", "skipped": "{n} not applied"},
    "zh": {"question": "第 {q} 題", "stem": "題幹", "statement": "陳述 ({n})", "option": "選項 {letter}", "part": "分題 {label}", "partText": "第 {n} 段",
           "en": "英文", "zh": "中文", "before": "原文", "after": "建議", "why": "原因", "changed": "改動",
           "notes": "備註", "clean": "已符合 HKDSE 風格，毋須修改。", "summary": "{questions} 題共有 {changes} 項建議修改",
           "styleNotes": "HKDSE 風格提示 {before} → {after}", "blockedCount": "{n} 項不建議採用（未通過檢查）",
           "terms": "教育局詞彙", "none": "沒有", "styleTitle": "HKDSE 試卷風格", "statementWord": "陳述", "optionWord": "選項",
           "answer": "答案", "offered": "建議", "blocked": "不建議採用", "accepted": "已套用 {n} 項修改", "skipped": "{n} 項未套用"},
}


def fill(template: str, **params) -> str:
    return re.sub(r"\{(\w+)\}", lambda m: str(params.get(m.group(1), m.group(0))), template)


def side_word(side, lang):
    w = style_data()["words"][lang]
    return w["styleSideZh"] if side == "zh" else w["styleSideEn"]


def _word_key(fid: str) -> str:
    return "style" + fid.split(".", 1)[1][0].upper() + fid.split(".", 1)[1][1:]


def finding_text(f: dict, lang: str) -> str:
    """A finding as a sentence in one language (the editor's words for style.*; the skill's own for the rest)."""
    p = dict(f.get("params") or {})
    if "side" in p:
        p["side"] = side_word(p["side"], lang)
    if "commands" in p:
        p["command"] = ", ".join(CMD_NAMES[lang][c] for c in p["commands"])
    if f["id"].startswith("style."):
        return fill(style_data()["words"][lang][_word_key(f["id"])], **p)
    if f["id"].startswith("lq."):
        if "command" in p:
            p["command"] = CMD_NAMES[lang][p["command"]]
        if "quotes" in p:
            p["quotes"] = "‘…’" if p["quotes"] == "en" else "「…」"
        return fill(LQ_WORDS[lang][f["id"].split(".", 1)[1]], **p)
    return fill(OWN_WORDS[lang][f["id"].split(".", 1)[1]], **p)


# ---------------------------------------------------------------- guards (ports of the editor's numbersMoved / orderMoved)

def plain(text: str) -> str:
    """The text as the guards read it: **bold** marks dropped (the editor's toRuns + plain)."""
    return re.sub(r"\*\*([^*\n]+)\*\*", r"\1", text or "")


def fold_width(text: str) -> str:
    return re.sub(r"[！-～]", lambda m: chr(ord(m.group(0)) - 0xFEE0), text).replace("　", " ")


def joined_thousands(text: str) -> str:
    """Half-width, with the separators inside a number taken out: 10 000 and 10,000 as 10000."""
    return re.sub(r"([0-9])[,  ](?=[0-9]{3}(?![0-9]))", r"\1", fold_width(text))


def digit_groups(text: str) -> list[str]:
    return re.findall(r"[0-9]+(?:\.[0-9]+)?%?", joined_thousands(text))


def numbers_moved(before: str, after: str):
    """The digit groups one side has that the other lacks (thousands separators ignored), or None."""
    def count(t):
        m: dict = {}
        for n in digit_groups(plain(t)):
            m[n] = m.get(n, 0) + 1
        return m
    a, b = count(before), count(after)
    lost = [n for n, k in a.items() for _ in range(b.get(n, 0), k)]
    added = [n for n, k in b.items() for _ in range(a.get(n, 0), k)]
    return {"lost": lost, "added": added} if lost or added else None


# ---- numbers written as words (the skill's own check over the port above: the editor compares digits only)

_EN_UNITS = {w: i for i, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen "
                                        "fifteen sixteen seventeen eighteen nineteen".split())}
_EN_TENS = {w: 10 * (i + 2) for i, w in enumerate("twenty thirty forty fifty sixty seventy eighty ninety".split())}
_EN_BIG = {"hundred": 100, "thousand": 10 ** 3, "million": 10 ** 6, "billion": 10 ** 9, "trillion": 10 ** 12}
_EN_ORDINALS = {w: i + 1 for i, w in enumerate(
    "first second third fourth fifth sixth seventh eighth ninth tenth eleventh twelfth thirteenth fourteenth fifteenth sixteenth "
    "seventeenth eighteenth nineteenth twentieth".split())}
_EN_PARTS = {"half": 2, "halve": 2, "quarter": 4, "hundredth": 100, **{w: n for w, n in _EN_ORDINALS.items() if n > 2}}
_EN_TIMES = {"twice": 2, "double": 2, "doubles": 2, "doubled": 2, "doubling": 2, "triple": 3, "triples": 3, "tripled": 3, "tripling": 3,
             "treble": 3, "trebles": 3, "trebled": 3, "trebling": 3, "quadruple": 4, "quadruples": 4, "quadrupled": 4, "quadrupling": 4}
_any = lambda words: "(?:" + "|".join(sorted(words, key=len, reverse=True)) + ")"
_BIG = _any(_EN_BIG)
_EN_SMALL = f"(?:{_any(_EN_TENS)}(?:[\\s-]{_any(list(_EN_UNITS)[1:10])})?|{_any(_EN_UNITS)})"
_EN_HUNDREDS = f"(?:(?:{_EN_SMALL}|an?)[\\s-]hundred(?:(?:\\s+and)?\\s+{_EN_SMALL}(?![\\s-]{_BIG}))?|{_EN_SMALL})"
_EN_LARGE = f"(?:{_EN_HUNDREDS}|an?)[\\s-](?:thousand|million|billion|trillion)"
_EN_NUMBER = f"(?:{_EN_LARGE}(?:(?:\\s+and)?\\s+{_EN_LARGE})*(?:(?:\\s+and)?\\s+{_EN_HUNDREDS}(?![\\s-]{_BIG}))?|{_EN_HUNDREDS}|{_BIG})"
_PART = r"(?:halves|quarters?|hundredths?|" + _any([w for w in _EN_ORDINALS if _EN_ORDINALS[w] > 2]) + "s?)"
# Words that only look like numbers: left out before the numbers are read.
_EN_NOT = re.compile(
    rf"\b(?:no one|one another|(?:any|some|every|each|which|this|that|the|another) one(?![\s-](?:{_BIG}|half|{_PART})\b)|one's|one-(?:way|off|sided)"
    r"|double (?:coincidence|counting|taxation|entry)|double-(?:decker|counting|entry)"
    r"|(?<=first )half|(?<=second )half|(?:latter|other|next|last|earlier) half|half-(?:way|hearted|day)|(?:a|per|each) second"
    r"|second[\s-]?hand(?:ed)?|second[\s-](?:best|thoughts?|nature)|third[\s-](?:part(?:y|ies)|world)|first of all|at first|first-?\s?hand"
    r"|first come,? first served)\b|(?:^|(?<=[.;:!?]\s)|(?<=\band\s))(?:second|third|fourth|fifth)(?=,)", re.I)
_EN_RX = re.compile(
    rf"\b(?:half\s+a\s+(?P<halfbig>{_BIG}|dozen)"
    rf"|(?P<mixed>{_EN_SMALL})\s+and\s+a\s+half(?:\s+(?P<mixedbig>{_BIG}))?"
    rf"|(?P<fold>{_EN_SMALL})-?fold"
    rf"|(?P<dozens>{_EN_SMALL}|a)\s+dozen"
    rf"|(?P<top>{_EN_SMALL})-(?P<part>{_PART})(?![\s-](?:part|hand))"
    rf"|(?P<top2>{_EN_SMALL}|an?)\s(?P<part2>{_PART})(?=\s+(?:of|in)\b|\s+(?:more|less|higher|lower|as)\b|\s*(?:[.,;:?!)]|$)|-)"
    r"|(?:(?:a|one)[\s-])?(?P<half>half|halve[sd]?|halving)"
    rf"|(?P<times>{_any(_EN_TIMES)})"
    rf"|(?P<number>{_EN_NUMBER})(?P<pc>\s+per\s?cent)?"
    rf"|(?P<ordinal>{_any(_EN_ORDINALS)})"
    r"|(?P<pair>both|either|neither|(?:a\s+)?(?:couple|pair)))\b", re.I)

_ZH_DIGIT = {**{c: i for i, c in enumerate("零一二三四五六七八九")}, "〇": 0, "兩": 2}
_ZH_UNIT = {"十": 10, "百": 100, "千": 1000}
_ZH_NUM = "[〇零一二兩三四五六七八九十百千萬億]{1,20}"
_ZH_NOT = re.compile(  # its commas are half-width: the text is folded before it is read
    r"零(?=[售食件用工星碎錢散部])|萬一(?=[^間個名])|千萬(?=[不別要勿])|百貨|百(?=分[點比率])|十(?=分(?![之鐘]|[一二三四五六七八九](?!致)))|十足|三角"
    r"|六合彩|八達通|九龍|三藩|四川|三文治|三明治|五金|[二三]手|第[二三](?:者|方|世界)|億萬富|千禧|百慕達|第?[一二三](?=[級線流]|產業)|[一二三四五]星(?!期)"
    r"|千(?=[克米瓦])|萬物|百姓|百萬富|千方百計|十分一般|數以[十百千萬億]+計|[數幾][十百千萬億]+|(?<![其當之])中[一二三四五六七](?=[學生畢級的,。、;]|$)|兩難|夾萬|四[周處]"
    r"|[統唯劃同單專哪另某]一|一(?=[般些定樣直旦致律向切貫時方])|不一")
_ZH_RX = re.compile(
    rf"百分之(?P<pct>{_ZH_NUM})(?:點(?P<pctdec>{_ZH_NUM}))?|(?P<bottom>{_ZH_NUM})分之?(?P<top>{_ZH_NUM})|(?P<half>一半|半數|減半|對半)"
    rf"|(?P<twice>雙倍)|(?P<doubles>加倍|翻倍|一倍|倍增)|(?P<tenths>[一二兩三四五六七八九])成(?![本為立員交功果長熟效份分])|第(?P<ordinal>{_ZH_NUM})"
    rf"|(?P<pair>兩者|雙方)|(?P<number>{_ZH_NUM})")
_DIGITS_RX = {
    "en": re.compile(r"(?P<money>\$\s*)?(?P<n>[0-9]+(?:\.[0-9]+)?)(?:(?P<pc>%)|(?P<th>st|nd|rd|th)\b|[\s-]*(?P<big>hundred|thousand|million|billion|trillion)\b)?"
                     r"(?=(?P<after>\s*(?:per\s?cent|times|-?fold)\b)?)", re.I),
    "zh": re.compile(r"(?P<money>\$\s*)?(?P<th>第\s*|百分之\s*)?(?P<n>[0-9]+(?:\.[0-9]+)?)(?:(?P<pc>%)|\s*(?P<big>萬億|[十百千]?[萬億]|[百千](?![分貨克米瓦])))?"
                     r"(?=(?P<after>\s*[倍成])?)"),
}
_LABEL = re.compile(r"(?:\b(?:source|figure|table|diagram|statement|question|option|year|period|worker|stage|phase)\s|(?:資料|圖|表|陳述|階段)\s*)$", re.I)
# 一 counts as a number only before what it counts, or where a value stands (彈性等於一). Half-width: the text is folded.
_ZH_ONE_COUNTS = re.compile(r"[個間位項種名件輛部隻張家年月天日次元單塊份條筆場艘所座組架棟期國人杯套瓶盒支枝台磅斤碗週周季噸包袋桶]|小時|星期|分鐘|公[斤里噸升頃]|\s*(?:[,。;、)?!:]|$)")


def _plain_number(x: Fraction) -> str:
    return str(x.numerator) if x.denominator == 1 else f"{x.numerator}/{x.denominator}"


def _decimal(x: Fraction):
    """The value in digits (0.5), or None when it does not end."""
    text = f"{float(x):.4f}".rstrip("0").rstrip(".")
    return text if Fraction(text) == x else None


def _percent(x: Fraction) -> set:
    """n per cent: as "n%" and as "n per cent"."""
    n = _decimal(x)
    return {n + "%", n + "pc"} if n else set()


def _part_forms(x: Fraction) -> set:
    """A share in its other forms: 1/2, 0.5, 50%."""
    return {_plain_number(x)} | ({_decimal(x)} - {None}) | _percent(x * 100)


def _en_value(words: str) -> int:
    total = group = 0
    for w in re.findall(r"[a-z]+", words.lower()):
        if w in _EN_UNITS or w in _EN_TENS:
            group += _EN_UNITS.get(w, 0) or _EN_TENS.get(w, 0)
        elif w == "hundred":
            group = (group or 1) * 100
        elif w in _EN_BIG:
            total, group = total + (group or 1) * _EN_BIG[w], 0
    return total + group


def _zh_value(chars: str) -> int:
    if len(chars) > 1 and all(c in _ZH_DIGIT for c in chars):  # 二〇二〇
        return int("".join(str(_ZH_DIGIT[c]) for c in chars))
    for unit, size in (("億", 10 ** 8), ("萬", 10 ** 4)):  # 三萬億 = 三萬 × 億
        if unit in chars:
            left, right = chars.rsplit(unit, 1)
            return (_zh_value(left) or 1) * size + _zh_value(right)
    total = n = 0
    for c in chars:
        if c in _ZH_DIGIT:
            n = _ZH_DIGIT[c]
        else:
            total, n = total + (n or 1) * _ZH_UNIT[c], 0
    return total + n


def number_tokens(text: str, side: str) -> list[dict]:
    """Every number of a text, in digits or in words, in the order they stand:
    "shown"; "same": the forms it may take, by kind, so that ten per cent is not $10: "10" a count, "10%" and "10pc" a
    percentage, "$10" money, "x2" a multiple, "#2" an ordinal; "kind": "digits", "word", or "weak" (one, zero, both, 一間,
    兩者: may stand for a number, but its going or coming is no change by itself); "of": the start of what it counts."""
    joined = joined_thousands(plain(text))
    found = []

    def add(m, shown, same, kind="word", digits=None):
        rest = joined[m.end():]
        of = re.match(r"[\s-]*([a-z]{1,4})", rest, re.I) if side == "en" else re.match(r"\s*(\S)", rest)
        same = set(same)
        if kind != "digits" and re.match(r"\s*(?:Hong Kong |US )?dollars?\b|\s*(?:港|美)?元", rest, re.I):
            same |= {"$" + s for s in same if s.isdigit()}
        if _LABEL.search(joined[:m.start()]):  # Source 2, 圖二: a label's number is never a count
            same = {"@" + s for s in same}
        found.append((m.start(), {"shown": re.sub(r"\s+", " ", shown).strip(), "same": same, "kind": kind, "digits": digits,
                                  "of": of.group(1).lower() if of else ""}))

    def digits(m):
        n, big, after = m.group("n"), m.group("big"), (m.group("after") or "").strip().lower()
        value = _plain_number(Fraction(n) * (_EN_BIG[big.lower()] if side == "en" else _zh_value(big))) if big else n
        if m.group("pc"):
            same = {n + "%"}
        elif m.group("money"):
            same = {"$" + value}
        elif (m.group("th") or "").startswith("百") or after.startswith("per"):
            same = {n + "pc"}
        elif m.group("th"):
            same = {"#" + n}
        elif after == "成":
            same = _percent(Fraction(n) * 10)
        elif after in ("倍", "times", "fold", "-fold"):
            same = {"x" + n} | ({"+1x"} if after == "倍" and n == "1" else set())
        elif re.match(r"\s*(?:(?:Hong Kong |US )?dollars?\b|(?:港|美)?元)", joined[m.end():], re.I):
            same = {"$" + value}
        else:
            same = {value}
        if not m.group("money") and re.search(r"[A-Za-z(]$", joined[:m.start()]):  # M2, statement (2): never a count
            same = set()
        shown = n + (m.group("pc") or "")
        add(m, f"{shown} {big}" if big else shown, same, "digits", value + (m.group("pc") or ""))
        return "\x00" * len(m.group(0))

    # Digits first, read as digit_groups reads them; then the words that are left.
    rest = _DIGITS_RX[side].sub(digits, joined)
    blank = lambda m: "\x00" * len(m.group(0))
    if side == "en":
        for m in _EN_RX.finditer(_EN_NOT.sub(blank, rest)):
            g, w = m.groupdict(), m.group(0)
            part, top = (g["part"] or g["part2"] or "").lower(), g["top"] or g["top2"]
            if g["halfbig"]:
                add(m, w, {_plain_number(Fraction({**_EN_BIG, "dozen": 12}[g["halfbig"].lower()], 2))})
            elif g["mixed"]:
                value = (_en_value(g["mixed"]) + Fraction(1, 2)) * (_EN_BIG[g["mixedbig"].lower()] if g["mixedbig"] else 1)
                add(m, w, {_plain_number(value), _decimal(value)})
            elif g["fold"]:
                add(m, w, {f"x{_en_value(g['fold'])}"})
            elif g["dozens"]:
                add(m, w, {str(12 * (_en_value(g["dozens"]) or 1))})
            elif part:
                top = _en_value(top) or 1
                if part == "quarters" and top != 3:  # two consecutive quarters: of a year
                    add(m, w, {str(top)})
                else:
                    add(m, w, _part_forms(Fraction(top, 2 if part == "halves" else _EN_PARTS[part[:-1] if part not in _EN_PARTS else part])))
            elif g["half"]:
                add(m, w, _part_forms(Fraction(1, 2)))
            elif g["times"]:
                n = _EN_TIMES[g["times"].lower()]
                verb = g["times"].lower() in ("doubles", "doubled", "doubling")
                add(m, w, {f"x{n}"} | (_percent(Fraction(100)) if verb else set()))  # doubles = rises by 100%; twice is not 100% of
            elif g["number"]:
                n = _en_value(g["number"])
                times = re.match(r"\s+times\b", joined[m.end():], re.I)
                add(m, w, _percent(Fraction(n)) if g["pc"] else {str(n)} | ({f"x{n}"} if times else set()), "word" if n > 1 or g["pc"] else "weak")
            elif g["ordinal"]:
                n = _EN_ORDINALS[g["ordinal"].lower()]
                add(m, w, {f"#{n}"}, "word" if n > 1 else "weak")
            else:
                add(m, w, {"2"}, "weak")
    else:
        rest = _ZH_NOT.sub(blank, rest)
        for m in _ZH_RX.finditer(rest):
            g, w = m.groupdict(), m.group(0)
            if g["pct"]:
                decimals = "".join(str(_ZH_DIGIT.get(c, "")) for c in g["pctdec"] or "")
                add(m, w, _percent(Fraction(f"{_zh_value(g['pct'])}.{decimals or 0}")))
            elif g["bottom"]:
                add(m, w, _part_forms(Fraction(_zh_value(g["top"]), _zh_value(g["bottom"]) or 1)))
            elif g["half"]:
                add(m, w, _part_forms(Fraction(1, 2)))
            elif g["twice"]:
                add(m, w, {"x2"})
            elif g["doubles"]:  # 增加一倍 = 加倍 = +100%; 增加兩倍 is more
                add(m, w, {"+1x"} | _percent(Fraction(100)))
            elif g["tenths"]:
                add(m, w, _percent(Fraction(10 * _ZH_DIGIT[g["tenths"]])))
            elif g["ordinal"]:
                n = _zh_value(g["ordinal"])
                add(m, w, {f"#{n}"}, "word" if n > 1 else "weak")
            elif g["pair"]:
                add(m, w, {"2"}, "weak")
            else:
                n = _zh_value(w)
                if n == 1 and not _ZH_ONE_COUNTS.match(rest[m.end():m.end() + 3]):
                    continue
                add(m, w, {f"x{n}"} if rest[m.end():m.end() + 1] == "倍" else {str(n)}, "word" if n > 1 else "weak")
    return [t for _, t in sorted(found, key=lambda x: x[0])]


def _same_number(x: dict, y: dict) -> bool:
    if x["kind"] == y["kind"] == "digits":
        return x["digits"] == y["digits"]  # as the editor compares them: 10元 → $10 is fine, 5% → 5 per cent is not
    if "digits" in (x["kind"], y["kind"]) and "weak" in (x["kind"], y["kind"]) and x["of"] != y["of"]:
        return False  # "$1" is not the one of "one good"
    return bool(x["same"] & y["same"])


def _number_residue(before: str, after: str, side: str) -> tuple[list, list]:
    """The numbers of each text that the other lacks. A number word said once more or once less is left out
    when the other text still says it of the same thing."""
    a, b = number_tokens(before, side), number_tokens(after, side)
    lost, added = list(a), list(b)
    for same in (lambda x, y: x["kind"] == y["kind"] and _same_number(x, y) and x["of"] == y["of"],
                 lambda x, y: x["kind"] == y["kind"] and _same_number(x, y), _same_number):
        for x in list(lost):
            y = next((y for y in added if same(x, y)), None)
            if y is not None:
                lost = [t for t in lost if t is not x]
                added = [t for t in added if t is not y]
    has = lambda tokens, t: any(_same_number(t, x) and (t["of"] == x["of"] or "50%" in t["same"]) for x in tokens)
    if not (_strong(lost) and _strong(added)) and not any(t["kind"] == "digits" for t in lost + added):
        lost, added = [t for t in lost if t["kind"] == "weak" or not has(b, t)], [t for t in added if t["kind"] == "weak" or not has(a, t)]
    return lost, added


def _strong(tokens: list) -> list:
    return [t for t in tokens if t["kind"] != "weak"]


def _only_two(t: dict) -> bool:
    return t["kind"] == "word" and t["same"] == {"2"}


def numbers_changed(before: str, after: str, side: str):
    """numbers_moved for numbers in digits and in words, or None. The same number in another form (two → 2,
    兩 → 二, half → 50%) is no change. A number in digits must keep its count, as in numbers_moved; a number
    word may be said once more or once less as long as the text still says it of the same thing and no other
    one comes in. A "two" / 兩 that only comes or goes ("Country A and Country B" ↔ "the two countries") is
    no change either: see twos_moved. "one firm" → "two firms" and "one" → "zero" are."""
    lost, added = _number_residue(before, after, side)
    weak = lambda tokens, value: [t for t in tokens if t["kind"] == "weak" and value in t["same"]]
    swapped = []  # one ↔ zero, where the value stands in the same place
    for x_side, y_side in ((lost, added), (added, lost)):
        for zero in weak(x_side, "0"):
            one = next((t for t in weak(y_side, "1") if t["of"] == zero["of"]), None)
            if one:
                swapped += [(id(zero), zero), (id(one), one)]
    if side == "en":  # both firms → one firm
        for x_side, y_side in ((lost, added), (added, lost)):
            both = next((t for t in weak(x_side, "2") if t["shown"].lower() == "both"), None)
            one = next((t for t in weak(y_side, "1") if both and t["of"] == both["of"]), None)
            if one:
                swapped += [(id(both), both), (id(one), one)]
    swapped = dict(swapped)
    if not (_strong(lost) and _strong(added)):
        # English says "one" of a thing on purpose; 一個 is often only "a", so there the measure word must agree.
        ones = lambda tokens, t: any(side == "en" or x["of"] == t["of"] for x in weak(tokens, "1"))
        lost = [t for t in lost if not _only_two(t) or ones(added, t)]
        added = [t for t in added if not _only_two(t) or ones(lost, t)]
    lost, added = ([t["shown"] for t in tokens if t["kind"] != "weak" or id(t) in swapped] for tokens in (lost, added))
    return {"lost": lost, "added": added} if lost or added else None


def twos_moved(before: str, after: str, side: str):
    """The "two" / 兩 a change adds or drops where numbers_changed lets it pass: a note for the teacher."""
    if numbers_changed(before, after, side):
        return None
    lost, added = ([t["shown"] for t in tokens if _only_two(t)] for tokens in _number_residue(before, after, side))
    return {"lost": lost, "added": added} if lost or added else None


def _bigrams(text: str) -> set:
    t = re.sub(r"\s+", " ", text.lower()).strip()
    out = {t[i:i + 2] for i in range(len(t) - 1)}
    if len(t) == 1:
        out.add(t)
    return out


def similarity(a: str, b: str) -> float:
    x, y = _bigrams(a), _bigrams(b)
    if not x and not y:
        return 1.0
    both = len(x & y)
    return both / (len(x) + len(y) - both)


MOVE_MARGIN = 0.15


def order_moved(before: list, after: list, sides) -> bool:
    """True when a list (options or statements) reads reordered. Combination options (every old
    text names statements, "(1) and (3) only") are short and alike, so similarity cannot tell a
    reword from a move: there, an option has moved only when the statement numbers it names change."""
    if len(before) != len(after):
        return True
    for side in sides:
        old = [plain(t[side]) for t in before]
        now = [plain(t[side]) for t in after]
        if len([o for o in old if o]) < 2:
            continue
        combos = all(not o or set_of(o) for o in old)
        for i, n in enumerate(now):
            if not n or n == old[i]:
                continue
            if combos:
                if set_of(n) != set_of(old[i]):
                    return True
                continue
            own = similarity(n, old[i])
            if any(j != i and old[j] and similarity(n, old[j]) > own + MOVE_MARGIN for j in range(len(old))):
                return True
    return False


STRIP = {
    "stem": re.compile(r"^\s*(?:Q(?:uestion)?\s*)?[0-9]{1,2}\s*[.)．、]\s*", re.I),
    "option": re.compile(r"^\s*(?:[(（][A-D][)）]|[A-D][.．)])\s*"),
    "statement": re.compile(r"^\s*[(（][1-9][)）]\s*"),
    "part": re.compile(r"^\s*(?:[(（][a-h][)）]\s*(?:[(（]" + _ROMAN_RX + r"[)）])?|[(（]" + _ROMAN_RX + r"[)）])\s*"),
}


# ---------------------------------------------------------------- diff (port of the editor's diffText)

_DIFF_CJK = re.compile(r"[㐀-鿿豈-﫿　-〿＀-￯]")


def tokens(text: str) -> list[str]:
    if _DIFF_CJK.search(text):
        return re.findall(r"[A-Za-z0-9$%.,]+|\s+|[\s\S]", text)
    return re.findall(r"\S+\s*|\s+", text)


def diff_text(before: str, after: str) -> list[dict]:
    a, b = tokens(before), tokens(after)
    if len(a) * len(b) > 250_000:
        return [p for p in ({"text": before, "op": "del"}, {"text": after, "op": "ins"}) if p["text"]]
    dp = [[0] * (len(b) + 1) for _ in range(len(a) + 1)]
    for i in range(len(a) - 1, -1, -1):
        for j in range(len(b) - 1, -1, -1):
            dp[i][j] = dp[i + 1][j + 1] + 1 if a[i] == b[j] else max(dp[i + 1][j], dp[i][j + 1])
    out: list[dict] = []

    def push(text, op):
        if out and out[-1]["op"] == op:
            out[-1]["text"] += text
        else:
            out.append({"text": text, "op": op})
    i = j = 0
    while i < len(a) and j < len(b):
        if a[i] == b[j]:
            push(a[i], "same"); i += 1; j += 1
        elif dp[i + 1][j] >= dp[i][j + 1]:
            push(a[i], "del"); i += 1
        else:
            push(b[j], "ins"); j += 1
    while i < len(a):
        push(a[i], "del"); i += 1
    while j < len(b):
        push(b[j], "ins"); j += 1
    return out


def diff_line(before: str, after: str) -> str:
    """'~~old~~ → new; ~~x~~ → y': the changed stretches only."""
    parts = []
    for p in diff_text(before, after):  # whitespace-only "same" between two changes joins them
        if parts and len(parts) >= 2 and p["op"] != "same" and parts[-1]["op"] == "same" and not parts[-1]["text"].strip() \
                and parts[-2]["op"] != "same":
            gap = parts.pop()["text"]
            for q in parts[::-1]:
                if q["op"] == "same":
                    break
                q["text"] += gap
        if parts and parts[-1]["op"] == p["op"]:
            parts[-1] = {"op": p["op"], "text": parts[-1]["text"] + p["text"]}
        else:
            parts.append(dict(p))
    out, k = [], 0
    while k < len(parts):
        p = parts[k]
        if p["op"] == "same":
            k += 1
            continue
        dele = p["text"] if p["op"] == "del" else ""
        ins = p["text"] if p["op"] == "ins" else ""
        if p["op"] == "del" and k + 1 < len(parts) and parts[k + 1]["op"] == "ins":
            ins = parts[k + 1]["text"]
            k += 1
        k += 1
        d, n = dele.strip(), ins.strip()
        if d == n:
            continue
        out.append(f"~~{d}~~ → {n}" if d and n else (f"~~{d}~~" if d else f"+ {n}"))
    return "; ".join(out)


# ---------------------------------------------------------------- EDB terms (the skill's check, on the editor's glossary data)

ZH_STRIP = re.compile(r"[\s 　「」《》『』\"“”]")
ZH_CHAR_FOLD = {"户": "戶", "週": "周", "鉤": "鈎", "捆": "綑", "託": "托", "綫": "線", "爲": "為", "凈": "淨", "着": "著",
                "甦": "蘇", "賬": "帳", "︰": "：", "﹔": "；", "（": "(", "）": ")"}
ZH_PHRASE_FOLD = [("部分", "部份"), ("係數", "系數")]


def fold_zh(text: str) -> tuple[str, list[int]]:
    chars, mp = [], []
    for i, c in enumerate(text):
        if ZH_STRIP.match(c):
            continue
        chars.append(ZH_CHAR_FOLD.get(c, c))
        mp.append(i)
    folded = "".join(chars)
    for a, b in ZH_PHRASE_FOLD:
        folded = folded.replace(a, b)
    return folded, mp


def fold_en_token(token: str) -> str:
    t = token.lower().replace("’", "'")
    t = re.sub(r"'s$|'$", "", t)
    t = re.sub(r"^(cris|analys)es$", r"\1is", t)
    t = re.sub(r"is(e|ed|es|er|ers|ing|ation|ations)$", r"iz\1", t)
    t = re.sub(r"^(labo|behavio|neighbo|favo|colo)ur", r"\1r", t)
    for a, b in (("^centre", "center"), ("^licence", "license"), ("^cheque", "check"), ("^programme", "program"),
                 ("^judgement", "judgment"), ("yse$", "yze")):
        t = re.sub(a, b, t)
    return t


def singular(t: str) -> str:
    if re.search(r"(ss|us|is|ics|ous)$", t) or len(t) < 4:
        return t
    if t == "indices":
        return "index"
    if t.endswith("theses"):
        return t[:-2] + "is"
    if re.search(r"[^aeiou]ies$", t):
        return t[:-3] + "y"
    if re.search(r"(ss|ch|sh|x|zz)es$", t):
        return t[:-2]
    return t[:-1] if t.endswith("s") else t


_EN_TOKEN = re.compile(r"[A-Za-z]+(?:['’][A-Za-z]+)?")
_TERMS: dict = {}


def _term_index():
    if not _TERMS:
        entries = data("edb-terms.json")["entries"]
        en: dict = {}
        zh: dict = {}
        for idx, e in enumerate(entries):
            if e.get("tier") != "core":
                continue
            for form in e["forms"]:
                toks = tuple(singular(fold_en_token(t)) for t in _EN_TOKEN.findall(form))
                if toks:
                    en.setdefault(toks[0], set()).add((toks, idx))
            for r in e["zh"]:
                f, _ = fold_zh(r)
                if len(f) >= 2:
                    zh.setdefault(f[0], {}).setdefault(f, set()).add(idx)
        _TERMS["en"] = {k: sorted(v, key=lambda x: -len(x[0])) for k, v in en.items()}
        _TERMS["zh"] = {k: sorted(v.items(), key=lambda x: -len(x[0])) for k, v in zh.items()}
        _TERMS["entries"] = entries
    return _TERMS


def terms_en(text: str) -> list[dict]:
    """EDB glossary terms in an English text: leftmost-longest, whole words."""
    idx = _term_index()
    toks = [(m.group(0), m.start(), m.end()) for m in _EN_TOKEN.finditer(plain(text))]
    keys = [singular(fold_en_token(t[0])) for t in toks]
    src = plain(text)
    out, i = [], 0
    while i < len(toks):
        hit = None
        for form, e in idx["en"].get(keys[i], []):
            n = len(form)
            if tuple(keys[i:i + n]) == form and all(
                    len(src[toks[k][2]:toks[k + 1][1]]) <= 3 and re.fullmatch(r"['’]?[\s \-‐–]*", src[toks[k][2]:toks[k + 1][1]])
                    for k in range(i, i + n - 1)):
                hit = (n, e)
                break
        if hit:
            e = idx["entries"][hit[1]]
            out.append({"en": e["en"], "text": src[toks[i][1]:toks[i + hit[0] - 1][2]], "zh": e["preferred"]})
            i += hit[0]
        else:
            i += 1
    return out


def zh_hits(folded: str) -> list[tuple[int, int, str]]:
    idx = _term_index()
    out, i = [], 0
    while i < len(folded):
        for form, _ in idx["zh"].get(folded[i], []):
            if folded.startswith(form, i):
                out.append((i, i + len(form), form))
                i += len(form)
                break
        else:
            i += 1
    return out


def terms_zh(text: str) -> list[dict]:
    """EDB glossary renderings in a Chinese text (folded: spaces and quote marks ignored), leftmost-longest."""
    idx = _term_index()
    folded, _ = fold_zh(plain(text))
    out = []
    for _, _, form in zh_hits(folded):
        ids = next(v for f, v in idx["zh"][form[0]] if f == form)
        out.append({"zh": form, "en": " / ".join(idx["entries"][k]["en"] for k in sorted(ids))})
    return out


def lost_terms(before: str, after: str, side: str) -> list[str]:
    """EDB terms of `before` that `after` no longer has anywhere (also not inside a longer term:
    消費者 is kept by 消費者盈餘). Each repeat counts."""
    if side == "zh":
        folded, _ = fold_zh(plain(after))
        out = []
        for t in terms_zh(before):
            if folded.count(t["zh"]) < sum(1 for x in terms_zh(before) if x["zh"] == t["zh"]) and t["zh"] not in out:
                out.append(t["zh"])
        return out
    idx = _term_index()
    keys = [singular(fold_en_token(t)) for t in _EN_TOKEN.findall(plain(after))]
    have = lambda form: any(tuple(keys[i:i + len(form)]) == form for i in range(len(keys)))
    out = []
    for t in terms_en(before):
        forms = [f for k, lst in idx["en"].items() for f, e in lst if idx["entries"][e]["en"] == t["en"]]
        if not any(have(f) for f in forms) and t["en"] not in out:
            out.append(t["en"])
    return out


def hk_forms(text: str) -> list[dict]:
    """Non-Hong-Kong forms of EDB terms in a Chinese text (the editor's deny list, 'wrong' rows),
    never inside a longer glossary term (公共財 in 公共財產) and never the reversal rows."""
    folded, _ = fold_zh(plain(text))
    hosts = zh_hits(folded)
    by_en = {e["en"]: e for e in data("edb-terms.json")["entries"]}
    out, seen = [], set()
    rows = [r for r in style_data()["deny"] if r["kind"] == "wrong" and not r.get("reversal")]
    found = []
    for r in rows:
        for form in r["forms"]:
            f, _ = fold_zh(form)
            start = folded.find(f)
            while start >= 0:
                end = start + len(f)
                hosted = any(h[0] <= start and h[1] >= end and h[1] - h[0] > end - start for h in hosts)
                if not hosted:
                    found.append((start, end, form, r))
                start = folded.find(f, start + 1)
    found.sort(key=lambda x: (-(x[1] - x[0]), x[0]))
    taken = []
    for s, e, form, r in found:
        if any(s < t[1] and e > t[0] for t in taken):
            continue
        taken.append((s, e))
        fix = r.get("fix") or by_en.get(r["en"], {}).get("preferred", "")
        if form not in seen and fix:
            seen.add(form)
            out.append({"form": form, "fix": fix, "en": r["en"]})
    return out


# A whole number written with 元 ("3 000 000元", "5 元"): HKDSE 中文 papers write "$3 000 000",
# "$5". Not 百萬元／億元 (a scale word sits before 元: the house style's own form), not 港元／美元
# (a word sits before 元), and not an amount after 人民幣 or another currency's name.
DOLLAR_LOST = re.compile(r"(?<![\d$.,])(\d{1,3}(?:[ ,]\d{3})+|\d+)(\.\d+)?\s?元")
OTHER_CURRENCY = re.compile(r"(?:人民幣|港幣|美金|澳門幣|台幣|日圓|歐羅)\s*$")


def dollars_lost(text: str) -> list[dict]:
    """Whole-number amounts in a Chinese text written with 元 where the papers keep "$" (the
    editor's translation check asks the same of a translation; the skill on any 中文 text)."""
    folded = fold_width(plain(text))
    out, seen = [], set()
    for m in DOLLAR_LOST.finditer(folded):
        if folded[:m.start()].rstrip().endswith("$") or OTHER_CURRENCY.search(folded[:m.start()]):
            continue
        number = m.group(1) + (m.group(2) or "")
        form = m.group(0)
        if form not in seen:
            seen.add(form)
            out.append({"form": form, "fix": "$" + number})
    return out


def dollars_lost_of(q: dict, over: dict | None) -> list[dict]:
    return dollars_lost("\n".join(all_texts(q, over, "zh"))) if "zh" in q["sides"] else []


# ---------------------------------------------------------------- blanks written as spaces (port of the editor's spacesAsBlanks)

SPACED_BLANK = re.compile(r"(?:[ \u00a0]|&nbsp;){4,}")
WORDISH = re.compile(r"[^\W_]")


def _is_cjk(ch: str) -> bool:
    return bool(re.match(r"[\u2e80-\u9fff\uf900-\ufaff\uff00-\uffef]", ch))  # the editor's isCjk


def spaces_as_blanks(text: str, blank: str = "________") -> str:
    """A blank an AI wrote as spaces ("the product is            ."): four or more spaces in a row
    (no-break ones too) are the blank it meant, so it stays a blank and is not tidied away.
    English keeps a space between a word and the blank; 中文 none."""
    def one(m):
        before = text[m.start() - 1] if m.start() > 0 else ""
        after = text[m.end()] if m.end() < len(text) else ""
        lead = " " if before and (WORDISH.match(before) or before == ">") and not _is_cjk(before) else ""
        trail = " " if after and (WORDISH.match(after) or after == "<") and not _is_cjk(after) else ""
        return f"{lead}{blank}{trail}"
    return SPACED_BLANK.sub(one, text)


# ---------------------------------------------------------------- tidy (light: the editor's studio tidy does more)

def tidy(text: str, side: str) -> str:
    """中文: Simplified characters to Traditional (the editor's list) and half-width ，？：；！ to full-width
    beside Chinese characters. English: as written."""
    t = text.strip()
    if side != "zh":
        return t
    t = to_traditional(t)
    full = {",": "，", "?": "？", ":": "：", ";": "；", "!": "！"}
    t = re.sub(r"(?<=[㐀-鿿])\s*([,?:;!])\s*|\s*([,?:;!])\s*(?=[㐀-鿿])", lambda m: full[m.group(1) or m.group(2)], t)
    t = re.sub(r"(?<=[㐀-鿿])\.(?![0-9])(?=\s|\Z)", "。", t)
    return t


# ---------------------------------------------------------------- review

def load_changes(path) -> list[dict]:
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    items = raw.get("items", raw) if isinstance(raw, dict) else raw
    out = []
    for item in items if isinstance(items, list) else []:
        if not isinstance(item, dict) or not isinstance(item.get("q"), (str, int)):
            continue
        fields = []
        for f in item.get("fields") or []:
            if not isinstance(f, dict) or not isinstance(f.get("id"), str):
                continue
            why = f.get("why")
            why = why if isinstance(why, dict) else {"en": why or "", "zh": ""}
            fields.append({"id": f["id"].strip(), "en": str(f.get("en") or ""), "zh": str(f.get("zh") or ""),
                           "why": {"en": str(why.get("en") or "").strip()[:240], "zh": str(why.get("zh") or "").strip()[:240]}})
        out.append({"q": str(item["q"]).strip(), "answer": str(item.get("answer") or "").strip().upper(), "fields": fields})
    return out


_nk = lambda k: re.sub(r"\s+", "", str(k).lower())


def _bold(text: str) -> list[str]:
    return re.findall(r"\*\*([^*\n]+)\*\*", text)


def changes_of(q: dict, item: dict) -> tuple[list[dict], list[dict]]:
    """A question's changes from its reply item, guarded as the editor guards them, plus the skill's notes.
    Returns (changes, ignored): ignored = ids not in the question, sides the text did not have."""
    field_by = {_nk(f["key"]): f for f in q["fields"]}
    changes, ignored, seen = [], [], set()
    for raw in item["fields"]:
        field = field_by.get(_nk(raw["id"]))
        if not field:
            ignored.append({"id": "own.unknownField", "params": {"id": raw["id"]}})
            continue
        if field["key"] in seen:
            continue
        seen.add(field["key"])
        after = dict(field["text"])
        sides, notes = [], []
        for side in SIDES:
            new = raw[side]
            if not new.strip():
                continue
            if side not in q["sides"] or not field["text"][side].strip():
                ignored.append({"id": "own.sideAdded", "params": {"side": side}, "field": field["key"]})
                continue
            old = field["text"][side]
            strip = STRIP[field["kind"]]
            stripped = new.strip() if strip.search(plain(old)) else strip.sub("", new.strip())
            if stripped != new.strip():
                notes.append({"id": "own.label", "params": {"label": new.strip()[:len(new.strip()) - len(stripped)].strip()}})
            if is_lq(q):  # the part's own marks, printed beside it, are not part of its text
                own = field.get("marks") if field["kind"] == "part" else (q["marks"] if not q["parts"] else None)
                m = MARKS_END.search(stripped)
                if m and own is not None and int(m.group(1)) == own and not MARKS_END.search(plain(old)):
                    notes.append({"id": "own.label", "params": {"label": m.group(0).strip()}})
                    stripped = stripped[:m.start()].rstrip()
            runs = tidy(spaces_as_blanks(stripped), side)
            if runs == old.strip():
                continue
            after[side] = runs
            sides.append(side)
        if not sides:
            continue
        change = {"id": field["key"], "q": q["q"], "kind": field["kind"], "before": field["text"], "after": after,
                  "sides": sides, "why": raw["why"], "notes": notes}
        if is_lq(q):
            lq_guards(change, sides)
        for side in sides:
            moved = numbers_changed(field["text"][side], after[side], side)
            if moved and "blocked" not in change:
                change["blocked"] = {"reason": "numbers",
                                     "detail": " ".join([f"−{n}" for n in moved["lost"]] + [f"+{n}" for n in moved["added"]])}
                break
        for side in sides:  # the skill's own notes (shown, never a block)
            b, a = field["text"][side], after[side]
            nb, na = len(BLANK.findall(b)), len(BLANK.findall(a))
            if nb != na:
                notes.append({"id": "own.blanks", "params": {"side": side, "before": nb, "after": na}})
            if [w for w in _bold(b) if w.strip().upper() not in [x.strip().upper() for x in _bold(a)]]:
                notes.append({"id": "own.bold", "params": {"side": side, "before": " ".join(_bold(b)) or "—",
                                                            "after": " ".join(_bold(a)) or "—"}})
            two = twos_moved(b, a, side) if "blocked" not in change else None
            if two:
                notes.append({"id": "own.twoMoved", "params": {"side": side, "detail": " ".join([f"−{n}" for n in two["lost"]] + [f"+{n}" for n in two["added"]])}})
            for term in ([] if is_lq(q) else lost_terms(b, a, side)):  # a long question blocks instead (lq_guards)
                notes.append({"id": "own.termLost", "params": {"side": side, "term": term}})
            if side == "zh":
                had = {h["form"] for h in hk_forms(b)}
                for h in hk_forms(a):
                    if h["form"] not in had:
                        notes.append({"id": "own.termHK", "params": {"form": h["form"], "fix": h["fix"]}})
                lost = {d["form"] for d in dollars_lost(b)}
                for d in dollars_lost(a):
                    if d["form"] not in lost:
                        notes.append({"id": "own.dollarLost", "params": {"form": d["form"], "fix": d["fix"]}})
        changes.append(change)

    def list_moved(kind):
        lst = [f for f in q["fields"] if f["kind"] == kind]
        now = [next((c["after"] for c in changes if c["id"] == f["key"]), f["text"]) for f in lst]
        return order_moved([f["text"] for f in lst], now, q["sides"])
    for kind in ("option", "statement"):
        if list_moved(kind):
            for c in changes:
                if c["kind"] == kind and "blocked" not in c:
                    c["blocked"] = {"reason": "order", "detail": ""}
    if item["answer"] and re.fullmatch(r"[A-H]", item["answer"]) and q["answer"] and item["answer"] != q["answer"]:
        for c in changes:
            c["blocked"] = {"reason": "key", "detail": f"{q['answer']} → {item['answer']}"}
    return changes, ignored


def _multiset_moved(before: list[str], after: list[str]) -> str:
    lost = list(before)
    added = []
    for x in after:
        if x in lost:
            lost.remove(x)
        else:
            added.append(x)
    return " ".join([f"−{x}" for x in lost] + [f"+{x}" for x in added])


def lq_guards(change: dict, sides) -> None:
    """A long question's guards, before the numbers guard: the marks printed in the text, the part labels
    it names ("in (a)", "(b)(i)"), the command words (Explain why …, Calculate …), the number of points
    asked (ONE, TWO …) and its EDB terms never change. Sets change["blocked"]."""
    for side in sides:
        b, a = plain(change["before"][side]), plain(change["after"][side])
        form = lambda m: fold_width(re.sub(r"\s+", " ", m.group(0))).replace("( ", "(").replace(" )", ")")
        moved = _multiset_moved([form(m) for m in MARKS_RX.finditer(b)], [form(m) for m in MARKS_RX.finditer(a)])
        if moved:
            change["blocked"] = {"reason": "marks", "detail": moved}
            return
        moved = _multiset_moved([f"({m.group(1)})" for m in PART_REF.finditer(b)], [f"({m.group(1)})" for m in PART_REF.finditer(a)])
        if moved:
            change["blocked"] = {"reason": "labels", "detail": moved}
            return
        cb, ca = commands_of(b, side, fine=True), commands_of(a, side, fine=True)
        if not cb and ca:  # no command the papers use before ("To what extent …"): the teacher checks the new one
            change["notes"].append({"id": "own.commandAdded", "params": {"commands": [c.split("/")[0] for c in ca]}})
        elif cb != ca:
            name = lambda cs: ", ".join(command_name(c, side) for c in cs) or "—"
            change["blocked"] = {"reason": "command", "detail": f"{name(cb)} → {name(ca)}"}
            return
        nb, na = sorted(count_words(b, side)), sorted(count_words(a, side))
        points = POINTS if side == "en" else ZH_POINTS
        if sorted(points[n] for n in nb) != sorted(points[n] for n in na):  # 兩個 → 二個 asks the same
            change["blocked"] = {"reason": "count", "detail": f"{' '.join(nb) or '—'} → {' '.join(na) or '—'}"}
            return
    for side in sides:
        lost = lost_terms(change["before"][side], change["after"][side], side)
        if lost:
            change["blocked"] = {"reason": "terms", "detail": "、".join(lost) if side == "zh" else ", ".join(lost)}
            return


def review(questions: list[dict], items: list[dict]) -> list[dict]:
    by_key = {_nk(i["q"]).lstrip("q"): i for i in items}
    results = []
    for q in questions:
        item = by_key.get(_nk(q["key"]).lstrip("q"))
        changes, ignored = changes_of(q, item) if item else ([], [])
        offered = {c["id"]: c["after"] for c in changes if "blocked" not in c}
        results.append({"q": q["q"], "key": q["key"], "sides": q["sides"], "changes": changes, "ignored": ignored,
                        "styleBefore": findings(q), "styleAfter": findings(q, offered),
                        "termsBefore": hk_forms_of(q, None), "termsAfter": hk_forms_of(q, offered),
                        "moneyBefore": dollars_lost_of(q, None), "moneyAfter": dollars_lost_of(q, offered)})
    return results


def hk_forms_of(q: dict, over: dict | None) -> list[dict]:
    return hk_forms("\n".join(all_texts(q, over, "zh")))


# ---------------------------------------------------------------- output

def paper_lang(questions: list[dict]) -> str:
    has = {s for q in questions for s in q["sides"]}
    return "zh" if has == {"zh"} else "en"


def where(q: dict, key: str, kind: str, lang: str) -> str:
    u = UI[lang]
    tail = key.split(".", 1)[1]
    if kind == "stem":
        n = int(tail[4:])
        part = u["stem"] + (f" {n}" if sum(1 for f in q["fields"] if f["kind"] == "stem") > 1 else "")
    elif kind == "statement":
        part = fill(u["statement"], n=tail[1:])
    elif kind == "part":
        label, _, n = tail.partition(".")
        part = fill(u["part"], label=show_label(label)) + (f" · {fill(u['partText'], n=n)}" if n else "")
    else:
        part = fill(u["option"], letter=tail)
    return f"{fill(u['question'], q=q['q'])} · {part}"


def block_text(c: dict, lang: str) -> str:
    b = c["blocked"]
    if b["reason"] == "numbers":
        return fill(OWN_WORDS[lang]["blockedNumbers"], detail=b["detail"])
    if b["reason"] == "order":
        return OWN_WORDS[lang]["blockedOrder"]
    if b["reason"] in ("marks", "labels", "terms", "command", "count"):
        return fill(OWN_WORDS[lang]["blocked" + b["reason"].capitalize()], detail=b["detail"])
    return fill(OWN_WORDS[lang]["blockedKey"], detail=b["detail"])


def check_report(questions: list[dict], lang: str) -> str:
    u = UI[lang]
    lines = []
    for q in questions:
        found = findings(q)
        hk = hk_forms_of(q, None)
        notes = ([finding_text(f, lang) for f in found] + [fill(OWN_WORDS[lang]["termHK"], **h) for h in hk]
                 + [fill(OWN_WORDS[lang]["dollarLost"], **d) for d in dollars_lost_of(q, None)])
        lines.append(f"**{fill(u['question'], q=q['q'])}**")
        lines += [f"- {n}" for n in notes] if notes else [f"- {u['clean']}"]
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def terms_report(questions: list[dict], lang: str) -> str:
    u = UI[lang]
    lines = []
    for q in questions:
        found = []
        for side in q["sides"]:
            texts = "\n".join(all_texts(q, None, side))
            if side == "en":
                found += [f"{t['text']} ({t['zh']})" for t in terms_en(texts)]
            else:
                found += [f"{t['zh']} ({t['en']})" for t in terms_zh(texts)]
        uniq = list(dict.fromkeys(found))
        lines.append(f"{fill(u['question'], q=q['q'])} · {u['terms']}: {', '.join(uniq) if uniq else u['none']}")
    return "\n".join(lines) + "\n"


def review_report(questions: list[dict], results: list[dict], lang: str) -> str:
    u = UI[lang]
    qmap = {q["key"]: q for q in questions}
    changes = [c for r in results for c in r["changes"]]
    blocked = [c for c in changes if "blocked" in c]
    before = sum(len(r["styleBefore"]) + len(r["termsBefore"]) + len(r["moneyBefore"]) for r in results)
    after = sum(len(r["styleAfter"]) + len(r["termsAfter"]) + len(r["moneyAfter"]) for r in results)
    head = [fill(u["summary"], changes=len(changes) - len(blocked), questions=len({c["q"] for c in changes if "blocked" not in c}))]
    if before != after:
        head.append(fill(u["styleNotes"], before=before, after=after))
    if blocked:
        head.append(fill(u["blockedCount"], n=len(blocked)))
    lines = [" · ".join(head), ""]
    n = 0
    for r in results:
        q = qmap[r["key"]]
        for c in r["changes"]:
            n += 1
            status = u["blocked"] if "blocked" in c else u["offered"]
            lines.append(f"**{n}. {where(q, c['id'], c['kind'], lang)}** · {status} · `{c['id']}`")
            for side in c["sides"]:
                tag = f" ({u[side]})" if len(q["sides"]) > 1 else ""
                lines.append(f"- {u['before']}{tag}: {c['before'][side]}")
                lines.append(f"- {u['after']}{tag}: {c['after'][side]}")
                lines.append(f"- {u['changed']}{tag}: {diff_line(c['before'][side], c['after'][side])}")
            why = (c["why"].get(lang) or c["why"].get("en" if lang == "zh" else "zh") or "").strip()
            if why:
                lines.append(f"- {u['why']}: {why}")
            if "blocked" in c:
                lines.append(f"- **{block_text(c, lang)}**")
            for note in c["notes"]:
                lines.append(f"- {u['notes']}: {finding_text(note, lang)}")
            lines.append("")
        left = ([finding_text(f, lang) for f in r["styleAfter"]] + [fill(OWN_WORDS[lang]["termHK"], **h) for h in r["termsAfter"]]
                + [fill(OWN_WORDS[lang]["dollarLost"], **d) for d in r["moneyAfter"]])
        if r["changes"] and left:
            lines.append(f"{fill(u['question'], q=q['q'])} · {u['notes']}: " + " ".join(left))
            lines.append("")
        for ig in r["ignored"]:
            lines.append(f"({fill(u['question'], q=q['q'])}: {finding_text(ig, lang)})")
    return "\n".join(lines).rstrip() + "\n"


def review_html(questions: list[dict], results: list[dict], lang: str) -> str:
    """A page a teacher can open: each change with the words taken out (red) and put in (green)."""
    u = UI[lang]
    qmap = {q["key"]: q for q in questions}
    esc = html.escape
    body = []
    n = 0
    for r in results:
        q = qmap[r["key"]]
        for c in r["changes"]:
            n += 1
            cls = "card blocked" if "blocked" in c else "card"
            rows = []
            for side in c["sides"]:
                parts = "".join(
                    f"<del>{esc(p['text'])}</del>" if p["op"] == "del" else f"<ins>{esc(p['text'])}</ins>" if p["op"] == "ins" else esc(p["text"])
                    for p in diff_text(c["before"][side], c["after"][side]))
                rows.append(f"<p class='diff'>{parts}</p>")
            why = (c["why"].get(lang) or c["why"].get("en") or "").strip()
            extra = [f"<p class='why'>{esc(u['why'])}: {esc(why)}</p>"] if why else []
            if "blocked" in c:
                extra.append(f"<p class='stop'>{esc(block_text(c, lang))}</p>")
            extra += [f"<p class='note'>{esc(finding_text(x, lang))}</p>" for x in c["notes"]]
            body.append(f"<section class='{cls}'><h2>{n}. {esc(where(q, c['id'], c['kind'], lang))}</h2>{''.join(rows)}{''.join(extra)}</section>")
    title = "Improve wording · HKDSE style" if lang == "en" else "改善措辭 · HKDSE 風格"
    return ("<!doctype html><html lang='" + ("zh-Hant-HK" if lang == "zh" else "en") + "'><meta charset='utf-8'>"
            f"<title>{title}</title><style>body{{font:16px/1.6 system-ui,'PingFang HK','Microsoft JhengHei',sans-serif;"
            "max-width:820px;margin:2rem auto;padding:0 1rem;color:#222}h2{font-size:1rem;margin:0 0 .4rem}"
            ".card{border:1px solid #ddd;border-radius:8px;padding:.8rem 1rem;margin:.8rem 0}.blocked{background:#fff6f5}"
            "del{background:#fde2e1;color:#8a1c1c}ins{background:#dcf5e3;color:#14532d;text-decoration:none}"
            ".why{color:#444}.stop{color:#a11;font-weight:600}.note{color:#7a5a00}</style>"
            f"<h1>{title}</h1>{''.join(body)}</html>\n")


def apply_changes(questions: list[dict], results: list[dict], only=None, skip=None) -> tuple[list[dict], int, int]:
    """The questions with the offered changes in place (blocked ones never). `only`/`skip`: change ids."""
    pick = {_nk(x) for x in only} if only else None
    drop = {_nk(x) for x in skip or []}
    applied = skipped = 0
    out = []
    for q, r in zip(questions, results):
        over = {}
        for c in r["changes"]:
            if "blocked" in c or (pick is not None and _nk(c["id"]) not in pick) or _nk(c["id"]) in drop:
                skipped += 1
                continue
            over[c["id"]] = c["after"]
            applied += 1
        out.append(to_json_question(q, over))
    return out, applied, skipped


def _flat(t: dict):
    filled = [s for s in SIDES if t[s]]
    return t[filled[0]] if len(filled) == 1 else {s: t[s] for s in SIDES}


def to_json_question(q: dict, over: dict | None = None) -> dict:
    over = over or {}
    get = lambda f: over.get(f["key"], f["text"])
    stem, n = [], 0
    stem_fields = [f for f in q["fields"] if f["kind"] == "stem"]
    for b in q["blocks"]:
        if "text" in b:
            stem.append(_flat(get(stem_fields[n])))
            n += 1
        else:
            stem.append({"table": [[_flat(c) for c in row] for row in b["table"]]})
    out = {"q": q["q"], "stem": stem}
    if is_lq(q):
        out["parts"] = []
        for p in q["parts"]:
            texts = [_flat(over.get(b["key"], b["text"])) if "text" in b else {"table": [[_flat(c) for c in row] for row in b["table"]]}
                     for b in p["blocks"]]
            out["parts"].append({"label": p["label"], "text": texts[0] if len(texts) == 1 else texts,
                                 **({"marks": p["marks"]} if p["marks"] is not None else {})})
        if q["marks"] is not None:
            out["marks"] = q["marks"]
        return out
    st = [_flat(get(f)) for f in q["fields"] if f["kind"] == "statement"]
    if st:
        out["statements"] = st
    out["options"] = [_flat(get(f)) for f in q["fields"] if f["kind"] == "option"]
    if q["answer"]:
        out["answer"] = q["answer"]
    return out


def paper_md(questions: list[dict], sides=None) -> str:
    """The questions as a paper: number, stem, statements (1)…, options A.…, per language."""
    lines = []
    sides = sides or [s for s in SIDES if any(s in q["sides"] for q in questions)]
    for side in sides:
        for q in questions:
            if side not in q["sides"]:
                continue
            first = True
            n = 0
            stem_fields = [f for f in q["fields"] if f["kind"] == "stem"]
            for b in q["blocks"]:
                if "text" in b:
                    text = stem_fields[n]["text"][side]
                    n += 1
                    text = text.replace("\n", "\n   ")
                    lines.append(f"{q['q']}. {text}" if first else f"   {text}")
                    first = False
                else:
                    lines += _table_md(b["table"], side)
            if is_lq(q):
                part_lines = _lq_part_lines(q, side)
                if first:  # no stem: the first part sits on the number's line, as the papers print it
                    lines.append(f"{q['q']}. {part_lines.pop(0).strip()}" if part_lines else f"{q['q']}.")
                lines += part_lines
                lines.append("")
                continue
            for i, s in enumerate(q["statements"]):
                lines.append(f"   ({i + 1}) {s[side]}")
            for i, o in enumerate(q["options"]):
                lines.append(f"   {option_letter(i)}. {o[side]}")
            lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def _table_md(rows, side: str) -> list[str]:
    return ["", "   | " + " | ".join(c[side] for c in rows[0]) + " |", "   |" + "---|" * len(rows[0]),
            *("   | " + " | ".join(c[side] for c in row) + " |" for row in rows[1:]), ""] if rows else []


def marks_text(n, side: str) -> str:
    """"(3 marks)", "(1 mark)", "(3分)": the forms HKDSE Paper 2 prints."""
    if side == "zh":
        return f"({n}分)"
    return f"({n} mark)" if n == 1 else f"({n} marks)"


def _lq_part_lines(q: dict, side: str) -> list[str]:
    labels = {p["label"] for p in q["parts"]}
    out = []
    if not q["parts"] and q["marks"] is not None:
        out.append(f"   {marks_text(q['marks'], side)}")
    for p in q["parts"]:
        label = p["label"]
        nested = "(" in label and label[:1] in labels
        shown = label[label.index("("):] if nested else show_label(label)
        texts = [i for i, b in enumerate(p["blocks"]) if "text" in b]
        for i, b in enumerate(p["blocks"]):
            if "table" in b:
                out += _table_md(b["table"], side)
                continue
            text = " ".join(x for x in [shown if i == texts[0] else "", b["text"][side].replace("\n", " ")] if x)
            if p["marks"] is not None and i == texts[-1]:
                text += ("" if side == "zh" else " ") + marks_text(p["marks"], side)
            out.append(("      " if nested else "   ") + text)
    if q["parts"] and q["marks"] is not None:
        out.append(f"   {marks_text(q['marks'], side)}")
    return out


# ---------------------------------------------------------------- read (questions out of a paper)

Q_START = re.compile(r"^\s*(?:Q(?:uestion)?\s*)?([0-9]{1,2})\s*[.)．、]\s*(.*)$", re.I)
OPT = re.compile(r"^\s*(?:[(（]([A-Z])[)）]|([A-Z])([.．)]))\s*(.*)$")  # past D only where _is_option says so
STMT = re.compile(r"^\s*[(（]([1-9])[)）]\s*(.*)$")
ANS = re.compile(r"^\s*(?:answer|ans|key|答案)\s*[:：]?\s*\(?([A-Z])\)?\s*$", re.I)
INLINE_OPT = re.compile(r"(\s{2,})(?=(?:[(（][B-Z][)）]|[B-Z][.．)])\s)")
PART_LINE = re.compile(r"^\s*(?:[(（]\s*([a-h])\s*[)）]\s*(?:[(（]\s*(" + _ROMAN_RX + r")\s*[)）])?|[(（]\s*(" + _ROMAN_RX + r")\s*[)）])\s*(.*)$")


def _ends(text: str) -> bool:
    return bool(re.search(r"[.?!:。？！：；]\s*$|_{3,}\s*$", text))


def _option_style(m) -> tuple:
    """How an option's letter is printed: "(E)", "E." or "E)", and whether its text is on the same line."""
    return bool(m.group(1)), m.group(3) == ")", bool(m.group(4))


def _is_option(m, seen: list, gap: str = "") -> bool:
    """Is this letter an option's? A to D always. A later letter only when the question was read with too
    many options, not when option D's text wraps at "E.U." or "(E)": it follows the letter before it, in
    the last option's style, or it is an E that opens a second column beside an option.
    `seen`: the (letter, style) of the question's options so far; `gap`: the spaces before it on its line."""
    letter = m.group(1) or m.group(2)
    if letter <= "D":
        return True
    abbreviation = m.group(3) and m.end(3) == m.start(4) and re.match(r"[A-Z][.．]", m.group(4))  # "E.U."
    if not seen or _option_style(m) != seen[-1][1] or abbreviation:
        return False
    if gap and not seen[-1][1][2]:
        return False  # "(B)  (E)": the letter is the text of option B
    column = letter == "E" and (len(gap) > 2 or "\t" in gap)
    return column or chr(ord(letter) - 1) in [s[0] for s in seen]


def parse_text(text: str) -> list[dict]:
    """Numbered MC questions out of plain text: stem lines, (1) statements, A–D options, 'Answer: C'.
    Options lettered past D (a question read wrongly) are kept apart too, for misread() to warn about.
    A line ending without a stop runs on into the next one (a wrapped line); '|' rows make a table.
    Long questions too: no options, but parts "(a)", "(b)(i)", "(ii)" and marks "(3 marks)" / "(3分)".
    A table under a part belongs to that part, with the lines after it (a list of texts and tables)."""
    qs, cur, table = [], None, None
    last = None  # where a continuation line goes: ('stem', i) / ('st', i) / ('opt', i) / ('part', i)

    def add_line(kind, line):
        nonlocal last
        target = {"stem": cur["stem"], "st": cur["statements"], "opt": cur["options"]}[kind]
        if last and last[0] == kind and target and not _ends(target[-1]) and kind == "stem":
            sep = "" if side_of(target[-1] + line) == "zh" else " "
            target[-1] = target[-1].rstrip() + sep + line.strip()
        else:
            target.append(line.strip())
        last = (kind, len(target) - 1)

    def add_part(m):
        nonlocal last
        letter, roman = m.group(1) or "", m.group(2) or m.group(3) or ""
        parent = cur["parts"][-1]["label"] if cur["parts"] else ""
        cur["parts"].append({"label": part_label(letter + roman, parent), "text": [m.group(4).strip()]})
        last = ("part", len(cur["parts"]) - 1)

    for raw in text.splitlines():
        line = raw.rstrip()
        if not line.strip():
            table = None
            last = None if not cur or not (cur["stem"] or cur["parts"]) else last
            if last and last[0] == "stem":
                last = ("stem-break", 0)
            continue
        if cur is not None and "|" in line and is_table_line(line):
            if re.fullmatch(r"\s*\|?\s*:?-{2,}.*", line):
                continue
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if table is None:
                table = []
                in_part = bool(cur["parts"]) and not cur["options"]
                (cur["parts"][-1]["text"] if in_part else cur["stem"]).append({"table": table})
                last = ("part", len(cur["parts"]) - 1) if in_part else None
            table.append(cells)
            continue
        table = None
        m = ANS.match(line)
        if m and cur is not None and (m.group(1).upper() <= "D" or m.group(1).upper() in [s[0] for s in cur["seen"]]):
            cur["answer"] = m.group(1).upper()
            continue
        m = Q_START.match(line)
        lq_done = cur is not None and (cur["parts"] or MARKS_END.search(_last_text(cur))) \
            and not re.match(r"\s*[0-9]{1,2}\s*[.．]\s*[0-9]", line)
        if m and (cur is None or cur["options"] or not (cur["stem"] or cur["parts"]) or lq_done):
            cur = {"q": m.group(1), "stem": [], "statements": [], "options": [], "parts": [], "seen": []}
            qs.append(cur)
            last = None
            if PART_LINE.match(m.group(2)):  # "1. (a) …": no stem, the first part on the number's line
                add_part(PART_LINE.match(m.group(2)))
            elif m.group(2).strip():
                add_line("stem", m.group(2))
            continue
        if cur is None:
            continue
        first, *more = INLINE_OPT.split(line)  # then a gap and a piece in turn
        om = OPT.match(first)
        if om and _is_option(om, cur["seen"]):
            for gap, piece in zip(["", *more[::2]], [first, *more[1::2]]):
                om = OPT.match(piece)
                if _is_option(om, cur["seen"], gap):
                    cur["options"].append(om.group(4).strip())
                    cur["seen"].append((om.group(1) or om.group(2), _option_style(om)))
                else:  # a capital letter in the option's own text
                    cur["options"][-1] = (cur["options"][-1] + gap + piece).strip()
                    label, style = cur["seen"][-1]
                    cur["seen"][-1] = (label, (*style[:2], True))
            last = ("opt", len(cur["options"]) - 1)
            continue
        m = PART_LINE.match(line)
        if m and not cur["options"] and not cur["statements"]:
            add_part(m)
            continue
        if last and last[0] == "part":
            texts = cur["parts"][-1]["text"]
            if isinstance(texts[-1], str):
                sep = "" if side_of(texts[-1] + line) == "zh" else " "
                texts[-1] = (texts[-1] + sep + line.strip()).strip()
            else:  # the first line under a table
                texts.append(line.strip())
            continue
        m = STMT.match(line)
        if m and not cur["options"]:
            cur["statements"].append(m.group(2).strip())
            last = ("st", len(cur["statements"]) - 1)
            continue
        if last and last[0] in ("opt", "st"):
            target = cur["options"] if last[0] == "opt" else cur["statements"]
            sep = "" if side_of(target[-1] + line) == "zh" else " "
            target[-1] = target[-1] + sep + line.strip()
            continue
        if last and last[0] == "stem-break":
            last = None
        add_line("stem", line)
    out = []
    for q in qs:
        letters = [s[0] for s in q.pop("seen")]
        if letters and max(letters) > "D" and len(set(letters)) == len(letters):
            # Columns read across (A, E, B, F …): back in letter order, so that the answer's letter still fits.
            q["options"] = [o for _, o in sorted(zip(letters, q["options"]))]
        if q["options"]:
            for part in q.pop("parts"):  # "(a) …" lines in an MC question stay in its stem
                q["stem"] += [f"{show_label(part['label'])} {part['text'][0]}".strip(), *part["text"][1:]]
            out.append(q)
        elif q["parts"] or MARKS_END.search(_last_text(q)):
            out.append(_lq_from_text(q))
    return out


def _last_text(q: dict) -> str:
    texts = [b for b in (q["parts"][-1]["text"] if q.get("parts") else q["stem"]) if isinstance(b, str)]
    return texts[-1] if texts else ""


def _lq_from_text(q: dict) -> dict:
    """A long question read from text: the marks at the end of a part (or of the question) moved into "marks"."""
    out = {"q": q["q"], "stem": q["stem"]}
    parts = []
    for p in q["parts"]:
        texts = list(p["text"])
        i = max(i for i, b in enumerate(texts) if isinstance(b, str))
        m = MARKS_END.search(texts[i])
        if m:
            texts[i] = texts[i][:m.start()].rstrip()
            if i and not texts[i]:  # only the marks stood under the table
                del texts[i]
        part = {"label": p["label"], "text": texts[0] if len(texts) == 1 else texts}
        if m:
            part["marks"] = int(m.group(1))
        parts.append(part)
    if parts:
        out["parts"] = parts
    else:
        i = max(i for i, b in enumerate(q["stem"]) if isinstance(b, str))
        m = MARKS_END.search(q["stem"][i])
        out["stem"] = list(q["stem"])
        out["stem"][i] = q["stem"][i][:m.start()].rstrip()
        out["stem"] = [b for b in out["stem"] if b != ""]
        out["parts"] = []
        out["marks"] = int(m.group(1))
    return out


W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def _docx_numbering(z: zipfile.ZipFile) -> dict:
    try:
        root = ET.fromstring(z.read("word/numbering.xml"))
    except KeyError:
        return {}
    abstract = {}
    for a in root.findall(f"{W}abstractNum"):
        lv = {}
        for l in a.findall(f"{W}lvl"):
            fmt = l.find(f"{W}numFmt")
            txt = l.find(f"{W}lvlText")
            start = l.find(f"{W}start")
            lv[l.get(f"{W}ilvl")] = (fmt.get(f"{W}val") if fmt is not None else "decimal",
                                     txt.get(f"{W}val") if txt is not None else "%1.",
                                     int(start.get(f"{W}val")) if start is not None else 1)
        abstract[a.get(f"{W}abstractNumId")] = lv
    nums = {}
    for n in root.findall(f"{W}num"):
        ref = n.find(f"{W}abstractNumId")
        if ref is not None:
            nums[n.get(f"{W}numId")] = abstract.get(ref.get(f"{W}val"), {})
    return nums


def _fmt_num(fmt: str, n: int) -> str:
    if fmt == "upperLetter":
        return LETTERS[(n - 1) % 8] if n <= 8 else chr(64 + n)
    if fmt == "lowerLetter":
        return chr(96 + n)
    if fmt in ("lowerRoman", "upperRoman"):
        r = ["i", "ii", "iii", "iv", "v", "vi", "vii", "viii", "ix", "x"][(n - 1) % 10]
        return r if fmt == "lowerRoman" else r.upper()
    return str(n)


def read_docx(path) -> str:
    """A .docx as text: bold as **…**, tables as '| a | b |' rows, Word's automatic numbering written out."""
    with zipfile.ZipFile(path) as z:
        root = ET.fromstring(z.read("word/document.xml"))
        numbering = _docx_numbering(z)
    counters: dict = {}

    def para_text(p) -> str:
        out = []
        for r in p.iter(f"{W}r"):
            rpr = r.find(f"{W}rPr")
            b = rpr.find(f"{W}b") if rpr is not None else None
            bold = b is not None and b.get(f"{W}val") not in ("0", "false")
            vert = rpr.find(f"{W}vertAlign") if rpr is not None else None
            t = "".join((x.text or "") if x.tag == f"{W}t" else "\t" if x.tag == f"{W}tab" else "\n" if x.tag == f"{W}br" else ""
                        for x in r)
            if vert is not None and t:
                t = ("_{" if vert.get(f"{W}val") == "subscript" else "^{") + t + "}"
            out.append(f"**{t}**" if bold and t.strip() else t)
        text = re.sub(r"\*\*\*\*", "", "".join(out))
        ppr = p.find(f"{W}pPr")
        num = ppr.find(f"{W}numPr") if ppr is not None else None
        if num is not None and text.strip():
            nid = num.find(f"{W}numId")
            ilvl = num.find(f"{W}ilvl")
            nid = nid.get(f"{W}val") if nid is not None else None
            lvl = ilvl.get(f"{W}val") if ilvl is not None else "0"
            fmt, pattern, start = numbering.get(nid, {}).get(lvl, ("decimal", "%1.", 1))
            if fmt not in ("bullet", "none"):
                key = (nid, lvl)
                counters[key] = counters.get(key, start - 1) + 1
                for k in list(counters):
                    if k[0] == nid and int(k[1]) > int(lvl):
                        del counters[k]
                label = re.sub(r"%(\d)", lambda m: _fmt_num(fmt, counters[key]) if m.group(1) == str(int(lvl) + 1) else "", pattern)
                text = f"{label} {text}"
        return text

    lines = []
    body = root.find(f"{W}body")
    for el in body if body is not None else []:
        if el.tag == f"{W}p":
            lines.append(para_text(el))
        elif el.tag == f"{W}tbl":
            lines.append("")
            for tr in el.iter(f"{W}tr"):
                cells = [" ".join(para_text(p) for p in tc.iter(f"{W}p")).strip() for tc in tr.findall(f"{W}tc")]
                lines.append("| " + " | ".join(c.replace("|", "/") for c in cells) + " |")
            lines.append("")
    return "\n".join(lines)


def read_pdf(path) -> str:
    try:
        import fitz  # PyMuPDF
        with fitz.open(path) as doc:
            return "\n".join(page.get_text() for page in doc)
    except ImportError:
        pass
    try:
        from pypdf import PdfReader
        return "\n".join(page.extract_text() or "" for page in PdfReader(str(path)).pages)
    except ImportError:
        raise SystemExit("read: no PDF reader here (PyMuPDF or pypdf). Read the paper yourself and write questions.json.")


def read_paper(path) -> list[dict]:
    p = Path(path)
    suffix = p.suffix.lower()
    if suffix == ".json":
        return [to_json_question(q) for q in load_questions(p)]
    if suffix == ".docx":
        text = read_docx(p)
    elif suffix == ".pdf":
        text = read_pdf(p)
    else:
        text = p.read_text(encoding="utf-8-sig")
        if suffix in (".html", ".htm"):
            text = html.unescape(re.sub(r"<[^>]+>", "\n", re.sub(r"</?(b|strong)>", "**", text)))
    return parse_text(text)


# ---------------------------------------------------------------- CLI

def _lang(args, questions) -> str:
    return args.lang or paper_lang(questions)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="dseword.py", description=__doc__.split("\n\n")[0])
    ap.add_argument("--version", action="version", version=__version__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("read", help="questions out of a paper")
    r.add_argument("paper")
    r.add_argument("-o", "--out")
    r.set_defaults(lang=None)
    for name in ("check", "terms"):
        c = sub.add_parser(name)
        c.add_argument("questions")
        c.add_argument("--lang", choices=SIDES)
        c.add_argument("--json", action="store_true")
    for name in ("review", "apply"):
        c = sub.add_parser(name)
        c.add_argument("questions")
        c.add_argument("changes")
        c.add_argument("--lang", choices=SIDES)
        c.add_argument("--json", action="store_true")
        c.add_argument("--html")
        if name == "apply":
            c.add_argument("--only", help="comma-separated change ids to apply (default: every offered change)")
            c.add_argument("--skip", help="comma-separated change ids to leave out")
            c.add_argument("-o", "--out", help="improved questions.json")
            c.add_argument("--md", help="the improved questions as a paper (.md)")
    args = ap.parse_args(argv)
    out = sys.stdout

    if args.cmd == "read":
        qs = read_paper(args.paper)
        text = json.dumps({"questions": qs}, ensure_ascii=False, indent=1) + "\n"
        for q in (norm_question(x, i + 1) for i, x in enumerate(qs)):
            for f in misread(q):
                lang = _lang(args, [q])
                print(f"{fill(UI[lang]['question'], q=q['q'])}: {finding_text(f, lang)}", file=sys.stderr)
        if args.out:
            Path(args.out).write_text(text, encoding="utf-8")
            n_ans = sum(1 for q in qs if q.get("answer"))
            print(f"read: {len(qs)} questions ({n_ans} with an answer) → {args.out}")
        else:
            out.write(text)
        return 0 if qs else 1

    questions = load_questions(args.questions)
    lang = _lang(args, questions)
    if args.cmd == "check":
        if args.json:
            res = [{"q": q["q"], "findings": findings(q), "hk": hk_forms_of(q, None), "money": dollars_lost_of(q, None)}
                   for q in questions]
            out.write(json.dumps(res, ensure_ascii=False, indent=1) + "\n")
        else:
            out.write(check_report(questions, lang))
        return 0
    if args.cmd == "terms":
        if args.json:
            res = []
            for q in questions:
                t = {}
                for side in q["sides"]:
                    texts = "\n".join(all_texts(q, None, side))
                    t[side] = terms_en(texts) if side == "en" else terms_zh(texts)
                res.append({"q": q["q"], "terms": t})
            out.write(json.dumps(res, ensure_ascii=False, indent=1) + "\n")
        else:
            out.write(terms_report(questions, lang))
        return 0

    results = review(questions, load_changes(args.changes))
    if args.html:
        Path(args.html).write_text(review_html(questions, results, lang), encoding="utf-8")
    if args.cmd == "review":
        if args.json:
            out.write(json.dumps(results, ensure_ascii=False, indent=1) + "\n")
        else:
            out.write(review_report(questions, results, lang))
        return 0
    only = [x.strip() for x in args.only.split(",")] if args.only else None
    skip = [x.strip() for x in args.skip.split(",")] if args.skip else None
    improved, applied, skipped = apply_changes(questions, results, only, skip)
    text = json.dumps({"questions": improved}, ensure_ascii=False, indent=1) + "\n"
    if args.out:
        Path(args.out).write_text(text, encoding="utf-8")
    elif not args.md:
        out.write(text)
    if args.md:
        Path(args.md).write_text(paper_md([norm_question(q, i + 1) for i, q in enumerate(improved)]), encoding="utf-8")
    u = UI[lang]
    print(" · ".join([fill(u["accepted"], n=applied)] + ([fill(u["skipped"], n=skipped)] if skipped else [])), file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
