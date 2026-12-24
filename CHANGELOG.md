# 变更日志

## 新增 WangLab@CSU 学习路线图 Skill — 2026-12-24

- 新增独立目录 `skills/wanglab-learning-roadmap/`，导入团队基础学习路线图，并仅移除内网资料库共享账号与密码；其他内容和链接按原文件保留。
- 提供针对性的背景自测、路线裁剪、周学习计划、M0–M5 里程碑验收与证据化复盘工作流，不依赖脚本、网络或额外 Python 包。
- 补齐独立使用 README、可复制计划模板、相对路径自包含结构及安装/安全回归测试；既可直接下载该目录使用，也可通过 `lisom-ai install --module wanglab-learning-roadmap` 统一注册。

## 新增 PaperDraw 与 ArtCraft / Craft Anything 入口 — 2026-12-24

- 在外部 Skill 目录登记 `paperdraw-research-figures`（`xzx34/PaperDraw`），固定提交并保留 Apache-2.0 许可证来源，同时说明自带字体的 OFL 许可。
- 在资源导航清单、README 和第三方 Skill 使用指南中增加入口与使用边界：完整 harness、依赖 Chrome/LaTeX、模型接口配置、token 成本和未发表稿件的数据外传边界。
- 修复外部目录解析器对仓库根目录 `SKILL.md`（如 `path: "SKILL.md"`、`url: .../tree/<commit>`）的入口名称与路径校验支持。
- 在 README 顶部显著推荐 [ArtCraft](https://getartcraft.com/) 与重点工具 [Craft Anything](https://getartcraft.com/apps/craft-anything)，新增 [ArtCraft 使用指南](docs/ARTCRAFT.md)覆盖官方下载校验、CLI/MCP 接入、Clean room 与 Deep 边界、供应链与数据风险。
- 在 `resource_lists.json` 中以 `reference-only` 登记 `craft-anything`（`MIT OR Apache-2.0`）与 `artcraft`（Apache-2.0）并固定提交；如实记录 Craft Anything 为 early alpha、Clean room 非系统沙箱、Claude Code builder 已支持而 Codex 适配器上游尚未在真实安装环境验证。
- 在 `mcp/catalog.json` 新增 `craft-anything` managed MCP 配置模板（v0.7.0，`experimental`）：`install-mcp` 只输出 `craft-anything-cli mcp` 的 TOML 片段，不下载、不校验也不执行第三方二进制。

## 多角色独立复核与可靠性加固 — 2026-12-18

- 安装改为暂存后无覆盖发布，防止目标目录被替换为符号链接后写出库外；回滚核对目录身份，避免删除替换后的用户目录。
- 安装过滤扩展至常见私钥、凭据和令牌文件名；`verify` 区分结构错误、依赖警告与 `--strict-dependencies` 严格模式。
- 无效的 `LISOM_AI_LIBRARY_ROOT` 不再静默回退；`show` 校验维护模块清单，外部目录错误元数据类型返回可读错误。
- 第三方列表直接展示稳定 key；MCP 示例固定 filesystem `2.4.3`，说明客户端环境变量展开要求。
- 科研诚信报告不再硬编码机构或作者身份，支持可选机构/用途字段并渲染无法核实事项。
- PDF 任一页面无可选择文本时列出页码并返回失败；PubMed 明确 `[PDAT]` 为出版日期，修复内联 XML 标题和摘要丢失。
- 日报亮点改为关键词提示，不再生成确定性科学断言；pancan 将 TIDE 从 TIMER3 方法中拆出，修正比例风险诊断门禁。

## 新增 Understand Anything 参考入口 — 2026-12-18

- 在资源导航清单和 README 中收录 `KnowifyLab/Understand-Anything`，提供中文说明、代码库分析 Skill 和在线演示入口。
- 在外部 Skill 检索目录中登记 `understand-anything-codebase-graph`，固定提交并保留 MIT 许可证来源。
- 明确它需要完整插件而非单独复制 Skill，并提示模型数据边界、token 成本和可选云端发布；星数不作为质量证明。

## 独立全库复核与安全加固 — 2026-12-18

- 将 `parse-recovery` 的归因、失败率和上下文阈值改为有边界的观察；移除私有端点与私有记忆依赖，保留旧版所有权块的兼容卸载。
- 修复 `cron_wrapper.sh` 的脚本路径；日报包装器不再强制 API key、执行 `.env` 或宣称创建飞书文档，Python 输出改为独立本地目录。
- PDF 提取拒绝覆盖、校验摘录长度、明确 DOI/登录号仅为候选，并对无文本扫描件返回 OCR 警告和失败状态。
- PDF 渲染拒绝隐式覆盖、校验报告结构、检查每页可选择文本，并记录 Chrome `--no-sandbox` 的隔离运行边界。
- 五个医学研究 Skill 补充统计显著性、预测模型、正式偏倚/证据框架、引用不端边界及官方报告规范入口。
- pancan 阶段门禁移除私有运行变量，要求预注册方向性假设、参考版本和容差，保留阴性及不一致结果。
- 新增独立 `daily-runner` 组件，修正组件计数；将 `zhuge-perspective` 标为 experimental。

## 资源导航与 PR 独立评审 — 2026-12-18

- 新增独立的 `catalog/resource_lists.json` 与资源导航指南，收录团队 Curated-List 及生信、单细胞、教育、MCP 资源库。
- README 增加资源导航入口，明确资源清单不能交给 `lisom-ai install`，收录不代表工具质量或安全性已验证。
- 新增 `catalog/resource_reviews.json`，记录 Curated-List PR #1（Doc2X）的独立评审、商业自荐披露和云处理边界。
- 扩展贡献指南和模块契约，区分具体 Skill、资源合集和单条资源 PR 的登记方式。

## 第三方 Skill 导航与使用指引 — 2026-12-18

- 新增 15 个 `reference-only` 外部 Skill 条目，覆盖 Anthropic、OpenAI、K-Dense 科学技能和 wshobson 开发技能。
- 外部目录记录固定提交、原始路径、任务关键词、具体许可证链接和核对日期，可由 `list --source all` 与 `show --key` 检索。
- 新增第三方 Skill 使用指南，提供固定提交、稀疏检出、单目录复制、客户端发现、交互式安装器、上游搜索、验收、更新与贡献流程。
- 严格校验外部目录的 key、来源、路径、提交、许可证和成熟度；外部条目仍不可由 `lisom-ai install` 安装。
- 修复外部条目默认权限和入口缺失导致 `show` 报错的问题，并补充 CLI、注册表和 MCP 回归测试。

## 0.1.0 — 2026-12-17

- 建立 10 个 Skill、9 个独立组件、3 个 managed MCP 模板和 4 个 Prompt/Agent/Workflow。
- 提供模块发现、检索、校验、独立安装与 MCP 配置片段生成。
- 增加只读 `lisom-catalog` stdio MCP，并完成官方 Python SDK 互通验证。
- 选择性纳入 5 个 MIT 医学研究 Skill，保留固定上游提交、许可证与适配记录。
- 修复 PubMed、PDF、Shell、安装回滚、敏感日志和 MCP 协议问题。
- 自有内容采用 Apache-2.0；第三方和上游模块保留原许可证。
- 清除私有仓库清单、本机资产索引与个人路径，增加公开内容审计。
- 增加贡献指南、Issue/PR 模板和自动化测试。

## 文档与公开使用完善 — 2026-12-17

- 补充克隆、安装、发现、Skill/Component 调用和 MCP 配置的完整使用指南。
- 明确何时直接使用、何时提 Issue、何时提交 PR，以及新增模块的验收流程。
- 增加团队试点、推广、维护和升级建议。
- 修正 MCP 集中登记方式、`show --json` 来源查看和新手调用示例。
- 增加本地 MCP 配置片段的忽略规则。

## 科研规范与 CI 强化 — 2026-12-17

- 增加科研使用规范，明确证据、统计、因果、科研诚信和人工复核边界。
- 将文献日报的关键词分值明确为未经验证的阅读线索，不再表述为创新性评价。
- 修正科研诚信报告模板的结论措辞，避免超出已核对材料的真实性暗示。
- 明确外部大型 Skill 合集应按需选择与审查，并修正 `show --key` 的独立调用。
- 为旧版加权审稿框架和思维框架添加明确的使用限制。
- CI 增加仓库结构、链接、Python/Shell/JSON 语法检查，并固定 Action、缓存依赖、限制权限和取消旧运行。

## 全仓库加固与独立复核 — 2026-12-17

- 安装器排除本地 `.env`、私钥、缓存和符号链接，拒绝越界模块与并发覆盖，失败时安全回滚。
- 强化清单、目录、MCP catalog 和 MCP 协议异常输入校验，错误不再触发未处理堆栈。
- `parse-recovery` 改为所有权记录驱动的安全安装/卸载，拒绝覆盖未托管或已修改文件。
- PubMed 网络失败不再被写成“无文献”；API key 改为可选，期刊筛选改为规范化精确匹配。
- 修正 PubMed 组件文件权限、Python 版本、飞书行为和外部 Skill 合集使用说明。
- 移除 pancan 工作流中的私有运行时绑定、指定模型首选和期刊质量承诺。
- 固定 Workflow Action 与 filesystem MCP 包版本/integrity，补充适配记录。
- 新增 `SECURITY.md`，启用私密漏洞报告，补充 wheel 边界、权威科研工具入口与审计记录。
- CI 增加 wheel 构建和隔离安装冒烟测试；修复公开审计文件计数语义。
