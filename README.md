# lisom-ai-library

一个公开、可复用的 AI 能力库。它不是需要整体加载的提示词合集，而是可以**按任务检索、按模块安装、按契约迭代**的 Skills、Components、MCP、Prompts、Agents 和 Workflows。

仓库：<https://github.com/WangLabCSU/lisom-ai-library>

## 重点推荐：ArtCraft 与 Craft Anything（外部开源工具）

> **[ArtCraft 官网 getartcraft.com](https://getartcraft.com/)** 汇集了开源创意工具生态与 AI 创作工作台。特别推荐其中的 **[Craft Anything](https://getartcraft.com/apps/craft-anything)**：它能观察网站、应用或游戏的可见行为与结构，再调用你的编程 agent **构建自己的版本 → 对比检查 → 持续迭代**（Study → Build → Check → Ready），同时提供桌面 App、CLI 和约 320 个工具的 MCP 服务。

| 你想做什么 | 从哪里开始 | 先看清楚的边界 |
|---|---|---|
| 让 AI 分析并复现一个网页、界面或小游戏原型 | **[Craft Anything 官网专题页](https://getartcraft.com/apps/craft-anything)** · [源码](https://github.com/storytold/craft-anything) · [本库完整使用指南](docs/ARTCRAFT.md) | 当前为 **early alpha**（核对 v0.7.0，`MIT OR Apache-2.0`）；只研究自有或获授权目标；Clean room 不是操作系统沙箱 |
| 给 Codex / Claude Code 接入 Craft Anything MCP | 先从官网或 [Releases](https://github.com/storytold/craft-anything/releases) 安装官方 CLI 并核对 `SHA256SUMS.txt`；再运行 `codex mcp add craft-anything -- craft-anything-cli mcp`，或用本库 `lisom-ai install-mcp --module craft-anything --target ../craft-anything-mcp.local.toml` 生成 TOML 片段 | `install-mcp` **只生成配置片段**，不下载、不校验也不运行第三方二进制；Claude Code builder 已支持，Codex builder 适配器上游注明“尚未在真实安装环境验证” |
| 找开源修图、矢量、PDF、视频工具或 AI 图像/视频 IDE | **[ArtCraft 官网](https://getartcraft.com/)** · [全部 Craft Apps](https://getartcraft.com/apps) · [ArtCraft Studio](https://github.com/storytold/artcraft) | 各 Craft App 成熟度不一，多数仍在 early alpha 或开发中；云端模型生成另涉及费用与素材数据政策 |

## 先找到你要用的能力

| 你的任务 | 推荐入口 | 类型 |
|---|---|---|
| 检索和整理生物信息学、肿瘤学文献 | `bioinfo-daily` | Skill |
| 只执行一次 PubMed 检索 | `pubmed-search` | Component |
| 从论文 PDF 提取证据 | `pdf-evidence-extractor` | Component |
| 生成科研诚信自查报告 | `scientific-paper-audit` | Skill |
| 比较论文的证据强度 | `evidence-level-ranker` | Skill |
| 识别研究设计 | `study-design-identifier` | Skill |
| 核对主张与引用是否匹配 | `paper-to-claim-verifier`、`reference-integrity-checker` | Skill |
| 检查论文报告规范 | `reporting-guideline-compliance-checker` | Skill |
| 为课题组成员制定和复盘个性化学习路线 | `wanglab-learning-roadmap` | Skill |
| 让 AI 使用本库的检索能力 | `lisom-catalog` | MCP |
| 编写 R 包更新日志 | `r-news-changelog` | Prompt |
| 盲评两个 Skill 的输出 | `blind-skill-comparator` | Agent |
| 评估 Skill 是否真正完成任务 | `skill-output-grader` | Agent |

完整列表、独立组件和运行边界见 [复用目录](docs/REUSE_CATALOG.md)。

## 五分钟开始

先克隆仓库并进入根目录：

```bash
git clone https://github.com/WangLabCSU/lisom-ai-library.git
cd lisom-ai-library
```

要求 Python 3.11+。在仓库根目录执行：

```bash
# 仅当需要隔离依赖时启用：
# python3 -m venv .venv
# source .venv/bin/activate
python3 -m pip install -e '.[documents]'

lisom-ai list
lisom-ai show evidence-level-ranker
lisom-ai verify
```

`verify` 会检查清单和声明的依赖；默认将缺失的外部工具列为 `warnings`，用于确认运行环境。纯文档模块可运行 `lisom-ai verify --module evidence-level-ranker`；需要生成 PDF 报告时安装 Chrome/Chromium。部署前可运行 `lisom-ai verify --strict-dependencies`，让缺失的 Python 包和可检测命令导致失败；无法自动检测的材料或服务要求仍保留为警告，必须人工确认。

然后安装一个能力到你的 agent 技能目录：

```bash
lisom-ai install --module evidence-level-ranker --target ~/.agents/skills
```

安装是**复制目录**，不会执行 Skill。Codex、Claude Code 等工具按自己的技能发现规则加载 `SKILL.md`；如果目标工具使用其他目录，把 `--target` 改成对应路径即可。

只想浏览、不安装包时：

```bash
PYTHONPATH=src python3 -m lisom_ai_library list
```

## 使用第三方大型 Skill 合集

不想从零写工作流时，不用先猜上游，也不用把几千个 Skill 全部装进 agent。先检索本库整理的**精选外部入口**：

```bash
PYTHONPATH=src python3 -m lisom_ai_library list --source all --kind skill --query 文献
PYTHONPATH=src python3 -m lisom_ai_library show --source all --key kdense-literature-review
```

当前入口覆盖 Anthropic、OpenAI、K-Dense 科学技能、wshobson 开发技能、[Understand Anything](https://github.com/KnowifyLab/Understand-Anything) 代码库知识图谱和 [PaperDraw](https://github.com/xzx34/PaperDraw) 论文图表绘制等来源。`reference-only` 表示只登记来源与路径，**不包含第三方源码，也不表示本库已执行或验证**。

[第三方 Skill 使用指南](docs/EXTERNAL_SKILLS.md) 提供从任务检索、固定提交、只复制单个目录、客户端发现、安全检查到更新与贡献的完整命令。第一次使用外部合集请先读该指南；本库维护模块仍使用上面的 `lisom-ai install` 安装。

## 找学习材料、科研工具和资源库

不知道学什么、用什么软件或数据库时，查看独立的 [资源导航清单](docs/RESOURCE_LISTS.md)，其中包含团队维护的 [Curated-List](https://github.com/WangLabCSU/Curated-List)、[Understand Anything](https://github.com/KnowifyLab/Understand-Anything) 代码库知识图谱、[PaperDraw](https://github.com/xzx34/PaperDraw) 论文图表绘制工具，以及生信、单细胞、教育和 MCP 资源库。

资源导航与可安装能力分开：清单中的项目不能交给 `lisom-ai install`，收录也不代表本库已验证其质量或安全性。

## 按需要阅读

- [如何使用](docs/USAGE.md)：安装、检索、Skill/Component 调用、MCP 配置、Prompt/Agent/Workflow 使用与排错。
- [第三方 Skill 使用指南](docs/EXTERNAL_SKILLS.md)：大型合集怎么搜、怎么选、怎么安全安装，以及何时收录进本库。
- [ArtCraft 与 Craft Anything 使用指南](docs/ARTCRAFT.md)：重点外部工具的下载校验、CLI/MCP 接入、AI builder 支持现状和 Clean room/Deep 边界。
- [资源导航清单](docs/RESOURCE_LISTS.md)：团队 Curated-List、通用资源库和单条资源 PR 的独立评审记录。
- [何时贡献以及如何贡献](CONTRIBUTING.md)：Issue 与 PR 的选择、新增模块流程、清单示例和验收标准。
- [团队采用与维护](docs/TEAM_GUIDE.md)：选型、权限、依赖、成熟度、版本与升级。
- [科研使用规范](docs/SCIENTIFIC_USE.md)：证据边界、统计与因果限制、人工复核和输出记录。
- [模块契约](docs/MODULE_CONTRACT.md)：`library.json` 字段、来源、许可证和组件规则。
- [独立审核记录](docs/AUDIT_REPORT.md)：已验证范围与明确限制。

## 能力类型

| 类型 | 解决的问题 | 使用单位 |
|---|---|---|
| **Skill** | 一类任务的完整工作流 | 整个 `skills/<name>/` |
| **Component** | Skill 中可独立调用的脚本或规则入口 | 组件名；安装时携带父模块资源 |
| **MCP** | 向模型提供工具、数据或检索服务 | 一个服务及其配置 |
| **Prompt** | 可重复填写的输入模板 | 一个提示词文件 |
| **Agent** | 有明确职责、权限和输出契约的角色 | 一份角色规则 |
| **Workflow** | 可审阅的自动化流程模板 | 一个工作流文件 |

## 当前内容

本库维护 **11 个 Skill、10 个独立组件、4 个 managed MCP 模板和 4 个 Prompt/Agent/Workflow**。模块数量和版本以 `lisom-ai list --json` 为准。

其中：

- 5 个医学研究 Skill 提供纯文档能力，无脚本或网络依赖。
- 5 个通用/科研 Skill 提供文献采集、PDF 证据提取、科研流程和会话恢复能力。
- [`wanglab-learning-roadmap`](skills/wanglab-learning-roadmap/README.md) 提供 WangLab@CSU 学习路线裁剪、周计划与证据化复盘，可独立下载或通过 `lisom-ai install` 注册。
- `lisom-catalog` 是只读目录检索 MCP，已用官方 Python MCP SDK 验证 stdio 互通。

## 安全与许可证

- 本库自有内容采用 [Apache-2.0](LICENSE)。
- 第三方或上游模块保留各自原始许可证，详见各模块的 `LICENSE` 和 `library.json`。
- 不提交真实凭据、患者数据、原始实验数据或本机绝对路径。
- `experimental` 模块和所有 AI 生成结果都需要人工复核。
- 模块成熟度描述工程和文档状态，不代表科学准确性或临床有效性已经验证。
- 漏洞请按 [安全政策](SECURITY.md) 私下报告，不要在公开 Issue 中粘贴敏感数据。

## 当前边界

本库不自动安装额外软件、不修改现有 agent/MCP 配置、不执行 Workflow。自包含资源分发包、定时自动更新和自动发布/tag 机制尚未提供。

非 editable 安装只安装 CLI 包，不包含 `skills/`、`prompts/` 与 MCP 源码。使用 CLI 前需通过克隆仓库或 `LISOM_AI_LIBRARY_ROOT` 提供完整库目录；不要把 wheel 当作自包含资源包。
