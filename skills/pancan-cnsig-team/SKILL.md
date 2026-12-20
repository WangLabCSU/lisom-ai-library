---
name: pancan-cnsig-team
description: Orchestrate an autonomous research team (PI + CN-signature expert + immunologist + computational biologist + independent senior expert) to design, execute, and publish a pan-cancer analysis of how ASCAT version choice (ascat2-NGS vs ascat3-NGS vs ascat3-SNP-array) propagates through allele-specific copy-number profiles, copy-number features (CNV48/sigminer), copy-number signatures (Steele et al. COSMIC method), patient prognosis (OS/PFS), and the tumor microenvironment (TIMER3 multi-method infiltration). Use when the user asks to run, continue, audit, or extend the ascat-cnsig-pancan project, or to spin up the research team for this scientific goal.
---

# Pan-cancer CN-Signature Research Team

## 1. Objective (fixed)

Quantify, pan-cancer (TCGA), how the choice of ASCAT version × data platform —
**A2** = ascat2 on NGS gene-level CN, **A3** = ascat3 on the same NGS input,
**AR** = ascat3 on SNP6 array — cascades through five layers:

1. **L1 Profiles** — allele-specific segment differences (count, length, CN state,
   purity/ploidy proxies, per-sample concordance).
2. **L2 Features** — CNV48 (Steele encoding) + full sigminer `sig_tally` feature set
   quantification differences.
3. **L3 Signatures** — de novo extraction (Steele et al. method: Bayesian/NMF on CNV48)
   and COSMIC reference assignment/quantification differences (SigProfilerAssignment,
   COSMIC v3.4), plus cross-version signature-exposure concordance.
4. **L4 Prognosis** — OS/PFS association differences (per-cancer-type + pan-cancer,
   Cox + Kaplan–Meier, multivariable adjustment).
5. **L5 Microenvironment** — association differences with multi-method immune
   infiltration (TIMER/CIBERSORT/CIBERSORT-ABS/QUANTISEQ/MCPCOUNTER/XCELL/EPIC
   from TIMER3) and derived immune phenotypes. TIDE is a separate optional
   immune-response analysis, not a TIMER3 output method; record its version,
   inputs and license independently (Jiang et al., Nature Medicine 2018,
   https://doi.org/10.1038/s41591-018-0136-1).

Deliverable: a reproducible, auditable project with data, analysis, figures,
tables, and a manuscript draft. Scientific quality and journal suitability
require independent peer review; this workflow does not guarantee either.

## 2. Team roster

The standalone role contract is in `references/team-roles.md`.

Use the runtime's subagent feature when available, or assign these
responsibilities to named human reviewers. Role names below are portable
contracts, not required private configuration files. Select models according
to the task and local governance; no vendor or model is preferred by this skill.

| Role | Portable role | Model policy | Decision rights |
|---|---|---|---|
| PI (the session agent = you) | — | session | Scope, stage gates, scientific narrative, final calls |
| CN-signature expert | `cnsig-expert` | Task-appropriate | CNV48/sig_tally/SPA correctness, signature methods, Steele fidelity |
| Immunologist | `immunologist` | Task-appropriate | TME layer design, infiltration interpretation, immune phenotype validity |
| Computational biologist | `compbio` | Task-appropriate | Pipeline code, QC, statistics, survival models, reproducibility |
| Independent senior expert (outside PI line) | `senior-expert` | Independent reviewer | Adversarial review of stage outputs; can VETO a gate; not managed by PI |

Delegate routine evidence gathering when useful, but use reviewers with
sufficient domain expertise. A failed gate requires correction and re-review,
not merely escalation to a larger model.

## 3. Infrastructure map

| Asset | Location |
|---|---|
| Approved NGS/array inputs | Project-defined read-only input location |
| Analysis workspace | Project-defined writable workspace |
| Immune infiltration results | Project-defined TIMER3 result location |
| TCGA multi-omics | UCSCXena / Zenodo record 12819839 (download on demand) |
| Clinical table | Project-defined clinical resource with version and checksum |
| Optional reference CNV48 + SPA fits (A2/A3) | Project-defined immutable reference location |
| Reference tooling | sigminer (R, installed on server), SigProfilerAssignment (python env on server), IOBR |
| PI ORCID | Optional project metadata |

Before execution, the operator defines these variables from the current project
configuration. Do not assume that any personal path, credential, or server
capacity from the reference run applies to a new environment. Record the
resolved paths and available compute resources in the project manifest.

## 4. Workflow (stage gates)

The standalone S0–S7 contract is in `references/stage-gates.md`.

Progress strictly stage-by-stage; a stage closes only when its gate passes and the
PI has appended a dated entry to `docs/AUDIT_LOG.md` + a git commit.

- **S0 Audit** — machine-readable manifest of every input: row/sample counts,
  formats, checksums, sample-type breakdown, GDC provenance of the NGS input.
  *Gate:* every downstream path exists and sample IDs parse to TCGA barcode.
- **S1 Harmonize** — three contexts → sigminer `CopyNumber` objects; patient-level
  intersection cohort; per-sample QC (ploidy, aberrant-cell fraction proxies,
  wGII). *Gate:* intersection cohort table written; no silent sample drops.
- **S2 Features** — CNV48 + sigminer full features per context; L1+L2 difference
  statistics. *Gate:* feature matrices have identical rows across contexts; spot
  checks reproduce a named reference matrix with recorded source and tolerance.
- **S3 Signatures** — SPA COSMIC v3.4 fit (all contexts incl. array) + de novo NMF
  (Steele-style) + cross-version concordance. *Gate:* exposure matrices
  non-negative with justified sums; any A2/A3 reference comparison uses immutable
  inputs, versions, seeds and predeclared tolerances.
- **S4 Prognosis** — survival table (GDC + curated PFI), Cox/KM per context,
  delta-hazard analysis. *Gate:* prespecified covariates, missing-data handling,
  minimum events per cancer type, FDR scope and heterogeneity handling; report
  proportional-hazards diagnostics and run prespecified time-dependent or
  alternative-model sensitivity analyses for serious violations.
- **S5 Microenvironment** — TIMER3 multi-method correlations per context,
  signature-vs-infiltration delta analysis. *Gate:* multiple-testing control and
  predeclared directional hypotheses; discordant or null results are retained and
  investigated rather than treated as gate failures.
- **S6 Integration & figures** — reproducible multi-panel figures + source-data tables.
  *Gate:* every panel scripted; visual review by `senior-expert`.
- **S7 Manuscript** — full draft, methods, supplements. *Gate:* senior-expert
  adversarial pass + PI final read; every number traceable to a table in `results/`.

## 5. Operating discipline

1. **Reproducibility:** every result produced by a script under `analysis/`,
   committed before running; raw data never edited — derived files only.
2. **Auditability:** `docs/AUDIT_LOG.md` records every scientific decision with
   date + rationale; server runs logged under `logs/` with timestamps.
3. **Git:** conventional commits; one commit per stage-gate or logical unit.
4. **Approved compute:** run heavy compute on an operator-approved cluster or
   workstation; sync back only compact results and exclude raw data.
5. **Verification before narration:** no number enters the manuscript unless it
   exists in a `results/tables/` TSV generated by a committed script.
6. **Honest uncertainty:** unstable signatures, non-PH hazards, and
   platform-confounded comparisons are reported, not hidden.

## 6. Execution loop (for the session agent)

```
for each stage S0..S7:
  1. PI drafts stage plan (1 screen) → commit
  2. assign suitable workers (compbio for code, cnsig-expert/immunologist for domain)
     in parallel where independent
  3. run stage on server / locally; verify gate
  4. senior-expert adversarial review using a suitably independent model or reviewer of stage outputs
  5. fix or accept; append AUDIT_LOG entry; commit; next stage
```

Parallelism map: literature review (WebSearch/scholar) can always run alongside
compute stages. S4 and S5 are independent after S3 and can be dispatched together.
