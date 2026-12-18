# 贡献指南

本库欢迎改进，但贡献的目标不是“增加内容数量”，而是让某个任务**更容易复用、验证和维护**。

## 1. 什么时候不需要提交 PR

以下情况通常不需要改代码：

- 你已经能完成一次性任务，且没有发现可复用缺口。
- 只想试用某个模块：先阅读 [使用指南](docs/USAGE.md)，本地安装即可。
- 项目内部数据、路径或流程：不要为了通用化而复制到本库；只在项目仓库中维护。
- 需要即时能力但尚未验证：先用原型完成任务，确认输入输出和复用价值后再贡献。
- 已有模块完全够用：优先复用，不为个人偏好重复新增重叠 Skill。

## 2. 什么时候提 Issue

优先提 Issue，而不是直接提交大型新模块：

- 现有模块不能满足明确任务，且不确定应该扩展现有模块还是新增。
- 需要新的外部服务、凭据、付费 API、集群或较高权限。
- 发现科学方法、隐私、许可证或数据来源方面的风险。
- 上游模块有更新，需要评估是否同步以及如何保留适配。
- 需要修改输入输出契约、权限、成熟度或破坏性兼容性。
- 文档无法判断应该由哪个模块负责。

Issue 应说明：任务场景、现有模块为何不够、预期输入输出、验收标准、权限与数据敏感性、候选来源和许可证。可使用仓库的 Capability request 模板。

## 3. 什么时候可以直接提交 PR

满足以下条件时可以直接提交小而完整的 PR：

- 修正错别字、失效链接、命令示例或不清楚的说明。
- 修复可复现的 Bug，且不改变模块契约。
- 为现有行为补充测试或非敏感示例。
- 修复 CI、清单校验或公开内容审计问题。
- 对现有模块做兼容性改进，并说明不会破坏现有调用方。

直接提交不等于跳过审查。PR 必须让审查者理解问题、修改范围、验证结果和剩余风险。

## 4. 贡献类型与落点

| 贡献类型 | 存放位置 | 最低要求 |
|---|---|---|
| 完整任务工作流 | `skills/<name>/` | `SKILL.md`、`library.json`、许可证、测试；完整 `SKILL.md` 可作为使用说明 |
| Skill 内独立入口 | 父 Skill 的 `library.json.components` | 独立名称、入口、描述、权限和测试 |
| 提示词模板 | `prompts/<name>/` | `prompt.md`、清单、变量说明、许可证、测试 |
| Agent 角色 | `prompts/<name>/` | `AGENT.md`、职责、权限、输出契约、测试 |
| Workflow 模板 | `prompts/<name>/` | 惰性模板、触发条件、权限、人工关口、测试 |
| MCP 服务 | `mcp/servers/<name>/` | 服务源码、协议测试、权限与依赖说明；在 `mcp/catalog.json` 登记 |
| 外部 MCP 参考 | `mcp/catalog.json` | 仅脱敏登记，不写本机端点或真实凭据；不创建独立服务目录 |
| 第三方 Skill 导航 | `catalog/ai_components.json` | 固定提交、原始路径、许可证链接、任务说明；只登记 `reference-only`，不复制源码 |
| 资源库或工具导航 | `catalog/resource_lists.json` | 用途、原始入口、固定提交、许可证和限制；不作为可安装模块 |
| 资源 PR 评审 | `catalog/resource_reviews.json` | PR 链接、提交、结论、风险和未验证范围；不代替维护者合并 |

新增目录前先运行：

```bash
lisom-ai list --query <关键词>
```

如果现有 Skill 只增加一个入口，优先新增组件，而不是复制整个工作流。

只想让成员更容易找到某个第三方 Skill 时，添加外部参考条目即可，不要把整个合集下载进仓库。条目必须使用小写连字符 `key`、`owner/repo`、完整提交 SHA、以 `SKILL.md` 结尾的安全相对路径，以及具体许可证链接。`reference-only` 只表示可发现，不表示已审核或可自动安装。格式见 [模块契约](docs/MODULE_CONTRACT.md#外部参考目录)，使用说明见 [第三方 Skill 使用指南](docs/EXTERNAL_SKILLS.md)。

确认团队需要固定版本、适配或独立测试时，再走完整模块收录流程，并遵守上游许可证。不能因为来源公开就默认可以再分发。

资源清单、工具目录和可执行模块分开登记。只想补充一个资源链接时，不需要创建 `library.json` 或伪装成 Skill；按资源导航契约记录来源和限制即可。涉及商业服务时，明确账号、费用、数据处理和利益关系。

## 5. 新增或更新模块的标准流程

### 第一步：定义复用契约

用一段话写清：

- 谁在什么场景下使用？
- 输入是什么，输出是什么？
- 什么情况明确不适用？
- 需要哪些权限、依赖和人工复核？
- 如何判断输出合格？

如果这些问题无法回答，先做原型，不要急于新增模块。

### 第二步：确认来源与许可证

- 自有内容采用 Apache-2.0，并附本地 `LICENSE`。
- 第三方内容保留原许可证、版权和归属，不得重新授权为 Apache-2.0。
- 清单必须记录 `upstream`、`upstream_commit`、`upstream_path`、`license` 和 `license_file`。
- 有修改时记录 `curation.adaptations`，说明改了什么以及为什么。
- 许可证不兼容或来源不明时，先提 Issue，不复制代码或正文。

### 第三步：实现模块

以一个新的纯文档 Skill 为例：

```text
skills/my-task/
├── SKILL.md          # 包含安装、调用、输入输出和不适用场景时，可代替 README
├── README.md         # 可选：较长示例或运维说明
├── library.json
└── LICENSE
```

最小 `library.json` 示例：

```json
{
  "name": "my-task",
  "version": "0.1.0",
  "maturity": "experimental",
  "description": "Perform one bounded task with explicit inputs, evidence, and outputs.",
  "permissions": [],
  "entrypoints": ["SKILL.md"],
  "python_dependencies": [],
  "external_requirements": [],
  "license": "Apache-2.0",
  "license_file": "LICENSE",
  "update_policy": "review-task-contract-and-regression-cases"
}
```

如果来自第三方，再增加：

```json
{
  "upstream": "https://github.com/OWNER/REPOSITORY",
  "upstream_commit": "FULL_COMMIT_SHA",
  "upstream_path": "path/to/module",
  "curation": {
    "status": "reviewed",
    "adaptations": ["Describe every substantive change."]
  }
}
```

组件示例：在父 Skill 清单中添加 `components`，每个组件必须有独立入口和权限：

```json
{
  "components": [
    {
      "name": "my-entrypoint",
      "description": "Run one independently addressable step.",
      "entrypoints": ["scripts/run.py"],
      "permissions": ["filesystem"]
    }
  ]
}
```

完整字段与安全规则见 [模块契约](docs/MODULE_CONTRACT.md)。

### 第四步：测试与文档

至少覆盖：

- 清单可被发现、入口存在、Python 语法有效。
- 所选模块可以独立安装，且不会安装无关模块。
- 正常路径与关键失败路径有断言。
- 外部服务使用本地 mock，不依赖真实凭据或付费账户。
- README/使用说明包含输入、输出、权限、限制和排错。
- 第三方来源、许可证和适配记录完整。

运行：

```bash
PYTHONPATH=src python3 -m lisom_ai_library verify
python3 scripts/validate_repo.py
python3 -m unittest discover -s tests -v
python3 scripts/audit_public.py
git diff --check
```

### 第五步：提交 PR

PR 说明应包含：

- 解决的问题和复用场景。
- 修改的模块与契约变化。
- 验证命令、结果和未覆盖范围。
- 权限、依赖、数据风险和许可证。
- 是否需要同步其他模块或文档。

优先提交小而完整的 PR。大型新增模块先通过 Issue 讨论边界，再实现。

## 6. 审查与合并

- 至少一名维护者审查；涉及权限、外部服务、科学方法或许可证的变化需要相应领域审查。
- 审查重点是复用契约、安全边界、可验证性和维护成本，不只是代码风格。
- 涉及科学方法的贡献应说明权威依据、适用范围、局限和验证证据，不得把结构化提示词称为科学验证。
- CI 必须通过；失败时先修复，不以“本地可用”为理由跳过。
- 合并后更新 `CHANGELOG.md`，写明新增、修复和限制。

## 7. 版本与升级

采用语义化版本：

- `MAJOR`：入口、权限或输出契约不兼容。
- `MINOR`：新增兼容能力或组件。
- `PATCH`：修复行为且保持兼容。

当前没有自动发布机制。维护者合并变更后，依据 `CHANGELOG.md` 判断是否需要发布新版本。

## 8. 安全报告

不要在公开 Issue 中发布真实密钥、患者数据、私有仓库地址或服务器信息。发现敏感信息泄露时，先轮换凭据，再联系维护者处理内容和历史。

## 9. 持续集成检查

每次 push、pull request 和手动触发都会运行 GitHub Actions：

- Python 3.11 与 3.13：安装包和可选依赖，运行单元测试、模块校验与公开审计。
- Repository quality：校验 Markdown 链接与代码块、Python/Shell/JSON 语法、模块清单和补丁空白错误。
- Action 固定到提交 SHA；工作流权限只有 `contents: read`，不保存 checkout 凭据。
- 同一分支或 PR 的新推送会取消尚未完成的旧运行；每个作业都有超时限制。

这些检查证明仓库结构、安装和已覆盖行为正常，不证明 AI 模块的科学准确性。科学使用边界见 [科研使用规范](docs/SCIENTIFIC_USE.md)。
