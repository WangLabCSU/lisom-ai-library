# lisom-ai-library

公开、可复用的 AI 能力库：把 Skills、独立组件、MCP、Prompt、Agent 与 Workflow 按明确契约版本化，支持检索、校验和单独安装。

仓库地址：https://github.com/WangLabCSU/lisom-ai-library

## 能力类型

| 类型 | 含义 | 使用方式 |
|---|---|---|
| **Skill** | 面向一类任务的完整工作流，含 `SKILL.md`、脚本、模板和清单 | `install --module <skill>` 后由 agent 加载 |
| **Component** | Skill 内可独立定位的入口 | `show/verify/install --module <component>`；安装时携带父模块资源 |
| **MCP** | Model Context Protocol 工具或数据服务 | `show` 查看；`install-mcp` 生成脱敏配置片段 |
| **Agent** | 角色规则或子代理定义 | 安装后在受限 agent 上下文中启用 |
| **Prompt** | 可复用提示词模板 | 安装后填入变量，不自动执行 |
| **Workflow** | 自动化流程模板 | 安装只复制文件，不自动启用或执行 |

## 快速开始

要求 Python 3.11+。已有 Python 环境时可直接运行：

```bash
# 仅当需要隔离依赖时启用：
# python3 -m venv .venv
# source .venv/bin/activate
python3 -m pip install -e '.[documents]'

lisom-ai list
lisom-ai verify
lisom-ai doctor
lisom-ai show pubmed-search
lisom-ai show lisom-catalog

# 安装单个 Skill 或组件
lisom-ai install --module evidence-level-ranker
lisom-ai install --module pubmed-search --target ~/.agents/skills

# 安装全部维护模块到指定目录
lisom-ai install --all --target ~/.codex/skills

# 生成 MCP 配置片段；不会修改现有客户端配置
lisom-ai install-mcp --module lisom-catalog --target mcp.local.toml

# 运行测试和公开安全检查
python3 -m unittest discover -s tests -v
python3 scripts/audit_public.py
```

不安装包也可运行：`PYTHONPATH=src python3 -m lisom_ai_library list`。

仅使用 CLI 和纯文档 Skill 时可执行 `python3 -m pip install -e .`；完整 `verify` 需要上面的 `documents` 可选依赖。

## 检索与安装

`list` 默认列出维护模块，支持 `--kind`、`--query`、`--offset`、`--limit` 和 `--json`。JSON 输出包含 `total`；`--limit 0` 只获取总数。

```bash
lisom-ai list --kind component --query pubmed --json
lisom-ai list --kind skill --query evidence --limit 5
```

每个模块的 `library.json` 记录版本、成熟度、权限、入口、依赖和许可证。`verify` 在安装前检查文件与依赖，不自动安装额外软件或执行未知模块。

独立安装会复制所选模块目录。安装组件时复制其父模块以保留相对资源，但不会安装其他无关模块。目标已存在时拒绝覆盖。

## MCP

`mcp/catalog.json` 提供 3 个 managed 模板和 4 个宿主服务参考登记：

- `lisom-catalog`：本库只读目录检索 stdio 服务。
- `filesystem`：文件系统 MCP 便携模板，必须显式设置允许根目录。
- `remote-http`：HTTP MCP 模板，端点与 bearer token 通过环境变量注入。

设置 `LISOM_AI_LIBRARY_ROOT` 指向本库检出目录，再按客户端要求合并 `install-mcp` 生成的片段。该命令只写新文件，不读取或修改现有配置。

`lisom-catalog` 已使用官方 Python MCP SDK 验证 stdio 互通，提供 `lisom_search` 与 `lisom_show` 两个只读工具。

## 维护模块

| Skill | 主要独立组件 | 运行要求 |
|---|---|---|
| `bioinfo-daily` | `pubmed-search`、`pubmed-fetch`、`topic-search` | 网络与 NCBI 配置 |
| `scientific-paper-audit` | `pdf-evidence-extractor`、`integrity-report-renderer` | 文档依赖与 Chrome/Chromium |
| `pancan-cnsig-team` | `stage-gates`、`team-roles` | R 工具链、计算集群与角色配置 |
| `parse-recovery` | `parse-failure-hook`、`claude-parse-guard-installer` | 特定解析故障场景 |
| `zhuge-perspective` | 综合思维工作流 | 结论需事实核查 |
| `evidence-level-ranker` | 文献证据排序 | 无外部依赖 |
| `study-design-identifier` | 研究设计识别 | 无外部依赖 |
| `paper-to-claim-verifier` | 主张核验 | 无外部依赖 |
| `reference-integrity-checker` | 引用完整性检查 | 无外部依赖 |
| `reporting-guideline-compliance-checker` | 报告规范检查 | 无外部依赖 |

另有 4 个可独立安装的 Prompt/Agent/Workflow，详见 `docs/REUSE_CATALOG.md`。Agent/Prompt 需要模型运行时，不是独立可执行程序；Workflow 启用前必须在目标仓库单独审查。

## 目录

- `skills/`：版本化 Skill 与组件。
- `prompts/`：Prompt、Agent 和 Workflow 模板。
- `mcp/`：MCP 目录、配置示例与只读服务源码。
- `src/lisom_ai_library/`：发现、校验和安装 CLI。
- `scripts/audit_public.py`：公开内容与许可证审计。
- `tests/`：模块、安装、MCP 与安全测试。
- `CONTRIBUTING.md`：贡献要求与验证命令。

## 许可证

本库自有内容采用 **Apache-2.0**，见 `LICENSE` 与 `NOTICE`。

第三方或历史模块保留各自原始许可证和归属，不因收录进本库而重新授权。各模块的确切许可证见其 `LICENSE` 与 `library.json`；使用或再分发前应遵守对应条款。

## 安全边界

- 不包含患者数据、原始实验数据、凭据或本机绝对路径。
- 权限声明是运行边界提示，不是细粒度授权；实际执行仍由使用环境和用户控制。
- 未达到 `stable` 的能力不得用于未经人工复核的临床、法律或学术结论。

## 暂缓事项

自包含资源分发包、定时自动更新、自动发布/tag 机制暂缓；不影响从本库检出目录使用或单独安装模块。
