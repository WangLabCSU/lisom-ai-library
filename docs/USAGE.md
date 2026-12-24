# 使用指南

本指南面向第一次使用本库的成员。先完成“安装与发现”，再按任务阅读对应章节；不需要一次配置所有能力。

## 1. 安装与发现

### 1.1 选择使用方式

| 方式 | 适用情况 | 命令 |
|---|---|---|
| 仓库内直接运行 | 先试用、维护本库 | `PYTHONPATH=src python3 -m lisom_ai_library list` |
| editable 安装 | 在自己的环境中反复使用 CLI | `python3 -m pip install -e '.[documents]'` |
| 单独安装 Skill/组件 | 只把需要的能力交给 agent | `lisom-ai install --module NAME --target DIR` |
| 生成 MCP 配置片段 | 让支持 MCP 的客户端调用本库工具 | `lisom-ai install-mcp --module NAME --target FILE` |

editable 安装后，`lisom-ai` 命令指向当前检出目录。修改源码或模块后无需重新安装，但应重新运行 `lisom-ai verify`。

基础 CLI 只依赖 Python 标准库。`documents` 额外依赖用于 PubMed 和 PDF 能力；Chrome/Chromium 是 PDF 渲染的外部要求。如果 `verify` 报告可选依赖缺失，先安装相应依赖，不要把该提示当成模块损坏。

### 1.2 查看环境

```bash
lisom-ai --version
lisom-ai doctor
lisom-ai list --json
```

- `doctor` 检查 Python、仓库根目录和 `git`/`gh` 是否可找到，不检查每个模块的全部运行依赖。
- `list --json` 返回当前维护模块、类型、版本、成熟度、权限、入口和依赖。
- `--limit 0` 只返回匹配总数，不返回条目。

### 1.3 搜索与检查

```bash
# 列出所有维护模块
lisom-ai list

# 按类型和关键词缩小范围
lisom-ai list --kind skill --query evidence
lisom-ai list --kind component --query pubmed

# 分页；offset 和 limit 必须是非负整数
lisom-ai list --offset 20 --limit 20

# 查看契约、来源、许可证和入口
lisom-ai show evidence-level-ranker --json
lisom-ai show pubmed-search --json
lisom-ai show pubmed-search --json | jq '.parent, .manifest'

# 安装前校验所有模块或单个模块
lisom-ai verify
lisom-ai verify --module scientific-paper-audit
```

Skill、Prompt、Agent 和 Workflow 的 `show --json` 包含各自清单中的来源、固定提交和许可证字段；Component 是父 Skill 的一部分，其 JSON 通过 `parent` 和 `manifest` 指向父级 `library.json`，来源与许可证应在该清单中查看。MCP 的来源、权限和模板字段以 `mcp/catalog.json` 为准，不保证包含许可证或固定提交。普通文本输出侧重展示任务、路径、权限和入口。`verify` 检查清单、入口、Python 语法和声明的依赖，不会运行模块或访问外部服务。校验通过表示“结构与依赖满足声明”，不表示科学结论已经正确。

### 1.4 外部 Skill 合集与本库的关系

本库不会自动扫描、导入或执行你另存的第三方 Skill 合集，但提供了经过整理的精选入口，避免初学者只能自己去上游盲目搜索：

```bash
# 默认只显示本库维护模块；all 才包含外部参考条目
lisom-ai list --source all --kind skill --query pdf
lisom-ai list --source all --kind skill --query 文献

# key 来自 list 结果或 catalog/ai_components.json
lisom-ai show --source all --key kdense-literature-review
```

`reference-only` 仅表示来源与路径可发现，不表示已验证、可自动安装或获得再分发授权。外部条目不会出现在 `lisom-ai install --module NAME` 的安装范围内。

从固定提交只复制一个 Skill、使用交互式安装器、检查客户端目录、更新和贡献的完整步骤见 [第三方 Skill 使用指南](EXTERNAL_SKILLS.md)。不要一次加载整个合集；安装前阅读上游许可证、脚本和权限要求。

## 2. 安装并使用 Skill 或 Component

### 2.1 先读契约，再安装

以文献证据排序为例：

```bash
lisom-ai show evidence-level-ranker
lisom-ai verify --module evidence-level-ranker
lisom-ai install --module evidence-level-ranker --target ~/.agents/skills
```

安装后可阅读 `~/.agents/skills/evidence-level-ranker/SKILL.md`，按其中的输入、步骤、质量门槛和输出格式向 agent 提出任务。Skill 是给 agent 的工作流，不是可以脱离模型独立运行的程序。

如果不知道如何开始，可以把下面这段作为任务说明，并替换方括号中的内容：

```text
请使用 evidence-level-ranker Skill，对以下论文进行证据排序。
研究问题：[疾病、干预、暴露或生物标志物，以及比较框架]
论文材料：[PDF、摘要或全文的本地路径]
下游用途：[背景引用、关键证据引用、机制支持或protocol支持]

请按 Skill 要求区分研究设计、方法质量、验证深度和引用优先级；
逐篇给出排序、证据页码/章节、局限和不能支持的结论。
不要仅凭期刊或研究设计标签排序；证据不足时明确标记不确定性。
最后给出可人工核对的引用优先级清单。
```

这只是调用示例，不替代模块内的完整输入校验和质量门槛。

### 2.2 单独安装组件

```bash
lisom-ai show pdf-evidence-extractor
lisom-ai install --module pdf-evidence-extractor --target ~/.agents/skills
```

组件安装会复制其父模块目录，以保留脚本、模板和相对引用。例如 `pdf-evidence-extractor` 会安装 `scientific-paper-audit/`，但不会安装其他 Skill。它不是只复制一个孤立脚本。

目标目录已有同名模块时，命令拒绝覆盖。升级前先备份旧目录，再移除旧副本并重新安装；本库当前没有自动升级或合并命令。

### 2.3 安装全部模块

```bash
lisom-ai install --all --target ~/.codex/skills
```

`--all` 包含当前所有可安装的 Skill、Component、Prompt、Agent 和 Workflow。命令会先检查全部目标；任一冲突都会终止，避免部分安装。Workflow 被复制为普通文件，不会自动执行。

### 2.4 直接运行脚本组件

只有声明了可执行入口的组件才能直接运行。先读取脚本帮助，再准备输入：

```bash
python3 ~/.agents/skills/bioinfo-daily/scripts/pubmed_search.py --help
python3 ~/.agents/skills/scientific-paper-audit/scripts/extract_paper.py --help
```

PubMed 脚本需要网络和 NCBI 配置；PDF 提取器需要本地 PDF 与文档依赖。具体参数以对应模块的 `README.md` 或 `SKILL.md` 为准。

## 3. 常见任务示例

以下示例假设相关模块已经安装，且 agent 能读取对应技能目录。

### 3.1 文献检索与证据整理

1. 使用 `bioinfo-daily` 让 agent 按主题检索文献并生成日报。
2. 使用 `evidence-level-ranker` 对同一问题下的论文进行证据排序。
3. 使用 `study-design-identifier` 核对研究设计。
4. 使用 `paper-to-claim-verifier` 检查主张是否超出证据。
5. 使用 `reference-integrity-checker` 检查引用完整性和二手引用。
6. 使用 `reporting-guideline-compliance-checker` 检查报告规范。

建议一次只加载完成当前任务所需的 Skill。排序结果必须附带证据与局限，不能直接作为临床建议或学术不端判定。

### 3.2 论文 PDF 证据提取与报告

1. 安装 `scientific-paper-audit` 或 `pdf-evidence-extractor`。
2. 按模块说明运行 PDF 提取，核对页码和章节位置。
3. 由 agent 依据证据填写报告 JSON。
4. 使用 `integrity-report-renderer` 生成 PDF，并逐页检查中文文本、表格和边界。

该能力是科研诚信自查工具，不是期刊审稿、图像取证或机构调查的替代品。

### 3.3 Prompt 与 Agent

- `r-news-changelog`：读取 `prompt.md`，填入包名、版本、提交和 diff 证据，再把完整提示词交给模型。
- `blind-skill-comparator`：准备两份去除身份线索的输出，在隔离上下文中让 agent 盲比。
- `skill-output-grader`：提供执行记录、输出目录和验收标准，让 agent 给出带证据的评分。

Prompt/Agent 安装后不会自动运行。调用方必须提供模型运行时、输入材料和受限文件权限。

### 3.4 Workflow

`r-news-changelog-workflow` 是 GitHub Actions 审阅模板，当前不是生产就绪版本。只有在该模板适用于目标项目、许可证义务已确认、模型 API 与数据处理政策已批准后，才可复制到目标仓库的 `.github/workflows/`。复制前先阅读模板目录中的 `README.md` 启用检查清单。

复制前必须固定第三方 action 到已审查的提交 SHA。模板不会自动提交或推送；生成结果应经过人工比较后再合并。

## 4. 配置 MCP

### 4.1 选择服务

```bash
lisom-ai list --kind mcp
lisom-ai show lisom-catalog
```

- `lisom-catalog`：本库提供的只读检索服务。
- `managed` 表示本库提供源码或便携配置模板，可以生成安装片段；不等于服务已自动注册。
- `filesystem`：便携文件系统服务模板，必须显式限制允许目录。
- `remote-http`：HTTP 服务模板，端点与令牌通过环境变量提供。
- `craft-anything`：外部 Craft Anything CLI 的 stdio 配置模板（`craft-anything-cli mcp`）。使用前须自行从[官方 Releases](https://github.com/storytold/craft-anything/releases)安装并核对校验和；本库只生成 TOML 片段，不分发二进制。详细边界见 [ArtCraft 指南](ARTCRAFT.md)。
- `reference` 服务：仅登记宿主用途，不能由本库安装。

### 4.2 生成并合并配置

```bash
export LISOM_AI_LIBRARY_ROOT="$(pwd)"
lisom-ai install-mcp --module lisom-catalog --target ../lisom-ai-mcp.local.toml
```

生成的 TOML 文件是**脱敏配置片段**，不是已经注册到客户端的完整配置。示例把它写到仓库外，降低误提交风险。请按客户端文档把它合并到本地 MCP 配置中；不要提交包含真实端点或令牌的文件。

片段中的 `${NAME}` 需要客户端支持环境变量展开。若客户端不展开，请按本地配置规范手动替换为实际路径或受控引用；不要把真实令牌提交到仓库。示例中的 filesystem 包与目录一样固定为 `2.4.3`。

`craft-anything` 模板不依赖 `${...}` 环境变量，直接调用 `PATH` 中的 `craft-anything-cli`；合并前请先用 `command -v craft-anything-cli` 确认命令来自你安装的官方版本。

`install-mcp` 只创建新文件，拒绝覆盖已有文件，不读取或修改现有客户端配置。若目标已存在，请选择新的文件名。

### 4.3 验证服务

客户端成功初始化后，应能看到：

- `lisom_search`：按关键词和类型检索维护模块。
- `lisom_show`：按名称或目录 key 查看一个模块。
- `lisom_search` 也会返回 `reference-only` 外部 Skill；需要固定来源时用 `lisom_show` 的 `key` 参数，避免同名条目歧义。

如果客户端无法启动服务，先检查 Python 3.11+、`LISOM_AI_LIBRARY_ROOT` 是否指向仓库根目录，以及客户端是否支持 stdio MCP。

## 5. 理解成熟度与权限

| 成熟度 | 含义 | 使用要求 |
|---|---|---|
| `experimental` | 方法或流程仍在验证 | 小范围试用，人工复核所有关键输出 |
| `usable-with-dependencies` | 契约稳定，但需要额外依赖或环境 | 满足依赖后使用，并检查权限 |
| `usable` | 输入输出契约和文档完整 | 运行方式与依赖以清单为准；仍需核对证据和科学适用性 |
| `stable` | 有重复使用、测试和维护记录 | 可以按文档使用，仍需遵守安全边界 |
| `configuration-only` | 仅登记外部宿主服务 | 不代表源码由本库维护 |

`filesystem`、`network`、`process`、`browser-process`、`session-transcript-read`、`desktop`、`ssh`、`compute`、`subagents` 等权限是边界提示，不是自动授权。访问集群、读取会话记录、启动浏览器或发送数据前，必须获得相应批准。

`lisom-ai install` 会排除模块目录中的 `.env`、`.env.*`（保留 `.env.example`）、私钥文件、Python 缓存和 `.DS_Store`。如果需要凭据，请在安装后通过环境变量或目标环境的受控配置提供，不要把秘密放进模块目录。

`parse-recovery` 的 `scripts/install.sh` 是显式修改 Claude 配置的例外工具：默认拒绝覆盖未托管文件，只有带所有权记录且文件未被修改时才允许重装或卸载。它与 `lisom-ai install` 的“只复制、不改现有配置”行为不同，启用前应阅读该模块 README 并隔离测试。

## 6. 排错

| 现象 | 优先检查 |
|---|---|
| 找不到 `lisom-ai` 命令 | 是否完成 editable 安装；可改用 `PYTHONPATH=src python3 -m lisom_ai_library` |
| 找不到仓库根目录 | 是否在仓库内运行；MCP 场景检查 `LISOM_AI_LIBRARY_ROOT` |
| `verify` 报告依赖缺失 | 安装 `.[documents]`，或检查模块声明的二进制/服务 |
| 安装提示拒绝覆盖 | 目标已有同名模块；先备份并移除旧副本 |
| Skill 没有被 agent 发现 | 检查目标工具的技能目录、`SKILL.md` frontmatter 和重启/刷新要求 |
| 脚本相对路径失效 | 是否只复制了入口文件；改为安装整个模块目录 |
| MCP 配置无法使用 | 片段是否已合并到客户端配置；环境变量和传输方式是否正确 |
| 输出看似合理但不可靠 | 核对证据、页码、引用和模型幻觉；不要跳过人工复核 |

仍无法解决时，按 [贡献指南](../CONTRIBUTING.md) 提交 Issue，并提供模块名、版本、脱敏命令、预期结果和实际结果。

非 editable 安装的 wheel 只包含 CLI 包，不包含 `skills/`、`prompts/` 与 MCP 源码。若从仓库外运行 CLI，请克隆完整仓库并设置 `LISOM_AI_LIBRARY_ROOT`，或继续使用 editable 安装。
