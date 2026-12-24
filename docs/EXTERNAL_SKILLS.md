# 第三方 Skill 使用指南

本指南解决一个具体问题：上游有几百甚至几千个 Skill 时，第一次使用的人不知道去哪里找、该装哪一个、怎样避免把整个目录加载进 agent。

先记住三个区别：

- **目录条目**：本库只保存名称、任务、原始路径、固定提交和许可证链接，便于检索；不包含第三方源码。
- **已维护模块**：`lisom-ai list` 默认显示的模块，已经纳入本库的契约、测试和安装流程。
- **外部参考条目**：`lisom-ai list --source all` 显示的 `reference-only` 条目，只表示“可以找到它”，不表示本库已经运行、审核或担保它；`installable: false` 明确禁止把它交给 `lisom-ai install`。

不要一次安装所有 Skill。agent 通常按任务动态发现 Skill，但无关脚本、依赖和权限提示仍会增加审查成本。

## 1. 先在本库检索，不用自己猜上游

在克隆的仓库根目录运行：

```bash
PYTHONPATH=src python3 -m lisom_ai_library list --source all --kind skill
PYTHONPATH=src python3 -m lisom_ai_library list --source all --kind skill --query 文献
PYTHONPATH=src python3 -m lisom_ai_library list --source all --kind skill --query pdf
PYTHONPATH=src python3 -m lisom_ai_library list --source all --kind skill --query 测试
```

每条结果包含 `类型 名称 上游仓库:原始路径`，外部条目还会显示稳定的目录 `key`。复制该 key 查看详情：

```bash
PYTHONPATH=src python3 -m lisom_ai_library show --source all --key kdense-literature-review
PYTHONPATH=src python3 -m lisom_ai_library show --source all --key anthropic-pdf --json
```

输出会告诉你：

- 它适合什么任务，路径中的名字通常就是上游 Skill 名。
- 源码属于哪个仓库、哪个目录、登记时核对的提交。
- 许可证声明和应该核实的许可证文件。
- 它是外部参考项，不是本库已安装或已验证的模块。

`lisom-ai list --source all` 目前是**本库维护模块 + 精选外部条目**，不是上游全量镜像。没有搜到不等于上游没有；下一步使用第 5 节的检索方法。

外部条目的权限显示为 `network, process, filesystem`，表示安装、运行或适配时可能涉及这些边界，**不是已授予这些权限**。实际权限以具体 Skill、运行环境和你的批准为准。

## 2. 当前精选了哪些上游

| 任务 | 推荐 key | 上游 |
|---|---|---|
| 阅读、合并、OCR 或生成 PDF | `anthropic-pdf` | `anthropics/skills` |
| Word、PowerPoint、Excel | `anthropic-docx`、`anthropic-pptx`、`anthropic-xlsx` | `anthropics/skills` |
| 开发 MCP 服务 | `anthropic-mcp-builder` | `anthropics/skills` |
| Codex 的 PDF、官方文档、安全实践、CI 修复 | `openai-pdf`、`openai-openai-docs`、`openai-security-best-practices`、`openai-gh-fix-ci` | `openai/skills` |
| 文献综述、同行评议 | `kdense-literature-review`、`kdense-peer-review` | `K-Dense-AI/scientific-agent-skills` |
| RNA-seq 差异表达、Nextflow | `kdense-pydeseq2`、`kdense-nextflow` | `K-Dense-AI/scientific-agent-skills` |
| Python 测试、GitHub Actions 模板 | `wshobson-python-testing-patterns`、`wshobson-github-actions-templates` | `wshobson/agents` |
| 代码库架构图谱、知识库可视化 | `understand-anything-codebase-graph` | `KnowifyLab/Understand-Anything` |
| 论文 Figure 1、正文图表与 LaTeX 表格绘制 | `paperdraw-research-figures` | `xzx34/PaperDraw` |

完整字段见 [`catalog/ai_components.json`](../catalog/ai_components.json)。各条目核对日期见 `reviewed_at`；固定提交是当时核对的版本，不代表永远最新。

这些只是入口，不是质量排行榜。Anthropic 的示例 Skill 主要用于展示模式；OpenAI 仓库按逐 Skill 许可证授权；K-Dense 明确提示合集包含社区贡献；wshobson 的插件还可能包含 Skill 之外的 Agent、命令和 hooks。安装前应阅读具体目录，而不是只看仓库首页。

`understand-anything-codebase-graph` 是完整插件的入口，不是自包含 Skill。不要按下一节只复制一个目录的方式安装它；请阅读[上游中文安装说明](https://github.com/KnowifyLab/Understand-Anything/blob/516b0e604e01bb5c36d19b772bbbc59be7e9217c/READMEs/README.zh-CN.md)，安装完整插件及其脚本依赖。上游提供 Claude Code 插件安装和交互式安装器；交互式安装器会修改客户端技能链接，执行前须审查脚本。分析前确认源码外传、模型供应商、token 成本及 `.ua/` 输出目录；不要把私有或保密代码发送给未经批准的模型，也不要默认启用云端发布。

`paperdraw-research-figures` 同样是**完整 harness**，不能按下一节“只复制一个目录”安装。它的根目录 [`SKILL.md`](https://github.com/xzx34/PaperDraw/blob/a35dad39ad33a7f6e1b14fcfeea69d45e2c4a09d/SKILL.md) 依赖仓库里的 `ORGANIZER.md`、`STANDARDS.md`、`kinds/`、`roles/`、`interface/` 和 `scripts/`。请先克隆并检出登记的固定提交，阅读 [INSTALL.md](https://github.com/xzx34/PaperDraw/blob/a35dad39ad33a7f6e1b14fcfeea69d45e2c4a09d/INSTALL.md) 与 [中文说明](https://github.com/xzx34/PaperDraw/blob/a35dad39ad33a7f6e1b14fcfeea69d45e2c4a09d/README.zh-CN.md)：

```bash
mkdir -p "$HOME/ai-skill-sources"
git clone --filter=blob:none --no-checkout \
  https://github.com/xzx34/PaperDraw.git \
  "$HOME/ai-skill-sources/PaperDraw"
git -C "$HOME/ai-skill-sources/PaperDraw" \
  checkout a35dad39ad33a7f6e1b14fcfeea69d45e2c4a09d
```

安装时它会在仓库内创建 `.venv`、编写模型接口 `interface/installed.py`，并把整个目录链接到 `~/.claude/skills/paperdraw` 或 `~/.codex/skills/paperdraw`。执行前请人工阅读 `INSTALL.md`、`scripts/` 和 `interface/`，确认软链接目标不与已有目录冲突。运行还需要 Chrome/Chromium、`tectonic` 或 `latexmk`，以及 Claude Code/Codex 订阅或 API key。论文正文和数据会发送给配置的模型服务；未发表或保密稿件必须先获得作者与机构许可。上游示例中 Figure 1 的四个初稿合计消耗约 870 万输入和 20 万输出 token，成本与耗时都不可忽视。代码为 Apache-2.0，捆绑字体遵循 `fonts/` 下各自的 OFL 许可；本库只登记来源，未实测绘图效果。

许可证也可能存在歧义。例如 `kdense-nextflow` 的 `SKILL.md` 写 Apache-2.0，但上游仓库根是 MIT，目录内没有单独的许可证文件。本库保留这一差异并明确提示，不替上游做法律判断；修改或再分发前应联系维护者确认。

## 3. 最稳妥的安装方法：固定提交 + 只复制一个目录

下面以文献综述为例。它只使用 `git` 和 shell，不需要安装第三方安装器，也不会运行上游脚本。请先创建独立的上游暂存目录，不要把第三方源码克隆到本库内部。

```bash
mkdir -p "$HOME/ai-skill-sources" "$HOME/.agents/skills"

git clone --filter=blob:none --no-checkout \
  https://github.com/K-Dense-AI/scientific-agent-skills.git \
  "$HOME/ai-skill-sources/scientific-agent-skills"

git -C "$HOME/ai-skill-sources/scientific-agent-skills" \
  checkout 157fc7be3a4b6784821be0b58fa19d69b26990e0

git -C "$HOME/ai-skill-sources/scientific-agent-skills" \
  sparse-checkout set skills/literature-review

test ! -e "$HOME/.agents/skills/literature-review"
test ! -L "$HOME/.agents/skills/literature-review"
cp -R "$HOME/ai-skill-sources/scientific-agent-skills/skills/literature-review" \
  "$HOME/.agents/skills/literature-review"
```

`test ! -e` 必须成功后才继续执行 `cp`。如果目标已经存在，不要覆盖：先备份、比较或换一个安装目录。安装后先阅读 `SKILL.md`，检查其中的脚本、网络请求、外部依赖和输出位置。

其他条目替换四处即可：仓库地址、固定提交、`sparse-checkout` 的目录、目标 Skill 名。以 Anthropic PDF 为例：

```bash
git clone --filter=blob:none --no-checkout \
  https://github.com/anthropics/skills.git \
  "$HOME/ai-skill-sources/anthropic-skills"

git -C "$HOME/ai-skill-sources/anthropic-skills" \
  checkout c82f95bc9d46711013adb11f692bcd915f559ce0

git -C "$HOME/ai-skill-sources/anthropic-skills" \
  sparse-checkout set skills/pdf

test ! -e "$HOME/.agents/skills/pdf"
test ! -L "$HOME/.agents/skills/pdf"
cp -R "$HOME/ai-skill-sources/anthropic-skills/skills/pdf" \
  "$HOME/.agents/skills/pdf"
```

OpenAI 的目录名包含 `.curated`，路径必须完整保留。复制后读取安装目录里的 `SKILL.md` 和 `LICENSE.txt`，不要把隐藏目录误当作不存在。

### 检查复制结果

```bash
sed -n '1,120p' "$HOME/.agents/skills/literature-review/SKILL.md"
find "$HOME/.agents/skills/literature-review" -type l -print
find "$HOME/.agents/skills/literature-review" -name '.env*' -o -name '*.pem' -o -name '*.key'
```

最后一条命令只是帮助发现可疑文件，不表示文件一定有危险。发现符号链接、凭据或要求无限制权限时，停止安装并人工处理。不要直接执行刚下载目录里的 `install.sh`、初始化脚本或工作流。

### 客户端目录不是固定不变的

`~/.agents/skills` 是常见的跨工具目录，但你的客户端可能使用项目级目录、插件目录或自己的技能路径。以上命令只负责把**一个完整目录**放到目标位置，不保证客户端已经发现它。请对照客户端文档确认发现路径，再重启或刷新技能列表。

## 4. 交互式安装器：方便，但需要额外审查

如果使用 [Vercel Labs `skills`](https://github.com/vercel-labs/skills)，需要 Node.js >= 22.20。它是安装工具，不是某个具体 Skill。

```bash
npx skills find "pdf"
npx skills add K-Dense-AI/scientific-agent-skills --skill literature-review
npx skills list
npx skills check
```

`npx` 会下载并执行第三方包，交互式安装通常也不会自动采用本目录登记的固定提交。不要把交互式安装等同于本库审核。团队复现建议使用第 3 节，或按安装器文档提交并审查 `skills-lock.json`，固定来源与实际提交。

安装器支持多种 agent，但具体目录、插件行为和可选 frontmatter 的解释由客户端决定。查看 [支持的工具](https://github.com/vercel-labs/skills/blob/main/docs/agents.md) 和 [命令参考](https://github.com/vercel-labs/skills/blob/main/docs/commands.md)。该工具会发送匿名使用统计；不需要时设置 `DISABLE_TELEMETRY=1`。

部分上游文档也提供 `gh skill install`，但它要求 GitHub CLI 2.90+。运行 `gh skill --help` 检查你的版本；本机命令不存在时，不要猜参数，改用第 3 节。

## 5. 目录里没有时，如何继续找上游

按下面的顺序找，通常比直接搜索“3000 skills”有效：

1. **先用任务词，不用技术名**：例如“文献综述”“差异表达”“PDF 表单”“GitHub CI”。
2. **在公开 Skills 目录搜索**：打开 [skills.sh](https://skills.sh/)，搜索任务词，然后进入原始仓库查看具体目录和许可证。目录排名不是安全或科学质量证明。
3. **在 GitHub 搜索代码**：例如 `literature review path:SKILL.md`、`pydeseq2 path:SKILL.md`，优先查看源码、提交历史和 Issue，而不是只看 Star 数。
4. **回到具体项目文档**：数据库、软件或框架官网若提供 Skills，优先使用其原始仓库链接。
5. **查看本库的 `repository` 字段**：它给出已登记条目所属合集，可按仓库浏览其他 Skill，但其他条目尚未因此被审核。

可以使用 GitHub CLI 做初步代码搜索（需要已登录且有相应权限）：

```bash
gh search code 'pydeseq2 path:SKILL.md' --limit 20
gh search code 'literature review path:SKILL.md' --limit 20
```

搜索结果可能来自个人仓库或 fork。下载前确认维护者、更新时间、许可证、脚本和外部服务；无法确认时不安装。

## 6. 安装后的验收顺序

1. **静态阅读**：读 `SKILL.md`、`LICENSE*`、脚本和相对引用，记录来源仓库与提交。
2. **环境隔离**：使用临时目录、无敏感数据的小样本和最小权限；不要让第一次试运行接触生产仓库或患者数据。
3. **小任务试跑**：让 agent 明确说出将使用的 Skill、输入、权限和输出位置；只批准当前任务所需操作。
4. **人工核对**：检查引用、文件、统计结果和失败行为。Skill 输出合理不代表正确。
5. **记录后再复用**：保存模块名、上游提交、安装方式、依赖版本、验收样本和已知限制。

科研 Skill 还需要遵守 [科研使用规范](SCIENTIFIC_USE.md)。可以辅助检索、整理和起草，不能替代领域判断、伦理审查或临床决策。

## 7. 什么时候贡献给本库

个人临时使用时，保留在上游暂存目录或自己的技能目录即可。只有出现以下情况才建议正式收录：

- 团队多人重复使用，或者需要固定版本和统一验收。
- 准备修正上游路径、补充中文说明、增加测试或限制权限。
- 该模块将成为其他模块的可复用组件，而不只是一次性任务记录。

按 [贡献指南](../CONTRIBUTING.md) 提交 Issue，说明用途、上游、固定提交、许可证和适配范围。确认许可后再复制源码；不能因为“网上能下载”就提交进公开仓库。只想补充导航时，可以按 [模块契约](MODULE_CONTRACT.md#外部参考目录) 添加 `reference-only` 条目，不必 vendoring 整个合集。

## 8. 更新与移除

本库不会自动更新外部 Skill。需要更新时：

1. 记录当前安装目录、来源和提交；备份本地修改。
2. 核对上游新提交、许可证、入口和依赖变化。
3. 在独立目录获取新版本，重复静态检查和小样本验收。
4. 确认后替换旧副本；不要在新旧版本之间自动合并配置。
5. 如果通过 `npx skills` 管理，先运行 `npx skills check`，再按该工具文档更新并审查 lock 文件变化。

不再使用时，只移除自己安装的副本和对应配置，不要删除共享的上游暂存目录。若安装器创建了 `skills-lock.json`，同步更新其中的记录。
