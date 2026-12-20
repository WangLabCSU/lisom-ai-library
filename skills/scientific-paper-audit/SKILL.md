---
name: scientific-paper-audit
description: Generate a formal Chinese research-integrity and data-authenticity self-audit PDF report for published papers, including PDF evidence, a non-scoring checklist, a data/resource inventory table, an explicit conclusion, and an evidence appendix. Use when a researcher or institution needs an integrity self-check for promotion, degree, grant, or college review. Do not use it as journal peer review or as an adjudication of misconduct.
metadata:
  short-description: Formal Chinese research-integrity self-audit PDF
---

# Scientific Paper Integrity Self-Audit

Produce a formal, printable Chinese report that documents how a paper's data,
figures, statistics, and public resources were checked. The report supports an
integrity self-audit; it does not grade the paper and does not recommend changes
to an already published article.

## Output Mode

Use the integrity self-audit format by default:

- no A/B/C/D grades, weighted scores, rankings, or "reviewability scores";
- no author commitment page, signature block, or college approval box;
- no "建议补充" or "需补充材料" wording for published papers;
- no inference of fabrication from missing text, reporting choices, or
  unavailable raw data;
- a checklist of what was checked, a data/resource table, and a bounded
  conclusion.

Use this bounded conclusion when supported by the reviewed materials:

> 在本次已核对的公开材料范围内，所列数据来源、样本计数、统计结果和公开资源入口可相互对应，未发现可定位的矛盾。本结论不涵盖未获取的原始数据、实验记录或原始图像，不构成数据真实性证明或学术不端认定。

Do not write stronger claims such as "数据绝对真实" or "不存在任何问题".
When inconsistencies are found, report their exact locations and uncertainty
instead of using the no-contradiction conclusion above. Any conclusion entering
a paper, degree material, institutional report, or research-integrity procedure
requires independent human review. Patient or participant data must not be sent
to an unapproved model service.

## Operating Principles

1. **Audit the public evidence.** Base every statement on the PDF, visible
   supplement, data/code statement, repository, accession, or DOI.
2. **Separate scope from misconduct.** A controlled-access dataset or a
   reasonable-request statement is a legitimate access route. It is not evidence
   of fabrication.
3. **Keep exact identifiers.** Never invent a DOI, URL, accession, repository,
   sample count, or page number.
4. **Use neutral, affirmative language.** Describe what is locatable and
   consistent. Reserve limitations for the scope section.
5. **Respect publication status.** Do not ask the author to add analyses,
   experiments, or reporting items to a paper that has already been published.
6. **State the boundary once.** The report covers public materials; it does not
   replace an institutional investigation or a forensic image examination.

## Workflow

### 1. Establish the review boundary

Record the Chinese and English title, journal, year, DOI, article type, author
role, PDF page count, and review date. State that the review covers the PDF and
public resources, not participant-level raw data or laboratory notebooks.
Do not assume a university, department, author role, or institutional purpose.
The template defaults to neutral wording. Set `organization`, `department`,
and `report_context` only when the user supplies them.

### 2. Extract the paper

```bash
python3 scripts/extract_paper.py PAPER.pdf --out work/paper_extract
```

The output directory must not already contain `full_text.txt` or `extract.json`;
the extractor never overwrites them. DOI and accession fields are regex
candidates and require authoritative lookup. A PDF without selectable text
on any page produces diagnostics and exit status 2; check `pages_without_text`,
use OCR for those pages, and inspect the original pages before drawing any
conclusion.

Read the complete methods, results, figure legends, data/code availability,
ethics, funding, and conflicts. Record PDF page numbers for the evidence table.

### 3. Cross-check data and reporting

Check at least:

- data source, unit of analysis, sample size, and counting rules;
- inclusion/exclusion, group totals, missingness, and follow-up;
- statistical test/model, effect size, confidence interval, P value, and
  multiplicity statement;
- figure legends, n, error bars, test annotations, and text numbers;
- ethics, consent, authorship, funding, conflicts, and AI-use disclosure;
- data/code availability, repository, accession, version, and access conditions.

### 4. Build the data/resource inventory

Extract URLs, DOIs, accessions, repository names, and platform addresses from
the paper and its data availability statement. Put them in a table with:

| Field | Meaning |
|---|---|
| `name` | dataset, code repository, platform, or supplement |
| `label` | accession, DOI, repository path, or short URL |
| `url` | exact public URL, if one is stated |
| `access` | 公开 / 受控访问 / 合理请求 / 论文内 / 不适用 |
| `status` | 已定位 / 受控访问（论文声明） / 合理请求 / 不适用 |

Use `已定位` when the paper or repository record provides an unambiguous source.
Use `受控访问（论文声明）` when UK Biobank, dbGaP, EGA, or an equivalent
controlled route is stated; this is not a compliance finding. Use
`合理请求` only when the paper explicitly says data are available on reasonable
request. Use `不适用` for reviews, perspectives, and other articles without
original data.

Do not list a broken or unverified URL as an active resource. If a repository
name is stated without a working public URL, show the stated name and mark it
`论文列明`.

### 5. Complete the checklist

Use these statuses only:

- `符合`: the public material contains the relevant statement and no
  contradiction was found;
- `已核对`: the paper states the source, access route, or design and the record
  is internally consistent;
- `目视未见异常`: PDF-visible figures show no obvious duplication, splicing, or
  annotation problem; no pixel-level forensic claim;
- `不适用`: the item does not apply to a review, perspective, or software paper.

Do not use `建议补充`, `需补充材料`, `待补强`, numeric scores, or letter grades.

### 6. Write the conclusion

Use a short, paper-specific headline and one paragraph summarizing the data
chain. End with the bounded conclusion above. Mention the resource inventory and
the fact that controlled or reasonable-request data follow the stated access
route.

### 7. Render and verify

```bash
python3 scripts/render_integrity_report.py report.json \
  --out output/ --name "01_论文简称_科研诚信自查报告"
```

The renderer uses HTML/CSS and local Google Chrome to produce selectable Chinese
text. It refuses to overwrite an existing HTML/PDF unless `--force` is supplied.
Chrome runs with `--no-sandbox`; use only trusted local report JSON in an
isolated environment, never on untrusted or shared production hosts. After rendering:

1. confirm every page has selectable text and no blank/orphan page;
2. inspect the cover, checklist table, resource table, conclusion, and evidence
   appendix;
3. search the final PDF for `建议补充`, `需补充`, `评分`, `等级`, `签名`, and
   `审稿人`;
4. ensure no table extends beyond the page boundary.

## Report Contract

The formal report contains:

1. cover and bibliographic metadata;
2. basic information and self-audit scope;
3. item-by-item checklist with evidence locations;
4. data/code/resource inventory table;
5. paper-specific conclusion;
6. scope and method limits;
7. evidence appendix with PDF page locators.

Do not include a signature page, author commitment page, or institutional
approval box.

## JSON Contract

Use [references/integrity-schema.md](references/integrity-schema.md). The report
JSON must contain an `integrity` object with `overall_label`, `headline`,
`summary`, `checks`, `resources`, and `unverifiable`. The evidence appendix uses
the top-level `evidence` array.

## Quality Gates

- no unsupported allegation of misconduct;
- no invented data, links, accessions, or page numbers;
- no letter grades or numeric scores;
- no recommendation language for published papers;
- no signature or commitment page;
- controlled access and reasonable-request data are described as legitimate
  routes, not as missing data;
- multi-paper portfolios have a summary index with the same conclusion counts;
- the PDF has selectable Chinese text and no clipped tables.

## Resources

- `scripts/extract_paper.py`: PDF text, metadata, section, and evidence extraction.
- `scripts/render_integrity_report.py`: integrity-report JSON to styled PDF.
- `assets/integrity_report.html`: formal report template.
- `assets/integrity_report.css`: compact A4 print stylesheet.
- `references/integrity-schema.md`: integrity report JSON contract.
- `scripts/render_report.py` and `assets/report.html`: unregistered legacy journal-review
  renderer, not used for the formal integrity mode.
