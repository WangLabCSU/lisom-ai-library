# claude-parse-guard

Fix for Claude Code sessions behind GLM-compatible gateways (e.g.
`api.chat.csu.edu.cn`) where tool calls intermittently fail with:

```
The model's tool call could not be parsed (retry also failed)
```

## Root cause (proven by direct API testing, 2026-08-29)

The GLM upstream, on the **streaming** path, sometimes terminates generation
mid-tool-call and wraps the truncated JSON arguments in a clean SSE envelope
(`content_block_stop` + `stop_reason=tool_use` + `message_stop`) instead of
reporting truncation. Claude Code trusts the envelope, tries to parse the
half-emit args, fails, retries into the same wall.

Measured characteristics:

- Failure rate grows with context size: ~0.2% below 100k tokens, ~2.7% above 500k.
- All observed failures involve long tool arguments (inline heredocs, long scripts).
- Non-streaming requests are unaffected; the gateway (new-api v0.13.1 + openresty)
  behaves correctly when the response completes.

## What this installs (3 layers)

| Layer | File | Effect |
|---|---|---|
| **Hook** (reactive) | `~/.claude/hooks/parse_fail_guard.sh` + a `UserPromptSubmit` entry in `~/.claude/settings.json` | On every user input, scans the session transcript tail (~45 ms) for parse failures; when ≥2 are found, injects a mitigation protocol into the model's context (short calls, Write-first); warns to `/compact` above 400k context; detects stuck loops (≥2 consecutive all-failed turns) |
| **Skill** (manual escape) | `~/.claude/skills/parse-recovery/` | `/parse-recovery` runs a fixed recovery protocol: assess transcript → switch failing step to Write-first → split turns → verify 2 consecutive successes |
| **Preventive** | appended block in `~/.claude/CLAUDE.md` | Tells the model up front: no heredocs >40 lines, use `Write` for >50-line content, one long call per turn |

## Install (one command)

From the `lisom-ai-library` checkout:

```bash
bash skills/parse-recovery/scripts/install.sh
```

The installer supports `CLAUDE_CONFIG_DIR` for isolated testing. It installs
into `~/.claude` by default and does not modify Codex configuration.

Running sessions pick the hook up after typing `/hooks` once (or on restart);
new sessions get everything automatically.

## Uninstall

```bash
bash skills/parse-recovery/scripts/uninstall.sh
```

Removes the hook script, the skill, the settings entry, and the CLAUDE.md
block (marker-based, only removes what this repo added).

## Manual escape hatch (works without any of this)

- `/compact` — drops the failure rate ~10× by shrinking context.
- Ask the model to use the Write tool for long content instead of inline heredocs.

## Verify it works

```bash
echo '{}' | ~/.claude/hooks/parse_fail_guard.sh && echo hook-ok
```

Point it at a stuck session transcript to see the guards fire:

```bash
echo '{"transcript_path": "/path/to/session.jsonl"}' | ~/.claude/hooks/parse_fail_guard.sh
```

## Background

Full forensic write-up (SSE evidence, test matrix, transcript statistics) is in
the originating session's memory: see `glm-parse-failure-mitigation` in
`~/.claude/projects/*/memory/`. The gateway-side bug is worth reporting to the
CSU proxy admins (streaming truncation misreported as `stop_reason=tool_use`).

## License

MIT
