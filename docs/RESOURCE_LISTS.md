# 资源导航清单

本清单用于寻找**学习材料、工具、数据库和外部服务**，与可安装的 Skills、Components 和 MCP 分开管理。资源导航不是代码依赖，也不是本库对工具质量、安全性或科学适用性的背书。

机器可读目录见 [`catalog/resource_lists.json`](../catalog/resource_lists.json)。所有条目均为 `reference-only`：本库只保存导航元数据，不镜像、不自动安装、不执行外部清单。

## 团队维护

| 资源 | 用途 | 开始入口 |
|---|---|---|
| [WangLabCSU/Curated-List](https://github.com/WangLabCSU/Curated-List) | 科研、生信、数据库、开发、数据科学、AI 与学习资源 | [AI 与机器学习](https://github.com/WangLabCSU/Curated-List/blob/main/ai_and_machine_learning.md)、[科研工具](https://github.com/WangLabCSU/Curated-List/blob/main/academic_resources.md)、[生信工具](https://github.com/WangLabCSU/Curated-List/blob/main/bioinformatics_tools.md) |

当你不确定应该学习或安装什么时，先在这里按任务浏览，再打开具体工具的官方文档。该仓库的 `scripts/build.py` 读取维护者本机 Edge 书签，**不是团队成员可复用的安装脚本**，不要在未知环境运行。

## 通用资源库

| 资源 | 适用场景 | 许可证 | 注意事项 |
|---|---|---|---|
| [Awesome Bioinformatics](https://github.com/danielecook/Awesome-Bioinformatics) | 广泛寻找生信软件与库 | 上游未明确声明 | 仅作导航；批量复制前先确认授权 |
| [shenwei356/awesome](https://github.com/shenwei356/awesome) | 生信、数据科学、机器学习和编程资料 | MIT | 外部工具仍需单独核查 |
| [Awesome Bioinformatics Education](https://github.com/lskatz/awesome-bioinformatics-education) | 课程、教材与培训 | CC0-1.0 | 先修要求和数据政策以课程为准 |
| [Awesome Single Cell](https://github.com/seandavi/awesome-single-cell) | 单细胞工具与数据资源 | MIT | 数据使用需遵守伦理和许可 |
| [Awesome MCP Servers](https://github.com/punkpeye/awesome-mcp-servers) | 寻找 MCP 服务 | MIT | 启用前审查服务源码、版本、权限和凭据 |
| [Understand Anything](https://github.com/KnowifyLab/Understand-Anything) | 将代码库、知识库或文档转为交互式知识图谱 | MIT | 需要完整插件与模型环境；私有代码和云端发布需审查数据边界 |
| [PaperDraw](https://github.com/xzx34/PaperDraw) | 多模型并行绘制、挑选、校对并安装论文图表到 LaTeX | Apache-2.0（字体另见 OFL） | 完整 harness；token 消耗高，未发表稿件需审查模型数据边界 |
| [Craft Anything](https://github.com/storytold/craft-anything)（[官网专题页](https://getartcraft.com/apps/craft-anything)） | 观察网站/应用/游戏，由编程 agent 构建、对比检查并迭代自己的版本 | MIT OR Apache-2.0 | **重点推荐但为 early alpha**；Clean room 非系统沙箱；Codex builder 适配器上游尚未实机验证；详见 [ArtCraft 指南](ARTCRAFT.md) |
| [ArtCraft](https://github.com/storytold/artcraft)（[官网](https://getartcraft.com/)） | 开源 Crafting Apps（修图、矢量、PDF、视频等）与 ArtCraft Studio AI 创作工作台 | Apache-2.0 | 多数 Craft App 处于 early alpha 或开发中；AI 云服务费用与素材政策另核 |

Understand Anything 核对时约 9.7 万 stars，固定提交为 `516b0e604e01bb5c36d19b772bbbc59be7e9217c`。可先阅读[中文说明](https://github.com/KnowifyLab/Understand-Anything/blob/516b0e604e01bb5c36d19b772bbbc59be7e9217c/READMEs/README.zh-CN.md)或[在线演示](https://understand-anything.com/demo/)，再按上游安装说明部署完整插件。它会把源码发送给所配置的模型，首次全库分析可能消耗大量 token；`/understand-publish` 是可选云端服务，不是本地分析的必要条件。星数和可视化效果不证明图谱准确性，生成结果仍需回到源码核对。

PaperDraw 固定提交为 `a35dad39ad33a7f6e1b14fcfeea69d45e2c4a09d`。它也登记在 [第三方 Skill 目录](EXTERNAL_SKILLS.md)（key：`paperdraw-research-figures`），可用 `lisom-ai show --source all --key paperdraw-research-figures` 查看。部署前请阅读[中文说明](https://github.com/xzx34/PaperDraw/blob/a35dad39ad33a7f6e1b14fcfeea69d45e2c4a09d/README.zh-CN.md)和 [INSTALL.md](https://github.com/xzx34/PaperDraw/blob/a35dad39ad33a7f6e1b14fcfeea69d45e2c4a09d/INSTALL.md)。星数与示例图效果不构成质量证明，最终图表的科学与事实准确性仍须作者逐图核对。

Craft Anything 与 ArtCraft 另提供比通用表格更详细的专门指南：[docs/ARTCRAFT.md](ARTCRAFT.md)。Craft Anything 虽不是本库维护模块，但本库提供 `craft-anything` managed MCP **配置模板**（只生成 TOML 片段，不分发二进制），方便已自行安装官方 CLI 的用户接入客户端。

## 单条外部资源 PR 评审

本库保留对团队清单重要新增的独立评审记录，避免把“合并了一个链接”误当成“验证了产品”。记录见 [`catalog/resource_reviews.json`](../catalog/resource_reviews.json)。

| PR | 评审结论 | 风险 | 原因 |
|---|---|---|---|
| [Curated-List #1：Doc2X](https://github.com/WangLabCSU/Curated-List/pull/1) | 已评审通过并合并 | 低 | 仅新增一行 Markdown；无重复、无脚本；功能与官网一致；保留商业自荐和云处理边界 |

本次核对了提交 `7c0ac71644d9f759c0b3e8bca9a87de7514fa2e2` 与基线 `385120f03d05ecab45d74739833927e7ce5ffc01`。结论是**内容层面可合并**。经维护者确认后，ShixiangWang 提交了 APPROVED 评审，并于 2026-12-18 以 squash 方式合并；合并提交为 `5c50816fe77b4802066c7e042c6a83ab6ee6a381`。

Doc2X 官网可访问，并说明支持 PDF/图片转换、公式表格处理、文档翻译以及套餐和 API 计费。本次没有注册账号、上传文件、调用 API 或测试转换质量，也没有验证隐私政策。网页处理可能涉及文档外传，不应上传患者数据、未发表保密稿件或无权共享的材料。

PR 说明披露“公司授权 AI 助手自荐”。这一关系不改变一行链接的技术风险，但应让读者知道它不是独立第三方评测。清单条目本身未体现该关系，披露保留在 [PR 评审记录](https://github.com/WangLabCSU/Curated-List/pull/1)。

## 使用和收录原则

1. **先按任务搜索**：例如文献综述、PDF 转换、单细胞分析、MCP 服务，而不是直接加载整个合集。
2. **查看原始来源**：优先官方仓库、官方文档、许可证和最近提交；目录排名不证明可靠性。
3. **区分导航与能力**：本清单中的项目不能交给 `lisom-ai install`；需要正式复用时走 [模块契约](MODULE_CONTRACT.md) 和 [贡献指南](../CONTRIBUTING.md)。
4. **商业服务额外审查**：确认账号要求、费用、数据处理、保留期限和隐私政策；未经批准不上传敏感数据。
5. **只新增可维护的导航**：新条目应说明用途、原始链接、固定提交、许可证和已知限制；不要复制整个第三方清单。

需要寻找具体 Skill 时，请使用 [第三方 Skill 使用指南](EXTERNAL_SKILLS.md)；本清单解决的是“找学习材料或工具”，不是“安装 agent 能力”。
