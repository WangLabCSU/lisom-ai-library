# 模块契约

每个 `skills/<name>/library.json` 与 `prompts/<name>/library.json` 必须包含：

| 字段 | 类型 | 含义 |
|---|---|---|
| `name` | string | 小写连字符名称，与目录和 `SKILL.md` frontmatter 一致 |
| `version` | string | 语义化版本 |
| `maturity` | string | 成熟度，见团队指南 |
| `description` | string | 非营销、可验证的能力描述 |
| `permissions` | string[] | 运行所需权限类别 |
| `entrypoints` | string[] | 相对模块目录的可执行入口或主文档 |
| `python_dependencies` | string[] | 可选 Python 依赖 |
| `external_requirements` | string[] | 二进制、模型、服务器或角色配置 |
| `update_policy` | string | 更新时需要复核的契约 |

## 注册规则

- CLI 只发现清单中显式登记的模块，不自动导入第三方目录。
- MCP 分为 `reference`（仅外部配置登记）与 `managed`（本库提供源码和配置模板），不得把本机个人配置误标为团队服务。
- 入口文件必须存在；可选依赖由 `verify` 报告，而不是安装时偷偷修改环境。
- 安装复制整个规范模块目录，因此脚本、模板和引用文件必须使用相对路径。
- `library.json` 的 `components` 可声明独立子组件；每个子组件有自己的名称、入口、权限和描述，在 `list` 中单独出现。
- 子组件复用父模块的版本与成熟度，但不需要安装整个仓库或其他无关组件。
- 禁止覆盖目标目录；升级前由使用者备份或删除旧副本后重新安装。
- `--all` 在写入前预检全部目标目录；任一冲突会终止，避免半安装状态。
- 模块名使用小写连字符；Skill 与组件版本必须符合语义化版本，MCP 登记版本可为 `external`。
- 入口必须是模块目录内的安全相对路径，禁止绝对路径和 `..`；Python 入口在验证时编译检查。
- Prompt/Agent 模块必须提供独立提示词或角色文件，不能只重复指向父级 `SKILL.md`。
- 第三方模块必须记录 `upstream`、`upstream_commit`、`upstream_path`、`license` 与本地 `license_file`；适配内容另记 `curation.adaptations`。
- 自有模块采用 Apache-2.0；第三方和上游模块保留原始许可证，不得仅因收录而重新授权。
- `lisom-catalog` MCP 实现 MCP 2024-11-05 的初始化、工具列表与只读调用；传输支持换行 JSON 和标准 `Content-Length` framing。
- MCP 配置不得包含真实令牌；凭据使用环境变量占位，安装只写新目标文件。

## 外部参考目录

`catalog/ai_components.json` 当前为空。若未来登记外部参考项，每项应包含：

- `key`：稳定且唯一的目录 key。
- `repository`：上游 `owner/repo`。
- `type`：本契约支持的能力类型。
- `path`：上游仓库内的相对路径。
- `url`：可公开访问的上游页面。
- 可选 `version`、`maturity` 和说明字段。

这些条目只用于发现，不表示已验证、可自动安装或获得再分发授权。`reference-only` 不是模块成熟度，也不是科学有效性声明。

## 权限类别

`filesystem`、`network`、`process`、`browser-process`、`ssh`、`compute`、`subagents`。权限是运行边界提示，不是细粒度授权；实际执行仍由使用环境和用户授权控制。
