# WangLab@CSU 学习路线图 Skill

面向 WangLab@CSU / LISOM 新成员、转方向学生和有经验合作者的个性化学习规划 Skill。它把 [`references/roadmap.zh-CN.md`](references/roadmap.zh-CN.md) 作为唯一路线图依据，帮助 agent 完成背景自测、路线裁剪、周计划、里程碑验收和进度复盘。

路线图导入自 `WangLab@CSU基础学习路线图.md`，模块内使用便于跨平台引用的文件名 `references/roadmap.zh-CN.md`。

## 目录内容

| 文件 | 说明 |
|---|---|
| [`SKILL.md`](SKILL.md) | 可直接交给 Codex、Claude Code 等 agent 使用的 Skill 工作流 |
| [`references/roadmap.zh-CN.md`](references/roadmap.zh-CN.md) | WangLabCSU (LISOM) 团队学习路线图；仅移除了内网共享账号与密码，其余内容与链接按原文件保留 |
| [`references/plan-template.md`](references/plan-template.md) | 个性化计划、周安排与复盘模板 |
| [`library.json`](library.json) | 本库模块清单与版本信息 |
| [`LICENSE`](LICENSE) | Apache-2.0 许可证 |

不需要 Python 依赖或网络连接。路线图里的内部入口是否可访问由团队管理员控制；使用时请遵守原文件中的授权与资料使用要求，不要索取、记录或传播共享凭据。

## 方式一：单独下载使用

只获取这个 Skill 目录（需要 Git）：

```bash
git clone --depth 1 --filter=blob:none --sparse https://github.com/WangLabCSU/lisom-ai-library.git
cd lisom-ai-library
git sparse-checkout set skills/wanglab-learning-roadmap
```

之后可以直接把 `skills/wanglab-learning-roadmap/` 交给支持 Skill 的 agent，或复制到客户端的技能目录：

```bash
mkdir -p ~/.agents/skills
cp -R skills/wanglab-learning-roadmap ~/.agents/skills/
```

也可以直接在 GitHub 打开 [skills/wanglab-learning-roadmap](https://github.com/WangLabCSU/lisom-ai-library/tree/main/skills/wanglab-learning-roadmap) 并下载目录压缩包。所有内部引用都是相对路径，目录移动后仍可使用。

## 方式二：通过仓库命令统一注册

在完整仓库根目录执行：

```bash
python3 -m pip install -e '.[documents]'
lisom-ai list --kind skill --query learning
lisom-ai show wanglab-learning-roadmap
lisom-ai verify --module wanglab-learning-roadmap
lisom-ai install --module wanglab-learning-roadmap --target ~/.agents/skills
```

`lisom-ai install` 会复制整个模块目录，不执行其中内容，也不会覆盖已有目标目录。如果使用 Claude Code 或其他客户端，把 `--target` 改为该客户端实际的 Skill 目录。

## 可以怎么问

- “我是零编程基础的生物医学背景新生，每周能学 8 小时，帮我按 16 周做路线计划。”
- “我是计算机背景，导师方向是肿瘤微环境，帮我裁剪通用必修和方向必修。”
- “按 M0–M5 检查我目前有哪些真实证据，哪些只能算看过。”
- “这周只完成了两项，请复盘并给出下周最重要的三个行动。”

## 边界

- 路线图用于学习规划，不替代导师对研究方向的确认，也不代替原始论文、官方文档或临床规范。
- 内部入口与课程受团队授权约束；公开目录中保留链接不代表取消原有访问控制和资料使用要求。
- 本 Skill 没有脚本、网络请求或环境修改动作；所有计划与判断均需人工复核。
