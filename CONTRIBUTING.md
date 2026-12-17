# 贡献指南

## 提交流程

1. 先查重：`lisom-ai list --query <关键词>`。
2. 在 Issue 中说明使用场景、预期输入输出、权限、依赖和来源。
3. 新增模块必须提供清单、许可证/来源和测试；自有模块采用 Apache-2.0，第三方代码保留原始许可证与声明。
4. 提交 PR，说明验证命令、结果和未覆盖范围。
5. 至少一名维护者审查后合并；涉及权限、凭据或外部服务的变化必须单独说明。

## 模块目录

- Skill：`skills/<name>/SKILL.md`、`library.json`、相对资源。
- Prompt/Agent：`prompts/<name>/library.json` 与提示词或角色文件。
- MCP：`mcp/servers/<name>/server.py` 与 `library.json`，或在 `mcp/catalog.json` 登记外部服务。

## 验证

```bash
python3 -m unittest discover -s tests -v
lisom-ai verify
python3 scripts/audit_public.py
git diff --check
```

测试不得访问真实患者数据、使用真实凭据或依赖付费服务。外部服务测试使用本地 mock 或显式跳过。公开仓库禁止提交私有仓库清单、本机资产索引或服务器连接信息。
