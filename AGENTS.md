# lisom-ai-library

公开、可复用的 AI 能力库。以 `README.md` 为使用入口，`docs/MODULE_CONTRACT.md` 为模块契约。

## 入口地图

- `src/lisom_ai_library/`：模块发现、校验与安装 CLI。
- `skills/*/library.json`：Skill 和独立组件清单。
- `prompts/*/library.json`：Prompt、Agent 与 Workflow 清单。
- `mcp/catalog.json`：MCP 服务目录；`mcp/servers/lisom_catalog/` 为只读检索服务。
- `catalog/ai_components.json` 与 `docs/EXTERNAL_SKILLS.md`：第三方 Skill 参考目录及使用流程；只登记来源，不 vendoring 源码。
- `catalog/resource_lists.json`、`catalog/resource_reviews.json` 与 `docs/RESOURCE_LISTS.md`：资源导航和资源 PR 评审；不得当作可安装模块。
- `scripts/audit_public.py`：公开内容、许可证与敏感信息审计。
- `tests/`：模块、安装、MCP、来源和安全测试。

## 约束

- 不写入令牌、Cookie、授权头、私钥、患者数据、原始实验数据或本机绝对路径。
- 第三方模块保留原始许可证、版权、来源、固定提交和修改说明。
- 新增模块必须提供 `library.json`、独立入口、许可证和测试。
- 安装不得覆盖已有目录，不得修改用户现有 agent 或 MCP 配置。
- `parse-recovery/scripts/install.sh` 是显式配置管理例外，必须使用所有权记录并拒绝覆盖未托管或已修改文件。
- Workflow 模板不得自动执行；外部服务测试不得依赖真实凭据。
- 变更后运行 `python3 -m unittest discover -s tests -v`、`PYTHONPATH=src python3 -m lisom_ai_library verify` 和 `python3 scripts/audit_public.py`。
