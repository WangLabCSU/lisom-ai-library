---
name: bioinfo-daily
description: 每日生物信息学与肿瘤学研究进展日报生成器。使用 PubMed API 搜索前一天的选定期刊文献，按主题整理生物信息学、肿瘤免疫、单细胞测序、空间转录组等阅读清单。可手动运行，也可由外部调度器触发；脚本只生成本地文件，不自动发送到飞书。
---

# Bioinfo Daily - 生物信息学日报

## 概述

本技能使用 PubMed E-utilities API 搜索并汇总前一天的生物信息学和肿瘤学研究进展，聚焦 CNS（Cell/Nature/Science）及子刊、Nature Index 等选定期刊，生成按主题整理的文献阅读清单。期刊名单只用于缩小检索范围，不代表研究质量。

## 功能特点

- 🔍 **自动搜索**: 使用 PubMed API 检索前一天出版日期 `[PDAT]` 的记录（限定 cancer 相关），不代表 PubMed 当日新增录入
- 📊 **期刊筛选**: 按明确名单精确匹配，不代表研究质量
- 🎯 **主题分类**: 用关键词辅助归类生物信息学、肿瘤免疫、单细胞测序、空间转录组、临床进展，需人工核对
- 💡 **中文亮点**: 每篇文献 30 字左右中文亮点介绍
- 📝 **智能摘要**: 日报抬头自动生成精选文章 summary
- 🧭 **阅读线索**: 按标题/摘要关键词提示值得人工阅读的主题，不评价创新性或质量
- 📰 **日报格式**: 结构化日报，便于阅读和分享

## 使用方法

### 1. 手动生成日报

```bash
python3 scripts/pubmed_search.py
```

### 2. 查看定时任务

```bash
openclaw cron list
```

### 3. 测试搜索（特定主题）

```bash
# 编辑脚本中的 SEARCH_TOPICS 添加自定义主题
```

## 数据源

**PubMed API**: https://eutils.ncbi.nlm.nih.gov/entrez/eutils

**搜索范围**:
- 🧬 生物信息学算法与工具
- 🦠 肿瘤免疫学最新研究
- 🔬 单细胞测序技术
- 🧪 空间转录组技术
- 💊 癌症免疫治疗临床进展

**期刊筛选**:
- Nature, Science, Cell 主刊及子刊
- Nature Index 期刊
- 其他明确列出的期刊（Lancet、JAMA、PNAS 等）；名单不代表研究质量

## 输出格式

日报包含：
1. 📅 日期和文献总数
2. 📚 每篇文献：标题、期刊、作者、亮点、链接
3. 📊 数据来源说明

## 配置

**API 配置**（使用环境变量）:
- `NCBI_EMAIL`: 推荐提供真实邮箱；脚本默认值为占位地址。
- `NCBI_API_KEY`: 可选。NCBI E-utilities 允许不带 key 的请求，但配额较低；生产使用建议申请正式 key。

**获取 API Key**: https://ncbiinsights.ncbi.nlm.nih.gov/2017/11/02/new-api-keys-for-the-e-utilities/

**配置方式**（任选其一）:

方式 1 - OpenClaw 配置文件 `~/.openclaw/openclaw.json`:
```json
{
  "env": {
    "NCBI_EMAIL": "your@email.com",
    "NCBI_API_KEY": "your_api_key"
  }
}
```

方式 2 - 环境变量:
```bash
export NCBI_EMAIL="your@email.com"
export NCBI_API_KEY="your_api_key"
```

**定时任务**:
- 执行时间：每天早上 8:00（北京时间）
- 检索范围：前一天出版日期 `[PDAT]`；PubMed 出版日期与新增录入日期不同，详见 <https://pubmed.ncbi.nlm.nih.gov/help/>

## 脚本

- `scripts/pubmed_search.py` - PubMed API 搜索和日报生成
- `cron_wrapper.sh` / `scripts/generate_daily.sh` - 便携包装器，仅调用主脚本，不执行 `.env` 或发布消息
- `scripts/generate_daily.sh` - 兼容性别名，与 `cron_wrapper.sh` 行为一致

## ⚠️ 安全注意事项

### 1. API Key 配置
- NCBI API 本身不强制要求 key；提供 key 可提高配额
- 未设置 key 时脚本仍可运行，但不发送 `api_key` 参数
- 获取 API Key: https://ncbiinsights.ncbi.nlm.nih.gov/2017/11/02/new-api-keys-for-the-e-utilities/

### 2. .env 文件安全
- 如果使用 `.env` 文件，只放置 NCBI 相关凭证
- 不要在同一文件放其他不相关的 secrets
- `.env` 文件已加入 `.gitignore`，不会提交到 Git

### 3. 网络活动说明
- `pubmed_search.py`: 直接调用 PubMed API（ncbi.nlm.nih.gov）
- `search_bioinfo.py`: 调用 OpenClaw 的 `web_search` 工具（会发送到配置的搜索提供商）
- 如需限制网络访问，可在隔离环境中运行

### 4. 飞书上传（如需自动发布）
- `generate_daily.sh` 只生成本地文本和 Markdown 文件
- 当前实现不调用飞书 API；发布需由外部工具或人工完成

## 依赖

- Python 3.11+
- requests 库

## 使用示例

```bash
# 生成前一天的日报
cd /path/to/bioinfo-daily
python3 scripts/pubmed_search.py
# 可用 --output-dir ./reports 指定输出根目录

# 输出保存至 ./bioinfo-daily-output/<日期>-<随机后缀>/
```
