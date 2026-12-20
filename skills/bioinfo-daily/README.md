# Bioinfo Daily - OpenClaw Skill

📰 **每日生物信息学与肿瘤学研究进展日报生成器**

## 功能特点

- 🔍 **自动搜索**: 使用 PubMed API 检索前一天出版日期 `[PDAT]` 的记录（限定 cancer 相关），不代表 PubMed 当日新增录入
- 📊 **期刊筛选**: 按脚本内明确列出的期刊名称精确筛选，不代表研究质量
- 🎯 **主题分类**: 用关键词辅助归类生物信息学、肿瘤免疫、单细胞测序、空间转录组、临床进展，结果需人工核对
- 💡 **中文亮点**: 每篇文献 30 字左右中文亮点介绍
- 📝 **智能摘要**: 日报抬头自动生成精选文章 summary
- 🧭 **阅读线索**: 按标题/摘要关键词提示值得人工阅读的主题线索，不评价科学创新性

## 安装

### 1. 安装到 OpenClaw

```bash
# 从 lisom-ai-library 检出目录安装
PYTHONPATH=src python3 -m lisom_ai_library install --module bioinfo-daily --target ~/.openclaw/workspace/skills
```

### 2. 配置 PubMed API（可选）

**注意：凭据不应硬编码。NCBI API key 可选；提供正式 key 可获得更高配额。**

#### 方式 1：OpenClaw 配置文件（推荐）

在 `~/.openclaw/openclaw.json` 中添加：

```json
{
  "env": {
    "NCBI_EMAIL": "your@email.com",
    "NCBI_API_KEY": "your_api_key"
  }
}
```

#### 方式 2：环境变量

```bash
export NCBI_EMAIL="your@email.com"
export NCBI_API_KEY="your_api_key"
```

#### 方式 3：.env 文件

在 `bioinfo-daily/` Skill 根目录创建 `.env` 文件（脚本只读取该位置）：

```
NCBI_EMAIL=your@email.com
NCBI_API_KEY=your_api_key
```

> ⚠️ **安全提示**: `.env` 文件只放 NCBI 相关凭证，不要放其他无关的 secrets。该文件已在 `.gitignore` 中，不会提交到 Git。包装器不会 `source` 此文件；需要文件配置时请直接运行 Python 入口。

**获取 API Key**: https://ncbiinsights.ncbi.nlm.nih.gov/2017/11/02/new-api-keys-for-the-e-utilities/

### 3. 设置定时任务

以下命令需要已安装并配置 OpenClaw；脚本本身只生成本地文件，不自动发送到飞书。

```bash
openclaw cron add \
  --name "生物信息学日报" \
  --cron "0 19 * * *" \
  --tz "Asia/Shanghai" \
  --channel feishu \
  --message "请运行 ~/.openclaw/workspace/skills/bioinfo-daily/scripts/pubmed_search.py 生成日报"
```

## 使用方法

### 手动生成日报

```bash
python3 ~/.openclaw/workspace/skills/bioinfo-daily/scripts/pubmed_search.py
```

默认在当前目录的 `bioinfo-daily-output/` 下创建独立运行目录，避免覆盖或跟随固定 `/tmp` 文件的符号链接。可指定输出根目录：

```bash
bash ~/.openclaw/workspace/skills/bioinfo-daily/cron_wrapper.sh \
  --output-dir ./reports
```

`scripts/generate_daily.sh` 与 `cron_wrapper.sh` 都是便携入口，仅调用主脚本；不会执行 `.env`，也不会创建或发送飞书消息。

### 查看定时任务

```bash
openclaw cron list
```

## 数据源

- **PubMed API**: https://eutils.ncbi.nlm.nih.gov/entrez/eutils
- **搜索范围**: Cancer 相关的生物信息学、肿瘤免疫、单细胞测序、空间转录组、临床进展
- **期刊筛选**: CNS 主刊及子刊、Nature Index 期刊、其他明确列出的期刊；不代表研究质量

## 输出格式

日报包含：
1. 📅 日期和精选文献 summary
2. 📚 每篇文献：标题、期刊、作者、中文亮点、链接
3. 🧭 关键词/主题阅读线索（不是创新性或质量评分）
4. 📊 数据来源说明

## 项目结构

```
bioinfo-daily/
├── SKILL.md              # Skill 说明文档
├── README.md             # 项目说明
├── scripts/
│   ├── pubmed_search.py  # PubMed API 搜索脚本（主脚本）
│   └── search_bioinfo.py # 备用搜索脚本
└── LICENSE               # MIT 许可证
```

## 配置说明

### 选定期刊名单

脚本内置 50+ 选定期刊，包括：
- **CNS 主刊**: Nature, Science, Cell
- **Nature 子刊**: Nature Medicine, Nature Genetics, Nature Biotechnology 等
- **Science 子刊**: Science Translational Medicine, Science Immunology 等
- **Cell 子刊**: Cell Research, Cancer Cell, Immunity 等
- **其他**: Lancet, JAMA, PNAS, Genome Research, Bioinformatics 等

### 搜索主题

```python
SEARCH_TOPICS = [
    ("生物信息学 AND cancer", "🧬 生物信息学"),
    ("肿瘤免疫", "🦠 肿瘤免疫"),
    ("单细胞测序 AND cancer", "🔬 单细胞测序"),
    ("空间转录组 AND cancer", "🧪 空间转录组"),
    ("临床进展 AND cancer", "💊 临床进展"),
]
```

## 关键词启发式（非创新性评分）

脚本会按期刊名称和标题/摘要关键词生成一个内部排序分值，用于选择阅读线索。该分值没有经过科学验证，**不是创新性、研究质量、证据强度或临床价值评分**，也不应用于论文、基金或人才评价。

- 期刊名称只用于缩小检索范围，不代表研究质量；不匹配的期刊不会被收录。
- `novel`、`breakthrough` 等词是作者措辞，不是创新性证据。
- 技术词频不能证明方法先进或结论可靠。

## 作者

- **王诗翔** (Shixiang Wang) - 中南大学
- Email: wangshx@csu.edu.cn
- GitHub: [@ShixiangWang](https://github.com/ShixiangWang)

## 许可证

MIT License - 详见 [LICENSE](LICENSE) 文件

## ⚠️ 安全注意事项

### 网络活动
- `pubmed_search.py`: 直接调用 PubMed API（ncbi.nlm.nih.gov）
- `search_bioinfo.py`: 调用 OpenClaw 的 `web_search` 工具（会发送到外部搜索提供商）
- 如需限制网络访问，请在隔离环境中运行

### 飞书自动发布
- `generate_daily.sh` 与 `cron_wrapper.sh` 只生成本地文本和 Markdown 文件
- 当前实现不调用飞书 API；发布需由外部工具或人工完成

### 运行要求与输出

- Python 3.11+ 和 `requests`。
- PubMed 脚本需要 `network` 与 `filesystem` 权限；日报默认写入 `./bioinfo-daily-output/<日期>-<随机后缀>/`，可用 `--output-dir` 指定根目录。
- `topic-search` 还会启动 `openclaw` 进程，需 `process` 权限。

### .env 文件
- 只放置 NCBI 相关凭证
- 不要在同一文件放其他不相关的 secrets
- 已加入 `.gitignore`，不会提交到 Git

## 致谢

- OpenClaw 团队提供的优秀 AI Agent 框架
- NCBI 提供的 PubMed API
- 生物信息学和肿瘤学研究社区
