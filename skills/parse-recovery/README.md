# claude-parse-guard

Experimental mitigation for Claude Code sessions behind GLM-compatible gateways (e.g.
`api.chat.csu.edu.cn`) where tool calls intermittently fail with:

```
The model's tool call could not be parsed (retry also failed)
```

## Observed failure pattern

In the originating environment, direct API testing on 2026-08-29 was consistent
with streaming responses terminating mid-tool-call while reporting a complete
tool-use stop. This is an observation from one environment, not proof of a
universal upstream defect. Gateway versions, client versions and prompts may
produce different behavior.

Characteristics observed in that environment:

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
Existing unmanaged hook, skill, or CLAUDE.md blocks cause a refusal rather than
being overwritten. Invalid `settings.json` is an error and is never replaced
silently. SHA-256 ownership metadata is stored in
`.lisom-parse-guard-install.json` so reinstalling detects local edits.

Running sessions pick the hook up after typing `/hooks` once (or on restart);
new sessions get everything automatically.

For manual upgrades, back up the ownership record, remove the unmodified managed
installation, then run the installer from the new module directory. There is no
automatic merge or in-place version upgrade.

## Uninstall

```bash
bash skills/parse-recovery/scripts/uninstall.sh
```

Removes only files and settings entries recorded by the installer. Modified
files cause a refusal, and unrelated files in an existing skill directory are
preserved. Without the ownership record, uninstallation does nothing.

## Manual escape hatch (works without any of this)

- `/compact` — may reduce context length; no failure-rate improvement is guaranteed.
- Ask the model to use the Write tool for long content instead of inline heredocs.

## Verify it works

```bash
echo '{}' | ~/.claude/hooks/parse_fail_guard.sh && echo hook-ok
```

Point it at a stuck session transcript to see the guards fire:

```bash
echo '{"transcript_path": "/path/to/session.jsonl"}' | ~/.claude/hooks/parse_fail_guard.sh
```

## Background and evidence boundary

The originating session's private memory is not distributed with this module and
is not required for independent use. Public regression tests in `tests/test_parse_guard.py`
cover synthetic transcript detection, isolated installation, refusal to overwrite
unmanaged files, and uninstall ownership checks. The measured failure-rate figures
above are anecdotal and must not be treated as a benchmark or a guarantee.

## License

MIT
