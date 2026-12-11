#!/usr/bin/env python3
"""dsecov: HKDSE Economics syllabus coverage for exam papers and mock sets.

The AI (or a person) decides which syllabus points each question tests;
this script does everything else, the same way every time, by the rules of
the worksheet editor's coverage check (DSE_ECON_Worksheet-editor): its EDB 2025
syllabus codes, its scoring and its report.

  extract   paper files (.pdf .docx .txt .md .html .json) -> questions.json
  suggest   questions.json -> draft mapping (keyword hints; the AI checks it)
  check     mapping.json -> errors if a topic id is not in the syllabus
  report    mapping.json -> coverage summary (stdout) + PDF / HTML / MD / JSON
  syllabus  print the codes the AI picks from (en or zh)

Topic names in every output come only from syllabus.json, never from the
mapping, so a model cannot invent a topic.  Needs Python 3.9+; the PDF needs
matplotlib; reading .pdf / .docx needs PyMuPDF or pypdf / python-docx (or
the AI reads the file itself and writes questions.json).
"""
from __future__ import annotations

import argparse
import datetime as _dt
import difflib
import glob
import html as _html
import json
import math
import os
import re
import sys
import zipfile
from pathlib import Path

__version__ = "0.3.2"
HERE = Path(__file__).resolve().parent

# ---------------------------------------------------------------------------
# syllabus (the worksheet editor's EDB 2025 data, byte for byte: see NOTICE.md)
# ---------------------------------------------------------------------------


def load_syllabus(path: str | os.PathLike | None = None) -> dict:
    """The bundled syllabus: next to this file, else the cwd, else $DSECOV_SYLLABUS.

    Codes: a topic `A`-`J`, `EL1`, `EL2`; a key point `C.ped`; a point `C.ped#arc`."""
    cands = [path, os.environ.get("DSECOV_SYLLABUS"), HERE / "syllabus.json", Path("syllabus.json")]
    for c in cands:
        if c and Path(c).is_file():
            syl = json.loads(Path(c).read_text(encoding="utf-8"))
            index = {}
            for topic in syl["topics"]:
                for kp in topic["keyPoints"]:
                    index[kp["code"]] = (topic, kp, None)
                    for p in kp["points"]:
                        index[p["code"]] = (topic, kp, p)
            syl["_index"] = index
            syl["_topics"] = {t["code"]: t for t in syl["topics"]}
            syl["_keywords"] = _load_keywords(Path(c).parent)
            return syl
    raise SystemExit("dsecov: syllabus.json not found (keep it next to dsecov.py)")


def _load_keywords(folder: Path) -> dict:
    for f in (folder / "keywords.json", HERE / "keywords.json"):
        if f.is_file():
            return json.loads(f.read_text(encoding="utf-8")).get("keywords", {})
    return {}


def lookup(syl: dict, code: str):
    """(topic, key point, point or None) for a key-point or point code; else None."""
    return syl["_index"].get(code)


def name(syl: dict, code: str, lang: str) -> str:
    """Display name of a topic, key point or point code, from the syllabus only.
    A point reads "key point · point" unless the two are the same."""
    if code in syl["_topics"]:
        return syl["_topics"][code][lang]
    hit = lookup(syl, code)
    if not hit:
        return code
    _, kp, p = hit
    return f"{kp[lang]} · {p[lang]}" if p and p["en"] != kp["en"] else kp[lang]


def key_point_hours(topic: dict, kp: dict) -> float:
    """A topic's lesson hours spread over its key points by their point counts (guide p. 23)."""
    points = sum(len(k["points"]) for k in topic["keyPoints"])
    return 0 if points == 0 else topic["hours"] * len(kp["points"]) / points


def syllabus_list(syl: dict) -> str:
    """The code list the AI picks from: the editor's prompt LIST, line for line."""
    lines = []
    for topic in syl["topics"]:
        part = f" (Elective Part {topic['code'][2:]}, optional)" if topic["part"] == "elective" else ""
        lines.append(f"# {topic['code']} {topic['en']}{part}")
        for kp in topic["keyPoints"]:
            lines.append(f"{kp['code']}  {kp['en']}")
            for p in kp["points"]:
                lines.append(f"{p['code']}  {kp['en']} · {p['en']}" if p["en"] != kp["en"]
                             else f"{p['code']}  {kp['en']} (the whole key point)")
    return "\n".join(lines)


def excluded_list(syl: dict) -> str:
    """The guide's NOT-required limits, one line per key point (the editor's EXCLUDED)."""
    return "\n".join(f"{kp['code']}: {'; '.join(kp['notRequired'])}"
                     for t in syl["topics"] for kp in t["keyPoints"] if kp["notRequired"])


# ---------------------------------------------------------------------------
# reading papers
# ---------------------------------------------------------------------------


def read_text(path: str | os.PathLike) -> str:
    """Plain text of a paper file.  Scanned PDFs have no text: the AI must read
    them itself (vision) and write questions.json by hand."""
    p = Path(path)
    ext = p.suffix.lower()
    if ext in (".txt", ".md", ".text", ""):
        return p.read_text(encoding="utf-8", errors="replace")
    if ext in (".html", ".htm"):
        raw = p.read_text(encoding="utf-8", errors="replace")
        raw = re.sub(r"(?is)<(script|style).*?</\1>", "", raw)
        raw = re.sub(r"(?i)<br\s*/?>|</p>|</li>|</div>|</h\d>|</tr>", "\n", raw)
        return _html.unescape(re.sub(r"<[^>]+>", "", raw))
    if ext == ".json":
        return _text_from_json(json.loads(p.read_text(encoding="utf-8")))
    if ext == ".docx":
        return _docx_text(p)
    if ext == ".pdf":
        return _pdf_text(p)
    raise SystemExit(f"dsecov: can't read {p.name} ({ext}); save it as .pdf, .docx or .txt")


def _text_from_json(data) -> str:
    """A worksheet export or any JSON: questions as {"q"/"number", "text"/"question"}."""
    qs = data.get("questions") if isinstance(data, dict) else data
    if isinstance(qs, list):
        out = []
        for i, q in enumerate(qs, 1):
            if isinstance(q, str):
                out.append(f"{i}. {q}")
            elif isinstance(q, dict):
                num = q.get("q") or q.get("number") or q.get("id") or i
                txt = q.get("text") or q.get("question") or q.get("stem") or ""
                parts = q.get("parts") or []
                out.append(f"{num}. {txt}")
                for j, pt in enumerate(parts):
                    ptxt = pt.get("text", "") if isinstance(pt, dict) else str(pt)
                    marks = pt.get("marks") if isinstance(pt, dict) else None
                    out.append(f"({chr(97 + j)}) {ptxt}" + (f" ({marks} marks)" if marks else ""))
                if q.get("marks") and not parts:
                    out[-1] += f" ({q['marks']} marks)"
        return "\n".join(out)
    return json.dumps(data, ensure_ascii=False)


def _docx_text(p: Path) -> str:
    try:
        import docx  # python-docx
        d = docx.Document(str(p))
        lines = [para.text for para in d.paragraphs]
        for t in d.tables:
            for row in t.rows:
                lines.append("  ".join(c.text for c in row.cells))
        return "\n".join(lines)
    except ImportError:
        return _docx_xml_text(p)


def _docx_xml_text(p: Path) -> str:
    """.docx without python-docx: it is a zip of XML."""
    with zipfile.ZipFile(p) as z:
        xml = z.read("word/document.xml").decode("utf-8")
    xml = re.sub(r"</w:p>", "\n", xml)
    xml = re.sub(r"<w:tab/>", "\t", xml)
    return _html.unescape(re.sub(r"<[^>]+>", "", xml))


def _pdf_text(p: Path) -> str:
    try:
        import pymupdf as fitz
    except ImportError:
        try:
            import fitz
        except ImportError:
            fitz = None
    if fitz is not None:
        with fitz.open(str(p)) as doc:
            return "\n".join(page.get_text() for page in doc)
    try:
        from pypdf import PdfReader
        return "\n".join(pg.extract_text() or "" for pg in PdfReader(str(p)).pages)
    except ImportError:
        pass
    try:
        from pdfminer.high_level import extract_text
        return extract_text(str(p))
    except ImportError:
        pass
    import shutil
    import subprocess
    if shutil.which("pdftotext"):
        return subprocess.run(["pdftotext", "-layout", str(p), "-"], capture_output=True,
                              text=True, check=False).stdout
    raise SystemExit("dsecov: no PDF reader here; read the PDF yourself and write questions.json")


# ---------------------------------------------------------------------------
# splitting a paper into questions
# ---------------------------------------------------------------------------

_FW = str.maketrans("０１２３４５６７８９（）．：［］", "0123456789().:[]")
_Q = re.compile(r"^\s*(?:Q(?:uestion)?\s*\.?\s*)?(\d{1,2})\s*(?:[.、)]\s*|\s+(?=\()|\s{2,})(.*)$")
_Q_ZH = re.compile(r"^\s*第\s*(\d{1,2})\s*題\s*[:：.]?\s*(.*)$")
_PART = re.compile(r"^\s*\(([a-h])\)\s*(.*)$")
_OPTION = re.compile(r"^\s*\(?([A-D])[.)]\s+\S")
_MARKS = re.compile(r"[(\[]\s*(\d{1,2})\s*(?:marks?|分)\s*[)\]]|\[(\d{1,2})\]", re.I)
_CJK = re.compile(r"[㐀-鿿]")


def detect_lang(text: str) -> str:
    """'zh' if the text is mostly Chinese, else 'en' (the report's rule, `report_language`)."""
    return report_language([text])


def _marks(text: str):
    found = [int(a or b) for a, b in _MARKS.findall(text.translate(_FW))]
    return sum(found) if found else None


def split_questions(text: str) -> list[dict]:
    """Numbered questions -> items; a question with parts (a), (b) ... gives one
    item per part ("3(a)"), sub-parts (i), (ii) stay inside their part.
    Numbers must run in order (1, 2, 3 ...), so stray numbers are ignored."""
    qs, last = [], 0
    for raw in text.splitlines():
        line = raw.translate(_FW)
        m = _Q.match(line) or _Q_ZH.match(line)
        if m and int(m.group(1)) == last + 1 and not _OPTION.match(line):
            last = int(m.group(1))
            qs.append({"n": last, "lines": [m.group(2)]})
        elif qs:
            qs[-1]["lines"].append(raw.strip())
    items = []
    for q in qs:
        stem, parts, expect = [], [], "a"
        for line in q["lines"]:
            pm = _PART.match(line.translate(_FW))
            if pm and pm.group(1) == expect:
                parts.append([pm.group(1), [pm.group(2)]])
                expect = chr(ord(expect) + 1)
            elif parts:
                parts[-1][1].append(line)
            else:
                stem.append(line)
        stem_txt = _clean(stem)
        if parts:
            for letter, lines in parts:
                txt = _clean(lines)
                items.append({"q": f"{q['n']}({letter})", "marks": _marks(txt), "text": txt, "stem": stem_txt})
        else:
            options = sum(1 for ln in q["lines"] if _OPTION.match(ln.translate(_FW)))
            mc = options >= 3
            marks = _marks(stem_txt)
            items.append({"q": str(q["n"]), "marks": marks if marks is not None else (1 if mc else None),
                          "type": "mc" if mc else "long", "text": stem_txt})
    return items


def _clean(lines) -> str:
    return re.sub(r"[ \t]+", " ", "\n".join(ln for ln in lines if ln.strip())).strip()


def extract(paths: list[str]) -> dict:
    papers = []
    for p in paths:
        text = read_text(p)
        items = split_questions(text)
        papers.append({"name": Path(p).stem, "file": Path(p).name, "lang": detect_lang(text),
                       "questions": items})
        if not items:
            print(f"dsecov: found no numbered questions in {Path(p).name}; "
                  "read it yourself and list the questions", file=sys.stderr)
    return {"set": "", "papers": papers}


# ---------------------------------------------------------------------------
# keyword suggestions (a starting point for the AI, never the final answer)
# ---------------------------------------------------------------------------


def suggest(questions: dict, syl: dict, max_topics: int = 2) -> dict:
    """Draft picks from keywords.json: key-point codes, first 'main', conf 'low'.
    The AI replaces them with the point codes the question really tests."""
    out = json.loads(json.dumps(questions))
    for paper in out["papers"]:
        for q in paper["questions"]:
            scores = _scores(q.get("text", "") + "\n" + q.get("text", "") + "\n" + q.get("stem", ""), syl)
            ranked = sorted(scores.items(), key=lambda kv: -kv[1])
            picked = [code for code, sc in ranked[:max_topics] if sc > 0 and sc >= 0.6 * ranked[0][1]]
            q["picks"] = [{"code": code, "weight": "main" if i == 0 else "also", "band": "apply",
                           "conf": "low", "why": ""} for i, code in enumerate(picked)]
            q["suggested"] = True
    return out


def _scores(text: str, syl: dict) -> dict:
    low = text.lower()
    scores = {}
    for code, kw in syl["_keywords"].items():
        sc = 0.0
        for k in kw.get("en", []):
            n = len(re.findall(r"(?<![a-z])" + re.escape(k.lower()) + r"(?![a-z])", low))
            sc += n * len(k.split())
        for k in kw.get("zh", []):
            sc += text.count(k) * len(k) / 2
        if sc and code in syl["_index"]:
            scores[code] = sc
    return scores


# ---------------------------------------------------------------------------
# checking a mapping (the AI's picks)
# ---------------------------------------------------------------------------

BANDS = ("know", "apply", "evaluate")
CONFIDENCES = ("high", "medium", "low")


class MappingError(ValueError):
    pass


def load_mappings(paths: list[str]) -> dict:
    """One or more mapping files -> one set {"set", "lang", "papers": [...]}."""
    merged = {"set": "", "papers": []}
    for p in paths:
        data = json.loads(Path(p).read_text(encoding="utf-8"))
        if isinstance(data, list):
            data = {"papers": [{"name": Path(p).stem, "questions": data}]}
        elif "papers" not in data:
            data = {"set": data.get("set", ""), "scope": data.get("scope") if isinstance(data.get("scope"), str) else None,
                    "papers": [dict(data, name=data.get("name") or Path(p).stem)]}
        merged["set"] = merged["set"] or data.get("set", "")
        for k in ("lang", "scope"):
            if data.get(k) and not merged.get(k) and not (k == "scope" and isinstance(data[k], list)):
                merged[k] = data[k]
        stored = _stored_scope(data)
        # A file's own topic scope belongs to its papers, so files given together keep theirs.
        merged["papers"].extend(pp if stored is None or _stored_scope(pp) is not None else dict(pp, topicScope=stored)
                                for pp in data["papers"])
    return merged


def resolve(token: str, syl: dict) -> str:
    """A key-point or point code ('C.ped', 'C.ped#arc', any case or spacing) or the
    exact English / Chinese name of one -> the code.  Anything else is refused."""
    t = re.sub(r"\s+", "", str(token))
    idx = syl["_index"]
    if t in idx:
        return t
    folded = {c.lower(): c for c in idx}
    if t.lower() in folded:
        return folded[t.lower()]
    raw = str(token).strip()
    for code, (_, kp, p) in idx.items():
        node = p or kp
        if raw.lower() == node["en"].lower() or raw == node["zh"]:
            return kp["code"] if p and p["en"] == kp["en"] else code
    close = difflib.get_close_matches(t, list(idx), n=3, cutoff=0.6)
    raise MappingError(f"'{raw}' is not a syllabus code" + (f" (did you mean {', '.join(close)}?)" if close else "")
                       + "; use a code from `python dsecov.py syllabus`")


def _picks_of(q: dict, where: str, syl: dict, errors: list, warnings: list) -> list[dict]:
    raw = q.get("picks")
    if raw is None:                                  # shorthand: "topics": [codes], first = main
        topics = q.get("topics") or []
        raw = [{"code": t, "weight": "main" if i == 0 else "also"}
               for i, t in enumerate([topics] if isinstance(topics, str) else topics)]
    picks = []
    for pk in raw if isinstance(raw, list) else []:
        if isinstance(pk, str):
            pk = {"code": pk}
        try:
            code = resolve(pk.get("code", ""), syl)
        except MappingError as e:
            errors.append(f"{where}: {e}")
            continue
        weight = pk.get("weight", pk.get("w"))
        weight = {2: "main", 1: "also", None: "also"}.get(weight, weight)
        band, conf = pk.get("band", "apply"), pk.get("conf", "low")
        for field, value, allowed in (("weight", weight, ("main", "also")), ("band", band, BANDS),
                                      ("conf", conf, CONFIDENCES)):
            if value not in allowed:
                errors.append(f"{where}: {field} must be {' / '.join(allowed)}, not {value!r}")
        picks.append({"code": code, "weight": weight, "band": band, "conf": conf,
                      "why": str(pk.get("why") or "").strip()})
    if not raw:
        errors.append(f"{where}: no picks - give it at least one syllabus code")
    if picks:
        mains = sum(p["weight"] == "main" for p in picks)
        if mains != 1:
            warnings.append(f"{where}: {mains} 'main' picks; give exactly one")
        if len(picks) > 3:
            warnings.append(f"{where}: {len(picks)} picks; keep one main and at most two 'also'")
    return picks


def check(mapping: dict, syl: dict) -> tuple[dict, list[str], list[str]]:
    """Validate and normalise; returns (clean mapping, errors, warnings)."""
    errors, warnings = [], []
    clean = {k: v for k, v in mapping.items() if k != "papers"}
    clean["papers"] = []
    if not mapping.get("papers"):
        errors.append("no papers in the mapping")
    for pi, paper in enumerate(mapping.get("papers", []), 1):
        pname = str(paper.get("name") or f"Paper {pi}")
        seen, qs = set(), []
        if not paper.get("questions"):
            errors.append(f"{pname}: no questions")
        for q in paper.get("questions", []):
            qid = re.sub(r"\s+", "", str(q.get("q", ""))) or "?"
            where = f"{pname} Q{qid}"
            if qid in seen:
                warnings.append(f"{where}: listed twice")
            seen.add(qid)
            marks = q.get("marks")
            if marks is not None:
                try:
                    marks = float(marks)
                    marks = int(marks) if marks == int(marks) else marks
                    if marks < 0:
                        raise ValueError
                except (TypeError, ValueError):
                    errors.append(f"{where}: marks must be a number, not {q.get('marks')!r}")
                    marks = None
            item = {"q": qid, "marks": marks, "picks": _picks_of(q, where, syl, errors, warnings)}
            for k in ("type", "text", "stem", "outside"):
                if q.get(k):
                    item[k] = q[k]
            qs.append(item)
        clean["papers"].append({"name": pname, "lang": paper.get("lang"), "questions": qs})
        if _stored_scope(paper) is not None:
            clean["papers"][-1]["topicScope"] = _stored_scope(paper)
    for where, d in [("the mapping", mapping)] + [(str(p.get("name") or f"Paper {i}"), p)
                                                  for i, p in enumerate(mapping.get("papers", []), 1)]:
        stored = _stored_scope(d)
        if stored is not None and not isinstance(stored, (list, str)):
            warnings.append(f"{where}: topicScope must be a list of topic codes such as [\"C\", \"D.structure\"]; "
                            "counting all topics")
        elif isinstance(stored, list):
            bad = [c for c in stored if not (isinstance(c, str) and TOPIC_CODE.fullmatch(c))]
            if bad:
                warnings.append(f"{where}: not topic codes, left out of the topic scope: {', '.join(map(str, bad))}")
    return clean, errors, warnings


# ---------------------------------------------------------------------------
# mapping -> the editor's per-question results
# ---------------------------------------------------------------------------

_LABEL = re.compile(r"^(?:Q|第)?\s*(\d+)\s*題?\s*(.*)$", re.I)
_PAPER_NO = re.compile(r"(?:paper|卷)\s*([12一二])\b|^\s*p([12])\s*$|試卷\s*([一二])", re.I)


def split_ref(q: str) -> tuple[str, str]:
    """'12(b)(ii)' -> ('12', '(b)(ii)'); '3' -> ('3', '')."""
    m = _LABEL.match(q)
    return (m.group(1), re.sub(r"\s+", "", m.group(2))) if m else (q, "")


def paper_numbers(names: list[str]) -> list[int]:
    """Paper 1 and Paper 2 by name ("Paper 2", "卷二", "試卷一") when each is one of them and
    no two are the same; else by place (the editor's `paperNumbers`)."""
    nums = []
    for n in names:
        m = _PAPER_NO.search(n)
        d = next((g for g in m.groups() if g), "") if m else ""
        nums.append({"1": 1, "2": 2, "一": 1, "二": 2}.get(d, 0))
    return nums if all(nums) and len(set(nums)) == len(nums) else list(range(1, len(names) + 1))


def to_results(paper: dict, number: int | None = None) -> tuple[list[dict], int]:
    """A checked paper -> (results, questions sent): one result per printed question,
    one unit per mapping item ('3(a)', '3(b)' are two units of question 3)."""
    results: list[dict] = []
    for q in paper["questions"]:
        num, label = split_ref(q["q"])
        if not results or results[-1]["number"] != num:
            results.append({"questionId": f"q{len(results) + 1}", "number": num, "ok": True, "units": []})
            if number is not None:
                results[-1]["paper"] = number
        results[-1]["units"].append({
            "key": f"q{num}{'.' + label if label else ''}", "label": label, "marks": q["marks"] or 0,
            "picks": [{"code": p["code"], "w": 2 if p["weight"] == "main" else 1, "band": p["band"],
                       "conf": p["conf"], "why": p["why"]} for p in q["picks"]],
            "outside": q.get("outside", ""),
        })
    return results, len(results)


# ---------------------------------------------------------------------------
# the report (a port of the editor's src/coverage/report.ts buildReport)
# ---------------------------------------------------------------------------


def _no_bands() -> dict:
    return {"know": 0, "apply": 0, "evaluate": 0}


def _where(result: dict, label: str) -> dict:
    w = {"paper": result["paper"]} if result.get("paper") is not None else {}
    w["at"] = result["number"] + re.sub(r"\s+", "", label)
    return w


def build_report(results: list[dict], sent: int, syl: dict, choice: str = "auto",
                 scope: set[str] | None = None) -> dict:
    """The coverage report, exactly as the editor builds it (`choice`: 'auto' | 'EL1' |
    'EL2').  `scope`: the key-point codes counted instead of the usual Compulsory Part +
    one Elective Part (the editor's paper topic scope, or this skill's `--scope`); hours
    then add up the counted key points, and the report also gives `scope` (those key
    points, in guide order) and `outside` (the places whose main pick falls outside it)."""
    kp_marks: dict = {}
    point_marks: dict = {}
    topic_marks: dict = {}
    bands = _no_bands()
    confidence = {"high": 0, "medium": 0, "low": 0}
    total = untagged = 0
    units = []
    for result in results:
        for unit in result["units"]:
            total += unit["marks"]
            picks = [p for p in unit["picks"] if lookup(syl, p["code"])] if result["ok"] else []
            units.append({"where": _where(result, unit["label"]), "marks": unit["marks"], "ok": result["ok"],
                          "picks": [{"code": p["code"], "main": p["w"] == 2, "band": p["band"], "conf": p["conf"],
                                     "why": p["why"]} for p in picks]})
            if not picks:
                untagged += unit["marks"]
                continue
            weight = sum(p["w"] for p in picks)
            seen = set()
            for pick in picks:
                topic, kp, point = lookup(syl, pick["code"])
                share = unit["marks"] * pick["w"] / weight
                row = kp_marks.setdefault(kp["code"], {"marks": 0, "bands": _no_bands(), "hit": False, "where": []})
                row["marks"] += share
                row["bands"][pick["band"]] += share
                row["hit"] = True
                if kp["code"] not in seen:
                    row["where"].append(_where(result, unit["label"]))
                seen.add(kp["code"])
                if point:
                    point_marks[point["code"]] = point_marks.get(point["code"], 0) + share
                topic_marks[topic["code"]] = topic_marks.get(topic["code"], 0) + share
                bands[pick["band"]] += share
                confidence[pick["conf"]] += share

    topics_by = syl["_topics"]

    def elective_marks(code):
        hit = any(kp_marks.get(kp["code"], {}).get("hit") for kp in topics_by[code]["keyPoints"])
        return topic_marks.get(code, 0) if hit else -1

    found = [c for c in ("EL1", "EL2") if elective_marks(c) >= 0]
    if not found:
        counted = None
    elif choice != "auto" and choice in found:
        counted = choice
    elif len(found) == 1:
        counted = found[0]
    else:
        counted = "EL2" if elective_marks("EL2") > elective_marks("EL1") else "EL1"

    if scope is None:
        in_scope = {kp["code"] for t in syl["topics"] if t["part"] == "compulsory" or t["code"] == counted
                    for kp in t["keyPoints"]}
        scope_hours = syl["hours"]["compulsory"] + (syl["hours"]["elective"] if counted else 0)
    else:
        in_scope = set(scope)
        scope_hours = sum(key_point_hours(t, kp) for t in syl["topics"] for kp in t["keyPoints"]
                          if kp["code"] in in_scope)
        counted = next((c for c in ("EL1", "EL2") if any(kp["code"] in in_scope for kp in topics_by[c]["keyPoints"])), None)
    breadth = {"keyPoints": {"hit": 0, "of": 0}, "points": {"hit": 0, "of": 0}, "hours": {"hit": 0, "of": scope_hours}}

    topics = []
    for topic in syl["topics"]:
        counts = any(kp["code"] in in_scope for kp in topic["keyPoints"])
        hit_any = any(kp_marks.get(kp["code"], {}).get("hit") for kp in topic["keyPoints"])
        if not (counts or (topic["part"] == "elective" and topic["code"] in found) or (scope is not None and hit_any)):
            continue
        kps, topic_hours = [], 0
        for kp in topic["keyPoints"]:
            got = kp_marks.get(kp["code"])
            hours = key_point_hours(topic, kp)
            points = [{"code": p["code"], "en": p["en"], "zh": p["zh"], "marks": point_marks[p["code"]]}
                      for p in kp["points"] if p["code"] in point_marks]
            if kp["code"] in in_scope:
                topic_hours += hours
                breadth["keyPoints"]["of"] += 1
                breadth["points"]["of"] += len(kp["points"])
                breadth["points"]["hit"] += len(points)
                if got and got["hit"]:
                    breadth["keyPoints"]["hit"] += 1
                    breadth["hours"]["hit"] += hours
            kps.append({"code": kp["code"], "en": kp["en"], "zh": kp["zh"], "hours": hours,
                        "marks": got["marks"] if got else 0, "bands": got["bands"] if got else _no_bands(),
                        "hit": bool(got and got["hit"]), "points": points, "where": got["where"] if got else []})
            if scope is not None:
                kps[-1]["counted"] = kp["code"] in in_scope
        marks = topic_marks.get(topic["code"], 0)
        tb = _no_bands()
        for kp in kps:
            for b in BANDS:
                tb[b] += kp["bands"][b]
        share_hours = topic["hours"] if scope is None else topic_hours
        topics.append({"code": topic["code"], "en": topic["en"], "zh": topic["zh"],
                       "elective": topic["part"] == "elective", "counted": counts, "hours": topic["hours"],
                       "hoursShare": share_hours / scope_hours if counts and scope_hours else None,
                       "marks": marks, "marksShare": marks / total if total > 0 else None,
                       "bands": tb, "keyPoints": kps})
    for c in CONFIDENCES:
        confidence[c] = js_round(confidence[c] * 1000) / 1000
    analysed = sum(1 for r in results if r["ok"])
    out = {"syllabus": syl["id"], "questions": sent, "analysed": analysed,
           "marks": {"total": total, "untagged": untagged}, "missing": max(0, sent - analysed),
           "elective": {"found": found, "counted": counted}, "breadth": breadth, "bands": bands,
           "confidence": confidence, "topics": topics, "units": units}
    if scope is not None:
        out["scope"] = [kp["code"] for t in syl["topics"] for kp in t["keyPoints"] if kp["code"] in in_scope]
        # A place is outside the scope when its main pick (else its first) falls outside it.
        out["outside"] = []
        for unit in units:
            lead = next((p for p in unit["picks"] if p["main"]), unit["picks"][0] if unit["picks"] else None)
            if lead and lookup(syl, lead["code"])[1]["code"] not in in_scope:
                out["outside"].append(unit["where"])
    return out


def js_round(x: float) -> int:
    """JavaScript's Math.round (halves go up), so numbers print as in the editor."""
    return math.floor(x + 0.5)


def percent(share) -> str:
    """0.634 -> '63%'; None -> '—'."""
    return "—" if share is None or not math.isfinite(share) else f"{js_round(share * 100)}%"


def marks_text(marks: float) -> str:
    """Marks to one decimal, never false precision: 2 -> '2', 0.6667 -> '0.7'."""
    r = js_round(marks * 10) / 10
    return str(int(r)) if r == int(r) else f"{r:.1f}"


def share_text(hit, of) -> str:
    return percent(hit / of if of else None)


def topic_tally(topic: dict) -> tuple[int, int]:
    """The editor's `topicTally`: a topic's key points tested, of those counted (only those in
    the topic scope on a report built with one). A topic wholly outside the scope (shown, not
    counted) reads like an Elective Part not counted: tested of all of them, never "0/0"."""
    in_scope = [kp for kp in topic["keyPoints"] if kp.get("counted", True)]
    counted = in_scope or topic["keyPoints"]
    return sum(1 for kp in counted if kp["hit"]), len(counted)


def gaps(report: dict) -> list[tuple[dict, list[dict]]]:
    """Key points in scope that no question tests, by topic, in guide order."""
    out = []
    for t in report["topics"]:
        if not t["counted"]:
            continue
        miss = [kp for kp in t["keyPoints"] if not kp["hit"] and kp.get("counted", True)]
        if miss:
            out.append((t, miss))
    return out


# ---------------------------------------------------------------------------
# scope, language, the whole run
# ---------------------------------------------------------------------------


def parse_scope(spec: str | None, syl: dict) -> tuple[str, set[str] | None]:
    """-> (elective choice, key points counted or None for the editor's rule).
    'auto' (default, as the editor: Compulsory Part + the Elective Part with more
    marks), 'EL1' / 'EL2' (that Elective Part), or this skill's own scopes:
    'compulsory', 'all', topics 'C,D,E' or 'A-E', key points 'C.ped', '-X' to leave out."""
    spec = (spec or "auto").strip()
    if spec.lower() == "auto":
        return "auto", None
    if spec.upper() in ("EL1", "EL2"):
        return spec.upper(), None
    order = [t["code"] for t in syl["topics"]]
    chosen: list[str] = []

    def kps(topics):
        return [kp["code"] for t in syl["topics"] if t["code"] in topics for kp in t["keyPoints"]]

    def codes_for(tok: str) -> list[str]:
        tl = tok.lower()
        if tl in ("all", "whole", "全部"):
            return kps(order)
        if tl in ("compulsory", "core", "必修", "必修部分"):
            return kps([t["code"] for t in syl["topics"] if t["part"] == "compulsory"])
        if tl in ("electives", "elective", "選修", "選修部分"):
            return kps(["EL1", "EL2"])
        m = re.fullmatch(r"([A-J])-([A-J])", tok.upper())
        if m:
            return kps(order[order.index(m.group(1)):order.index(m.group(2)) + 1])
        if tok.upper() in syl["_topics"]:
            return kps([tok.upper()])
        try:
            code = resolve(tok, syl)
        except MappingError:
            raise MappingError(f"scope '{tok}' is not a part, topic or key point of the syllabus")
        return [lookup(syl, code)[1]["code"]]

    for tok in re.split(r"[,\s]+", spec):
        if not tok:
            continue
        if tok.startswith("-"):
            drop = set(codes_for(tok[1:]))
            chosen = [c for c in chosen if c not in drop]
        else:
            chosen += [c for c in codes_for(tok) if c not in chosen]
    return "auto", set(chosen)


# A paper's topic scope as the editor stores it (src/model/topicScope.ts, `Worksheet.topicScope`):
# topic codes, `C` = the whole topic, `C.ped` = one key point; absent or empty = all topics.
TOPIC_CODE = re.compile(r"(?:[A-Z]|EL[0-9]+)(?:\.[a-z0-9-]+)?")


def _scope_order(code: str, syl: dict) -> int:
    coarse = [t["code"] for t in syl["topics"]]
    letter, _, sub = code.partition(".")
    base = (coarse.index(letter) if letter in coarse else len(coarse)) * 1000
    if not sub:
        return base
    topic = syl["_topics"].get(letter)
    kps = [kp["code"] for kp in topic["keyPoints"]] if topic else []
    return base + 1 + (kps.index(code) if code in kps else 900)


def read_topic_scope(raw, syl: dict) -> list[str] | None:
    """The editor's `normalizeTopicScope`: a stored scope as a list of topic codes, each once,
    a key point dropped when its whole topic is there, in guide order. Not a list, nothing
    left, or every topic whole -> None (all topics). A code in the grammar that this syllabus
    does not list (a later build's) is kept and counts nothing."""
    if not isinstance(raw, list):
        return None
    codes = list(dict.fromkeys(c for c in raw if isinstance(c, str) and TOPIC_CODE.fullmatch(c)))
    whole = {c for c in codes if "." not in c}
    kept = [c for c in codes if "." not in c or c.split(".")[0] not in whole]
    if not kept:
        return None
    kept.sort(key=lambda c: (_scope_order(c, syl), c))
    every = [t["code"] for t in syl["topics"]]
    return None if all(c in kept for c in every) and all(c in every for c in kept) else kept


def scope_key_points(raw, syl: dict) -> set[str] | None:
    """The editor's `scopeKeyPoints`: the key points a stored scope covers (a whole topic =
    all its key points); None = all topics. A code this syllabus does not list adds nothing."""
    codes = read_topic_scope(raw, syl)
    if codes is None:
        return None
    out: set[str] = set()
    for code in codes:
        if code in syl["_topics"]:
            out.update(kp["code"] for kp in syl["_topics"][code]["keyPoints"])
        elif code in syl["_index"] and syl["_index"][code][2] is None:
            out.add(code)
    return out


def scope_codes(key_points, syl: dict) -> list[str] | None:
    """The editor's `scopeFromKeyPoints`: the scope holding exactly these key points, a topic
    with all of them as its letter; all of them -> None (all topics)."""
    chosen = set(key_points)
    codes = []
    for t in syl["topics"]:
        picked = [kp["code"] for kp in t["keyPoints"] if kp["code"] in chosen]
        if picked:
            codes += [t["code"]] if len(picked) == len(t["keyPoints"]) else picked
    return read_topic_scope(codes, syl)


def scope_codes_text(key_points, syl: dict, codes=()) -> str:
    """The editor's `scopeCodesText` for the key points a report counted: "A–C, E (2/3), EL1".
    Runs of three or more whole Compulsory Part topics next to each other read as a range.
    No key point at all (only a later syllabus's codes): those `codes` as given."""
    chosen = set(key_points)
    order = [t["code"] for t in syl["topics"]]
    pieces: list[str] = []
    run: list[str] = []

    def flush():
        pieces.extend([f"{run[0]}–{run[-1]}"] if len(run) >= 3 else run)
        run.clear()

    for t in syl["topics"]:
        picked = sum(1 for kp in t["keyPoints"] if kp["code"] in chosen)
        if not picked:
            continue
        whole = picked == len(t["keyPoints"])
        if whole and t["part"] == "compulsory":
            if not (run and order.index(t["code"]) == order.index(run[-1]) + 1):
                flush()
            run.append(t["code"])
            continue
        flush()
        pieces.append(t["code"] if whole else f"{t['code']} ({picked}/{len(t['keyPoints'])})")
    flush()
    return ", ".join(pieces or codes)


def _stored_scope(d: dict):
    """A mapping's or paper's stored topic scope: `topicScope`, else a list given as `scope`."""
    if "topicScope" in d:
        return d["topicScope"]
    return d["scope"] if isinstance(d.get("scope"), list) else None


_LATIN = re.compile(r"[A-Za-z]")
_HAN = re.compile(r"[㐀-鿿豈-﫿]")
LETTERS_PER_CHARACTER = 3
INCIDENTAL = 0.25


def report_language(texts: list[str], fallback: str = "en") -> str:
    """The paper's language, by the editor's rule (`coverage/language.ts`): one language
    really written -> that one; both (a bilingual paper) -> English; no words -> fallback."""
    latin = sum(len(_LATIN.findall(t)) for t in texts)
    cjk = sum(len(_HAN.findall(t)) for t in texts)
    en = latin / LETTERS_PER_CHARACTER
    if en == 0 and cjk == 0:
        return fallback
    if cjk <= en * INCIDENTAL:
        return "en"
    if en <= cjk * INCIDENTAL:
        return "zh"
    return "en"


def _scope_of(clean: dict, syl: dict, given: str | None, warnings: list[str]):
    """-> (spec as given, elective choice, key points counted or None, topic codes or None).

    Which scope counts, first found: `--scope` on the command line; the mapping's stored
    topic scope (`topicScope`, or a list as `scope`: the editor's codes, `C` / `C.ped`); a
    set's papers' own stored scopes together (one paper on all topics makes it all, as the
    editor's whole-set report); a text `scope` in the mapping (this skill's spec); `auto`."""
    stored = _stored_scope(clean)
    if stored is None:
        per = [_stored_scope(p) for p in clean["papers"]]
        if any(s is not None for s in per):
            if all(isinstance(s, list) or s is None for s in per):
                read = [read_topic_scope(s, syl) for s in per]
                stored = [] if any(r is None for r in read) else [c for r in read for c in r]
            else:
                stored = next(s for s in per if isinstance(s, str))
            if len({json.dumps(s) for s in per}) > 1:
                warnings.append("the papers have different topic scopes: the set counts them together"
                                + (" (a paper on all topics makes it all topics)" if stored == [] else ""))
    if given:
        if stored is not None:
            warnings.append(f"--scope {given} is used, not the paper's own topic scope")
        stored = None
    elif isinstance(stored, str):
        given, stored = stored, None
    elif stored is None:
        given = clean.get("scope") if isinstance(clean.get("scope"), str) else None
    if stored is not None:
        topics = read_topic_scope(stored, syl)
        if topics is None:
            return "auto", "auto", None, None
        unknown = [c for c in topics if scope_key_points([c], syl) == set()]
        if unknown:
            warnings.append(f"topic scope codes not in this syllabus, not counted: {', '.join(unknown)}")
        return ",".join(topics), "auto", scope_key_points(topics, syl), topics
    spec = given or "auto"
    choice, counted = parse_scope(spec, syl)
    return spec, choice, counted, (scope_codes(counted, syl) if counted is not None else None)


def coverage(mapping: dict, syl: dict, scope: str | None = None, lang: str | None = None,
             report_lang: str | None = None) -> dict:
    """Everything the report shows (also written as JSON): the editor's CoverageResult.
    `language` is the paper's (it names the syllabus items); `reportLanguage` is the one the
    user picked for every other word, the paper's unless chosen. `lang`
    overrides the paper's language only when the detection is wrong."""
    clean, errors, warnings = check(mapping, syl)
    if errors:
        raise MappingError("\n".join(errors))
    if lang not in ("en", "zh"):
        lang = mapping.get("lang") if mapping.get("lang") in ("en", "zh") else None
    if lang is None:
        texts = [q.get("text", "") + "\n" + q.get("stem", "") for p in clean["papers"] for q in p["questions"]]
        langs = [p.get("lang") for p in clean["papers"] if p.get("lang") in ("en", "zh")]
        lang = report_language(texts, max(set(langs), key=langs.count) if langs else "en")
    papers = clean["papers"]
    spec, choice, counted, topics = _scope_of(clean, syl, scope, warnings)
    multi = len(papers) > 1
    title = clean.get("set") or (papers[0]["name"] if not multi else "")
    if report_lang not in ("en", "zh"):
        report_lang = mapping.get("reportLang") if mapping.get("reportLang") in ("en", "zh") else lang
    out = {"tool": f"dsecov {__version__}", "language": lang, "reportLanguage": report_lang, "title": title,
           "scope": "set" if multi else "paper", "scopeSpec": spec,
           "at": os.environ.get("DSECOV_DATE") or _dt.date.today().isoformat(), "warnings": warnings}
    if topics:
        out["topics"] = topics
    if counted is not None:
        # how the notes and the glance name the topics counted within (the editor's scopeCodesText)
        out["scopeText"] = scope_codes_text(counted, syl, topics or ())
    if not multi:
        results, sent = to_results(papers[0])
        out["report"] = build_report(results, sent, syl, choice, counted)
        return out
    numbers = paper_numbers([p["name"] for p in papers])
    runs = [(n, p["name"], *to_results(p)) for n, p in zip(numbers, papers)]
    combined = [dict(r, paper=n) for n, _, results, _ in runs for r in results]
    out["report"] = build_report(combined, sum(s for *_, s in runs), syl, choice, counted)
    out["papers"] = [{"paper": n, "title": t, "report": build_report(results, s, syl, choice, counted)}
                     for n, t, results, s in runs]
    return out


# ---------------------------------------------------------------------------
# words for the report: the editor's src/coverage/reportText.ts, EN / 繁中
# ---------------------------------------------------------------------------

_MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September",
           "October", "November", "December"]
_ZH_NUMERALS = "〇一二三四五六七八九十"


def zh_number(n: int) -> str:
    return _ZH_NUMERALS[n] if 0 <= n < len(_ZH_NUMERALS) else str(n)


def _date(d) -> _dt.date:
    return d if isinstance(d, _dt.date) else _dt.date.fromisoformat(str(d)[:10])


def _en_where(w):
    return f"{'P' + str(w['paper']) + ' ' if w.get('paper') is not None else ''}Q{w['at']}"


def _zh_where(w):
    return f"{'卷' + zh_number(w['paper']) if w.get('paper') is not None else ''}第 {w['at']} 題"


WORDS = {
    "en": {
        "reportTitle": "Syllabus coverage report",
        "syllabus": "HKDSE Economics · Curriculum and Assessment Guide (2025)",
        "checked": "Checked",
        "scope": "Scope",
        "scopePaper": "Whole paper",
        "scopePart": lambda n: f"Part of the paper ({n} {'question' if n == 1 else 'questions'})",
        "scopeSet": lambda papers: f"Whole set: {papers}",
        "analysed": lambda a, s: f"{a} of {s} {'question' if s == 1 else 'questions'} analysed",
        "disclaimer": "AI estimates of what each question tests: a guide for planning, not an official HKEAA "
                      "analysis. The questions themselves were not changed.",
        "keyPoints": "Key points tested",
        "hours": "Lesson hours touched",
        "points": "Points tested",
        "marks": "Marks analysed",
        "ofN": lambda hit, of: f"{hit} of {of}",
        "hoursOf": lambda hit, of: f"{hit} of {of} hours",
        "confidence": lambda h, m, lo: f"AI confidence by marks: high {h}, medium {m}, low {lo}",
        "electiveNone": "No Elective Part questions found: Compulsory Part only.",
        "electiveCounted": lambda name: f"Counted with the Compulsory Part: {name}.",
        "electivePart1": "Elective Part 1",
        "electivePart2": "Elective Part 2",
        "untagged": lambda m: f"{m} marks not matched to the syllabus.",
        "notAnalysed": lambda n: f"{n} {'question' if n == 1 else 'questions'} not analysed.",
        "paper": lambda n: f"Paper {n}",
        "paperJoin": ", ",
        "byPaper": "By paper",
        "colPaper": "Paper",
        "colQuestions": "Questions",
        "byTopic": "Coverage by topic",
        "colTopic": "Topic and key point",
        "colKnow": "Know",
        "colApply": "Apply",
        "colEvaluate": "Evaluate",
        "colMarks": "Marks",
        "colShare": "% marks",
        "colHours": "% hours",
        "colWhere": "Questions",
        "notTested": "not tested",
        "notCounted": "not counted",
        "keyPointsOf": lambda hit, of: f"{hit} of {of} key points",
        "pointsLine": lambda names: f"Points: {names}",
        "gaps": "Gaps: key points not tested",
        "gapsNone": "Every key point in scope is tested.",
        "byQuestion": "Which questions cover what",
        "main": "main",
        "also": "also",
        "bandKnow": "Know",
        "bandApply": "Apply",
        "bandEvaluate": "Evaluate",
        "confHigh": "high",
        "confMedium": "medium",
        "confLow": "low",
        "unitMarks": lambda m: f"{m} {'mark' if m == '1' else 'marks'}",
        "unitFailed": "not analysed",
        "unitNone": "no syllabus match",
        "where": _en_where,
        "listJoin": ", ",
        "pointsJoin": "; ",
        "denominators": "Key points and points count each item once. Hours spread each topic’s suggested lesson "
                        "time (guide p. 23) over its key points by their points. A part tagged with more than one "
                        "point splits its marks, main 2 : also 1. A whole set adds the papers’ marks as printed.",
        "page": lambda n, of: f"Page {n} of {of}",
        "date": lambda d: f"{_date(d).day} {_MONTHS[_date(d).month - 1]} {_date(d).year}",
        "fileName": lambda title: f"{title} - Syllabus coverage.pdf",
        # the editor's redesigned report (pinned; this skill's PDF does not use them all yet)
        "brand": "HKDSE Economics",
        "syllabusLabel": "Syllabus",
        "keyFigures": "Key figures",
        "headline": lambda hit, of: f"{hit} of {of} key points tested",
        "atAGlance": "At a glance",
        "subjectPaper": "This paper",
        "subjectPart": "These questions",
        "subjectSet": "This set",
        "partsCompulsory": "the Compulsory Part",
        "partsWith": lambda name: f"the Compulsory Part and {name}",
        # a paper's topic scope
        "partsScope": lambda codes: f"this paper’s topics ({codes})",
        "scopeCounted": lambda codes: f"Counted within this paper’s topics: {codes}.",
        "outsideScope": lambda places: f"Outside this paper’s topics: {places}.",
        "glanceCoverage": lambda subject, hit, of, pct, parts:
            f"{subject} tests {hit} of the {of} key points ({pct}) in {parts}.",
        "glanceBest": lambda lst: f"Best covered: {lst}.",
        "sectionCount": lambda code, nm, hit, of: f"{code} {nm} ({hit} of {of})",
        "glanceUntested": lambda lst: f"Not tested at all: {lst}.",
        "glanceAllSections": "Every section is tested at least once.",
        "glanceSkill": lambda skill, pct: f"Most marks go to {skill} ({pct}).",
        "bySection": "Coverage by section",
        "bySectionHint": "Key points tested in each section of the syllabus; the bar is the share tested.",
        "colSection": "Section",
        "colTested": "Key points tested",
        "skillsTitle": "Skills tested, by marks",
        "gapsTitle": "Gaps and suggestions",
        "gapsLead": lambda n: f"{n} {'key point' if n == 1 else 'key points'} in scope {'is' if n == 1 else 'are'} "
                              f"not tested by any question.",
        "biggestGaps": "Largest gaps by lesson time",
        "biggestGapsHint": "Worth a question next time: of the key points not tested, these carry the most "
                           "suggested lesson time.",
        "aboutHours": lambda h: f"about {h} h",
        "untestedSections": "Sections not tested at all",
        "allGaps": "Every key point not tested",
        "checkLow": lambda pct: f"The AI was unsure of {pct} of the marks it matched: check those parts in the appendix.",
        "notes": "Notes",
        "topicByTopic": "Topic by topic",
        "topicByTopicHint": "Each key point, the questions that test it, its marks and the skills they ask for. "
                            "Grey: not tested.",
        "colKeyPoint": "Key point",
        "colTestedIn": "Tested in",
        "colSkills": "Skills",
        "appendix": "Appendix: question by question",
        "appendixHint": "What the AI matched each part to, main key point first, with its reason.",
        "colQuestion": "Question",
        "colTests": "Tests",
        "colSkill": "Skill",
        "colNote": "AI note",
        "runningHead": lambda title: title,
        "footNote": "AI estimates · not an official analysis",
        "sure": lambda word: f"{word} confidence",
        # this skill only (not in the editor): the chat summary
        "reportFile": "Full report",
    },
    "zh": {
        "reportTitle": "課程覆蓋報告",
        "syllabus": "HKDSE 經濟科 · 課程及評估指引（2025）",
        "checked": "檢查日期",
        "scope": "範圍",
        "scopePaper": "全份試卷",
        "scopePart": lambda n: f"部分試卷（{n} 條題目）",
        "scopeSet": lambda papers: f"整套試卷：{papers}",
        "analysed": lambda a, s: f"已分析 {s} 條題目中的 {a} 條",
        "disclaimer": "由 AI 估算每條題目考核的內容，只供備課參考，並非考評局的官方分析。題目本身沒有被更改。",
        "keyPoints": "已考核的學習要點",
        "hours": "涉及的課時",
        "points": "已考核的細項",
        "marks": "已分析的分數",
        "ofN": lambda hit, of: f"{hit} / {of}",
        "hoursOf": lambda hit, of: f"{hit} / {of} 小時",
        "confidence": lambda h, m, lo: f"按分數計的 AI 把握：高 {h}、中 {m}、低 {lo}",
        "electiveNone": "沒有找到選修部分的題目：只計必修部分。",
        "electiveCounted": lambda name: f"與必修部分一併計算：{name}。",
        "electivePart1": "選修單元(一)",
        "electivePart2": "選修單元(二)",
        "untagged": lambda m: f"{m} 分未能對照課程。",
        "notAnalysed": lambda n: f"{n} 條題目未能分析。",
        "paper": lambda n: f"卷{zh_number(n)}",
        "paperJoin": "、",
        "byPaper": "按試卷",
        "colPaper": "試卷",
        "colQuestions": "題目",
        "byTopic": "按課題的覆蓋",
        "colTopic": "課題及學習要點",
        "colKnow": "知識",
        "colApply": "應用",
        "colEvaluate": "評鑑",
        "colMarks": "分數",
        "colShare": "佔分數",
        "colHours": "佔課時",
        "colWhere": "題目",
        "notTested": "未考核",
        "notCounted": "不計算",
        "keyPointsOf": lambda hit, of: f"{of} 個學習要點中的 {hit} 個",
        "pointsLine": lambda names: f"細項：{names}",
        "gaps": "缺口：未考核的學習要點",
        "gapsNone": "範圍內每個學習要點都有考核。",
        "byQuestion": "各題考核的內容",
        "main": "主要",
        "also": "其次",
        "bandKnow": "知識",
        "bandApply": "應用",
        "bandEvaluate": "評鑑",
        "confHigh": "高",
        "confMedium": "中",
        "confLow": "低",
        "unitMarks": lambda m: f"{m} 分",
        "unitFailed": "未能分析",
        "unitNone": "沒有對照到課程",
        "where": _zh_where,
        "listJoin": "、",
        "pointsJoin": "；",
        "denominators": "學習要點及細項每項計一次。課時把每個課題的建議課時（指引第 23 頁）按細項數目分給其學習要點。"
                        "一部分有多於一個學習要點時，分數按主要 2 : 其次 1 分配。整套試卷按各卷印出的分數相加。",
        "page": lambda n, of: f"第 {n} 頁，共 {of} 頁",
        "date": lambda d: f"{_date(d).year}年{_date(d).month}月{_date(d).day}日",
        "fileName": lambda title: f"{title} 課程覆蓋報告.pdf",
        "brand": "HKDSE 經濟科",
        "syllabusLabel": "課程",
        "keyFigures": "重要數據",
        "headline": lambda hit, of: f"已考核 {of} 個學習要點中的 {hit} 個",
        "atAGlance": "總覽",
        "subjectPaper": "本卷",
        "subjectPart": "這些題目",
        "subjectSet": "整套試卷",
        "partsCompulsory": "必修部分",
        "partsWith": lambda name: f"必修部分及{name}",
        "partsScope": lambda codes: f"這份試卷的課題範圍（{codes}）",
        "scopeCounted": lambda codes: f"只計算這份試卷的課題範圍：{codes}。",
        "outsideScope": lambda places: f"在這份試卷的課題範圍以外：{places}。",
        "glanceCoverage": lambda subject, hit, of, pct, parts: f"{subject}考核了{parts} {of} 個學習要點中的 {hit} 個（{pct}）。",
        "glanceBest": lambda lst: f"覆蓋最多：{lst}。",
        "sectionCount": lambda code, nm, hit, of: f"{code} {nm}（{of} 個中的 {hit} 個）",
        "glanceUntested": lambda lst: f"完全未有考核：{lst}。",
        "glanceAllSections": "每個課題最少考核一次。",
        "glanceSkill": lambda skill, pct: f"最多分數屬「{skill}」（{pct}）。",
        "bySection": "各課題的覆蓋",
        "bySectionHint": "課程每個課題已考核的學習要點；橫條為已考核的比例。",
        "colSection": "課題",
        "colTested": "已考核的學習要點",
        "skillsTitle": "考核的能力（按分數）",
        "gapsTitle": "缺口及建議",
        "gapsLead": lambda n: f"範圍內有 {n} 個學習要點沒有任何題目考核。",
        "biggestGaps": "課時最多的缺口",
        "biggestGapsHint": "下次可考慮就以下內容出題：在未考核的學習要點中，它們的建議課時最多。",
        "aboutHours": lambda h: f"約 {h} 小時",
        "untestedSections": "完全未有考核的課題",
        "allGaps": "所有未考核的學習要點",
        "checkLow": lambda pct: f"AI 對其中 {pct} 已對照分數的把握較低：請在附錄核對這些部分。",
        "notes": "備註",
        "topicByTopic": "逐個課題",
        "topicByTopicHint": "每個學習要點、考核它的題目、分數及所考核的能力。灰色：未考核。",
        "colKeyPoint": "學習要點",
        "colTestedIn": "考核題目",
        "colSkills": "能力",
        "appendix": "附錄：逐題分析",
        "appendixHint": "AI 把每部分對照到的學習要點（主要的排先）及其理由。",
        "colQuestion": "題目",
        "colTests": "考核內容",
        "colSkill": "能力",
        "colNote": "AI 說明",
        "runningHead": lambda title: title,
        "footNote": "AI 估算 · 並非官方分析",
        "sure": lambda word: f"把握：{word}",
        "reportFile": "完整報告",
    },
}
EDITOR_ONLY_KEYS = ()          # every editor key is here; the last one is this skill's own
SKILL_ONLY_KEYS = ("reportFile",)


def T(lang: str) -> dict:
    return WORDS["zh" if lang == "zh" else "en"]


def langs(r: dict) -> tuple[str, str]:
    """(words, names): the report's own words in the language picked for it, the syllabus
    names in the paper's (the editor's `ReportLanguages`)."""
    return r.get("reportLanguage") or r["language"], r["language"]


def report_file_name(title: str, lang: str) -> str:
    """The editor's `reportFileName`: the title made safe for Windows and macOS, in the
    language of the report's words."""
    safe = re.sub(r'[\\/:*?"<>|]', "-", title or "").strip() or ("試卷" if lang == "zh" else "Paper")
    return T(lang)["fileName"](safe)


# ---------------------------------------------------------------------------
# what the report says, in the editor's reading order (insights.ts,
# CoverageReportSheets.tsx); words in langs(r)[0], syllabus names in langs(r)[1]
# ---------------------------------------------------------------------------


def insights(report: dict, limit: int = 5) -> dict:
    """The editor's `insights`: each section's key points tested, the two
    best-covered sections, the sections not tested at all, the skills the marks go to,
    the largest gaps by lesson time and the share of marks the AI was unsure of."""
    sections = []
    for tp in report["topics"]:
        hit, of = topic_tally(tp)
        sections.append({"topic": tp, "hit": hit, "of": of, "share": hit / of if of else 0})
    counted = [s for s in sections if s["topic"]["counted"]]
    best = sorted((s for s in counted if s["hit"] > 0), key=lambda s: (-s["share"], -s["hit"]))[:2]
    tagged = sum(report["bands"][b] for b in BANDS)
    skills = {b: report["bands"][b] / tagged for b in BANDS} if tagged > 0 else None
    top = None
    if skills:
        top = BANDS[0]
        for b in BANDS:
            if skills[b] > skills[top]:
                top = b
    missing = [(tp, kp) for tp, kps in gaps(report) for kp in kps]
    sure = sum(report["confidence"][k] for k in CONFIDENCES)
    return {"sections": sections, "best": best, "untested": [s for s in counted if s["hit"] == 0],
            "skills": skills, "topSkill": top,
            "biggestGaps": sorted(missing, key=lambda g: -g[1]["hours"])[:limit], "gapCount": len(missing),
            "lowConfidence": report["confidence"]["low"] / sure if sure > 0 else 0}


def scope_text(r: dict) -> str | None:
    """The topics a report was counted within, as the editor prints them ("A–C, E (2/3)");
    None for the usual rule (the Compulsory Part + one Elective Part)."""
    return r.get("scopeText") if r["report"].get("scope") is not None else None


def _scope_value(r: dict) -> str:
    t = T(langs(r)[0])
    if r.get("papers"):
        return t["scopeSet"](t["paperJoin"].join(t["paper"](p["paper"]) for p in r["papers"]))
    return t["scopePaper"]


def _scope_text(r: dict) -> str:
    rep = r["report"]
    return f"{_scope_value(r)} · {T(langs(r)[0])['analysed'](rep['analysed'], rep['questions'])}"


def _meta(r: dict) -> list[tuple[str, str]]:
    """The cover's four facts: checked, scope, questions, syllabus."""
    t, rep = T(langs(r)[0]), r["report"]
    return [(t["checked"], t["date"](r["at"])), (t["scope"], _scope_value(r)),
            (t["colQuestions"], t["analysed"](rep["analysed"], rep["questions"])), (t["syllabusLabel"], t["syllabus"])]


def _figures(rep: dict, lang: str) -> list[dict]:
    """Key figures: key points (the large one), lesson hours, points, marks."""
    t, b = T(lang), rep["breadth"]
    kp, pts, hrs = b["keyPoints"], b["points"], b["hours"]
    return [{"label": t["keyPoints"], "value": share_text(kp["hit"], kp["of"]), "detail": t["headline"](kp["hit"], kp["of"]),
             "bar": kp["hit"] / kp["of"] if kp["of"] else 0},
            {"label": t["hours"], "value": share_text(hrs["hit"], hrs["of"]),
             "detail": t["hoursOf"](marks_text(hrs["hit"]), marks_text(hrs["of"])), "bar": hrs["hit"] / hrs["of"] if hrs["of"] else 0},
            {"label": t["points"], "value": share_text(pts["hit"], pts["of"]), "detail": t["ofN"](str(pts["hit"]), str(pts["of"])),
             "bar": pts["hit"] / pts["of"] if pts["of"] else 0},
            {"label": t["marks"], "value": marks_text(rep["marks"]["total"]), "detail": "", "bar": None}]


def _tiles(rep: dict, lang: str) -> list[tuple[str, str, str]]:
    """The figures for the chat summary: (label, value, detail)."""
    t, kp = T(lang), rep["breadth"]["keyPoints"]
    out = [(f["label"], f["value"], f["detail"]) for f in _figures(rep, lang)]
    out[0] = (out[0][0], out[0][1], t["ofN"](str(kp["hit"]), str(kp["of"])))
    return out


def _confidence_line(rep: dict, lang: str) -> str:
    c = rep["confidence"]
    tagged = c["high"] + c["medium"] + c["low"]
    pc = [percent(c[k] / tagged if tagged else None) for k in CONFIDENCES]
    return T(lang)["confidence"](*pc)


def glance(r: dict) -> list[str]:
    """'At a glance': the editor's plain sentences about the paper or set."""
    L, N = langs(r)
    t, rep = T(L), r["report"]
    facts = insights(rep)
    hit, of = rep["breadth"]["keyPoints"]["hit"], rep["breadth"]["keyPoints"]["of"]
    subject = t["subjectSet"] if r.get("papers") else t["subjectPaper"]
    counted = rep["elective"]["counted"]
    codes = scope_text(r)
    if codes is not None:
        parts = t["partsScope"](codes)
    elif counted:
        parts = t["partsWith"](t["electivePart1"] if counted == "EL1" else t["electivePart2"])
    else:
        parts = t["partsCompulsory"]
    out = [t["glanceCoverage"](subject, hit, of, share_text(hit, of), parts)]
    if facts["best"]:
        out.append(t["glanceBest"](t["paperJoin"].join(
            t["sectionCount"](s["topic"]["code"], s["topic"][N], s["hit"], s["of"]) for s in facts["best"])))
    out.append(t["glanceUntested"](t["paperJoin"].join(f"{s['topic']['code']} {s['topic'][N]}" for s in facts["untested"]))
               if facts["untested"] else t["glanceAllSections"])
    if facts["topSkill"]:
        out.append(t["glanceSkill"](_band(t, facts["topSkill"]), percent(facts["skills"][facts["topSkill"]])))
    return out


def _band(t: dict, band: str) -> str:
    return {"know": t["bandKnow"], "apply": t["bandApply"], "evaluate": t["bandEvaluate"]}[band]


def _conf(t: dict, conf: str) -> str:
    return {"high": t["confHigh"], "medium": t["confMedium"], "low": t["confLow"]}[conf]


def report_notes(r: dict) -> list[str]:
    """The notes under the gaps: the topics counted within (or the elective counted), the
    places outside them, unmatched marks, questions not analysed, and a warning when the AI
    was unsure of a quarter of the marks or more."""
    t, rep = T(langs(r)[0]), r["report"]
    notes = []
    codes = scope_text(r)
    if codes is not None:
        notes.append(t["scopeCounted"](codes))
    else:
        counted = rep["elective"]["counted"]
        notes.append(t["electiveCounted"](t["electivePart1"] if counted == "EL1" else t["electivePart2"])
                     if counted else t["electiveNone"])
    if rep.get("outside"):
        notes.append(t["outsideScope"](t["listJoin"].join(t["where"](w) for w in rep["outside"])))
    if rep["marks"]["untagged"] > 0:
        notes.append(t["untagged"](marks_text(rep["marks"]["untagged"])))
    if rep["missing"] > 0:
        notes.append(t["notAnalysed"](rep["missing"]))
    low = insights(rep)["lowConfidence"]
    if low >= 0.25:
        notes.append(t["checkLow"](percent(low)))
    return notes


def _cell(m) -> str:
    return marks_text(m) if m > 0 else ""


def pick_name(syl: dict, code: str, names: str) -> str:
    """'C · Price elasticity of demand · Arc elasticity' as the editor's appendix prints a pick."""
    hit = lookup(syl, code)
    if not hit:
        return code
    tp, kp, p = hit
    return f"{tp['code']} · {kp[names]}" + (f" · {p[names]}" if p and p["en"] != kp["en"] else "")


def _key_point_skills(kp: dict, t: dict) -> str:
    return t["listJoin"].join(f"{_band(t, b)} {marks_text(kp['bands'][b])}" for b in BANDS if kp["bands"][b] > 0)


def _topic_note(tp: dict, t: dict) -> str:
    note = t["keyPointsOf"](*topic_tally(tp)) if tp["counted"] else t["notCounted"]
    if tp["marks"] > 0:
        note += f" · {t['unitMarks'](marks_text(tp['marks']))} ({percent(tp['marksShare'])})"
    return note


def paper_label(p: dict, lang: str) -> str:
    """'Paper 2 · Mock B' as the editor prints it; just 'Paper 2' when the name says no more."""
    label = T(lang)["paper"](p["paper"])
    plain = re.sub(r"\s+", "", p["title"]).lower()
    same = {f"paper{p['paper']}", f"p{p['paper']}", f"卷{zh_number(p['paper'])}", f"試卷{zh_number(p['paper'])}",
            re.sub(r"\s+", "", label).lower()}
    return label if not plain or plain in same else f"{label} · {p['title']}"


def summary_md(r: dict, path: str | None = None) -> str:
    """The short answer for the chat: words in the report's language, names in the paper's."""
    L, N = langs(r)
    rep = r["report"]
    t = T(L)
    c, semi = ("：", "；") if L == "zh" else (": ", "; ")
    lp, rp = ("（", "）") if L == "zh" else (" (", ")")
    title = f"**{t['reportTitle']}**" + (f" · {r['title']}" if r["title"] else "")
    lines = [title, _scope_text(r), ""]
    for label, value, detail in _tiles(rep, L):
        lines.append(f"- {label}{c}**{value}**" + (f"{lp}{detail}{rp}" if detail else ""))
    for p in r.get("papers") or []:
        b = p["report"]["breadth"]
        lines.append(f"- {paper_label(p, L)}{c}{t['keyPoints']} "
                     f"{share_text(b['keyPoints']['hit'], b['keyPoints']['of'])}, {t['marks']} {marks_text(p['report']['marks']['total'])}")
    lines += ["", ("" if L == "zh" else " ").join(glance(r)), ""]
    facts = insights(rep, 3)
    if facts["biggestGaps"]:
        lines.append(f"- {t['biggestGaps']}{c}" + semi.join(
            f"{kp[N]}{lp}{tp['code']} · {t['aboutHours'](marks_text(kp['hours']))}{rp}" for tp, kp in facts["biggestGaps"]))
    else:
        lines.append(f"- {t['gapsNone']}")
    notes = report_notes(r)
    if notes:
        lines.append(f"- {' '.join(notes)}")
    if path:
        lines.append(f"\n{t['reportFile']}{c}{path}")
    return "\n".join(lines)


def report_md(r: dict, syl: dict) -> str:
    """The whole report as Markdown, in the editor's sections and order."""
    L, N = langs(r)
    rep = r["report"]
    t = T(L)
    facts = insights(rep)
    c = "：" if L == "zh" else ": "
    figs = _figures(rep, L)
    out = [f"# {r['title'] or t['reportTitle']}", "", f"**{t['brand']} · {t['reportTitle']}**", ""]
    out += [f"{label}{c}{value}  " for label, value in _meta(r)]
    out += ["", f"_{t['disclaimer']}_", "", f"## {t['keyFigures']}", "",
            "| " + " | ".join(f["label"] for f in figs) + " |", "|---|---|---|---|",
            "| " + " | ".join(f"**{f['value']}** {f['detail']}".strip() for f in figs) + " |", "",
            _confidence_line(rep, L), "", f"## {t['atAGlance']}", "", ("" if L == "zh" else " ").join(glance(r)), ""]
    if facts["skills"]:
        out += [f"**{t['skillsTitle']}**{c}" + t["listJoin"].join(
            f"{_band(t, b)} {percent(facts['skills'][b])}" for b in BANDS), ""]
    if r.get("papers"):
        out += [f"## {t['byPaper']}", "", f"| {t['colPaper']} | {t['colQuestions']} | {t['colMarks']} | {t['colTested']} |",
                "|---|---|---|---|"]
        for p in r["papers"]:
            pr, kp = p["report"], p["report"]["breadth"]["keyPoints"]
            out.append(f"| {paper_label(p, L)} | {pr['analysed']} | {marks_text(pr['marks']['total'])} | "
                       f"{share_text(kp['hit'], kp['of'])} ({t['ofN'](str(kp['hit']), str(kp['of']))}) |")
        out.append("")
    out += [f"## {t['bySection']}", "", f"_{t['bySectionHint']}_", "",
            f"| | {t['colSection']} | {t['colTested']} | {t['colShare']} |", "|---|---|---|---|"]
    for s in facts["sections"]:
        tp = s["topic"]
        out.append(f"| {tp['code']} | {tp[N]}{'' if tp['counted'] else ' · ' + t['notCounted']} | {s['hit']} / {s['of']} | "
                   f"{percent(tp['marksShare']) if tp['marks'] > 0 else '–'} |")
    out += ["", f"## {t['gapsTitle']}", ""]
    g = gaps(rep)
    notes = report_notes(r)
    if not g:
        out += [f"**{t['gapsNone']}**", ""]
        if notes:
            out += [" ".join(notes), ""]
    else:
        out += [f"**{t['gapsLead'](facts['gapCount'])}**", ""]
        if facts["untested"]:
            out += [f"{t['untestedSections']}{c}" + t["paperJoin"].join(
                f"{s['topic']['code']} {s['topic'][N]}" for s in facts["untested"]), ""]
        out += [f"### {t['biggestGaps']}", "", f"_{t['biggestGapsHint']}_", ""]
        out += [f"{i}. **{kp[N]}** · {tp['code']} {tp[N]} · {t['aboutHours'](marks_text(kp['hours']))}"
                for i, (tp, kp) in enumerate(facts["biggestGaps"], 1)]
        out += ["", f"### {t['allGaps']}", ""]
        for tp, miss in g:
            out += [f"**{tp['code']} {tp[N]}** · {t['keyPointsOf'](*topic_tally(tp))}  ",
                    t["pointsJoin"].join(kp[N] for kp in miss), ""]
        if notes:
            out += [f"**{t['notes']}:** " + " ".join(notes), ""]
    out += [f"## {t['topicByTopic']}", "", f"_{t['topicByTopicHint']}_", ""]
    for tp in rep["topics"]:
        out += [f"### {tp['code']} {tp[N]} · {_topic_note(tp, t)}", "",
                f"| {t['colKeyPoint']} | {t['colTestedIn']} | {t['colMarks']} | {t['colSkills']} |", "|---|---|---|---|"]
        for kp in tp["keyPoints"]:
            pts = f" ({t['pointsLine'](t['pointsJoin'].join(p[N] for p in kp['points']))})" if kp["points"] else ""
            where = t["listJoin"].join(t["where"](w) for w in kp["where"]) if kp["hit"] else t["notTested"]
            out.append(f"| {kp[N]}{pts} | {where} | {_cell(kp['marks'])} | {_key_point_skills(kp, t)} |")
        out.append("")
    out += [f"## {t['appendix']}", "", f"_{t['appendixHint']}_", ""]
    papers = list(dict.fromkeys(u["where"].get("paper") for u in rep["units"]))
    for paper in papers:
        if paper is not None:
            out += [f"### {t['paper'](paper)}", ""]
        out += [f"| {t['colQuestion']} | {t['colMarks']} | {t['colTests']} | {t['colSkill']} | {t['colNote']} |",
                "|---|---|---|---|---|"]
        for u in (u for u in rep["units"] if u["where"].get("paper") == paper):
            q, m = t["where"]({"at": u["where"]["at"]}), marks_text(u["marks"])
            if not u["ok"] or not u["picks"]:
                out.append(f"| **{q}** | {m} | {t['unitFailed'] if not u['ok'] else t['unitNone']} | | |")
            for i, p in enumerate(u["picks"]):
                label = pick_name(syl, p["code"], N)
                label = f"**{label}**" if p["main"] else label
                out.append(f"| {'**' + q + '**' if i == 0 else ''} | {m if i == 0 else ''} | {label} "
                           f"({t['main'] if p['main'] else t['also']}) | {_band(t, p['band'])} · {t['sure'](_conf(t, p['conf']))} | "
                           f"{p['why'].replace('|', '/')} |")
        out.append("")
    out += [f"_{t['denominators']}_", "", f"_{r['tool']} · {rep['syllabus']}_", ""]
    return "\n".join(out)


def report_html(r: dict, syl: dict) -> str:
    """Self-contained HTML (prints to PDF in any browser, Chinese included)."""
    import html as h
    body, in_table, in_list = [], False, False
    for line in report_md(r, syl).splitlines():
        if line.startswith("|"):
            cells = [h.escape(cell.strip()) for cell in line.strip().strip("|").split("|")]
            cells = [re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", cell) for cell in cells]
            if set("".join(cells)) <= set("-"):
                continue
            if not in_table:
                body.append("<table>")
                in_table = True
                body.append("<tr>" + "".join(f"<th>{cell}</th>" for cell in cells) + "</tr>")
            else:
                body.append("<tr>" + "".join(f"<td>{cell}</td>" for cell in cells) + "</tr>")
            continue
        if in_table:
            body.append("</table>")
            in_table = False
        text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", h.escape(line.rstrip()))
        if line.startswith("- "):
            if not in_list:
                body.append("<ul>")
                in_list = True
            body.append(f"<li>{text[2:]}</li>")
            continue
        if in_list:
            body.append("</ul>")
            in_list = False
        if line.startswith("# "):
            body.append(f"<h1>{text[2:]}</h1>")
        elif line.startswith("## "):
            body.append(f"<h2>{text[3:]}</h2>")
        elif line.startswith("### "):
            body.append(f"<h3>{text[4:]}</h3>")
        elif line.startswith("_") and line.endswith("_"):
            body.append(f"<p class=small>{text.strip('_')}</p>")
        elif line.strip():
            body.append(f"<p>{text}</p>")
    if in_table:
        body.append("</table>")
    if in_list:
        body.append("</ul>")
    css = ("body{font-family:Arial,'Noto Sans TC','PingFang TC','Microsoft JhengHei',sans-serif;max-width:52em;"
           "margin:2em auto;color:#1b2230;line-height:1.5}h1{font-size:1.9em;margin:.2em 0 .5em}"
           "h2{font-size:1.25em;border-bottom:1.5px solid #1e5d8a;padding-bottom:.2em;margin-top:1.6em}"
           "h3{font-size:1.02em;margin:1.1em 0 .3em}table{border-collapse:collapse;width:100%;margin:.4em 0}"
           "td,th{border-bottom:1px solid #dde2e8;padding:.3em .45em;text-align:left;vertical-align:top;font-size:.9em}"
           "th{border-bottom:1px solid #8b94a3;color:#566072;font-weight:600}.small{color:#566072;font-size:.85em}"
           "ul{margin:.2em 0 .6em}")
    words = langs(r)[0]
    return (f"<!doctype html><html lang='{'zh-Hant-HK' if words == 'zh' else 'en'}'><meta charset='utf-8'>"
            f"<title>{h.escape(T(words)['reportTitle'])}</title><style>{css}</style><body>"
            + "\n".join(body) + "</body></html>\n")


# ---------------------------------------------------------------------------
# PDF (matplotlib only, so it runs in every AI sandbox)
# ---------------------------------------------------------------------------

CJK_FONTS = ["Noto Sans CJK TC", "Noto Sans CJK HK", "Source Han Sans TC", "PingFang TC", "PingFang HK",
             "Microsoft JhengHei", "Heiti TC", "Noto Serif CJK TC", "Songti TC", "PMingLiU", "MingLiU",
             "Noto Sans TC", "Noto Serif TC", "Noto Sans CJK SC", "Noto Sans CJK JP", "WenQuanYi Zen Hei",
             "Microsoft YaHei", "SimHei", "Arial Unicode MS"]
LATIN_FONTS = ["Liberation Sans", "Arial", "Helvetica", "DejaVu Sans"]
CJK_URL = "https://raw.githubusercontent.com/google/fonts/main/ofl/notosanstc/NotoSansTC%5Bwght%5D.ttf"
FONT_DIRS = [".", str(HERE), "/mnt/data", "/mnt/user-data/uploads", "/mnt/user-data", "/home/user",
             "/workspace", "/tmp", os.path.expanduser("~"), os.path.join(os.path.expanduser("~"), ".cache", "dsecov")]


def _fonts(need_cjk: bool):
    """(family list, has_cjk).  Chinese font: installed -> uploaded file next to
    the script / in the chat -> any installed font with Chinese -> download."""
    from matplotlib import font_manager as fm
    have = {f.name for f in fm.fontManager.ttflist}
    latin = next((f for f in LATIN_FONTS if f in have), "DejaVu Sans")
    if not need_cjk:
        return [latin], False

    def has_cjk(path):
        try:
            from matplotlib.ft2font import FT2Font
            return FT2Font(path).get_char_index(ord("經")) > 0
        except Exception:
            return False

    def add(path):
        try:
            fm.fontManager.addfont(path)
            return fm.FontProperties(fname=path).get_name()
        except Exception:
            return None

    cjk = next((f for f in CJK_FONTS if f in have), None)
    if not cjk:
        for d in FONT_DIRS:
            for f in sorted(glob.glob(os.path.join(d, "*.[tToO][tT][fFcC]"))):
                if has_cjk(f) and (cjk := add(f)):
                    break
            if cjk:
                break
    if not cjk:
        cjk = next((f.name for f in fm.fontManager.ttflist if has_cjk(f.fname)), None)
    if not cjk:
        path = os.path.join(FONT_DIRS[-1], "NotoSansTC.ttf")
        try:
            if not os.path.exists(path):
                import urllib.request
                os.makedirs(FONT_DIRS[-1], exist_ok=True)
                with urllib.request.urlopen(CJK_URL, timeout=20) as r, open(path + ".part", "wb") as f:
                    f.write(r.read())
                os.replace(path + ".part", path)
            cjk = add(path)
        except Exception:
            cjk = None
    if not cjk:
        print("dsecov: NO CHINESE FONT - the PDF would show boxes for Chinese; "
              "send the .html report instead (open it and print to PDF)", file=sys.stderr)
        return [latin], False
    # Latin first, then the Chinese face (as the editor), where matplotlib falls back per glyph (3.6+);
    # older matplotlib takes the first family only, and the Chinese face has Latin letters too
    import matplotlib
    new = tuple(int(x) for x in re.findall(r"\d+", matplotlib.__version__)[:2]) >= (3, 6)
    return ([latin, cjk] if new else [cjk, latin]), True


def pack_blocks(blocks: list[dict], heights: list[float], heads: dict, room: float) -> list[list[dict]]:
    """The editor's `packBlocks`: sheets from measured heights. In order, a new sheet when
    the next block (with its table's head, and for a heading the block after it) does not
    fit, or when it starts a major section (`breakBefore`, or `breakUnless` when less than
    that share of the sheet is free). A table's head goes first on every sheet it starts."""
    pages, page, used, open_ = [], [], 0.0, None

    def head_of(table):
        return heads.get(table, 0) if table else 0

    for i, b in enumerate(blocks):
        table = b.get("table")
        need = heights[i] + (head_of(table) if table and open_ != table else 0)
        if b.get("keepWithNext") and i + 1 < len(blocks):
            need += heights[i + 1] + head_of(blocks[i + 1].get("table"))
        cornered = b.get("breakUnless") is not None and room - used < b["breakUnless"] * room
        if page and (b.get("breakBefore") or cornered or used + need > room):
            pages.append(page)
            page, used, open_ = [], 0.0, None
        if table and open_ != table:
            page.append({"head": table})
            used += head_of(table)
        page.append({"block": i})
        used += heights[i]
        open_ = table
    if page:
        pages.append(page)
    return pages


PX = 0.75            # the editor lays the report out in CSS px; 1 px = 0.75 pt
_C = {"ink": "#1b2230", "muted": "#566072", "faint": "#8b94a3", "rule": "#dde2e8", "track": "#e6eaf0",
      "accent": "#1e5d8a", "accentSoft": "#edf3f8", "panel": "#f5f7f9", "warnBg": "#fdf6ea", "warnRule": "#efd5a6",
      "warnInk": "#7a4800", "white": "#ffffff"}
_SKILL_COLOURS = {"know": "#a9cbe3", "apply": "#4a8bbd", "evaluate": "#1b4a6e"}
_TOKEN = re.compile(r"[⺀-鿿　-〿＀-￯豈-﫿]|[^\s⺀-鿿　-〿＀-￯豈-﫿]+\s*|\s+")
_NO_LINE_START = set("、。，；：！？）」』〉》,.;:!?)%")


class _Canvas:
    """An A4 sheet in pt, y down from the top, drawn with matplotlib. While measuring
    (`ax is None`) every draw call is skipped but heights are still returned, so one
    function both measures and draws a block, as the editor measures then prints."""
    W, H = 595.28, 841.89
    TOP, SIDE, BOTTOM = 70 * PX, 60 * PX, 68 * PX

    def __init__(self, family, fonttype):
        import matplotlib
        matplotlib.use("Agg")
        from matplotlib.backends.backend_agg import RendererAgg
        from matplotlib.font_manager import FontProperties
        matplotlib.rcParams.update({"font.family": family, "pdf.fonttype": fonttype, "axes.unicode_minus": False})
        # measured at 20x (hinting and whole-pixel rounding at 72 dpi skew small text)
        self.family, self._fp, self._r, self._w = family, FontProperties, RendererAgg(10, 10, 72 * 20), {}
        self.x0, self.cw = self.SIDE, self.W - 2 * self.SIDE
        self.room = self.H - self.TOP - self.BOTTOM
        self.ax = None

    # measuring
    def width(self, s: str, size: float, bold: bool = False) -> float:
        key = (s, size, bold)
        if key not in self._w:
            prop = self._fp(family=self.family, size=size, weight="bold" if bold else "normal")
            self._w[key] = self._r.get_text_width_height_descent(s, prop, ismath=False)[0] / 20
        return self._w[key]

    class _Dry:
        def __init__(self, c):
            self.c = c

        def __enter__(self):
            self.ax, self.c.ax = self.c.ax, None

        def __exit__(self, *exc):
            self.c.ax = self.ax

    def dry(self):
        """Measure without drawing (to size a box before its content goes in)."""
        return self._Dry(self)

    def layout(self, runs, size: float, width: float) -> list[list[tuple]]:
        """Wrap runs [(text, bold, colour)] into lines of (text, bold, colour, x)."""
        lines, x = [[]], 0.0
        for text, bold, colour in runs:
            for k, part in enumerate(str(text).split("\n")):
                if k:
                    lines.append([])
                    x = 0.0
                for tok in _TOKEN.findall(part):
                    tw = self.width(tok, size, bold)
                    if x + tw > width + 0.01 and any(t[0].strip() for t in lines[-1]) and tok[0] not in _NO_LINE_START:
                        tok = tok.lstrip()
                        lines.append([])
                        x = 0.0
                        if not tok:
                            continue
                        tw = self.width(tok, size, bold)
                    lines[-1].append((tok, bold, colour, x))
                    x += tw
        return lines

    def line_width(self, line, size) -> float:
        if not line:
            return 0.0
        tok, bold, _, x = line[-1]
        return x + self.width(tok.rstrip(), size, bold)

    # drawing
    def new_sheet(self):
        import matplotlib.pyplot as plt
        self.fig = plt.figure(figsize=(self.W / 72, self.H / 72))
        self.ax = self.fig.add_axes([0, 0, 1, 1])
        self.ax.set_xlim(0, self.W)
        self.ax.set_ylim(self.H, 0)
        self.ax.axis("off")

    def text(self, x, y, s, size, bold=False, colour=_C["ink"], ha="left"):
        """One line; y is the top of its line box (line height 1.5)."""
        if self.ax is not None and s:
            self.ax.text(x, y + 0.25 * size + 0.86 * size, s, fontsize=size, fontweight="bold" if bold else "normal",
                         color=colour, ha=ha, va="baseline")

    def rich(self, x, y, w, runs, size, lh=1.5, ha="left") -> float:
        """Wrapped runs of differently styled text; returns the height."""
        lines = self.layout(runs, size, w)
        L = size * lh
        if self.ax is not None:
            for i, line in enumerate(lines):
                shift = w - self.line_width(line, size) if ha == "right" else 0
                base = y + i * L + (L - size) / 2 + 0.86 * size
                j = 0
                while j < len(line):         # one text call per run of the same style
                    tok, bold, colour, tx = line[j]
                    s = tok
                    while j + 1 < len(line) and line[j + 1][1:3] == (bold, colour):
                        j += 1
                        s += line[j][0]
                    self.ax.text(x + shift + tx, base, s.rstrip() if j == len(line) - 1 else s, fontsize=size,
                                 fontweight="bold" if bold else "normal", color=colour, ha="left", va="baseline")
                    j += 1
        return len(lines) * L

    def para(self, x, y, w, s, size, bold=False, colour=_C["ink"], lh=1.5, ha="left") -> float:
        return self.rich(x, y, w, [(s, bold, colour)], size, lh, ha) if s else 0.0

    def hline(self, x1, x2, y, colour, lw):
        if self.ax is not None:
            self.ax.plot([x1, x2], [y, y], color=colour, lw=lw, solid_capstyle="butt")

    def box(self, x, y, w, h, fill=None, edge=None, lw=0.75, r=0.0, corners=(1, 1, 1, 1), sides=(1, 1, 1, 1)):
        """A rectangle with rounded corners (tl, tr, br, bl on/off) and the stroked sides
        (top, right, bottom, left) - an open side lets a panel run over several blocks."""
        if self.ax is None or w <= 0 or h <= 0:
            return
        from matplotlib.patches import PathPatch
        from matplotlib.path import Path as P
        r = min(r, w / 2, h / 2)
        tl, tr, br, bl = (r if on else 0.0 for on in corners)
        k = 0.5523                    # a quarter circle as one cubic curve
        # four sides clockwise from the top, each a line then the corner that ends it
        starts = [(x + tl, y), (x + w, y + tr), (x + w - br, y + h), (x, y + h - bl)]
        sides_pts = [
            [(x + w - tr, y)] + ([(x + w - tr + k * tr, y), (x + w, y + tr - k * tr), (x + w, y + tr)] if tr else []),
            [(x + w, y + h - br)] + ([(x + w, y + h - br + k * br), (x + w - br + k * br, y + h), (x + w - br, y + h)] if br else []),
            [(x + bl, y + h)] + ([(x + bl - k * bl, y + h), (x, y + h - bl + k * bl), (x, y + h - bl)] if bl else []),
            [(x, y + tl)] + ([(x, y + tl - k * tl), (x + tl - k * tl, y), (x + tl, y)] if tl else []),
        ]

        def codes(pts):
            return [P.LINETO] + [P.CURVE4] * (len(pts) - 1)
        if fill:
            verts, cs = [starts[0]], [P.MOVETO]
            for pts in sides_pts:
                verts += pts
                cs += codes(pts)
            self.ax.add_patch(PathPatch(P(verts + [starts[0]], cs + [P.CLOSEPOLY]), facecolor=fill, edgecolor="none", lw=0))
        if edge:
            for on, start, pts in zip(sides, starts, sides_pts):
                if on:
                    self.ax.add_patch(PathPatch(P([start] + pts, [P.MOVETO] + codes(pts)), facecolor="none",
                                                edgecolor=edge, lw=lw, capstyle="butt"))

    def bar(self, x, y, w, h, value, colour=_C["accent"]):
        self.box(x, y, w, h, fill=_C["track"], r=h / 2)
        v = max(0.0, min(1.0, value or 0))
        if v > 0:
            self.box(x, y, max(w * v, h), h, fill=colour, r=h / 2)

    def badge(self, x, y, code, muted=False) -> tuple[float, float]:
        """The topic code in a small rounded tag; returns (width, height)."""
        w = max(22 * PX, self.width(code, 8, True) + 8 * PX)
        h = 8 * 1.5 + 2 * PX
        self.box(x, y, w, h, fill=_C["panel"] if muted else _C["accentSoft"], r=4 * PX)
        if self.ax is not None:
            self.ax.text(x + w / 2, y + PX + 0.25 * 8 + 0.86 * 8, code, fontsize=8, fontweight="bold",
                         color=_C["faint"] if muted else _C["accent"], ha="center", va="baseline")
        return w, h


def _cols(c: _Canvas, spec: list[float]) -> list[tuple[float, float]]:
    """Grid columns: fixed widths in px; 0 = the flexible column. -> [(x, width)]."""
    fixed = sum(s * PX for s in spec if s)
    flex = c.cw - fixed
    out, x = [], c.x0
    for s in spec:
        w = s * PX if s else flex
        out.append((x, w))
        x += w
    return out


_GRID = {"papers": [0, 64, 56, 200], "sections": [30, 0, 170, 64], "keyPoints": [0, 150, 44, 118],
         "units": [64, 50, 0], "picks": [0, 84, 0]}


def _row(c: _Canvas, y: float, cells: list, pad_y: float, rule=True, middle=False) -> float:
    """A table row: cells are functions (y) -> height drawn in their column; a rule below."""
    with c.dry():
        hs = [f(y) for f in cells]
    h = max(hs) + 2 * pad_y
    for f, ch in zip(cells, hs):
        f(y + pad_y + ((h - 2 * pad_y - ch) / 2 if middle else 0))
    if rule:
        c.hline(c.x0, c.x0 + c.cw, y + h, _C["rule"], 0.5)
    return h


def _report_blocks(r: dict, syl: dict, c: _Canvas):
    """The report as blocks in reading order, and the table heads (the editor's
    `reportBlocks` / `tableHeads`). Each block is fn(y) -> height."""
    L, N = langs(r)
    t, rep = T(L), r["report"]
    facts = insights(rep)
    x0, cw = c.x0, c.cw
    out = []
    upper = (lambda s: s.upper()) if L == "en" else (lambda s: s)
    title = r["title"] or t["reportTitle"]

    def add(fn, **opts):
        out.append(dict(opts, fn=fn))

    def heading(text, hint=None, top=18, **opts):
        def fn(y):
            h = top * PX
            h += c.para(x0, y + h, cw, text, 12.5, True)
            h += 4 * PX
            c.hline(x0, x0 + cw, y + h, _C["accent"], 1)
            h += 1
            if hint:
                h += 5 * PX + c.para(x0, y + h + 5 * PX, cw, hint, 8.5, colour=_C["muted"])
            return h + 8 * PX
        add(fn, keepWithNext=True, **opts)

    # 1. Title and what was checked
    def cover(y):
        h = c.para(x0, y, cw, upper(f"{t['brand']} · {t['reportTitle']}"), 8, True, _C["accent"])
        h += 6 * PX
        h += c.para(x0, y + h, cw, title, 21, True, lh=1.2) + 12 * PX
        c.hline(x0, x0 + cw, y + h, _C["rule"], 0.75)
        meta = _meta(r)
        gap = 12 * PX
        l1 = max(c.width(meta[0][0], 9), c.width(meta[2][0], 9))
        l2 = max(c.width(meta[1][0], 9), c.width(meta[3][0], 9))
        vw = (cw - l1 - l2 - 3 * gap) / 2
        yy = y + h + 10 * PX
        for (a, av), (b, bv) in ((meta[0], meta[1]), (meta[2], meta[3])):
            xs = [x0, x0 + l1 + gap, x0 + l1 + gap + vw + gap, x0 + l1 + 2 * gap + vw + l2 + gap]
            rh = max(c.para(xs[0], yy, l1 + 1, a, 9, colour=_C["muted"]), c.para(xs[1], yy, vw, av, 9),
                     c.para(xs[2], yy, l2 + 1, b, 9, colour=_C["muted"]), c.para(xs[3], yy, vw, bv, 9))
            yy += rh + 4 * PX
        yy += 10 * PX - 4 * PX
        c.hline(x0, x0 + cw, yy, _C["rule"], 0.75)
        h = yy - y + 8 * PX
        h += c.para(x0, y + h, cw, t["disclaimer"], 8, colour=_C["muted"])
        return h + 6 * PX
    add(cover)

    # 2. Key figures
    heading(t["keyFigures"], top=12)

    def figures(y):
        figs = _figures(rep, L)
        gap = 10 * PX
        fr = (cw - 3 * gap) / 4.55
        widths = [1.55 * fr, fr, fr, fr]

        def big(x, y, w):
            f = figs[0]
            h = c.para(x, y, w, f["label"], 8.5, colour=_C["muted"])
            h += c.para(x, y + h, w, f["value"], 28, True, _C["accent"], lh=1.1)
            h += c.para(x, y + h, w, f["detail"], 9) + 7 * PX
            c.bar(x, y + h, w, 8 * PX, f["bar"])
            return h + 8 * PX

        def small(f, x, y, w):
            h = max(c.para(x, y, w, f["label"], 8, colour=_C["muted"]), 2.4 * 8)
            h += c.para(x, y + h, w, f["value"], 17, True, lh=1.15)
            if f["detail"]:
                h += c.para(x, y + h, w, f["detail"], 8, colour=_C["muted"]) + 5 * PX
            if f["bar"] is not None:
                c.bar(x, y + h, w, 5 * PX, f["bar"])
                h += 5 * PX
            return h

        with c.dry():
            hb = big(0, 0, widths[0] - 28 * PX) + 24 * PX
            hs = [small(f, 0, 0, widths[1] - 24 * PX) + 20 * PX for f in figs[1:]]
        ch = max([hb] + hs)
        x = x0
        c.box(x, y, widths[0], ch, fill=_C["accentSoft"], r=8 * PX)
        big(x + 14 * PX, y + 12 * PX, widths[0] - 28 * PX)
        for f, w in zip(figs[1:], widths[1:]):
            x += gap + (widths[0] if x == x0 else w)
            c.box(x, y, w, ch, edge=_C["rule"], r=8 * PX)
            small(f, x + 12 * PX, y + 10 * PX, w - 24 * PX)
        h = ch + 6 * PX
        return h + c.para(x0, y + h, cw, _confidence_line(rep, L), 8, colour=_C["muted"])
    add(figures)

    # 3. At a glance, then the skills the marks go to
    heading(t["atAGlance"])

    def glance_block(y):
        text = ("" if L == "zh" else " ").join(glance(r))
        with c.dry():
            th = c.para(0, 0, cw - 28 * PX, text, 10, lh=1.65)
        h = th + 22 * PX
        c.box(x0, y, cw, h, fill=_C["panel"], r=8 * PX)
        c.para(x0 + 14 * PX, y + 11 * PX, cw - 28 * PX, text, 10, lh=1.65)
        return h
    add(glance_block)
    if facts["skills"]:
        def skills(y):
            sk = facts["skills"]
            h = 12 * PX + c.para(x0, y + 12 * PX, cw, t["skillsTitle"], 9, True) + 6 * PX
            bh = 12 * PX
            c.box(x0, y + h, cw, bh, fill=_C["track"], r=bh / 2)
            shown = [b for b in BANDS if sk[b] > 0]
            x = x0
            for i, b in enumerate(shown):
                w = cw * sk[b]
                c.box(x, y + h, w, bh, fill=_SKILL_COLOURS[b], r=bh / 2,
                      corners=(i == 0, i == len(shown) - 1, i == len(shown) - 1, i == 0))
                x += w
            h += bh + 6 * PX
            x = x0
            for b in BANDS:
                sw = 9 * PX
                c.box(x, y + h + (8.5 * 1.5 - sw) / 2, sw, sw, fill=_SKILL_COLOURS[b], r=2 * PX)
                x += sw + 5 * PX
                word, pct = _band(t, b) + " ", percent(sk[b])
                c.rich(x, y + h, cw, [(word, False, _C["ink"]), (pct, True, _C["ink"])], 8.5)
                x += c.width(word, 8.5) + c.width(pct, 8.5, True) + 18 * PX
            return h + 8.5 * 1.5
        add(skills)

    # 4. A whole set: each paper
    if r.get("papers"):
        heading(t["byPaper"])
        cols = _cols(c, _GRID["papers"])
        for p in r["papers"]:
            def paper_row(y, p=p):
                pr, kp = p["report"], p["report"]["breadth"]["keyPoints"]
                label = paper_label(p, L)
                head, _, rest = label.partition(" · ")
                pad = 6 * PX

                def tested(yy):
                    (x, w) = cols[3]
                    c.bar(x + pad, yy + (13.5 - 7 * PX) / 2, 80 * PX, 7 * PX, kp["hit"] / kp["of"] if kp["of"] else 0)
                    xx = x + pad + 80 * PX + 8 * PX
                    return c.rich(xx, yy, w - 2 * pad - 80 * PX - 8 * PX,
                                  [(share_text(kp["hit"], kp["of"]) + " ", False, _C["ink"]),
                                   (f"({t['ofN'](str(kp['hit']), str(kp['of']))})", False, _C["muted"])], 9)
                return _row(c, y, [
                    lambda yy: c.rich(cols[0][0] + pad, yy, cols[0][1] - 2 * pad,
                                      [(head, True, _C["ink"])] + ([(" · " + rest, False, _C["muted"])] if rest else []), 9),
                    lambda yy: c.para(cols[1][0] + pad, yy, cols[1][1] - 2 * pad, str(pr["analysed"]), 9, ha="right"),
                    lambda yy: c.para(cols[2][0] + pad, yy, cols[2][1] - 2 * pad, marks_text(pr["marks"]["total"]), 9, ha="right"),
                    tested], pad, middle=True)
            add(paper_row, table="papers")

    # 5. Every section as a bar
    heading(t["bySection"], t["bySectionHint"])
    scol = _cols(c, _GRID["sections"])
    for s in facts["sections"]:
        def section_row(y, s=s):
            tp, muted = s["topic"], not s["topic"]["counted"]
            ink = _C["faint"] if muted else _C["ink"]
            pad = 6 * PX
            warn = s["hit"] == 0 and not muted

            def badge(yy):
                return c.badge(scol[0][0], yy, tp["code"], muted)[1]

            def bar(yy):
                x, w = scol[2]
                c.bar(x + pad, yy + (13.5 - 7 * PX) / 2, 96 * PX, 7 * PX, s["share"])
                return c.para(x + pad + 96 * PX + 8 * PX, yy, w - 2 * pad - 104 * PX, f"{s['hit']} / {s['of']}", 9, warn,
                              _C["warnInk"] if warn else ink)
            return _row(c, y, [
                badge,
                lambda yy: c.rich(scol[1][0] + pad, yy, scol[1][1] - 2 * pad,
                                  [(tp[N], False, ink)] + ([(" · " + t["notCounted"], False, ink)] if muted else []), 9),
                bar,
                lambda yy: c.para(scol[3][0] + pad, yy, scol[3][1] - 2 * pad,
                                  percent(tp["marksShare"]) if tp["marks"] > 0 else "–", 9, colour=ink, ha="right")],
                5 * PX, middle=True)
        add(section_row, table="sections")

    # 6. Gaps and suggestions: one tinted panel over several blocks
    heading(t["gapsTitle"])
    missing = gaps(rep)
    notes = report_notes(r)

    def panel(content, edge):
        top, bottom = edge in ("top", "only"), edge in ("bottom", "only")

        def fn(y):
            pt, pb, side = (12 if top else 2) * PX, (12 if bottom else 2) * PX, 14 * PX
            with c.dry():
                ch = content(x0 + side, 0, cw - 2 * side)
            h = pt + ch + pb
            corners = (top, top, bottom, bottom)
            c.box(x0, y, cw, h, fill=_C["warnBg"], edge=_C["warnRule"], r=8 * PX, corners=corners,
                  sides=(top, True, bottom, True))
            content(x0 + side, y + pt, cw - 2 * side)
            return h
        add(fn)

    if not missing:
        panel(lambda x, y, w: c.para(x, y, w, t["gapsNone"], 10, True, _C["warnInk"]), "only")
    else:
        def lead(x, y, w):
            h = c.para(x, y, w, t["gapsLead"](facts["gapCount"]), 10.5, True, _C["warnInk"])
            if facts["untested"]:
                h += 8 * PX
                h += c.para(x, y + h, w, t["untestedSections"], 8.5, True, _C["warnInk"]) + 4 * PX
                cx, cy, chip_h = x, y + h, 8.5 * 1.5 + 2 * PX
                for s in facts["untested"]:
                    label = f"{s['topic']['code']} {s['topic'][N]}"
                    cwid = c.width(label, 8.5) + 16 * PX
                    if cx > x and cx + cwid > x + w:
                        cx, cy = x, cy + chip_h + 5 * PX
                    c.box(cx, cy, cwid, chip_h, fill=_C["white"], edge=_C["warnRule"], r=10 * PX)
                    c.text(cx + 8 * PX, cy + PX, label, 8.5)
                    cx += cwid + 5 * PX
                h = cy + chip_h - y
            return h
        panel(lead, "top")

        def biggest(x, y, w):
            h = 8 * PX + c.para(x, y + 8 * PX, w, t["biggestGaps"], 9.5, True, _C["warnInk"])
            h += c.para(x, y + h, w, t["biggestGapsHint"], 8.5, colour=_C["muted"]) + 4 * PX
            for i, (tp, kp) in enumerate(facts["biggestGaps"], 1):
                c.text(x, y + h, f"{i}.", 9, True, _C["warnInk"])
                h += c.rich(x + 18 * PX, y + h, w - 18 * PX,
                            [(kp[N], True, _C["ink"]),
                             (f" · {tp['code']} {tp[N]} · {t['aboutHours'](marks_text(kp['hours']))}", False, _C["muted"])],
                            9) + 3 * PX
            return h
        panel(biggest, "middle")
        panel(lambda x, y, w: 8 * PX + c.para(x, y + 8 * PX, w, t["allGaps"], 9.5, True, _C["warnInk"]), "middle")
        for i, (tp, miss) in enumerate(missing):
            def gap_topic(x, y, w, tp=tp, miss=miss):
                h = 4 * PX + c.rich(x, y + 4 * PX, w, [
                    (f"{tp['code']} {tp[N]}", True, _C["ink"]),
                    (f" · {t['keyPointsOf'](*topic_tally(tp))}", False, _C["muted"])], 8.5)
                h += c.para(x + 10 * PX, y + h, w - 10 * PX, t["pointsJoin"].join(kp[N] for kp in miss), 8.5)
                return h + 2 * PX
            panel(gap_topic, "bottom" if i == len(missing) - 1 and not notes else "middle")
    if notes and missing:
        panel(lambda x, y, w: 8 * PX + c.rich(x, y + 8 * PX, w, [(f"{t['notes']}: ", True, _C["warnInk"]),
                                                               (" ".join(notes), False, _C["muted"])], 8.5), "bottom")
    elif notes:
        add(lambda y: 8 * PX + c.para(x0, y + 8 * PX, cw, " ".join(notes), 8.5, colour=_C["muted"]))

    # 7. Topic by topic
    heading(t["topicByTopic"], t["topicByTopicHint"], top=24, breakUnless=0.4)
    kcol = _cols(c, _GRID["keyPoints"])
    for tp in rep["topics"]:
        def topic_head(y, tp=tp):
            muted = not tp["counted"]
            ink = _C["faint"] if muted else _C["ink"]
            bw, _ = c.badge(x0, y + 14 * PX + (10.5 * 1.5 - 8 * 1.5 - 2 * PX) / 2, tp["code"], muted)
            note = _topic_note(tp, t)
            nw = c.width(note, 8.5)
            name_w = cw - bw - 8 * PX - nw - 8 * PX
            h = c.para(x0 + bw + 8 * PX, y + 14 * PX, name_w, tp[N], 10.5, True, ink)
            c.text(x0 + cw, y + 14 * PX + (10.5 - 8.5) * 1.5 / 2 + (10.5 - 8.5) * 0.36, note, 8.5, colour=_C["muted"], ha="right")
            return 14 * PX + h + 4 * PX
        add(topic_head, keepWithNext=True)
        for kp in tp["keyPoints"]:
            def kp_row(y, kp=kp, muted=not tp["counted"] or kp.get("counted") is False):
                dim = muted or not kp["hit"]
                ink = _C["faint"] if dim else _C["ink"]
                pad = 6 * PX

                def name_cell(yy):
                    x, w = kcol[0]
                    h = c.para(x, yy, w - pad, kp[N], 9, colour=ink)
                    if kp["points"]:
                        h += PX + c.para(x, yy + h + PX, w - pad, t["pointsLine"](t["pointsJoin"].join(p[N] for p in kp["points"])),
                                         7.5, colour=_C["muted"])
                    return h
                where = t["listJoin"].join(t["where"](w) for w in kp["where"]) if kp["hit"] else t["notTested"]
                return _row(c, y, [
                    name_cell,
                    lambda yy: c.para(kcol[1][0] + pad, yy, kcol[1][1] - 2 * pad, where, 9, colour=ink),
                    lambda yy: c.para(kcol[2][0] + pad, yy, kcol[2][1] - 2 * pad, marks_text(kp["marks"]) if kp["marks"] > 0 else "",
                                      9, colour=ink, ha="right"),
                    lambda yy: c.para(kcol[3][0] + pad, yy, kcol[3][1] - 2 * pad, _key_point_skills(kp, t), 8, colour=_C["muted"])],
                    5 * PX)
            add(kp_row, table="keyPoints")

    # 8. Appendix: question by question (a whole set by paper)
    heading(t["appendix"], t["appendixHint"], top=24, breakUnless=0.4)
    ucol = _cols(c, _GRID["units"])
    px0, pw = ucol[2]
    pick_cols = [(px0, (pw - 84 * PX) / 2), (px0 + (pw - 84 * PX) / 2, 84 * PX), (px0 + (pw + 84 * PX) / 2, (pw - 84 * PX) / 2)]
    for paper in dict.fromkeys(u["where"].get("paper") for u in rep["units"]):
        if paper is not None:
            add(lambda y, paper=paper: 10 * PX + c.para(x0, y + 10 * PX, cw, t["paper"](paper), 10, True, _C["accent"]) + 4 * PX,
                keepWithNext=True)
        for u in (u for u in rep["units"] if u["where"].get("paper") == paper):
            def unit_row(y, u=u):
                pad = 6 * PX

                def picks(yy):
                    h = 0.0
                    if not u["ok"] or not u["picks"]:
                        return pad + c.para(px0 + pad, yy, pw - 2 * pad, t["unitFailed"] if not u["ok"] else t["unitNone"], 8.5,
                                            colour=_C["warnInk"] if not u["ok"] else _C["muted"]) + pad
                    for p in u["picks"]:
                        def cells(y2, p=p):
                            a = c.rich(pick_cols[0][0] + pad, y2, pick_cols[0][1] - 2 * pad,
                                       [(pick_name(syl, p["code"], N), p["main"], _C["ink"]),
                                        (f" ({t['main'] if p['main'] else t['also']})", False, _C["faint"])], 8.5)
                            b = c.para(pick_cols[1][0] + pad, y2, pick_cols[1][1] - 2 * pad, _band(t, p["band"]), 8.5,
                                       colour=_C["muted"])
                            b += c.para(pick_cols[1][0] + pad, y2 + b, pick_cols[1][1] - 2 * pad, t["sure"](_conf(t, p["conf"])),
                                        7.5, colour=_C["faint"])
                            w_ = c.para(pick_cols[2][0] + pad, y2, pick_cols[2][1] - 2 * pad, p["why"], 8.5, colour=_C["muted"])
                            return max(a, b, w_)
                        h += pad + cells(yy + h + pad) + pad
                    return h
                with c.dry():
                    ph = picks(0)
                qh = c.para(ucol[0][0], y + pad, ucol[0][1] - pad, t["where"]({"at": u["where"]["at"]}), 8.5, True)
                c.para(ucol[1][0] + pad, y + pad, ucol[1][1] - 2 * pad, marks_text(u["marks"]), 8.5, ha="right")
                picks(y)
                h = max(qh + 2 * pad, ph)
                c.hline(x0, x0 + cw, y + h, _C["rule"], 0.5)
                return h
            add(unit_row, table="units")

    add(lambda y: 14 * PX + c.para(x0, y + 14 * PX, cw, t["denominators"], 7.5, colour=_C["faint"]))

    # the table heads, repeated on each sheet a table runs onto
    def head(spec, labels, right=()):
        cols = _cols(c, spec)

        def fn(y):
            def cell(i):
                x, w = cols[i]
                pad_l = 0 if (spec is _GRID["keyPoints"] or spec is _GRID["units"]) and i == 0 else 6 * PX
                return lambda yy: c.para(x + pad_l, yy, w - pad_l - 6 * PX, upper(labels[i]), 7.5, True, _C["muted"],
                                         ha="right" if i in right else "left")
            cells = [cell(i) for i in range(len(labels))]
            with c.dry():
                hs = [f(y) for f in cells]
            h = max(hs) + 8 * PX
            for f in cells:
                f(y + 4 * PX)
            c.hline(x0, x0 + cw, y + h, _C["faint"], 0.75)
            return h
        return fn

    def units_head(y):
        cols = [ucol[0], ucol[1]] + pick_cols
        labels = [t["colQuestion"], t["colMarks"], t["colTests"], t["colSkill"], t["colNote"]]
        with c.dry():
            hs = [c.para(0, 0, w - 12 * PX, upper(s), 7.5, True) for (x, w), s in zip(cols, labels)]
        h = max(hs) + 8 * PX
        for i, ((x, w), s) in enumerate(zip(cols, labels)):
            pl = 0 if i == 0 else 6 * PX
            c.para(x + pl, y + 4 * PX, w - pl - 6 * PX, upper(s), 7.5, True, _C["muted"], ha="right" if i == 1 else "left")
        c.hline(x0, x0 + cw, y + h, _C["faint"], 0.75)
        return h

    heads = {"papers": head(_GRID["papers"], [t["colPaper"], t["colQuestions"], t["colMarks"], t["colTested"]], (1, 2)),
             "sections": head(_GRID["sections"], ["", t["colSection"], t["colTested"], t["colShare"]], (3,)),
             "keyPoints": head(_GRID["keyPoints"], [t["colKeyPoint"], t["colTestedIn"], t["colMarks"], t["colSkills"]], (2,)),
             "units": units_head}
    return out, heads


def _render_pdf(r: dict, syl: dict, path, family, fonttype) -> int:
    """Measure every block, pack them into sheets as the editor does, then draw the sheets
    with the running head (from the second sheet) and the footer."""
    from matplotlib.backends.backend_pdf import PdfPages
    import matplotlib.pyplot as plt
    c = _Canvas(family, fonttype)
    L = langs(r)[0]
    t = T(L)
    blocks, heads = _report_blocks(r, syl, c)
    heights = [b["fn"](0.0) for b in blocks]
    head_h = {k: fn(0.0) for k, fn in heads.items()}
    pages = pack_blocks(blocks, heights, head_h, c.room)
    meta = {"Creator": f"dsecov {__version__}", "Producer": None, "CreationDate": None}
    title = r["title"] or t["reportTitle"]
    with PdfPages(path, metadata=meta) as pdf:
        for n, items in enumerate(pages, 1):
            c.new_sheet()
            y = c.TOP
            for item in items:
                y += heads[item["head"]](y) if "head" in item else blocks[item["block"]]["fn"](y)
            edge = 7.5
            if n > 1:
                c.text(c.x0, 30 * PX, t["runningHead"](title), edge, colour=_C["faint"])
                c.text(c.x0 + c.cw, 30 * PX, f"{t['brand']} · {t['reportTitle']}", edge, colour=_C["faint"], ha="right")
                c.hline(c.x0, c.x0 + c.cw, 30 * PX + edge * 1.5 + 5 * PX, _C["rule"], 0.5)
            fy = c.H - 30 * PX - edge * 1.5
            c.text(c.x0, fy, f"{t['checked']} {t['date'](r['at'])} · {t['footNote']}", edge, colour=_C["faint"])
            c.text(c.x0 + c.cw, fy, t["page"](n, len(pages)), edge, colour=_C["faint"], ha="right")
            pdf.savefig(c.fig)
            plt.close(c.fig)
    return len(pages)


def report_pdf(r: dict, path: str, syl: dict) -> bool:
    """Write the PDF report; False if Chinese is needed but no font was found."""
    need_cjk = "zh" in langs(r) or bool(_CJK.search(json.dumps(r, ensure_ascii=False)))
    family, ok = _fonts(need_cjk)
    if need_cjk and not ok:
        return False
    # Type 42 garbles glyphs from .ttc collections (the usual CJK fonts); Type 3 is safe
    _render_pdf(r, syl, path, family, 3 if need_cjk else 42)
    return True


# ---------------------------------------------------------------------------
# command line
# ---------------------------------------------------------------------------


def _write_json(obj, path):
    text = json.dumps(obj, ensure_ascii=False, indent=2) + "\n"
    if path in (None, "-"):
        sys.stdout.write(text)
    else:
        Path(path).write_text(text, encoding="utf-8")
        print(f"dsecov: wrote {path}", file=sys.stderr)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="dsecov", description=__doc__.split("\n\n")[0])
    ap.add_argument("--syllabus", help="syllabus.json (default: next to dsecov.py)")
    sp = ap.add_subparsers(dest="cmd", required=True)
    a = sp.add_parser("extract", help="paper files -> questions.json")
    a.add_argument("files", nargs="+")
    a.add_argument("-o", "--out")
    a = sp.add_parser("suggest", help="questions.json -> draft mapping with keyword hints")
    a.add_argument("questions")
    a.add_argument("-o", "--out")
    a = sp.add_parser("check", help="validate mapping file(s)")
    a.add_argument("mappings", nargs="+")
    a = sp.add_parser("report", help="mapping file(s) -> coverage summary and report files")
    a.add_argument("mappings", nargs="+")
    a.add_argument("--scope", help="auto (default: Compulsory Part + the Elective Part with more marks) | EL1 | EL2 | "
                                   "compulsory | all | topics or key points, e.g. 'A-E' or 'compulsory,-J'")
    a.add_argument("--report-lang", "--lang", dest="report_lang", choices=["en", "zh"],
                   help="language of the report's words (default: the paper's); topic names stay in the paper's")
    a.add_argument("--paper-lang", choices=["en", "zh"],
                   help="the paper's language, only if it was read wrong (it names the topics)")
    a.add_argument("--set", help="name of the paper or mock set")
    a.add_argument("--pdf", help="write the PDF report here; a folder (or a path ending in /) gets the "
                                 "editor's file name, e.g. 'Mock A - Syllabus coverage.pdf'")
    a.add_argument("--html", help="write an HTML report here")
    a.add_argument("--md", help="write a Markdown report here")
    a.add_argument("--json", help="write the coverage data as JSON here")
    a = sp.add_parser("syllabus", help="list the syllabus codes (the AI's LIST) or the NOT-required limits")
    a.add_argument("--lang", choices=["en", "zh"], default="en")
    a.add_argument("--excluded", action="store_true", help="the guide's NOT-required limits instead")
    args = ap.parse_args(argv)
    syl = load_syllabus(args.syllabus)

    if args.cmd == "extract":
        _write_json(extract(args.files), args.out)
        return 0
    if args.cmd == "suggest":
        _write_json(suggest(json.loads(Path(args.questions).read_text(encoding="utf-8")), syl), args.out)
        return 0
    if args.cmd == "syllabus":
        if args.excluded:
            print(excluded_list(syl))
        elif args.lang == "en":
            print(syllabus_list(syl))
        else:
            for topic in syl["topics"]:
                print(f"# {topic['code']} {topic['zh']}")
                for kp in topic["keyPoints"]:
                    print(f"{kp['code']}  {kp['zh']}")
                    for p in kp["points"]:
                        print(f"{p['code']}  {kp['zh']} · {p['zh']}" if p["en"] != kp["en"] else f"{p['code']}  {kp['zh']}")
        return 0

    mapping = load_mappings(args.mappings)
    if args.cmd == "check":
        _, errors, warnings = check(mapping, syl)
        for w in warnings:
            print("warning:", w, file=sys.stderr)
        for e in errors:
            print("error:", e, file=sys.stderr)
        if not errors:
            n = sum(len(p["questions"]) for p in mapping["papers"])
            print(f"dsecov: OK - {len(mapping['papers'])} paper(s), {n} questions")
        return 2 if errors else 0

    if args.set:
        mapping["set"] = args.set
    try:
        r = coverage(mapping, syl, scope=args.scope, lang=args.paper_lang, report_lang=args.report_lang)
    except MappingError as e:
        print("dsecov: fix these and run again:\n" + str(e), file=sys.stderr)
        return 2
    for w in r["warnings"]:
        print("warning:", w, file=sys.stderr)
    pdf_ok = None
    if args.pdf and (args.pdf.endswith(("/", os.sep)) or Path(args.pdf).is_dir()):
        Path(args.pdf).mkdir(parents=True, exist_ok=True)
        args.pdf = str(Path(args.pdf) / report_file_name(r["title"], langs(r)[0]))
    if args.pdf:
        pdf_ok = report_pdf(r, args.pdf, syl)
        if not pdf_ok and not args.html:
            args.html = str(Path(args.pdf).with_suffix(".html"))
    if args.html:
        Path(args.html).write_text(report_html(r, syl), encoding="utf-8")
    if args.md:
        Path(args.md).write_text(report_md(r, syl), encoding="utf-8")
    if args.json:
        _write_json(r, args.json)
    print(summary_md(r, args.pdf if pdf_ok else args.html))
    return 0


if __name__ == "__main__":
    sys.exit(main())
