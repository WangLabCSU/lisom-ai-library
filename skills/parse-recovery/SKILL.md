---
name: parse-recovery
description: Recover a session after repeated tool-call parse failures using bounded transcript observations and small-call mitigations. Use when the user reports repeated parse errors or the session seems stuck; do not infer an upstream defect from parse failures alone.
---

# Parse-failure recovery

Some model clients and gateways can produce repeated tool-call parse failures.
The transcript shows the observed client errors, not necessarily the upstream
root cause. This skill applies conservative, reversible recovery steps without
claiming that a particular model, gateway, or context length caused the failure.

## Step 1 — Assess

Read a relevant excerpt of this session's transcript only with the user's
permission. The hook environment can provide `transcript_path`; otherwise ask
the user for an approved path or pasted excerpt. Classify:

- **trailing synthetic parse errors >= 2** → repeated failures near the current turn.
- **scattered malformed tool_use** → intermittent failures; large arguments are only a hypothesis to test.
- **large observed context** → contextual information, not proof of a failure threshold.

## Step 2 — Recover (in order)

1. **Acknowledge + shrink**: report the observed parse failures without blaming
   the prompt or asserting a server-side defect.
2. **Switch the failing step to Write-first**: any content > ~50 lines goes to a
   file with a short Write call, then execute via a short Bash call
   (`python3 ./script.py` in the working directory). Never re-emit the same long heredoc that failed.
3. **Split multi-intent turns**: one small tool call per message until two
   consecutive successes.
4. **If still failing or context is large**: offer `/compact` where the client
   supports it, or a fresh session with an approved summary of working state.
   Neither action is guaranteed to improve reliability; do not assume a private
   memory file exists or read it without permission.

## Step 3 — Verify

After mitigation, confirm recovery: 2 consecutive successful tool calls with
no observed parse error in the tail. Only then resume the original task.

## Report

One line to the user: failure count, trigger classification, action taken,
current context size.
