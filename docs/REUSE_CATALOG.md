# 独立复用目录

完整机器可读清单见各模块的 `library.json`，发现入口为 `lisom-ai list`。第三方大型合集的精选入口另见 [第三方 Skill 使用指南](EXTERNAL_SKILLS.md)，通过 `lisom-ai list --source all` 检索；这些条目是 `reference-only`，不包含在本目录的已维护模块中。

## Skills 与组件

| 模块 | 独立组件 | 复用边界 |
|---|---|---|
| `bioinfo-daily` | `pubmed-search`、`pubmed-fetch`、`topic-search`、`daily-runner` | PubMed 数据采集；需要网络，NCBI key 可选 |
| `scientific-paper-audit` | `pdf-evidence-extractor`、`integrity-report-renderer` | PDF 证据与报告；需要文档依赖与 Chrome |
| `pancan-cnsig-team` | `stage-gates`、`team-roles` | 科研流程契约；运行分析需要计算环境 |
| `parse-recovery` | `parse-failure-hook`、`claude-parse-guard-installer` | 特定解析故障；支持隔离配置目录 |
| `zhuge-perspective` | 综合思维工作流 | 无外部依赖；结论需事实核查 |
| `evidence-level-ranker` | 文献证据排序 | 纯文档能力 |
| `study-design-identifier` | 研究设计识别 | 纯文档能力 |
| `paper-to-claim-verifier` | 主张核验 | 纯文档能力 |
| `reference-integrity-checker` | 引用完整性检查 | 纯文档能力 |
| `reporting-guideline-compliance-checker` | 报告规范检查 | 纯文档能力 |
| `wanglab-learning-roadmap` | 个性化路线裁剪、周计划与证据化复盘 | 纯文档；独立目录含路线图、模板与使用说明，支持单独下载或 `lisom-ai install` |

以上医学研究 Skill 是 AI 辅助的初步分析工具，未经过本库的科学准确性基准验证。使用限制和人工复核要求见 [科研使用规范](SCIENTIFIC_USE.md)。

```bash
lisom-ai show pubmed-search
lisom-ai verify --module pubmed-search
lisom-ai install --module pubmed-search
```

## Prompt、Agent 与 Workflow

| 模块 | 类型 | 原始许可证 | 复用边界 |
|---|---|---|---|
| `r-news-changelog` | Prompt | GPL-3.0 | 根据调用方提供的提交和 diff 证据生成 R NEWS |
| `blind-skill-comparator` | Agent | AGPL-3.0 | 在隔离上下文中盲比两份输出 |
| `skill-output-grader` | Agent | AGPL-3.0 | 根据执行记录和产物证据评分 |
| `r-news-changelog-workflow` | Workflow | GPL-3.0 | 仅审阅模板；安装不启用、不执行、不推送 |

固定上游提交、路径、许可证与权限见各自 `library.json`。Prompt/Agent 需要模型运行时；Workflow 在目标仓库启用前必须单独审查。

## MCP

| 模块 | 模式 | 说明 |
|---|---|---|
| `lisom-catalog` | managed | 只读目录检索 stdio 服务 |
| `filesystem` | managed | 文件系统便携模板，必须显式设置允许根目录 |
| `remote-http` | managed | HTTP 模板，端点与 bearer token 通过环境变量注入 |
| `craft-anything` | managed（external binary） | 仅生成外部 Craft Anything CLI v0.7.0 的 stdio 配置片段（`craft-anything-cli mcp`）；本库不下载二进制，上游为 early alpha，详见 [ArtCraft 指南](ARTCRAFT.md) |
| `computer-use`、`magpie-artifacts`、`node-repl`、`websearch` | reference | 宿主管理服务，只登记用途，不分发本机配置 |

## 选择原则

1. 一个任务优先选择一个主组件，避免同时加载重叠 Skills。
2. 先检查权限和外部依赖，再阅读入口文件。
3. 项目绑定组件只在对应环境中启用。
4. 第三方技能的名称和描述不能证明可靠性；使用前检查来源、脚本和输出契约。
5. 模块版本与上游固定提交绑定，升级时重新验证入口与许可证义务。
