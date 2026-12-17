---
name: parse-recovery
description: Recover the current session from repeated GLM tool-call parse failures ("The model's tool call could not be parsed"). Diagnoses the failure mode from the session transcript and applies the working mitigation (short calls / Write-first / compact advice). Use when the user reports repeated parse errors or the session seems stuck.
---

# Parse-failure recovery

GLM (via api.chat.csu.edu.cn) sometimes terminates streaming mid-tool-call and
misreports the truncation as a clean `stop_reason=tool_use`, so the CLI sees
truncated JSON args. This skill runs the recovery protocol.

## Step 1 — Assess

Read the last 100 lines of this session's transcript (the hook environment or
the user can provide the path; default pattern:
`~/.claude/projects/<project-slug>/<session-id>.jsonl`). Classify:

- **trailing_synthetic >= 2** → model is stuck in a retry loop on one call shape.
- **scattered malformed tool_use** → intermittent truncation; large args are the trigger.
- **context > 400k tokens** (last real assistant message usage) → context-size-driven rate.

## Step 2 — Recover (in order)

1. **Acknowledge + shrink**: tell the user the failure is server-side (proven:
   SSE envelope completes around truncated args), not their prompt.
2. **Switch the failing step to Write-first**: any content > ~50 lines goes to a
   file with a short Write call, then execute via a short Bash call
   (`python3 /tmp/script.py`). Never re-emit the same long heredoc that failed.
3. **Split multi-intent turns**: one small tool call per message until two
   consecutive successes.
4. **If still failing or context > 400k**: instruct the user to run `/compact`
   (drop failure rate ~10x, measured 2.7% >500k vs 0.2% <100k), or start a
   fresh session — project memory (`MEMORY.md`) carries the working state.

## Step 3 — Verify

After mitigation, confirm recovery: 2 consecutive successful tool calls with
no `<synthetic>` error in the tail. Only then resume the original task.

## Report

One line to the user: failure count, trigger classification, action taken,
current context size.
