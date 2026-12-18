# Report JSON Schema (Legacy Journal-Review Renderer)

This document describes `scripts/render_report.py` and `assets/report.html` only.
It is not the formal research-integrity self-audit mode. Its scores and grades
are unvalidated editorial heuristics; do not use them as scientific-quality,
authenticity, or misconduct conclusions. Formal self-audit reports must use
`integrity-schema.md` and `scripts/render_integrity_report.py`.
This legacy renderer is not a registered component or a recommended entrypoint.
Use it only when maintaining an existing legacy report. It refuses to overwrite
existing output unless `--force` is supplied, and its Chrome invocation uses
`--no-sandbox`, so run only with trusted local files in an isolated environment.
`--keep-html` is retained for compatibility; HTML is always retained.

The renderer accepts a JSON object with the fields below. Unknown fields are
ignored; missing optional fields render as empty sections.

```json
{
  "report_id": "CSU-AUDIT-2026-001",
  "review_date": "2026-12-10",
  "title_cn": "中文标题或论文主题",
  "title_en": "English title",
  "journal": "Journal name",
  "year": "2025",
  "doi": "10.xxxx/xxxxx",
  "article_type": "原创研究 / 软件 / 综述 / 评论",
  "author_role": "共同第一作者 / 共同通讯作者 / 共同资深作者",
  "role_basis": "论文署名页；作者确认",
  "pages": 12,
  "boundary": "仅审查PDF正文与可见补充材料；未获取原始个体数据",
  "one_liner": "一句话结论",
  "overall_score": 78.5,
  "grade": "B",
  "verdict": "两段式总体判断",
  "scores": [
    {"name": "数据来源与完整性", "value": 82, "weight": 30, "note": "..."},
    {"name": "统计设计与推断", "value": 76, "weight": 25, "note": "..."},
    {"name": "可重复性与开放科学", "value": 74, "weight": 25, "note": "..."},
    {"name": "图表与结果一致性", "value": 80, "weight": 15, "note": "..."},
    {"name": "伦理与报告透明", "value": 85, "weight": 5, "note": "..."}
  ],
  "study": {
    "design": "...",
    "data_sources": ["..."],
    "sample": "...",
    "exposure": "...",
    "outcomes": "...",
    "key_findings": ["..."]
  },
  "data_inventory": [
    {"item": "发现队列", "detail": "...", "status": "已核验"}
  ],
  "data_audit": [
    {
      "dimension": "来源与授权",
      "status": "已核验",
      "evidence": "Data availability, PDF p.8",
      "assessment": "..."
    }
  ],
  "stats_audit": [
    {"item": "主要效应量", "status": "部分满足", "assessment": "..."}
  ],
  "repro_audit": [
    {"item": "代码仓库", "status": "已核验", "assessment": "..."}
  ],
  "figure_audit": {
    "count": 5,
    "table_count": 1,
    "summary": "...",
    "checks": [
      {"item": "样本量标注", "status": "部分满足", "assessment": "..."}
    ]
  },
  "findings": [
    {
      "priority": "P1",
      "category": "数据完整性",
      "title": "...",
      "evidence": "...",
      "impact": "...",
      "action": "...",
      "uncertainty": "..."
    }
  ],
  "strengths": ["..."],
  "limitations": ["..."],
  "action_plan": [
    {"timeline": "立即", "action": "...", "deliverable": "..."}
  ],
  "evidence": [
    {"page": 8, "section": "Data availability", "quote": "..."}
  ],
  "appendix_note": "..."
}
```

## Field Guidance

- `overall_score`: calculated from `scores` if omitted.
- `grade`: derived from the score if omitted.
- `scores[].weight`: use 30/25/25/15/5.
- `status`: use `已核验`, `部分满足`, `待补强`, `不适用`, or `需作者确认`.
- `priority`: `P0`, `P1`, or `P2`.
- `evidence`: include page or section locators; never cite a page not inspected.
- `quote`: keep under 260 characters and preserve technical meaning.

## Tone

Use "本报告" rather than "我认为". Use "当前 PDF 支持 / 不支持" rather than
"证明作者". Avoid legal conclusions. Prefer actionable requests:

- "请提供样本流图与排除原因"
- "请说明多重比较校正方法"
- "请给出代码运行环境与会话信息"
- "请补充该图的 n、误差定义和检验方法"
