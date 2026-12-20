#!/usr/bin/env python3
"""
Bioinfo Daily - PubMed 文献日报生成器
使用 PubMed E-utilities API 搜索前一天的生物信息学和肿瘤学文献
筛选 CNS 及 Nature Index 期刊，生成中文亮点介绍
"""

import requests
import json
import argparse
from pathlib import Path
import tempfile
from datetime import datetime, timedelta
from typing import List, Dict
import xml.etree.ElementTree as ET
import time

# PubMed API 配置（从环境变量或 .env 文件读取，避免硬编码）
import os

# 尝试加载 .env 文件（方式3）
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
SKILL_DIR = os.path.dirname(SCRIPT_DIR)
ENV_FILE = os.path.join(SKILL_DIR, '.env')

if os.path.exists(ENV_FILE):
    with open(ENV_FILE, 'r') as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith('#') and '=' in line:
                key, value = line.split('=', 1)
                if key not in os.environ:  # 环境变量优先
                    os.environ[key] = value

NCBI_EMAIL = os.environ.get("NCBI_EMAIL", "your@email.com")
NCBI_API_KEY = os.environ.get("NCBI_API_KEY", "")
BASE_URL = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"

# 选定期刊名单 (CNS + 子刊 + Nature Index)
HIGH_IMPACT_JOURNALS = {
    # CNS 主刊
    "Nature", "Science", "Cell",
    # Nature 子刊
    "Nature Medicine", "Nature Genetics", "Nature Biotechnology", "Nature Methods",
    "Nature Immunology", "Nature Cancer", "Nature Cell Biology", "Nature Reviews Cancer",
    "Nature Reviews Clinical Oncology", "Nature Reviews Drug Discovery", "Nature Biomedical Engineering",
    "Nature Computational Science", "Nature Machine Intelligence", "Nature Communications",
    "Nature Structural & Molecular Biology", "Nature Chemical Biology", "Nature Microbiology",
    # Science 子刊
    "Science Translational Medicine", "Science Immunology", "Science Signaling",
    "Science Advances", "Science Robotics",
    # Cell 子刊
    "Cell Research", "Cell Metabolism", "Cell Host & Microbe", "Cell Stem Cell",
    "Cell Systems", "Molecular Cell", "Cancer Cell", "Immunity", "Neuron",
    "Cell Genomics", "Cell Reports", "iScience", "Heliyon",
    # 其他选定期刊
    "The Lancet", "The Lancet Oncology", "The Lancet Digital Health",
    "JAMA", "JAMA Oncology", "PNAS", "Proceedings of the National Academy of Sciences",
    "Genome Research", "Genome Biology", "Nucleic Acids Research",
    "Bioinformatics", "Briefings in Bioinformatics",
    "Cancer Research", "Clinical Cancer Research", "Journal of Clinical Oncology",
    "Blood", "Leukemia", "Journal of Experimental Medicine",
    "Gut", "Hepatology", "Gastroenterology",
}

# 搜索主题配置（限定 cancer 相关）
SEARCH_TOPICS = [
    ("(bioinformatics[Title/Abstract] OR computational biology[Title/Abstract]) AND (cancer[Title/Abstract] OR tumor[Title/Abstract] OR neoplasm[Title/Abstract])", "🧬 生物信息学"),
    ("cancer immunotherapy[Title/Abstract] OR tumor immunity[Title/Abstract] OR immuno-oncology[Title/Abstract] OR checkpoint inhibitor[Title/Abstract]", "🦠 肿瘤免疫"),
    ("(single cell sequencing[Title/Abstract] OR single-cell RNA-seq[Title/Abstract] OR scRNA-seq[Title/Abstract]) AND (cancer[Title/Abstract] OR tumor[Title/Abstract])", "🔬 单细胞测序"),
    ("(spatial transcriptomics[Title/Abstract] OR spatial genomics[Title/Abstract]) AND (cancer[Title/Abstract] OR tumor[Title/Abstract])", "🧪 空间转录组"),
    ("(cancer[Title/Abstract] OR tumor[Title/Abstract]) AND (clinical trial[Publication Type] OR therapeutic[Title/Abstract] OR treatment[Title/Abstract])", "💊 临床进展"),
]

def get_yesterday_date() -> str:
    """获取昨天的日期 (YYYY/MM/DD)"""
    yesterday = datetime.now() - timedelta(days=1)
    return yesterday.strftime("%Y/%m/%d")

def search_pubmed(query: str, date: str, max_results: int = 100, *, raise_on_error: bool = False) -> List[str]:
    """按前一天出版日期检索 PubMed 文献，不代表 PubMed 当日新增录入。"""
    date_query = f"({query}) AND ({date}[PDAT])"

    # 第一步：搜索获取 PMIDs
    search_url = f"{BASE_URL}/esearch.fcgi"
    params = {
        "db": "pubmed",
        "term": date_query,
        "retmax": max_results,
        "retmode": "json",
        "sort": "date",
        "email": NCBI_EMAIL,
        **({"api_key": NCBI_API_KEY} if NCBI_API_KEY else {}),
    }

    try:
        response = requests.get(search_url, params=params, timeout=30)
        response.raise_for_status()
        data = response.json()

        pmids = data.get("esearchresult", {}).get("idlist", [])
        return pmids
    except Exception as e:
        print(f"搜索失败: {type(e).__name__}")
        if raise_on_error:
            raise RuntimeError(f"PubMed search failed: {type(e).__name__}") from None
        return []

def fetch_article_details(pmids: List[str], *, raise_on_error: bool = False) -> List[Dict]:
    """获取文献详细信息"""
    if not pmids:
        return []

    # 第二步：获取文献详情
    fetch_url = f"{BASE_URL}/efetch.fcgi"
    params = {
        "db": "pubmed",
        "id": ",".join(pmids),
        "retmode": "xml",
        "email": NCBI_EMAIL,
        **({"api_key": NCBI_API_KEY} if NCBI_API_KEY else {}),
    }

    try:
        response = requests.get(fetch_url, params=params, timeout=30)
        response.raise_for_status()

        # 解析 XML
        root = ET.fromstring(response.content)
        articles = []

        for article in root.findall(".//PubmedArticle"):
            try:
                # 提取标题
                title_elem = article.find(".//ArticleTitle")
                title = "".join(title_elem.itertext()) if title_elem is not None else "N/A"

                # 提取期刊名
                journal_elem = article.find(".//Journal/Title")
                journal = journal_elem.text if journal_elem is not None else "N/A"

                # 提取摘要
                abstract_elems = article.findall(".//Abstract/AbstractText")
                abstract = " ".join(["".join(elem.itertext()) for elem in abstract_elems]) or "N/A"

                # 提取作者
                author_elems = article.findall(".//Author/LastName")
                authors = [elem.text for elem in author_elems if elem.text]
                first_author = authors[0] if authors else "N/A"

                # 提取日期
                date_elem = article.find(".//PubDate/Year")
                year = date_elem.text if date_elem is not None else "N/A"

                # 提取 PMID
                pmid_elem = article.find(".//PMID")
                pmid = pmid_elem.text if pmid_elem is not None else "N/A"

                # 提取 DOI
                doi_elem = article.find(".//ArticleId[@IdType='doi']")
                doi = doi_elem.text if doi_elem is not None else "N/A"

                articles.append({
                    "pmid": pmid,
                    "title": title,
                    "journal": journal,
                    "abstract": abstract[:500] + "..." if len(abstract) > 500 else abstract,
                    "first_author": first_author,
                    "year": year,
                    "doi": doi,
                })
            except Exception:
                continue

        return articles
    except Exception as error:
        print(f"获取文献详情失败: {type(error).__name__}")
        if raise_on_error:
            raise RuntimeError(f"PubMed detail fetch failed: {type(error).__name__}") from None
        return []



# ============ 改进的分类和亮点生成 ============

# 分类关键词（标题+摘要）
CATEGORY_KEYWORDS = {
    "🧬 生物信息学": ["bioinformatics", "computational", "algorithm", "machine learning", "deep learning", "AI", "neural network", "prediction", "omics", "pipeline"],
    "🦠 肿瘤免疫": ["immunotherapy", "immune", "checkpoint", "PD-1", "PD-L1", "CTLA-4", "CAR-T", "t cell", "B cell", "macrophage", "tumor microenvironment", "immunosurveillance"],
    "🔬 单细胞测序": ["single-cell", "single cell", "scRNA", "scRNA-seq", "single nucleus", "cell atlas", "cell heterogeneity"],
    "🧪 空间转录组": ["spatial transcriptomics", "spatial genomics", "VISIUM", "CODEX", "MIBI", "spatial mapping", "tissue architecture"],
    "💊 临床进展": ["clinical trial", "phase I", "phase II", "phase III", "therapeutic", "treatment", "therapy", "response", "resistance", "survival"],
    "🔬 肿瘤生物学": ["tumor", "cancer", "carcinoma", "mutation", "genome", "apoptosis", "proliferation", "metastasis", "oncogene"]
}

# 癌种关键词
CANCER_TYPES = {
    "肺癌": ["lung cancer", "NSCLC", "SCLC", "non-small cell lung"],
    "乳腺癌": ["breast cancer", "BRCA", "HER2"],
    "结直肠癌": ["colorectal cancer", "colon cancer", "CRC"],
    "肝癌": ["hepatocellular carcinoma", "HCC", "liver cancer"],
    "胃癌": ["gastric cancer", "stomach cancer"],
    "胰腺癌": ["pancreatic cancer", "PDAC"],
    "前列腺癌": ["prostate cancer"],
    "黑色素瘤": ["melanoma"],
    "食管癌": ["esophageal cancer"],
    "鼻咽癌": ["nasopharyngeal carcinoma", "NPC"],
    "淋巴瘤": ["lymphoma"],
    "白血病": ["leukemia", "AML", "CML"]
}

# 研究方法
METHOD_KEYWORDS = {
    "单细胞": ["single-cell", "single cell", "scRNA"],
    "空间组学": ["spatial transcriptomics", "VISIUM", "CODEX"],
    "多组学": ["multi-omics", "integrative", "proteogenomics"],
    "CRISPR": ["CRISPR", "Cas9", "gene editing"],
    "类器官": ["organoid", "patient-derived"],
    "AI模型": ["deep learning", "neural network", "AI"]
}

def classify_article(title: str, abstract: str) -> set:
    """基于标题+摘要重新分类"""
    text = (title + " " + abstract).lower()
    categories = set()

    for cat, keywords in CATEGORY_KEYWORDS.items():
        for kw in keywords:
            if kw in text:
                categories.add(cat)
                break

    if not categories:
        categories.add("🔬 肿瘤生物学")

    return categories

def extract_cancer_type(title: str, abstract: str) -> str:
    """提取癌症类型"""
    text = (title + " " + abstract).lower()
    for cancer, keywords in CANCER_TYPES.items():
        for kw in keywords:
            if kw in text:
                return cancer
    return None

def extract_methods(title: str, abstract: str) -> list:
    """提取研究方法"""
    text = (title + " " + abstract).lower()
    methods = []
    for method, keywords in METHOD_KEYWORDS.items():
        for kw in keywords:
            if kw in text:
                methods.append(method)
                break
    return methods[:2]

def generate_highlight_v2(article: dict) -> str:
    """生成专业亮点解读"""
    title = article.get("title", "")
    abstract = article.get("abstract", "")
    journal = article.get("journal", "")
    categories = article.get("categories", set())

    cancer = extract_cancer_type(title, abstract)
    methods = extract_methods(title, abstract)

    parts = []
    if cancer:
        parts.append(f"针对{cancer}")
    if methods:
        parts.append(f"使用{'/'.join(methods)}")

    # 研究内容
    if "🦠 肿瘤免疫" in categories:
        if any(k in abstract.lower() for k in ["checkpoint", "PD-1", "PD-L1"]):
            parts.append("关键词提示：可能涉及免疫检查点")
        elif "CAR-T" in abstract:
            parts.append("关键词提示：可能涉及 CAR-T 治疗")
        else:
            parts.append("关键词提示：可能涉及免疫调控")
    elif "🔬 单细胞测序" in categories:
        parts.append("关键词提示：可能涉及单细胞分析")
    elif "🧪 空间转录组" in categories:
        parts.append("关键词提示：可能涉及空间组学")
    elif "🧬 生物信息学" in categories:
        if "AI" in abstract or "deep learning" in abstract:
            parts.append("关键词提示：可能涉及 AI 模型")
        else:
            parts.append("关键词提示：可能涉及计算分析流程")
    elif "💊 临床进展" in categories:
        parts.append("关键词提示：可能涉及临床治疗")
    else:
        if "mutation" in abstract.lower():
            parts.append("关键词提示：可能涉及基因突变")
        elif "apoptosis" in abstract.lower():
            parts.append("关键词提示：可能涉及细胞凋亡")
        else:
            parts.append("关键词提示：可能涉及肿瘤生物学")

    result = "关键词匹配，需阅读摘要核对：" + "，".join(parts) if parts else "主题关键词匹配，需阅读摘要核对"
    return result[:45]


def filter_high_impact(articles: List[Dict]) -> List[Dict]:
    """按选定期刊名单精确筛选"""
    filtered = []
    aliases = {
        "proc natl acad sci u s a": "pnas",
        "proceedings of the national academy of sciences": "pnas",
    }
    allowed = {journal.casefold() for journal in HIGH_IMPACT_JOURNALS}

    def normalized_journal(journal: str) -> str:
        normalized = " ".join(journal.casefold().replace(":", " ").split())
        return aliases.get(normalized, normalized)

    for article in articles:
        journal = article.get("journal", "")
        if normalized_journal(journal) in allowed:
            article["categories"] = classify_article(article.get("title", ""), article.get("abstract", ""))
            article["journal_tier"] = "Selected Journal"
            filtered.append(article)
    return filtered


def calculate_innovation_score(article: Dict) -> int:
    """Calculate an unvalidated keyword/journal reading hint, not study quality."""
    score = 0
    title = article.get("title", "").lower()
    abstract = article.get("abstract", "").lower()
    journal = article.get("journal", "").lower()

    # 期刊级别得分
    if any(tier in journal for tier in ["nature", "science", "cell"]):
        score += 30
    elif "pnas" in journal or "proceedings of the national academy" in journal:
        score += 25
    elif any(j in journal for j in ["lancet", "jama", "bmj"]):
        score += 25

    # Reading-hint keywords only; these do not establish novelty or quality.
    innovation_keywords = [
        ("novel", 5), ("new", 3), ("first", 5), ("breakthrough", 8),
        ("innovative", 5), ("pioneering", 6), ("landmark", 7),
        ("single-cell", 4), ("spatial", 4), ("multi-omics", 5),
        ("artificial intelligence", 5), ("machine learning", 4), ("deep learning", 4),
        ("crispr", 5), ("car-t", 5), ("checkpoint inhibitor", 4),
        ("biomarker", 3), ("therapeutic target", 4), ("drug resistance", 3),
    ]

    for keyword, points in innovation_keywords:
        if keyword in title or keyword in abstract:
            score += points

    return score

def select_diverse_articles(articles: List[Dict], max_count: int = 100) -> List[Dict]:
    """不优选，返回所有筛选出的文献"""
    # 不做任何筛选，返回全部文献
    return articles

def generate_summary(articles: List[Dict]) -> str:
    """生成精选文章 summary"""
    if not articles:
        return "昨日出版日期条件下暂无符合选定期刊名单的文献。"

    # 统计各方向
    categories = {}
    top_journals = []

    for article in articles:
        cat = article.get("category", "其他")
        categories[cat] = categories.get(cat, 0) + 1
        journal = article.get("journal", "")
        if any(tier in journal for tier in ["Nature", "Science", "Cell", "Lancet", "JAMA"]):
            top_journals.append(journal.split(":")[0])

    summary_parts = []
    summary_parts.append(f"本日共筛选出 {len(articles)} 篇选定期刊文献")

    if top_journals:
        unique_journals = list(set(top_journals))[:3]
        summary_parts.append(f"，涵盖 {', '.join(unique_journals)} 等期刊")

    if categories:
        cat_str = ", ".join([f"{cat.split()[1] if ' ' in cat else cat}({count}篇)" for cat, count in sorted(categories.items(), key=lambda x: -x[1])[:3]])
        summary_parts.append(f"；主要涉及 {cat_str}")

    # Surface a keyword-based reading hint, never a scientific-quality claim.
    if articles:
        most_innovative = max(articles, key=lambda x: x.get("innovation_score", 0))
        if most_innovative.get("innovation_score", 0) > 20:
            title = most_innovative.get("title", "")[:50] + "..." if len(most_innovative.get("title", "")) > 50 else most_innovative.get("title", "")
            summary_parts.append(f"。关键词阅读线索（非质量或创新性评价）：{title}")

    return "".join(summary_parts)

def generate_daily_report(articles: List[Dict], date: str) -> str:
    """生成日报 - 按分类展示所有文献"""
    if not articles:
        return f"📰 生物信息学日报 ({date})\n\n昨日出版日期条件下暂无新文献。"

    # 使用全部文献，不做优选
    all_articles = select_diverse_articles(articles, max_count=100)

    # 按类别分组
    categories = {}
    for article in all_articles:
        cat = article.get("category", "其他")
        if cat not in categories:
            categories[cat] = []
        categories[cat].append(article)

    report = []
    report.append("=" * 60)
    report.append("📰 生物信息学日报")
    report.append(f"📅 {date}")
    report.append("=" * 60)
    report.append("")

    # 添加 summary
    summary = generate_summary(all_articles)
    report.append(f"📝 {summary}")
    report.append("")

    report.append(f"🔍 共 {len(all_articles)} 篇选定期刊文献（全部展示）")
    report.append("")

    # 按分类展示
    category_order = ["🧬 生物信息学", "🦠 肿瘤免疫", "🔬 单细胞测序", "🧪 空间转录组", "💊 临床进展"]

    for cat in category_order:
        if cat not in categories:
            continue
        cat_articles = categories[cat]
        report.append(f"## {cat} ({len(cat_articles)} 篇)")
        report.append("")
        for i, article in enumerate(cat_articles, 1):
            highlight = generate_highlight_v2(article)
            journal = article.get("journal", "")
            journal_short = journal.split(":")[0] if ":" in journal else journal
            report.append(f"### {i}. {article.get('title', 'N/A')}")
            report.append(f"- 📚 {journal_short}")
            report.append(f"- 👤 {article.get('first_author', 'N/A')} et al. | {article.get('year', 'N/A')}")
            report.append(f"- 💡 {highlight}")
            report.append(f"- 🔗 https://pubmed.ncbi.nlm.nih.gov/{article.get('pmid', '')}/")
            report.append("")

    report.append("=" * 60)
    report.append("📊 数据来源: PubMed | 筛选标准: CNS及Nature Index期刊")
    report.append("=" * 60)

    return "\n".join(report)

def save_markdown_report(report_text: str, date: str, output_dir: Path) -> str:
    """保存为 Markdown 格式，便于分享"""
    # 转换为 Markdown 格式
    md_content = report_text

    # 添加 Markdown 标题格式
    md_content = md_content.replace("📰 生物信息学日报", "# 📰 生物信息学日报")
    md_content = md_content.replace("📝 ", "## 📝 ")
    md_content = md_content.replace("🔍 精选", "## 🔍 精选")

    # 保存文件
    md_file = output_dir / f"bioinfo_daily_{date.replace('/', '')}.md"
    with open(md_file, 'x', encoding='utf-8') as f:
        f.write(md_content)

    return md_file

def main(output_dir: Path | None = None):
    """主函数"""
    print("🔬 正在生成生物信息学日报...\n")

    yesterday = get_yesterday_date()
    print(f"📅 搜索日期: {yesterday}")
    print("🔍 正在按选定期刊名单检索文献...\n")

    all_articles = []

    for query, category in SEARCH_TOPICS:
        print(f"搜索: {category}...")
        try:
            pmids = search_pubmed(query, yesterday, max_results=50, raise_on_error=True)
            articles = fetch_article_details(pmids, raise_on_error=True) if pmids else []
        except RuntimeError as error:
            print(f"  ✗ {error}")
            return 1
        high_impact_articles = filter_high_impact(articles)
        for article in high_impact_articles:
            article["category"] = category
        all_articles.extend(high_impact_articles)
        print(f"  ✓ 找到 {len(high_impact_articles)} 篇选定期刊文献")
        time.sleep(0.5)  # 避免请求过快

    # 去重
    unique_articles = {article["pmid"]: article for article in all_articles}
    all_articles = list(unique_articles.values())

    print(f"\n📊 总计: {len(all_articles)} 篇选定期刊文献")

    # 生成日报
    report = generate_daily_report(all_articles, yesterday)
    print("\n" + report)

    # 保存到文本文件
    output_root = output_dir or Path.cwd() / "bioinfo-daily-output"
    output_root.mkdir(parents=True, exist_ok=True)
    output_dir = Path(tempfile.mkdtemp(prefix=f"{yesterday.replace('/', '')}-", dir=output_root))
    output_file = output_dir / f"bioinfo_daily_{yesterday.replace('/', '')}.txt"
    with open(output_file, 'x', encoding='utf-8') as f:
        f.write(report)
    print(f"\n📄 日报已保存: {output_file}")

    # 保存为 Markdown 格式，便于分享
    md_file = save_markdown_report(report, yesterday, output_dir)
    print(f"📥 Markdown 格式: {md_file}")
    print("\n💡 提示: 本地输出目录已创建；不会自动发送到飞书。")

    # 在报告末尾添加下载链接信息
    report += f"\n\n{'=' * 60}\n"
    report += f"📥 文件下载:\n"
    report += f"   文本格式: {output_file}\n"
    report += f"   Markdown: {md_file}\n"
    report += f"{'=' * 60}\n"

    return 0

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="生成 PubMed 生物信息学日报")
    parser.add_argument("--output-dir", type=Path, default=Path.cwd() / "bioinfo-daily-output",
                        help="本地输出根目录；每次运行创建独立子目录，默认 ./bioinfo-daily-output")
    args = parser.parse_args()
    try:
        raise SystemExit(main(args.output_dir))
    except OSError as error:
        print(f"输出失败: {type(error).__name__}")
        raise SystemExit(1)
