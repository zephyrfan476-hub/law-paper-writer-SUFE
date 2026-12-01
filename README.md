# law-paper-writer-SUFE

<p align="center">
  <img src="./assets/logo.svg" alt="law-paper-writer-SUFE" width="96" />
</p>

面向**中文法学学术论文**写作、改写、润色与去AI味审校的轻量级 Antigravity 插件（按需 Skill，**不注入全局规则**）。

## 核心特性

- **按需唤出、零全局污染**：仅包含 Skill `law-paper-writer-sufe`，无 `rules/AGENTS.md`，不占用非论文场景上下文。
- **四大维度十四项硬性检查点**：
  1. **立场与论证推进**：杜绝过度平衡稀释立场、模板连接词与演讲式工整句式、淡化学术争议与边界条件；
  2. **表达质感与标点语感**：清除“仍/须/若/即”与高频生硬标点（`“”`、`：`、`（）`、`；`）、规范国号、消除空洞总结、“本文如何如何”表态及“只指方向不析界限”；
  3. **问题意识与学术张力**：拒绝热词拼盘标题与“张三认为、李四指出”式综述，清除“填补空白”等空泛修饰；
  4. **引注规范与法条细析**：严禁杜撰文献与二手转引错归、标明引文属性、纠偏段尾引注错位、坚持在正文呈现核心法条原文并作细致规范分析。

## 目录结构

```text
law-paper-writer-SUFE/
├── plugin.json
├── README.md
├── assets/logo.svg
└── skills/law-paper-writer-sufe/
    ├── SKILL.md
    └── references/source-verbatim.md
```

## 安装与调用

1. **全局按需使用（推荐）**：将本仓库克隆至 `~/.gemini/config/plugins/law-paper-writer-SUFE/`：
   ```bash
   git clone https://github.com/zephyrfan476-hub/law-paper-writer-SUFE.git ~/.gemini/config/plugins/law-paper-writer-SUFE
   ```
2. **单项目隔离使用**：仅将 `skills/law-paper-writer-sufe/` 复制到论文项目根目录的 `.agents/skills/` 下。
3. **唤出示例**：写论文或改稿时直接说明“调用 `law-paper-writer-sufe` 技能，审校/起草这段法学论文……”。
