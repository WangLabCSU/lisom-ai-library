# Pan-cancer CN-Signature Stage Gates

This document is the independently reusable S0–S7 contract extracted from the
`pancan-cnsig-team` skill. It compares ASCAT ascat2-NGS (A2), ascat3-NGS (A3),
and ascat3-SNP-array (AR) across allele-specific copy-number profiles, CNV48
features, copy-number signatures, prognosis, and the tumor microenvironment.

## Required project state

- Record the selected context(s), cohort definition, reference versions, and
  input manifest before running a stage.
- Keep raw inputs immutable and place every result-producing script under
  `analysis/` in version control.
- Record scientific decisions with a date and rationale in `docs/AUDIT_LOG.md`.
- Close a stage only after its gate passes, the PI accepts the evidence, and the
  decision is committed. A failed gate returns the stage to active work; it does
  not authorize silently advancing.

## Gates

- **S0 Audit** — Build a machine-readable manifest of every input: row/sample
  counts, formats, checksums, sample-type breakdown, and GDC provenance of NGS
  input. **Gate:** every downstream path exists and sample IDs parse to TCGA
  barcodes.
- **S1 Harmonize** — Convert all contexts to sigminer `CopyNumber` objects,
  define the patient-level intersection cohort, and perform per-sample QC
  (ploidy, aberrant-cell-fraction proxies, wGII). **Gate:** the intersection
  cohort table is written and no sample is dropped silently.
- **S2 Features** — Compute CNV48 and the full sigminer feature set per context,
  then compare L1/L2 differences. **Gate:** feature matrices have identical rows
  across contexts and spot checks reproduce a named reference matrix, with its
  source, version and numerical tolerance recorded in advance.
- **S3 Signatures** — Fit SPA COSMIC v3.4 for every context, extract de novo
  NMF signatures using the Steele-style method, and measure cross-version
  concordance. **Gate:** exposure matrices are non-negative with defined,
  justified sums, and any comparison with an A2/A3 reference run names the
  immutable reference inputs, tool versions, seeds and predeclared tolerances.
- **S4 Prognosis** — Build the survival table from GDC plus curated PFI, fit Cox
  and Kaplan–Meier models per context, and analyze hazard differences.
  Before fitting, record covariates, missing-data handling, minimum event counts
  per cancer type, the FDR family, and pan-cancer heterogeneity handling.
  **Gate:** report proportional-hazards diagnostics rather than requiring a
  non-significant violation test; for serious violations, run prespecified
  time-dependent coefficient, time-split, or alternative-model sensitivity
  analyses, and retain all results. No batch information may leak into predictors.
- **S5 Microenvironment** — Compare TIMER3 multi-method correlations and
  signature-versus-infiltration differences across contexts. **Gate:**
  multiple-testing control is applied. Directional hypotheses and analysis
  strata must be specified before inspecting outcomes; a discordant or null
  result is retained and investigated, not failed merely for contradicting
  prior expectations (for example, assumptions about CN2/HRD/BRCA or CN3).
- **S6 Integration and figures** — Produce reproducible multi-panel figures and
  source-data tables. **Gate:** every panel is scripted, traceable to a committed
  table, and visually reviewed by the independent senior expert. Journal
  suitability requires external review and is not guaranteed.
- **S7 Manuscript** — Draft the full manuscript, methods, and supplements.
  **Gate:** the senior expert completes an adversarial review, the PI performs a
  final read, and every number traces to a committed table in `results/`.

## Completion record

For each stage, append a short record containing the date, inputs and reference
versions used, gate checks and their evidence paths, reviewer, known limitations,
and the PI decision. Keep negative and inconclusive findings in the record.
