# ArtCraft 与 Craft Anything 使用指南

**官网入口：**

- **ArtCraft 总入口**：<https://getartcraft.com/> — 开源创意工具生态（Crafting Apps）与 AI 图像/视频创作工具 ArtCraft Studio。
- **重点推荐 Craft Anything**：<https://getartcraft.com/apps/craft-anything> — 先观察网站、应用或游戏如何工作，再让你的编程 agent 构建自己的版本，对比检查并持续迭代。

> 定位说明：ArtCraft 与 Craft Anything 都是**第三方外部项目**，本库不镜像、不分发其源码或二进制，也不通过 `lisom-ai install` 安装它们。本库提供：来源与固定提交导航、实践边界说明，以及一个只生成 TOML 文本片段的 `craft-anything` MCP 配置模板。

核对日期：**2026-12-24**。以下为文档与上游元数据核对，**不代表本库已在各操作系统实测其构建质量**。

## 1. 项目关系与核对版本

| 项目 | 官方入口 | 源码仓库与核对提交 | 许可证 | 当前定位 |
|---|---|---|---|---|
| Craft Anything（重点） | [官网专题页](https://getartcraft.com/apps/craft-anything) | [`storytold/craft-anything`](https://github.com/storytold/craft-anything) @ `7d7a8dc8af374479e309e480229d816f6f7d0bc0` | `MIT OR Apache-2.0` | v0.7.0，上游标注 **early alpha** |
| ArtCraft / ArtCraft Studio | [ArtCraft 官网](https://getartcraft.com/) | [`storytold/artcraft`](https://github.com/storytold/artcraft) @ `1f3977c6a8d1245c6406e8dc9e2f191b4de5ddd1` | `Apache-2.0` | AI 图像/视频创作 IDE；与 Craft Anything 不是同一个程序 |
| 各 Crafting Apps | [全部应用](https://getartcraft.com/apps) | 分布在 `storytold` 组织各仓库 | 以各仓库为准 | 官网列出 18 个 Rust 应用，多数为 early alpha 或仍在开发 |

Craft Anything 仓库采用双许可证 `MIT OR Apache-2.0`（根目录 `LICENSE-MIT` 与 `LICENSE-APACHE`，`Cargo.toml` 声明一致），并附 `ATTRIBUTION.md` 与 `NOTICE`。复用代码或素材时仍需查看第三方组件和素材的归属说明。GitHub API 有时只识别出 `Apache-2.0`，不能据此漏掉 MIT 选项。

## 2. Craft Anything 能做什么

核心流程是 **Study → Build → Check → Ready**：

1. **Study（观察）**：用内置检查工具观察目标网站在不同宽度下的页面、桌面应用行为或游戏机制，并记录证据与置信度。
2. **Build（构建）**：调用你本机的编程 agent（例如 Claude Code），按你指定的语言、框架或引擎创建一个新项目。
3. **Check（对比）**：把构建结果与原目标对比，列出仍不一致的地方。
4. **Ready（交付与迭代）**：预览、运行或继续提出修改要求。

它有三种使用形态：

- **桌面 App**：Simple 模式面向直接描述需求；Advanced 模式提供函数列表、伪代码、反汇编视图等更深入的工作台。
- **CLI（`craft-anything-cli`）**：每个工具都是子命令，可运行 `craft-anything-cli commands` 查看。
- **MCP 服务**：运行 `craft-anything-cli mcp` 后，MCP 客户端可调用上游约 320 个工具。工具数量多意味着权限面也大，只应在需要时启用。

## 3. 安全下载与安装（用户手动完成）

优先使用[官网](https://getartcraft.com/apps/craft-anything)提供的 Launcher 或 [GitHub Releases](https://github.com/storytold/craft-anything/releases) 中的独立安装包。下载 release 页面附带的 `SHA256SUMS.txt`，在下载目录核对校验和：

```bash
# macOS
shasum -a 256 -c SHA256SUMS.txt

# Linux（二选一执行对应平台命令）
sha256sum -c SHA256SUMS.txt
```

安装注意：

- **macOS**：`.dmg` 上游声明已签名并公证。App 内自带 CLI，建议软链接到用户目录而不是复制二进制：

  ```bash
  mkdir -p ~/.local/bin
  # 若下面目标已存在，ln -s 会失败而不会覆盖；先确认原文件来源再决定是否调整
  ln -s "/Applications/Craft Anything.app/Contents/MacOS/craft-anything-cli" ~/.local/bin/craft-anything-cli
  ```

  确认 `~/.local/bin` 已加入 `PATH`。
- **Linux**：如果计划做网页研究或本机构建，上游提示 Flatpak 沙箱会限制浏览器和本地编译工具链；优先按官网建议选非 Flatpak 包。
- **首次检查**：安装后先运行 `craft-anything-cli doctor` 查看环境诊断，再运行 `craft-anything-cli commands` 浏览工具。`craft-anything-cli setup` 用于把 Craft Anything 接入编程 agent/客户端；运行前先阅读交互提示，因为它可能修改 agent 或 MCP 配置。

## 4. 接入 Codex、Claude Code 或其他 MCP 客户端

### 方式 A：客户端命令直接注册（推荐，最直观）

确认 `craft-anything-cli` 已在 `PATH` 中（否则把下面命令换成绝对路径）：

```bash
# Codex CLI：由 Codex 自己写入其 MCP 配置
codex mcp add craft-anything -- craft-anything-cli mcp

# Claude Code：写入 user 作用域；不需要全局可改用 --scope local
claude mcp add --scope user craft-anything -- craft-anything-cli mcp
```

### 方式 B：用本库生成脱敏 TOML 片段

本库的 `mcp/catalog.json` 登记了 `craft-anything` managed MCP 模板（版本 `0.7.0`，成熟度 `experimental`，对应上游 early alpha 状态）：

```bash
lisom-ai install-mcp --module craft-anything --target ../craft-anything-mcp.local.toml
cat ../craft-anything-mcp.local.toml
```

生成的内容等价于：

```toml
[mcp_servers.craft-anything]
command = "craft-anything-cli"
args = ["mcp"]
```

请注意：

- `install-mcp` **只新建一个 TOML 文件**，不会下载 `craft-anything-cli`、不会校验二进制签名，也不会自动改你的 Codex 或 Claude 配置；目标文件已存在时会拒绝覆盖。
- 你需要自行把片段合并进客户端的 MCP 配置。若客户端启动时报找不到命令，把 `command` 改为本机 `craft-anything-cli` 的实际路径（仅保留在你的本地配置中，不要提交回本仓库）。
- 让客户端完成 MCP 初始化后，先用只读检查类工具做小范围验证，再尝试构建任务。
- 在未安装 `craft-anything-cli` 的电脑上运行本库 `lisom-ai verify`，会看到 `craft-anything: MCP command missing: craft-anything-cli` 警告。这是本库在如实提示外部依赖尚未就位，不是清单损坏；安装并把 CLI 加入 `PATH` 后警告即消失。

其他 ArtCraft 应用的 MCP 接入方式通常是 `<app>-cli mcp`，具体名称和路径因应用而异。官方说明见：

- <https://craft.wiki/apps/connect-ai/overview/>
- <https://craft.wiki/apps/connect-ai/find-your-app/>

## 5. AI Builder 支持现状（重要，别误解“支持 MCP”）

**Craft Anything 能作为 MCP 服务被调用，不等于它的内置“Build（编程 agent 构建）”步骤支持所有 MCP 客户端。**

根据核对提交的上游 README：

- **Claude Code**：官方 builder 路径已支持。它调用你本机未修改的 `claude` 程序，使用你自己的 Claude 登录与订阅/协议；Craft Anything 声明不接触你的账号凭据。细节见上游 [`docs/claude-code.md`](https://github.com/storytold/craft-anything/blob/7d7a8dc8af374479e309e480229d816f6f7d0bc0/docs/claude-code.md)。
- **Codex**：上游原文为 *"A Codex adapter exists but hasn't been verified on a real install yet."* 即**适配器代码存在，但尚未在真实安装环境验证**。想用 Codex 驱动构建时，应先在隔离测试目录小规模验证，不要直接用于重要仓库。
- **其他 agent**：GitHub Copilot CLI 和 Grok Build 可通过 ACP 使用本机已登录程序；部分 ACP agent 同样存在未实机验证的限制，以上游最新文档为准。
- **问答与分析**：不一定需要完整 builder；上游支持配置 Anthropic、OpenAI、OpenRouter、xAI 或本地 OpenAI 兼容端点用于问答/分析类任务，API 费用与数据政策由所选服务商决定。

另外，上游 README 说明内置检查工具本身不需要 AI（“No AI is needed to inspect”）；真正调用 AI 问答、编程 agent 构建、长上下文对比和多轮迭代会消耗模型额度或 token，成本可能迅速增加。上游星数很高也不代表构建结果无需人工验收。

## 6. Clean room 与 Deep 模式：法律与系统边界

| 模式 | 允许的证据 | 主要风险 |
|---|---|---|
| **Clean room（默认）** | 只使用界面可见行为、公开输出等外部证据，拒绝查看内部代码或私有文件 | **不是操作系统沙箱**！它只约束 Craft Anything 向 agent 提供/拒绝哪些信息，不能隔离你的电脑；你启动的编程 agent 仍以你的用户权限运行 |
| **Deep（`--deep` 或 `settings_set deep_mode true`）** | 读取反汇编、网站 JavaScript、内部文件等更深层信息 | 触及更多知识产权、许可协议与商业秘密风险；同时把更多敏感实现细节发送给模型服务 |

使用底线：

1. **只研究你拥有或明确获授权的软件、网站和游戏。** 遵守目标产品的服务条款与许可协议。
2. 不绕过 DRM、付费墙、登录认证、验证码或反作弊机制。
3. Clean room 不是“法律免责开关”，也不阻止编程 agent 以你的系统权限读写文件或执行命令。复现外观或交互时要自行评估著作权、商标、专利与不正当竞争风险。
4. 新项目默认生成在 `~/Documents/Craft Anything`（上游默认），重要实验可先改成专门的隔离测试目录。

## 7. 供应链与数据安全清单

在开始一个 Craft Anything 构建任务前，逐项确认：

- **依赖与构建脚本会执行代码**：builder 安装依赖时可能触发 npm lifecycle scripts、`cargo` build scripts 或 Python 包安装钩子。它们和你的 agent 一样拥有当前用户权限。遇到命令审批时看清再批，谨慎使用“always allow”。
- **源码与运行证据会发给模型**：目标页面、截图、代码片段、反汇编或内部文件可能进入模型请求。未公开的商业项目、公司内部系统或含个人数据的内容，先确认数据出境与保密要求。
- **第三方二进制供应链**：只从 `getartcraft.com` 官方跳转或 `storytold/craft-anything` Releases 下载，核对 `SHA256SUMS.txt`；不要从不明镜像或第三方脚本下载。
- **大工具面 MCP**：约 320 个 MCP 工具覆盖文件、进程、浏览器和构建等能力。不使用的项目及时在客户端禁用该 MCP 服务。
- **版本与许可**：早期 alpha 接口和配置格式可能快速变化。升级 release 后重新核对 `mcp/catalog.json` 中的版本说明；复用其代码时遵守 `MIT OR Apache-2.0` 及 `NOTICE`/`ATTRIBUTION.md`。

## 8. ArtCraft 其他项目什么时候用

- **想直接做图、修矢量、处理 PDF、剪视频**：先看 [ArtCraft Apps](https://getartcraft.com/apps) 中的 PhotoCraft、VectorCraft、PdfCraft、FilmCraft 等。它们主打开源原生创作工具，但多数仍在早期阶段；用于正式交付前先验证格式兼容性和数据备份。
- **想做 AI 图像或视频生成工作台**：看 [ArtCraft Studio](https://github.com/storytold/artcraft)（`storytold/artcraft`，Apache-2.0）。它与 Craft Anything 是不同产品，云端模型生成通常另计费用。
- **想把 ArtCraft 工具接给 agent**：先查[官方 Connect AI 文档](https://craft.wiki/apps/connect-ai/overview/)确认对应应用是否已有 CLI/MCP，再按第 4 节方式手动注册，不要直接套用 `craft-anything` 的命令。
