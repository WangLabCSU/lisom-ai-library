# 团队使用与迭代指南

## 1. 快速选择能力

```bash
lisom-ai list
lisom-ai verify --module scientific-paper-audit
```

先看模块成熟度和权限，再阅读对应 `SKILL.md`。不要因为模块存在就自动启用；涉及 SSH、计算集群、浏览器进程或网络的模块需要项目负责人的运行授权。

## 2. 使用方式

| 方式 | 适用场景 | 命令 |
|---|---|---|
| 仓库内使用 | 维护本库或临时调用 | `PYTHONPATH=src python3 -m lisom_ai_library list` |
| 可编辑安装 | 团队长期使用并跟随更新 | `python3 -m pip install -e .` |
| 独立安装模块 | 只把某个技能加入自己的 agent | `lisom-ai install --module NAME --target ~/.agents/skills` |
| MCP 配置 | 生成选定服务的脱敏 TOML，不修改现有配置 | `lisom-ai install-mcp --module NAME --target mcp.local.toml` |

非 editable 安装不包含仓库目录与 Skill 资源；使用时将 `LISOM_AI_LIBRARY_ROOT` 指向本库检出目录。团队推荐 editable 安装或独立安装所需 Skill。

独立安装是复制规范目录中的模块，不复制用户凭据或其他技能。目标目录已有同名模块时拒绝覆盖。

`install --all` 会先检查全部目标目录，再开始写入；若任一模块已存在，不会安装其他模块。

`--module` 也接受子组件名，例如 `lisom-ai install --module pubmed-search`。安装子组件时复制其父模块目录以保留相对资源，但只安装所选父模块，不安装其他无关模块；命令会打印该组件的入口。

## 3. 浏览维护模块

```bash
lisom-ai list
lisom-ai list --kind skill --query pubmed --limit 20
lisom-ai list --kind prompt --json
lisom-ai show pubmed-search
lisom-ai list --query alphafold --offset 20 --limit 20 --json
```

默认视图展示本库维护、可校验安装的模块。公开库不保存私有仓库清单或本机资产索引。

`--offset` 与 `--limit` 必须为非负整数；`--limit 0` 只返回总数，不返回条目。

## 3.1 MCP 使用

MCP 是模型上下文协议服务，不是 Skill。`show` 可查看传输方式、用途和权限；`install-mcp` 只在指定目标写入选定的脱敏 TOML 片段。它不会读取或修改现有 Codex/Claude 配置，也不会写入真实凭据。用户确认后再把片段合并到本地配置，并通过环境变量注入 secret。

`lisom-catalog` 提供 `lisom_search` 与 `lisom_show` 两个只读工具。生成片段后设置 `LISOM_AI_LIBRARY_ROOT` 指向本库检出目录，再按客户端要求合并配置；本服务不修改文件、不执行安装、不访问外部服务。

安装后按目标工具的技能发现规则使用，例如 Codex 的 `~/.codex/skills/<name>/SKILL.md` 或通用 agents 的 `~/.agents/skills/<name>/SKILL.md`。模块内的脚本、模板与引用必须保留相对目录结构；只复制 `SKILL.md` 可能丢失运行资源。

## 3.2 安装依赖

基础 CLI 没有第三方 Python 依赖。文档报告与 PubMed 能力：

```bash
python3 -m pip install -e '.[documents]'
lisom-ai verify --module scientific-paper-audit
```

Chrome/Chromium 是外部运行要求。服务器型能力的环境与访问授权由具体项目维护，不能把服务器配置误认为通用依赖。

## 4. 新增或更新能力

1. 使用 `lisom-ai list --query <关键词>` 查重。
2. 核验来源、许可证、敏感信息和维护状态；自有模块采用 Apache-2.0，第三方模块保留原许可证。
3. 自有能力放入 `skills/<name>/`，Prompt/Agent/Workflow 放入 `prompts/<name>/`，均提供清单和许可证。
4. 为确定性逻辑添加测试；涉及外部服务的测试必须可跳过且不得要求真实凭据。
5. 更新 `CHANGELOG.md`，必要时更新架构与模块契约。
6. 运行 `lisom-ai verify`、单元测试和 `scripts/audit_public.py`。
7. 通过 PR 审查后合并；破坏性契约变更提升主版本或次版本。

## 5. 成熟度

- `experimental`：方法或流程仍在验证，结果必须人工复核。
- `usable-with-dependencies`：契约稳定、可在满足依赖时使用。
- `stable`：有重复使用记录、测试和明确维护人。
- `configuration-only`：仅登记外部 MCP 配置，不代表源码已被本库维护。

未达到 `stable` 的能力不得暗示可用于未经人工复核的临床、法律或学术结论。

## 6. 版本与维护

采用语义化版本 `MAJOR.MINOR.PATCH`。入口、权限或输出契约不兼容时升主版本；新增兼容能力升次版本；修复升修订号。变更记录写入 `CHANGELOG.md`。自动发布、定时更新和自包含资源分发包暂缓，当前由维护者手动审核与版本变更。

## 7. 安全边界

- MCP 凭据只放环境变量或本机凭据存储。
- 不把患者数据、原始测序数据、服务器私钥或内部路径写入公开文档。
- 安装只写用户明确指定的技能目录，不修改现有 agent 规则或 MCP 配置。
- 遇到疑似密钥先轮换，再清理历史；仅删除当前文件不够。
