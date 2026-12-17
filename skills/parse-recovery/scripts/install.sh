#!/bin/bash
# Install the claude-parse-guard mitigation into ~/.claude.
# Idempotent: safe to re-run; re-copies files and re-registers the hook.
set -euo pipefail

CLAUDE_DIR="${CLAUDE_CONFIG_DIR:-${HOME}/.claude}"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SRC_DIR="$(dirname "$SCRIPT_DIR")"

echo "==> claude-parse-guard installer"

if ! command -v python3 >/dev/null 2>&1; then
    echo "❌ python3 is required" >&2
    exit 1
fi

# 1. Hook script
mkdir -p "${CLAUDE_DIR}/hooks"
cp "${SRC_DIR}/hooks/parse_fail_guard.sh" "${CLAUDE_DIR}/hooks/parse_fail_guard.sh"
chmod +x "${CLAUDE_DIR}/hooks/parse_fail_guard.sh"
echo "   installed hook: ~/.claude/hooks/parse_fail_guard.sh"

# 2. Skill
mkdir -p "${CLAUDE_DIR}/skills/parse-recovery"
cp "${SRC_DIR}/SKILL.md" "${CLAUDE_DIR}/skills/parse-recovery/SKILL.md"
if [ -f "${SRC_DIR}/library.json" ]; then
    cp "${SRC_DIR}/library.json" "${CLAUDE_DIR}/skills/parse-recovery/library.json"
fi
echo "   installed skill: ~/.claude/skills/parse-recovery/"

# 3. Register UserPromptSubmit hook in ~/.claude/settings.json (idempotent)
SETTINGS="${CLAUDE_DIR}/settings.json"
touch "${SETTINGS}"
python3 - "$SETTINGS" "$CLAUDE_DIR" <<'PYEOF'
import json, os, sys

path = sys.argv[1]
claude_dir = sys.argv[2]
try:
    with open(path) as f:
        s = json.load(f)
except Exception:
    s = {}

HOOK_CMD = os.path.join(claude_dir, "hooks", "parse_fail_guard.sh")
hooks = s.setdefault("hooks", {})
ups = hooks.setdefault("UserPromptSubmit", [])

def has_hook(entries):
    for entry in entries:
        for h in entry.get("hooks", []):
            if h.get("command", "").endswith("parse_fail_guard.sh"):
                return True
    return False

if not has_hook(ups):
    ups.append({"hooks": [{"type": "command", "command": HOOK_CMD, "timeout": 10}]})
    with open(path, "w") as f:
        json.dump(s, f, indent=2)
    print("   registered UserPromptSubmit hook in ~/.claude/settings.json")
else:
    print("   UserPromptSubmit hook already registered (skip)")
PYEOF

# 4. Append the preventive block to ~/.claude/CLAUDE.md (idempotent, marker-based)
CLAUDE_MD="${CLAUDE_DIR}/CLAUDE.md"
BLOCK_START="# Tool-call robustness (GLM backend)"
if [ -f "${CLAUDE_MD}" ] && grep -qF "${BLOCK_START}" "${CLAUDE_MD}"; then
    echo "   CLAUDE.md preventive block already present (skip)"
else
    cat "${SRC_DIR}/references/CLAUDE-md-snippet.md" >> "${CLAUDE_MD}"
    echo "" >> "${CLAUDE_MD}"
    echo "   appended preventive block to ~/.claude/CLAUDE.md"
fi

echo ""
echo "==> Done. Take effect:"
echo "   - new sessions: automatic"
echo "   - running sessions: type /hooks once (re-snapshot) or restart"
echo ""
echo "Verify:  echo '{}' | ~/.claude/hooks/parse_fail_guard.sh && echo hook-ok"
