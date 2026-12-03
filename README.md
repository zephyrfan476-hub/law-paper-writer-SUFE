# law-paper-writer-SUFE

<p align="center">
  <img src="./assets/logo.svg" alt="law-paper-writer-SUFE" width="96" />
</p>

中文法学学术论文写作插件，按写作阶段按需触发，不写入全局规则。

所有阶段的起草、改稿与定稿均遵循 [skills/law-paper-writer-sufe/references/source-verbatim.md](./skills/law-paper-writer-sufe/references/source-verbatim.md) 中的四大维度十四项原则。

## 目录结构

```text
law-paper-writer-SUFE/
├── plugin.json                                     # 插件清单
├── mcp_config.json                                 # 通过 uvx 托管 wuruiqi/cnki-mcp（检索、PDF下载、入库）
├── scripts/check_paper.py                          # Python 标准库校验脚本（正文去AI味、摘要、双轨引注）
├── tests/test_check_paper.py                       # 校验脚本单元测试
└── skills/
    ├── law-topic-outline/SKILL.md                  # 阶段一：选题诊断、拟题与大纲
    ├── law-lit-research/SKILL.md                   # 阶段二：Zotero/CNKI 文献核验、PDF下载与综述
    ├── law-paper-writer-sufe/                      # 阶段三：正文起草、教义学与案例分析、改稿与总控
    │   ├── SKILL.md
    │   └── references/
    │       ├── source-verbatim.md                  # 最高原则逐字稿
    │       └── methods-compact.md                  # 法教义学、类案、图尔敏论证与改稿五层次速查卡
    └── law-citation-publish/                       # 阶段四：双轨引注、核心期刊摘要与投稿策略
        ├── SKILL.md
        └── references/
            ├── citation-dual.md                    # 《法学引注手册》+ GB/T 7714-2015 速查卡
            └── journals-compact.md                 # CLSCI/CSSCI 期刊定位速查表
```

## 安装与环境要求

1. **安装插件**：
   ```bash
   git clone https://github.com/zephyrfan476-hub/law-paper-writer-SUFE.git ~/.gemini/config/plugins/law-paper-writer-SUFE
   ```
2. **依赖**：
   - `python3`（3.10+）用于运行 `scripts/check_paper.py`；
   - `uv` / `uvx` 用于启动 `mcp_config.json` 中配置的 `wuruiqi/cnki-mcp`（首次需准备 Playwright Chromium 或系统 Chrome，并在校园网/机构认证环境下调用 `cnki_open_login_page` 手动登录一次）；
   - 如需本地文献库核验，请在用户侧 MCP 配置中启用 `zotero` MCP。

## 校验脚本与测试

```bash
# 校验整篇论文（正文、摘要、双轨引注）
python3 scripts/check_paper.py draft.md --scope all --cite-mode dual

# 单独校验核心期刊摘要（支持 stdin）
cat abstract.txt | python3 scripts/check_paper.py - --scope abstract --json

# 运行单元测试
python3 -m unittest discover -s tests -v
```
