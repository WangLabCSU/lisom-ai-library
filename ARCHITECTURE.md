# 架构

## 目标

把 AI 能力变成可检索、可追溯、可独立安装的模块。使用者无需加载整个仓库，只选择任务所需组件。

库分为四层：

- **能力层**：Skills、Components、MCP、Prompts、Agents 与 Workflows。
- **注册层**：`library.json` 与 `mcp/catalog.json` 描述版本、入口、权限和依赖。
- **运行层**：CLI 提供 `list`、`show`、`verify`、`install`、`install-mcp` 与 `doctor`。
- **治理层**：测试、公开内容审计、许可证归属和贡献审查。

## 目录

```text
skills/<name>/             Skill、脚本、模板、组件入口与许可证
prompts/<name>/            Prompt、Agent 与 Workflow 模板
mcp/catalog.json           managed 模板与 reference 登记
mcp/config.example.toml    脱敏配置示例
mcp/servers/lisom_catalog/ 只读 stdio MCP
src/lisom_ai_library/      模块注册、校验与安装实现
scripts/audit_public.py    公开内容审计
tests/                    契约与安全测试
docs/                     使用、复用、契约与审核记录
```

## 数据流

1. 注册层读取显式清单，不自动导入第三方目录。
2. `list/show` 发现模块并展示来源、权限、成熟度和入口。
3. `verify` 校验清单、入口、Python 语法和声明的依赖。
4. `install` 预检目标后复制模块目录，不执行模块。
5. `install-mcp` 校验 managed 服务并写新的脱敏 TOML 片段。
6. `lisom-catalog` MCP 通过同一注册表提供只读检索。
7. 测试与公开审计验证许可证、敏感信息、安装隔离和协议行为。

## 边界

- 不下载或执行未知模块，不修改用户现有配置。
- 第三方代码不因收录而改变原许可证。
- 权限声明不替代用户授权。
- 自包含分发包、定时更新和自动发布暂缓。
