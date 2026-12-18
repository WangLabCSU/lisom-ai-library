#!/bin/bash
# Guard against repeated tool-call parse failures in a session transcript.
# Reads hook JSON from stdin; inspects the current session transcript for
# recent parse failures; emits advisory context when repeated failures are observed.
command -v python3 >/dev/null 2>&1 || exit 0
transcript=$(python3 -c 'import json, sys
try:
    print(json.load(sys.stdin).get("transcript_path") or "")
except Exception:
    print("")' 2>/dev/null)
[ -z "$transcript" ] || [ ! -f "$transcript" ] && exit 0

python3 - "$transcript" <<'PYEOF'
import json, sys, os

path = sys.argv[1]
try:
    # Read only the tail for huge transcripts (12MB+ files otherwise add latency).
    with open(path, 'rb') as f:
        f.seek(0, 2)
        size = f.tell()
        f.seek(max(0, size - 2_000_000))
        tail = f.read().decode('utf-8', errors='replace')
    lines = tail.splitlines()
    # Drop the first partial line (mid-JSON cut) if we seeked.
    if size > 2_000_000:
        lines = lines[1:]
except Exception:
    sys.exit(0)

# Scan the tail (last 400 events) for failure signals.
synthetic_err = 0
malformed = 0
window = lines[-400:]
for line in window:
    try:
        d = json.loads(line)
    except Exception:
        continue
    if d.get('type') in {'assistant', 'user'}:
        m = d.get('message') or {}
        c = m.get('content')
        txt = c if isinstance(c, str) else json.dumps(c, ensure_ascii=False)
        if 'could not be parsed' in (txt or '') or 'malformed' in (txt or ''):
            synthetic_err += 1
        for b in (m.get('content') or []) if isinstance(m.get('content'), list) else []:
            if isinstance(b, dict) and b.get('type') == 'tool_use' and '__unparsedToolInput' in b.get('input', {}):
                malformed += 1

# Context size from the last real (non-synthetic) assistant message;
# count trailing synthetic errors without inferring their root cause.
ctx = 0
trailing_synthetic = 0
seen_real = False
for line in reversed(lines):
    try:
        d = json.loads(line)
    except Exception:
        continue
    if d.get('type') != 'assistant':
        continue
    m = d.get('message') or {}
    if m.get('model') == '<synthetic>':
        if not seen_real:
            trailing_synthetic += 1
        continue
    if not seen_real:
        u = m.get('usage') or {}
        if any(isinstance(u.get(key), (int, float)) for key in ('input_tokens', 'cache_read_input_tokens', 'output_tokens')):
            ctx = (u.get('input_tokens') or 0) + (u.get('cache_read_input_tokens') or 0) + (u.get('output_tokens') or 0)
            seen_real = True

fails = synthetic_err + malformed
if fails == 0 and ctx < 300_000:
    sys.exit(0)

if fails == 0:
    sys.exit(0)

msgs = []
if fails >= 2:
    msgs.append(
        f"AUTOMATED GUARD: this session has hit {fails} tool-call parse failures "
        "in the inspected transcript tail; the upstream cause is not established. "
        "Optional mitigation for THIS reply: "
        "(1) keep every tool call SHORT — no heredocs, no long inline scripts; "
        "(2) write long content with the Write tool to a file, then execute it with a short Bash call; "
        "(3) prefer one small tool call per turn."
    )
if ctx >= 400_000 and fails:
    msgs.append(
        f"AUTOMATED GUARD: the last reported context is ~{ctx:,} tokens. "
        "This is an observation, not a validated failure threshold. If failures continue, "
        "the user may consider /compact at the next natural break; improvement is not guaranteed."
    )
if trailing_synthetic >= 2:
    msgs.insert(0, (
        f"AUTOMATED GUARD: the last {trailing_synthetic} model turns all failed to parse "
        "near the current turn. Do NOT retry the same call shape unchanged. "
        "Restart the step with a minimal tool call; if the step needs long content, "
        "use the Write tool to create a script file first, then execute it with a short Bash call."
    ))
if msgs:
    print(' '.join(msgs))
PYEOF
