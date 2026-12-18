# claude-parse-guard

Experimental mitigation for Claude Code sessions where tool calls intermittently fail with:

```
The model's tool call could not be parsed (retry also failed)
```

## Observed failure pattern and evidence boundary

The originating environment included GLM-compatible gateways, but the public
module does not establish a universal upstream defect. Transcript parse errors
alone cannot distinguish model output, gateway streaming, client parsing, prompt
shape, or context-related causes. Gateway, client and prompt changes may produce
different behavior.

Long inline arguments were a hypothesis in the originating environment, not a
proven trigger. No failure-rate benchmark or context threshold is distributed
with this module. The hook therefore reports observations and optional mitigations,
not causal attribution or guaranteed improvement.

## What this installs (3 layers)

| Layer | File | Effect |
|---|---|---|
| **Hook** (reactive) | `~/.claude/hooks/parse_fail_guard.sh` + a `UserPromptSubmit` entry in `~/.claude/settings.json` | On user input, scans an approved transcript tail for parse failures; when ≥2 are found, suggests short calls and Write-first; reports large context only alongside failures and offers `/compact` without promising improvement |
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

No private memory is distributed with this module or required for independent use.
Public regression tests in `tests/test_parse_guard.py`
cover synthetic transcript detection, bounded advisory output, isolated installation, refusal to overwrite
unmanaged files, and uninstall ownership checks. The measured failure-rate figures
from the originating environment are not distributed as benchmarks or guarantees.

## License

MIT
