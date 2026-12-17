#!/bin/bash
# Remove claude-parse-guard from ~/.claude. Marker-based: only removes what
# install.sh added. Idempotent.
set -euo pipefail

CLAUDE_DIR="${CLAUDE_CONFIG_DIR:-${HOME}/.claude}"
echo "==> claude-parse-guard uninstaller"

rm -f "${CLAUDE_DIR}/hooks/parse_fail_guard.sh"
echo "   removed hook script"

rm -rf "${CLAUDE_DIR}/skills/parse-recovery"
echo "   removed skill"

python3 - "${CLAUDE_DIR}/settings.json" <<'PYEOF'
import json, os, sys

path = sys.argv[1]
if not os.path.exists(path):
    print("   no settings.json (skip)")
    raise SystemExit
with open(path) as f:
    s = json.load(f)
hooks = s.get("hooks", {})
ups = hooks.get("UserPromptSubmit", [])
before = len(ups)
ups = [
    entry for entry in ups
    if not any(h.get("command", "").endswith("parse_fail_guard.sh")
               for h in entry.get("hooks", []))
]
if ups:
    hooks["UserPromptSubmit"] = ups
else:
    hooks.pop("UserPromptSubmit", None)
    if not hooks:
        s.pop("hooks", None)
if len(ups) != before:
    with open(path, "w") as f:
        json.dump(s, f, indent=2)
    print("   unregistered hook from settings.json")
else:
    print("   hook not registered (skip)")
PYEOF

CLAUDE_MD="${CLAUDE_DIR}/CLAUDE.md"
MARKER_START="# Tool-call robustness (GLM backend)"
if [ -f "${CLAUDE_MD}" ] && grep -qF "${MARKER_START}" "${CLAUDE_MD}"; then
    python3 - "${CLAUDE_MD}" <<'PYEOF'
import sys

path = sys.argv[1]
src = open(path).read()
marker = "# Tool-call robustness (GLM backend)"
idx = src.find(marker)
if idx != -1:
    # Cut from the marker to the end of its block (next top-level heading or EOF),
    # plus one preceding blank line if present.
    end = src.find("\n# ", idx + 1)
    block = src[idx:] if end == -1 else src[idx:end]
    pre = src[:idx]
    if pre.endswith("\n\n"):
        pre = pre[:-1]
    open(path, "w").write(pre + ("" if end == -1 else src[end + 1:]))
    print("   removed CLAUDE.md block")
PYEOF
else
    echo "   CLAUDE.md block not present (skip)"
fi

echo ""
echo "==> Done. Running sessions: /hooks once or restart to drop the hook."
