# Integrity Report JSON

The integrity renderer reads a report JSON with a top-level `integrity` object.
Bibliographic fields come from the paper or an authoritative publication record.
The renderer refuses existing HTML/PDF paths unless `--force` is explicitly used.
It invokes local Chrome with `--no-sandbox`; run it only in a trusted, isolated
environment. Passing `--force` permits replacement of the selected report files.

## Required Top-Level Fields

| Field | Type | Meaning |
|---|---|---|
| `report_id` | string | Stable report identifier |
| `review_date` | string | Review date |
| `title_cn` | string | Chinese title |
| `title_en` | string | English title |
| `journal` | string | Journal name |
| `year` | string or number | Publication year |
| `doi` | string | DOI |
| `article_type` | string | Article type |
| `author_role` | string | Author role declared by the user or publication |
| `role_basis` | string | Evidence for the role |
| `pages` | integer | PDF page count |
| `boundary` | string | One-sentence material boundary |
| `organization` | string | Optional report owner or neutral default; no institution is assumed |
| `department` | string | Optional department; empty by default |
| `report_context` | string | Optional purpose and audience; no author role or college requirement is assumed |
| `evidence` | array | Evidence appendix rows |
| `integrity` | object | Formal integrity content |

## Integrity Object

```json
{
  "integrity": {
    "overall_label": "已核对范围内未发现可定位矛盾",
    "headline": "数据与代码入口清楚；结论仅限已核对的公开材料。",
    "summary": "论文数据来源、样本计数、统计结果与公开资源入口可相互对应。",
    "checks": [
      {
        "item": "数据来源与样本量",
        "check": "来源、样本量与计数口径",
        "status": "符合",
        "status_class": "pass",
        "evidence": "PDF p.2–4",
        "note": "来源、样本量与计数口径可在原文定位，已核对范围内未见加总矛盾。"
      }
    ],
    "resources": [
      {
        "name": "源码仓库",
        "label": "github.com/example/project",
        "url": "https://github.com/example/project",
        "access": "公开",
        "status": "已定位",
        "status_class": "pass"
      }
    ],
    "unverifiable": [
      "原始图像"
    ]
  }
}
```

## Check Status Vocabulary

Labels describe only the supplied materials. They are not authenticity findings or misconduct determinations.

- `符合` / `pass`
- `已核对` / `pass`
- `目视未见异常` / `pass`
- `不适用` / `na`

Do not use `建议补充`, `需补充材料`, scores, or letter grades.

## Resource Status Vocabulary

- `已定位` / `pass`: DOI, accession, repository, platform, or supplement is
  explicitly identified.
- `受控访问（论文声明）` / `controlled`: the paper states an approved access
  route such as UK Biobank, dbGaP, or EGA; this is not a compliance finding.
- `合理请求` / `controlled`: the paper explicitly states reasonable-request
  access.
- `不适用` / `na`: review, perspective, or other article without original data.
- `论文列明` / `na`: repository name or identifier is stated without a working
  public URL.

## Evidence Row

```json
{
  "page": 4,
  "section": "Data availability",
  "quote": "Short verbatim excerpt or precise location note."
}
```

Pages are PDF file pages, not journal page numbers. Do not invent page locators.

## Recommended Checks

For original research and software papers:

1. 数据来源与样本量
2. 样本流、变量与缺失
3. 统计方法与结果一致性
4. 图表与正文一致性
5. 图像完整性（PDF 可见层面）
6. 数据与代码可用性
7. 伦理、署名、引用与 AI 使用

Adapt items 1–3 for reviews, meta-analyses, perspectives, and database papers.
