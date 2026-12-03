import subprocess
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import check_paper as cp


class TestCheckPaper(unittest.TestCase):
    def test_clean_body_and_dual_citations_pass(self):
        doc = """## 一、引言
本文拟从解释论立场检讨公共数据授权运营的规范构造。

## 二、规范分析
> 《公共数据资源登记管理暂行办法》第3条规定：“公共数据资源，是指依法履职或者提供公共服务过程中产生、具有利用价值的数据集合。”若涉及特定敏感数据，仍须依法脱敏；即未经授权不得流通。

前引条款将公共数据资源的识别锚定在履职过程与利用价值两项要件上。[^1]这一界定解决的是资源登记的对象问题，至于具体资源能否授权，还需结合行政任务与市场竞争边界逐项检视。学界对此尚无深入研究。

[^1]: 国家发展改革委、国家数据局：《公共数据资源登记管理暂行办法》（发改数据规〔2025〕26号），第3条。

## 参考文献
[1] 苏力. 法治及其本土资源[J]. 中外法学, 1995, (5): 23-31.
[2] 王泽鉴. 民法总则[M]. 北京: 北京大学出版社, 2009: 156.
"""
        res = cp.audit_text(doc, scope="all", cite_mode="dual")
        self.assertEqual(res["status"], "PASS", res)
        self.assertEqual(res["hard_fail_count"], 0)

    def test_ai_traces_caught(self):
        doc = """## 二、论证
值得注意的是，学界普遍认为该制度具有重要意义。首先看背景，其次看现状，再次看问题，最后看对策。综上所述，本文认为应当完善，本文主张重构。
既要考虑效率，也要考虑公平，更要考虑安全。
不是形式审查，而是实质审查。
我国制度下我国法院在我国司法实践中经常处理中华人民共和国层面的政策。
"""
        res = cp.audit_text(doc, scope="body")
        rules = {x["rule"] for x in res["hard_fails"]}
        self.assertEqual(res["status"], "FAIL")
        self.assertTrue({"R1.1", "R1.2", "R1.3", "R2.3", "R2.5", "R3.2"}.issubset(rules), rules)
        self.assertIn("R2.3", {w["rule"] for w in res["warnings"]})

    def test_statute_mention_in_prose_not_exempt_only_blockquote_exempt(self):
        prose_with_statute = """## 二、法条细析
依据《民法典》第143条，若甲仍须承担责任，即须按规处理，本文认为成立，本文主张严格解释。
"""
        res_prose = cp.audit_text(prose_with_statute, scope="body")
        rules = {x["rule"] for x in res_prose["hard_fails"]}
        self.assertTrue({"R2.1", "R2.5"}.issubset(rules), rules)

        blockquote = """## 二、法条细析
> 《民法典》第143条：若当事人具备民事行为能力，即意思表示真实，仍须不违反强制性规定；“合法”：（一）主体适格；（二）意思真实。
"""
        self.assertEqual(cp.audit_text(blockquote, scope="body")["status"], "PASS")

    def test_footnote_misalignment_supports_circled_numerals(self):
        doc = """## 二、分析
某办法界定了数据集合的范围。这一界定只解决登记对象，能否授权有待另行回答。①
"""
        res = cp.audit_text(doc, scope="body")
        self.assertTrue(any(w["rule"] == "R4.2" for w in res["warnings"]))

    def test_opening_intro_and_single_benwen_warn(self):
        doc = """本文讨论数据确权的规范构造。

## 二、分析
本文认为该观点存在漏洞。
"""
        res = cp.audit_text(doc, scope="body")
        self.assertEqual(res["status"], "PASS", res)
        self.assertTrue(any(w["rule"] == "R2.5" for w in res["warnings"]))

    def test_bracket_item_in_body_not_misclassified_as_reference(self):
        doc = """## 二、分析
[1] 第一种解释路径侧重文义边界。
"""
        res = cp.audit_text(doc, scope="all", cite_mode="dual")
        self.assertEqual(res["status"], "PASS", res)

    def test_abstract_standalone_label_and_errors(self):
        good = (
            "摘要：\n"
            "追缴、责令退赔、返还和没收是刑事涉案财物处置的四大措施。结合相关规范和实践情况可以发现，"
            "上述措施存在标的物范围不周延、实施方式不明、衔接机制模糊等体系性问题。这些问题根源于刑事涉财产判项审判范畴与执行范畴不清，"
            "以及刑事实体法与程序法相关规定贯通不足。对此，应当对刑事涉财产判项的执行权配置进行系统性优化，"
            "并在刑事实体法与程序法相关规定有效贯通的前提下，对刑事涉案财物处置措施体系进行重新厘定，"
            "将处置措施种类限缩为没收与返还两种，扩充处置措施标的物范围并明确衔接机制。\n"
            "关键词：刑事涉案财物；处置措施；审执分离；没收；返还"
        )
        res_ok = cp.audit_text(good, scope="abstract")
        self.assertEqual(res_ok["status"], "PASS", res_ok)

        bad = "本文认为这个问题很重要？\n第二段。\n关键词：法学；论文"
        res_bad = cp.audit_text(bad, scope="abstract")
        rules = {x["rule"] for x in res_bad["hard_fails"]}
        self.assertTrue({"ABS.1", "ABS.2", "ABS.3", "ABS.4"}.issubset(rules), rules)
        self.assertTrue(any(w["rule"] == "ABS.5" for w in res_bad["warnings"]))

    def test_clic_and_gbt7714_rules_and_unique_ids(self):
        doc = """[^1]: 王泽鉴著《民法总则》，北大出版社2009年版，P.156
[^2]: 苏力：《法治及其本土资源》，载《中外法学》1995年第5期，第23页。
[^3]: 最高院《关于适用《中华人民共和国民法典》的解释》（发改数据规（2025）26号）第1条。[待核验]
[^4]: [德]拉伦茨：《法学方法论》，陈爱娥译，商务印书馆2003年版，第1页。

## 参考文献
[1] 张三. 论行政协议的效力[J]. 中国法学, 2023, (3): 45-62. DOI: 10.14111/j.cnki.zgfx.2023.03.003
[3] 李四. 缺少类型标识的论文. 法学研究, 2024, (1): 10-20
"""
        res = cp.audit_text(doc, scope="citations", cite_mode="dual")
        fail_rules = {x["rule"] for x in res["hard_fails"]}
        warn_rules = {w["rule"] for w in res["warnings"]}
        self.assertTrue(
            {"CLIC.1", "CLIC.2", "CLIC.3", "CLIC.4", "CLIC.5", "GBT.1", "GBT.2", "GBT.3"}.issubset(fail_rules),
            fail_rules,
        )
        self.assertTrue({"CLIC.6", "CLIC.7", "GBT.5"}.issubset(warn_rules), warn_rules)
        # Ensure [待核验] in footnote 3 does NOT trigger CLIC.6
        clic6_lines = [w["line"] for w in res["warnings"] if w["rule"] == "CLIC.6"]
        self.assertEqual(clic6_lines, [4])

    def test_stiff_chars_ai_punct_and_duplicate_gbt(self):
        doc = """## 二、论证
若甲须承担责任，即仍须履行义务；若乙仍须配合，即须按“规则”：（一）“审查”；（二）“核验”；（三）“确认”：（含“补充”）。

## 参考文献
[1] 张三. 论数据确权[J]. 中国法学, 2024, (1): 12-28.
[2] 张三. 论数据确权[J]. 中国法学, 2024, (1): 12-28.
"""
        res = cp.audit_text(doc, scope="all", cite_mode="gbt7714")
        rules = {x["rule"] for x in res["hard_fails"]}
        self.assertTrue({"R2.1", "R2.2", "GBT.4"}.issubset(rules), rules)

    def test_cli_stdin_exit_codes(self):
        script = str(Path(__file__).resolve().parents[1] / "scripts" / "check_paper.py")
        p_ok = subprocess.run(
            [sys.executable, script, "-", "--scope", "body", "--json"],
            input="## 二、分析\n该条款的适用边界取决于行政任务的公共属性与市场竞争秩序的权衡。\n",
            text=True,
            capture_output=True,
            check=False,
        )
        self.assertEqual(p_ok.returncode, 0, p_ok.stdout + p_ok.stderr)
        p_fail = subprocess.run(
            [sys.executable, script, "-", "--scope", "body"],
            input="## 二、分析\n值得注意的是，学界普遍认为该问题具有重要意义。\n",
            text=True,
            capture_output=True,
            check=False,
        )
        self.assertEqual(p_fail.returncode, 1, p_fail.stdout + p_fail.stderr)

    def test_english_clic_footnote_and_bare_circled_footnotes(self):
        en_ok = "[^1]: See H.L.A. Hart, *The Concept of Law*, 3rd ed., Oxford University Press, 2012, p. 124."
        self.assertEqual(cp.audit_text(en_ok, scope="citations", cite_mode="clic")["status"], "PASS")

        bare_bad = "① 王泽鉴著《民法总则》，北大出版社2009年版，P.156"
        res_bare = cp.audit_text(bare_bad, scope="citations", cite_mode="clic")
        rules = {x["rule"] for x in res_bare["hard_fails"]}
        self.assertTrue({"CLIC.1", "CLIC.4"}.issubset(rules), rules)

    def test_modern_disyllabic_words_and_blockquote_exempt(self):
        modern_prose = """# 论行政协议的司法审查
本文从解释论检视行政协议效力规则。

## 一、问题的提出
本文聚焦最高法《关于适用〈行政诉讼法〉若干问题的解释》，必须承认即使仍然存在司法分歧，法院也应立即在即时强制与协议履约之间划清边界。

## 二、裁判原话引述
> 综上所述，本院认为该制度具有重要意义，因此驳回上诉。[^1]
"""
        res = cp.audit_text(modern_prose, scope="body")
        self.assertEqual(res["status"], "PASS", res)

    def test_outline_labels_tables_and_all_scope_standalone_abstract(self):
        outline = """## 一、大纲
- 核心判断：公共数据授权边界应区分公共任务与市场收益。
- 核心法条：[待核验：公共数据登记办法第3条]
- 对立观点：财产权说与管理权说之争。
- 小结新信息：引出下节收益分配机制。

| 文献 | 状态 |
| :--- | :--- |
| 张三（2024） | 原文核实 |
"""
        self.assertEqual(cp.audit_text(outline, scope="body")["status"], "PASS")

        full_with_bad_abs = """摘要：
本文认为该制度存在问题？
关键词：法学；制度

## 一、引言
引言内容。
"""
        res_abs = cp.audit_text(full_with_bad_abs, scope="all")
        rules = {x["rule"] for x in res_abs["hard_fails"]}
        self.assertTrue({"ABS.1", "ABS.3", "ABS.4"}.issubset(rules), rules)

    def test_long_paper_parallel_density_not_over_defensive(self):
        filler = "司法实践围绕规范要件展开细致权衡并回应现实争议。" * 60
        doc = f"## 二、论证\n不是形式审查，而是实质审查。{filler}\n## 三、展开\n不是孤立判断，而是体系权衡。{filler}\n"
        self.assertEqual(cp.audit_text(doc, scope="body")["status"], "PASS")


if __name__ == "__main__":
    unittest.main()
