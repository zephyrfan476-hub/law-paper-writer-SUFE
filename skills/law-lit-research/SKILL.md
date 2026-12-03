---
name: law-lit-research
description: 联动 Zotero 与 CNKI 检索下载法学文献、核验原文防转引，并撰写文献综述。
---

# 文献检索、原文核验与综述写作

遵循 [source-verbatim.md](../law-paper-writer-sufe/references/source-verbatim.md) 维度 3.1 与 4.0–4.1。

## 一、双 MCP 核验顺序（L1–L3）

### L1 本地库优先（`zotero` MCP）
先用 `zotero_search_items`、`zotero_get_item_metadata`、`zotero_get_item_fulltext`、`zotero_read_pdf_pages`、`zotero_get_annotations` 核实已有题录、原话页码与是否属于二手转引。

### L2 知网扩展与下载（`cnki` MCP）
1. 先调 `cnki_login_status`；未登录或遇到验证码与机构认证墙时，调 `cnki_open_login_page` 并暂停等待用户手动完成，禁止尝试绕过，完成后调 `cnki_save_cookies`。
2. 检索调 `cnki_search`，优先 CLSCI、CSSCI 与北大核心，侧重近 5 年进展与奠基文献，排除匿名文、书评、会议综述与简讯。
3. 下载全文调 `cnki_download_pdf`，批量处理调 `cnki_batch`，入库调 `cnki_import_to_zotero` 或 `zotero_add_item`，元数据补全先调 `cnki_preview_metadata_updates` 核对后再调 `cnki_apply_metadata_updates`。

### L3 证据分级与防转引错归
- 每篇拟引文献标明核验状态：`[原文核实]`、`[摘要参考]`、`[二手转引]` 或 `[待核验：...]`。
- 禁止编造题录、页码或案号；转引观点应追查原典，确需转引的在脚注明示“转引自”，绝不把甲文引述的乙文观点归给甲作者。
- 无全文且无可靠摘要的文献不纳入核心论证。

## 二、文献综述写作

1. 抛弃按作者逐一点名的拼接写法，按四层推进：
   - **学术谱系**：按解释路径、理论前提或方法阵营归类学说演化。
   - **核心争论点**：提炼各方真正交锋的教义或价值分歧。
   - **争议结构与边界**：揭示各派隐含前提、适用边界与反例。
   - **研究断裂点**：指明既有争论未能回应的盲区，自然引出后续研究问题。
2. 标明文献与正文论点的关系（支持、反例或拓展），引导语格式见 [citation-dual.md](../law-citation-publish/references/citation-dual.md)。

## 三、交付门禁
由当前 `SKILL.md` 路径向上两级解析 `<plugin_root>`，运行 `python3 "<plugin_root>/scripts/check_paper.py" - --scope all --cite-mode dual`；返回 `FAIL` 时按行号改写重检，最多返工 2 轮（仅专有名词或法条原文误报可声明豁免）。交付综述正文、核验状态表与 `[待核验]` 清单。
