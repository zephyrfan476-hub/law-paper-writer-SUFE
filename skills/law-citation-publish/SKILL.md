---
name: law-citation-publish
description: 处理《法学引注手册》与 GB/T 7714 双轨引注、核心期刊摘要、审稿修订与投稿匹配。
---

# 双轨引注、核心摘要与发表定稿

遵循 [source-verbatim.md](../law-paper-writer-sufe/references/source-verbatim.md)（重点核查 2.5、3.2、4.0–4.3），按子任务读取对应参考卡。

## 子任务 A：双轨引注定稿
读取 [citation-dual.md](./references/citation-dual.md)。
- 默认双轨：正文脚注按《法学引注手册》，文末参考文献按 `GB/T 7714-2015` 且清零全部 DOI；单轨由用户指定 `--cite-mode clic` 或 `gbt7714`。
- 题录优先用 `zotero_get_item_metadata`、`zotero_export_bibliography` 或 `cnki_search` 核实，缺项标 `[待核验：...]`，同时核查角标紧贴所引句末。
- 交付前执行下方门禁（`--scope citations --cite-mode dual`）。

## 子任务 B：核心期刊摘要与关键词
缺全文时先请用户提供核心论题、分析路径与对策，成文严守四条硬规：
1. 单段落，字数严格控制在 200–300 字，按“问题层 → 分析层 → 对策层”推进。
2. 全陈述句，去人称化，绝对禁用“本文”“笔者”“本人”“作者认为”，以研究对象或制度现象为主语。
3. 关键词 4–5 个实体名词短语，按“核心概念 → 制度层 → 理论层”排列。
4. 交付前执行下方门禁（`--scope abstract`），未通过自动调字数并删禁词重检。

## 子任务 C：审稿修订与投稿策略
读取 [journals-compact.md](./references/journals-compact.md)。
- 按审稿五问（问题价值、方法契合、规范与案例扎实度、表达质感、具体知识增量）结合下方门禁（`--scope all`）给出修订方案。
- 结合部门法、方法与篇幅推荐 3–5 本梯队期刊，提示核对目标刊近 3 期目录与最新投稿须知。

## 交付门禁
由当前 `SKILL.md` 路径向上两级解析 `<plugin_root>`，运行 `python3 "<plugin_root>/scripts/check_paper.py" - --scope <citations|abstract|all> --cite-mode <dual|clic|gbt7714>`；返回 `FAIL` 时按行号改写重检，最多返工 2 轮（仅专有名词或法条原文误报可声明豁免）。
