# Scientific Paper Data-Audit Framework (Legacy)

## Purpose

This legacy rubric evaluates whether a paper's data claims can be understood,
traced, and reconstructed. It is retained only for the legacy journal-review
renderer. Do not use its weighted scores for research-integrity conclusions,
funding, promotion, degree review, misconduct allegations, or journal decisions.
It does not replace raw-data forensics, image-forensics specialists,
institutional review, or statistical consultancy. For the formal non-scoring
mode, use `SKILL.md` and `integrity-schema.md` instead.

## Legacy Scoring Model (Not Scientifically Validated)

The weights and thresholds below are editorial heuristics, not a validated
scientific instrument. They must not be interpreted as probabilities,
authenticity scores, or evidence of misconduct.

| Dimension | Weight | Core question |
|---|---:|---|
| Data provenance and completeness | 30 | Can a reader identify, access, and reconstruct the analysed data? |
| Statistical design and inference | 25 | Do the design, tests, models, and uncertainty support the claims? |
| Reproducibility and open science | 25 | Are code, environment, parameters, and materials sufficient to rerun? |
| Figure/table and result consistency | 15 | Are displays traceable to numbers, groups, and sample sizes? |
| Ethics and reporting transparency | 5 | Are approval, consent, conflicts, funding, and AI use disclosed? |

Total = sum of dimension score x weight / 100.

## Anchors

### Data provenance and completeness (30)

**90-100**
- Every cohort/dataset has a named source, accession or access route, version or
  retrieval date, sample size, and inclusion/exclusion logic.
- The analysis unit, missing-data handling, exclusions, and derived variables are
  explicit.
- Participant-level or summary data are available at the level needed to verify the
  main claims, or controlled access is clearly described.

**70-89**
- Main sources and sample sizes are clear.
- One of versioning, missingness, exclusions, derived variables, or access detail
  remains incomplete.
- Main claims are broadly reconstructable with modest author clarification.

**50-69**
- Sources are listed but several cohorts lack accession/version/sample-flow detail.
- Multiple transformations or overlaps are opaque.
- Reproduction would require substantial author input.

**Below 50**
- The data chain cannot be reconstructed.
- Sample sizes or cohort membership are inconsistent or unspecified.
- Access statements are absent or too generic for the claims.

**Review prompts**
- What is the unit of analysis: patient, sample, cell, spot, event, or study?
- Are discovery, validation, and replication cohorts distinct?
- Are sample overlaps explicitly excluded?
- Are missing values, censoring, batch, and confounding addressed?
- Do accession numbers resolve to the described assay and sample count?

### Statistical design and inference (25)

**90-100**
- Design and estimand match the question.
- Effect sizes and 95% CIs accompany tests.
- Assumptions, model diagnostics, multiplicity, and sensitivity analyses are
  reported.
- Prediction models have independent validation and calibration.

**70-89**
- Main tests are appropriate and sample sizes are visible.
- Some uncertainty, assumption, multiplicity, or validation detail is missing.
- No obvious inference reversal.

**50-69**
- P-value-centric reporting, unclear multiplicity, or untested model assumptions.
- Small subgroups or high-dimensional selection without adequate correction.
- Conclusions may exceed the validated evidence.

**Below 50**
- Design cannot support the causal or predictive claim.
- No uncertainty estimate or validation for a central claim.
- Multiple testing or selective reporting materially threatens interpretation.

**Review prompts**
- Is the primary outcome prespecified or clearly distinguished from exploratory
  analyses?
- Are tests paired where appropriate; are repeated measures modelled?
- Are proportional hazards, normality, linearity, independence, and calibration
  checked where relevant?
- Is there a sample-size or power justification?
- Are subgroups preplanned and multiplicity-controlled?
- Are machine-learning results Cross-validated, externally validated, and calibrated?

### Reproducibility and open science (25)

**90-100**
- Code, versioned environment, parameters, seeds, and data access instructions are
  sufficient for an independent rerun.
- A licence and persistent repository/DOI are present.
- Figure-generating code or source data are available.

**70-89**
- Public repository and main dependencies are provided.
- Some parameters, seeds, preprocessing, or figure-generation code are missing.
- A skilled analyst could reconstruct most results with author clarification.

**50-69**
- "Available on request" or a generic repository link without runnable detail.
- Key software versions or preprocessing steps are missing.
- The workflow cannot be rerun end-to-end.

**Below 50**
- No usable code or environment.
- Data access statement does not match the analysed data.
- Core results depend on undisclosed manual steps.

**Review prompts**
- Is the repository public, versioned, licensed, and populated?
- Are package versions captured by lockfile/container/session info?
- Are random seeds and cross-validation folds fixed?
- Does the README reproduce the exact figures?
- Are controlled-access data handled lawfully and transparently?

### Figure/table and result consistency (15)

**90-100**
- Each display states n, summary statistic, error definition, test, and significance
  threshold.
- Numbers reconcile across abstract, text, tables, and figures.
- Panel labels and legends are unambiguous.

**70-89**
- Most displays are interpretable.
- A few error bars, n values, statistical labels, or panel mappings need
  clarification.

**50-69**
- Recurrent missing n/error/test definitions.
- Apparent inconsistencies require author explanation.
- Figures carry claims not supported by reported statistics.

**Below 50**
- Central figures cannot be mapped to reported data.
- Contradictory sample sizes or effect directions.
- Visible splicing/duplication concerns that require original-image review.

**Review prompts**
- Is n biological or technical?
- Are error bars SD, SEM, or CI?
- Are significance brackets defined and multiplicity-adjusted?
- Do axis scales, denominators, and group labels match the methods?
- Are representative images quantified and replicated?

### Ethics and reporting transparency (5)

**90-100**
- Approval number, consent, animal welfare, conflicts, funding, and AI use are
  explicit and consistent.

**70-89**
- Core approvals and disclosures are present; minor identifiers or role details
  are missing.

**50-69**
- Generic ethics statement or unclear consent/animal oversight.
- Some disclosures missing.

**Below 50**
- Required approval/consent is absent for human or animal work.
- Undisclosed competing interest materially affects interpretation.

## Evidence Labels

Use these labels consistently:

- `已核验`: directly supported by the supplied PDF or source file.
- `部分满足`: present but incomplete or ambiguous.
- `待补强`: not reported or not reconstructable from supplied materials.
- `不适用`: legitimately not required for the article type.
- `需作者确认`: requires information outside the supplied files.

## Risk Language

Allowed:
- "该处存在需核对的不一致"
- "当前材料不足以复核"
- "可能影响结论的稳健性"
- "建议提供原始数据/代码后确认"

Not allowed without forensic evidence:
- "数据造假"
- "图片伪造"
- "抄袭"
- "统计学作弊"

## Portfolio-Level Consistency

When reviewing multiple papers:

- use the same rubric and grade boundaries;
- distinguish original research, software, review, commentary, and protocol;
- do not penalize narrative reviews for lacking primary data;
- compare each paper only with the rubric, not against another paper's score;
- include a portfolio table with article type, score, main gap, and data/code status.
