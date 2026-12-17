# Research Team Roles

This document is the independently reusable role contract extracted from the
`pancan-cnsig-team` skill. A session agent may act as PI and create specialist
agents when its runtime supports subagents. Otherwise, the same responsibilities
can be assigned to named human reviewers.

## Roles and decision rights

| Role | Runtime type | Model guidance | Decision rights |
|---|---|---|---|
| PI (session agent or accountable human) | coordinator | session model | Scope, stage gates, scientific narrative, resource decisions, and final acceptance |
| CN-signature expert | `cnsig-expert` | fast model | CNV48, sig_tally, SPA correctness, signature methods, and Steele-method fidelity |
| Immunologist | `immunologist` | fast model | Tumor-microenvironment design, infiltration interpretation, and immune-phenotype validity |
| Computational biologist | `compbio` | fast model | Pipeline code, QC, statistics, survival models, and reproducibility |
| Independent senior expert | `senior-expert` | full reasoning model | Adversarial review of stage outputs; may veto a gate; remains outside the PI reporting line |

## Operating rules

- Assign the exact role names only when matching role files are configured in the
  target runtime. Otherwise, provide the role contract and required task context
  directly in the subagent prompt.
- Route searches, summaries, tables, code drafts, and routine reviews to a fast
  model. Reserve a full reasoning model for adversarial senior review or after a
  fast model fails the same gate twice.
- Workers gather evidence and recommend decisions; they do not approve their own
  stage gates.
- Give every worker the objective, stage, allowed inputs, required outputs,
  acceptance criteria, and prohibited actions.
- Keep the senior reviewer blind to the PI's preferred conclusion when reviewing
  evidence. The reviewer must be able to return a veto with specific reasons.
- The PI records worker disagreements, reviewer vetoes, and their resolution in
  the audit log rather than averaging incompatible scientific conclusions.

## Handoff checklist

1. State the role and the exact question being assigned.
2. Provide input paths and reference versions, not unsupported summaries alone.
3. Specify the evidence files and verdict format expected in return.
4. State which decisions the worker may make and which require PI approval.
5. Require explicit uncertainty, missing-data, and failed-check reporting.
