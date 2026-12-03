#!/usr/bin/env python3
"""Zero-dependency guardrail checker for law-paper-writer-SUFE.

Checks Chinese legal academic drafts against:
1. source-verbatim.md (4 dimensions / 14 checkpoints)
2. Core law journal abstract rules (200-300 chars, single para, no 本文/1st-person)
3. Dual-track citations: CLIC footnotes (《法学引注手册》) + GB/T 7714-2015 refs (no DOI)
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

BANNED_PHRASES = [
    ("R1.1", "稀释立场套话", r"值得注意的是|既有研究表明"),
    ("R1.2", "模板化总结/过渡词", r"综上所述|不难发现|由此可见|总而言之"),
    ("R1.3", "抹平学术争议话术", r"学界普遍认为|学界一致认为"),
    (
        "R3.2",
        "空泛修饰或空夸话术",
        r"填补了?[^，。；]{0,8}空白|首次系统考察|具有重要意义|日益凸显|广泛关注|全面发展|深刻影响|(?:进行了|作了|开展)深入研究",
    ),
]
ORDINAL_RE = re.compile(r"首先|其次|再次|最后")
PARALLEL_RE = re.compile(r"既[^。！？\n]{1,25}也[^。！？\n]{1,25}更|不是[^。！？\n]{1,25}而是")
MODERN_WORD_RE = re.compile(r"若干|必须|无须|须知|即使|即便|立即|即时|即将|当即|随即|即刻|即期|仍然|仍旧")
STIFF_CHAR_RE = re.compile(r"[仍须若即]")
AI_PUNCT_RE = re.compile(r"[“：（；]")
ALL_PUNCT_RE = re.compile(r"[，。、；：（）“”‘’？！]")
DOC_NO_PAREN_RE = re.compile(r"（[^）]{1,24}号）")
LIST_LABEL_RE = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s*[^，。；：\n]{1,16}：")
TABLE_LINE_RE = re.compile(r"^\s*\|")
PENDING_RE = re.compile(r"\[待核验(?:[：:][^\]]*)?\]")
FOOTNOTE_DEF_RE = re.compile(r"^\s*(?:\[\^(\d+)\]:|([①②③④⑤⑥⑦⑧⑨⑩]|\d+\.)\s+)(.+)$")
GBT_REF_RE = re.compile(r"^\s*\[(\d+)\]\s*(.+)$")
DOI_RE = re.compile(r"(?:DOI\s*[:：]|https?://(?:dx\.)?doi\.org/)", re.I)
DOC_TYPE_RE = re.compile(r"\[(?:J|M|D|C|N|R|S|G|Z|EB|DB|CP|P|A)(?:/[A-Z]{2})?\]")
HEADING_RE = re.compile(r"^\s{0,3}(#{1,6})\s*(.+?)\s*$")
INTRO_OUTRO_RE = re.compile(r"引\s*言|导\s*言|导\s*论|绪\s*论|问题的提出|结\s*语|结\s*论|余\s*论")
STATUTE_BLOCK_RE = re.compile(r"^\s*>")
FOOTNOTE_MARK_RE = re.compile(r"\[\^\d+\]|[¹²³⁴⁵⁶⁷⁸⁹⁰]+|[①②③④⑤⑥⑦⑧⑨⑩]")
DOC_NO_BAD_PAREN_RE = re.compile(r"[\u4e00-\u9fff]{2,8}[（(](?:19|20)\d{2}[）)]\d+号")
FOREIGN_BRACKET_RE = re.compile(r"(?:^|[：:，,]\s*)\[[\u4e00-\u9fff]{1,3}\][^\s]")
EN_CITE_PAGE_RE = re.compile(r"[A-Za-z]{3,}.*,\s*(?:19|20)\d{2},\s*pp?\.\s*\d+")


def _hit(line: int, rule: str, msg: str, snippet: str) -> dict:
    return {"line": line, "rule": rule, "msg": msg, "snippet": snippet.strip()[:80]}


def _split_sections(lines: list[str], allow_bare_citations: bool = False) -> dict[str, list[tuple[int, str]]]:
    sec: dict[str, list[tuple[int, str]]] = {
        "abstract": [],
        "keywords": [],
        "body": [],
        "footnotes": [],
        "references": [],
    }
    mode = "body"
    in_fence = False
    seen_section_heading = False
    in_intro_outro = False

    for idx, raw in enumerate(lines, 1):
        s = raw.strip()
        if s.startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        m_h = HEADING_RE.match(raw)
        if m_h:
            level, title = len(m_h.group(1)), m_h.group(2)
            if level >= 2:
                seen_section_heading = True
            if re.search(r"摘\s*要", title):
                mode = "abstract"
            elif re.search(r"参考文献", title):
                mode = "references"
            elif re.search(r"脚\s*注|注\s*释", title):
                mode = "footnotes"
            else:
                mode = "body"
                in_intro_outro = bool(INTRO_OUTRO_RE.search(title))
            continue

        if re.match(r"^(?:\*\*)?摘要(?:\*\*)?[：:]", s):
            body = re.sub(r"^(?:\*\*)?摘要(?:\*\*)?[：:]\s*", "", s).strip()
            if body:
                sec["abstract"].append((idx, body))
            else:
                mode = "abstract"
            continue
        if re.match(r"^(?:\*\*)?关键词(?:\*\*)?[：:]", s):
            sec["keywords"].append((idx, re.sub(r"^(?:\*\*)?关键词(?:\*\*)?[：:]\s*", "", s).strip()))
            if mode == "abstract":
                mode = "body"
            continue
        if mode == "references" or (allow_bare_citations and not seen_section_heading and GBT_REF_RE.match(raw)):
            if s:
                sec["references"].append((idx, raw))
            continue
        if (
            mode == "footnotes"
            or re.match(r"^\s*\[\^\d+\]:", raw)
            or (allow_bare_citations and not seen_section_heading and FOOTNOTE_DEF_RE.match(raw))
        ):
            if s:
                sec["footnotes"].append((idx, raw))
            continue
        if mode == "abstract":
            if s:
                sec["abstract"].append((idx, raw))
            continue
        if s:
            tag = "IO" if (in_intro_outro or not seen_section_heading) else "BODY"
            sec["body"].append((idx, f"{tag}\t{raw}"))
    return sec


def check_body(items: list[tuple[int, str]], fails: list[dict], warns: list[dict]) -> None:
    stiff_total, char_total, ai_punct, all_punct = 0, 0, 0, 0
    parallel_lines: list[tuple[int, str]] = []
    benwen_hits: list[tuple[int, str]] = []
    country_terms: set[str] = set()

    for line_no, tagged in items:
        tag, raw = tagged.split("\t", 1)
        if STATUTE_BLOCK_RE.match(raw) or TABLE_LINE_RE.match(raw):
            continue
        plain = re.sub(r"[*_`]", "", raw)

        for rule, label, pat in BANNED_PHRASES:
            for m in re.finditer(pat, plain):
                fails.append(_hit(line_no, rule, f"命中{label}：{m.group(0)}", plain))

        if len(ORDINAL_RE.findall(plain)) >= 3:
            fails.append(_hit(line_no, "R1.2", "同段密集堆砌模板序数词（首先/其次/再次/最后）", plain))

        p_matches = PARALLEL_RE.findall(plain)
        if len(p_matches) >= 2:
            fails.append(_hit(line_no, "R1.2", "同段反复使用演讲式工整句式（既…也…更… / 不是…而是…）", plain))
        elif len(p_matches) == 1:
            parallel_lines.append((line_no, plain))

        if tag != "IO":
            for _ in re.finditer(r"本文", plain):
                benwen_hits.append((line_no, plain))

        no_law = re.sub(r"《[^》]*中华人民共和国[^》]*》", "", plain)
        if no_law.count("我国") >= 3:
            fails.append(_hit(line_no, "R2.3", "单段机械堆砌“我国”（>=3次）", plain))
        for term in ("我国", "中华人民共和国"):
            if term in no_law:
                country_terms.add(term)

        marks = list(FOOTNOTE_MARK_RE.finditer(plain))
        sent_cnt = len(re.findall(r"[。！？]", plain))
        if sent_cnt >= 2 and len(marks) == 1 and marks[0].end() >= len(plain.strip()) - 2:
            warns.append(_hit(line_no, "R4.2", "多句段落仅在段尾出现角标，请核查是否穿插作者自述", plain))

        clean_metric = LIST_LABEL_RE.sub("", PENDING_RE.sub("", plain))
        zh_chars = len(re.findall(r"[\u4e00-\u9fff]", clean_metric))
        char_total += zh_chars
        stiff_cnt = len(STIFF_CHAR_RE.findall(MODERN_WORD_RE.sub("", clean_metric)))
        stiff_total += stiff_cnt
        if stiff_cnt >= 4:
            fails.append(_hit(line_no, "R2.1", f"单段高频使用生硬单字（仍/须/若/即共{stiff_cnt}次）", plain))

        punct_text = DOC_NO_PAREN_RE.sub("", clean_metric)
        ai_punct += len(AI_PUNCT_RE.findall(punct_text))
        all_punct += len(ALL_PUNCT_RE.findall(punct_text))

    if len(benwen_hits) >= 2:
        for ln, txt in benwen_hits:
            fails.append(_hit(ln, "R2.5", "正文非导言/结语段反复出现“本文”表态", txt))
    elif len(benwen_hits) == 1:
        ln, txt = benwen_hits[0]
        warns.append(_hit(ln, "R2.5", "正文非导言/结语段出现“本文”，建议删去表态语", txt))

    if parallel_lines and (
        (char_total < 1500 and len(parallel_lines) >= 2)
        or (char_total >= 1500 and len(parallel_lines) / (char_total / 1000.0) > 1.0)
    ):
        for ln, txt in parallel_lines:
            fails.append(_hit(ln, "R1.2", "反复使用演讲式工整句式（既…也…更… / 不是…而是…）", txt))

    if char_total >= 200 and (stiff_total / (char_total / 500.0)) > 4.5:
        fails.append(_hit(0, "R2.1", f"全文生硬单字（仍/须/若/即）密度过高：{stiff_total}次/{char_total}字", ""))

    if all_punct >= 12 and ai_punct >= 6 and (ai_punct / all_punct) > 0.30:
        fails.append(_hit(0, "R2.2", f"AI高频标点（“：（；）占比过高：{ai_punct}/{all_punct} ({ai_punct/all_punct:.0%})", ""))

    if {"我国", "中华人民共和国"}.issubset(country_terms):
        warns.append(_hit(0, "R2.3", "正文非法律全称处同时混用“我国”与“中华人民共和国”，请统一国号", ""))


def check_abstract(
    abs_items: list[tuple[int, str]],
    kw_items: list[tuple[int, str]],
    fails: list[dict],
    warns: list[dict],
) -> None:
    if not abs_items:
        return
    if len(abs_items) > 1:
        fails.append(_hit(abs_items[1][0], "ABS.2", f"摘要应为单段落，当前共{len(abs_items)}段", abs_items[1][1]))
    full = "".join(t.strip() for _, t in abs_items)
    ln = abs_items[0][0]
    count = len(re.sub(r"\s+", "", full))
    if not (200 <= count <= 300):
        fails.append(_hit(ln, "ABS.1", f"摘要字数应在200-300字之间，当前{count}字", full))
    m_forb = re.search(r"本文|笔者|本人|作者认为", full)
    if m_forb:
        fails.append(_hit(ln, "ABS.3", f"摘要严禁出现“{m_forb.group(0)}”", full))
    if re.search(r"[？！?!]", full):
        fails.append(_hit(ln, "ABS.4", "摘要应全部为陈述句，禁用问号或感叹号", full))
    if kw_items:
        k_ln, k_txt = kw_items[0]
        kws = [k.strip() for k in re.split(r"[;；、，,\s]+", k_txt.strip()) if k.strip()]
        if not (4 <= len(kws) <= 5):
            warns.append(_hit(k_ln, "ABS.5", f"建议关键词为4-5个实体词，当前{len(kws)}个", k_txt))


def check_clic(footnotes: list[tuple[int, str]], fails: list[dict], warns: list[dict]) -> None:
    for ln, raw in footnotes:
        m = FOOTNOTE_DEF_RE.match(raw)
        txt = m.group(3).strip() if m else raw.strip()
        if not txt:
            continue
        is_en_cite = bool(EN_CITE_PAGE_RE.search(txt)) or (
            not re.search(r"[《》]", txt) and len(re.findall(r"[A-Za-z]+", txt)) >= 4
        )
        if not is_en_cite and re.search(r"(?:^|[\s，,])(?:[Pp]\.\s*\d+|页\s*\d+|第[一二三四五六七八九十百]+页)", txt):
            fails.append(_hit(ln, "CLIC.1", "页码格式不规范，应使用阿拉伯数字“第X页”", txt))
        if re.search(r"载于?《", txt) and not re.search(r"主编|集刊|论丛|公报|论文集|文集", txt):
            fails.append(_hit(ln, "CLIC.2", "期刊论文引注不应使用“载/载于《刊名》”", txt))
        if re.search(r"《[^》]*《", txt):
            fails.append(_hit(ln, "CLIC.3", "书名号嵌套错误，内层应改用单书名号〈〉", txt))
        if re.search(r"最高院|北大出版社|[^\s：:《]+著《", txt):
            fails.append(_hit(ln, "CLIC.4", "存在非规范简称或“著《”格式，应写机构/出版社全称并用“作者：《书名》”", txt))
        if DOC_NO_BAD_PAREN_RE.search(txt):
            fails.append(_hit(ln, "CLIC.5", "规范性文件或司法解释发文字号应使用六角括号〔YYYY〕", txt))
        if FOREIGN_BRACKET_RE.search(txt):
            warns.append(_hit(ln, "CLIC.6", "外籍作者国籍方括号后建议保留空格，如“[德] 拉伦茨”", txt))
        if not is_en_cite and re.search(r"[\u4e00-\u9fff]", txt) and not txt.endswith("。"):
            warns.append(_hit(ln, "CLIC.7", "中文脚注建议以中文句号“。”收尾", txt))


def check_gbt7714(refs: list[tuple[int, str]], fails: list[dict], warns: list[dict]) -> None:
    expected = 1
    seen_bodies: set[str] = set()
    for ln, raw in refs:
        s = raw.strip()
        if DOI_RE.search(s):
            fails.append(_hit(ln, "GBT.1", "参考文献残留 DOI 字段，必须彻底清除", s))
        m = GBT_REF_RE.match(s)
        if not m:
            warns.append(_hit(ln, "GBT.2", "参考文献条目缺少标准顺序编码 [序号]", s))
            continue
        num, body = int(m.group(1)), m.group(2).strip()
        if num != expected:
            fails.append(_hit(ln, "GBT.2", f"参考文献序号不连续：期望 [{expected}]，实际 [{num}]", s))
        expected = num + 1
        if not DOC_TYPE_RE.search(body):
            fails.append(_hit(ln, "GBT.3", "缺少合法 GB/T 7714 文献类型标识（如 [J]/[M]/[D]/[C]/[N]/[EB/OL]）", s))
        norm = re.sub(r"\s+", "", body)
        if norm in seen_bodies:
            fails.append(_hit(ln, "GBT.4", "存在重复参考文献条目", s))
        seen_bodies.add(norm)
        if not body.endswith("."):
            warns.append(_hit(ln, "GBT.5", "GB/T 7714 条目建议以英文句点“.”收尾", s))


def audit_text(text: str, scope: str = "all", cite_mode: str = "dual") -> dict:
    lines = text.splitlines()
    fails: list[dict] = []
    warns: list[dict] = []
    pending = [
        {"line": idx, "marker": m.group(0)}
        for idx, line in enumerate(lines, 1)
        for m in PENDING_RE.finditer(line)
    ]

    if scope == "abstract":
        non_empty = [(i, l.strip()) for i, l in enumerate(lines, 1) if l.strip()]
        kw = [
            (i, re.sub(r"^(?:\*\*)?关键词(?:\*\*)?[：:]\s*", "", l).strip())
            for i, l in non_empty
            if re.match(r"^(?:\*\*)?关键词(?:\*\*)?[：:]", l)
        ]
        abs_lines = []
        for i, l in non_empty:
            if re.match(r"^(?:\*\*)?关键词(?:\*\*)?[：:]", l) or HEADING_RE.match(l):
                continue
            cleaned = re.sub(r"^(?:\*\*)?摘要(?:\*\*)?[：:]\s*", "", l).strip()
            if cleaned:
                abs_lines.append((i, cleaned))
        check_abstract(abs_lines, kw, fails, warns)
    else:
        sec = _split_sections(lines, allow_bare_citations=(scope == "citations"))
        if scope in ("body", "all"):
            check_body(sec["body"], fails, warns)
        if scope == "all":
            check_abstract(sec["abstract"], sec["keywords"], fails, warns)
        if scope in ("citations", "all"):
            if cite_mode in ("dual", "clic"):
                check_clic(sec["footnotes"], fails, warns)
            if cite_mode in ("dual", "gbt7714"):
                check_gbt7714(sec["references"], fails, warns)

    return {
        "status": "PASS" if not fails else "FAIL",
        "hard_fail_count": len(fails),
        "warning_count": len(warns),
        "pending_count": len(pending),
        "hard_fails": fails,
        "warnings": warns,
        "pending_verifications": pending,
    }


def main() -> int:
    p = argparse.ArgumentParser(description="SUFE law paper writing guardrail checker")
    p.add_argument("target", help="Markdown/text file path or '-' for stdin")
    p.add_argument("--scope", choices=("all", "body", "abstract", "citations"), default="all")
    p.add_argument("--cite-mode", choices=("dual", "clic", "gbt7714"), default="dual")
    p.add_argument("--json", action="store_true", dest="as_json", help="Print JSON output")
    args = p.parse_args()

    text = sys.stdin.read() if args.target == "-" else Path(args.target).read_text(encoding="utf-8")
    res = audit_text(text, scope=args.scope, cite_mode=args.cite_mode)

    if args.as_json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        print(f"[{res['status']}] fails={res['hard_fail_count']} warns={res['warning_count']} pending={res['pending_count']}")
        for item in res["hard_fails"]:
            print(f"  FAIL L{item['line']} [{item['rule']}] {item['msg']}")
        for item in res["warnings"]:
            print(f"  WARN L{item['line']} [{item['rule']}] {item['msg']}")
        for item in res["pending_verifications"]:
            print(f"  TODO L{item['line']} {item['marker']}")
    return 0 if res["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
