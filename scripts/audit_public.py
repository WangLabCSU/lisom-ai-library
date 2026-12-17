"""Audit public files for sensitive values and required license provenance."""

from __future__ import annotations

import json
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SKIP_PARTS = {".git", "__pycache__", ".venv", "build", "dist"}
SENSITIVE_PATTERNS = {
    "github_token": re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{30,}\b"),
    "private_key": re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    "literal_bearer": re.compile(r"Bearer\s+(?!\$\{)[A-Za-z0-9._~+/=-]{16,}"),
    "local_home_path": re.compile(r"(?:^|[\s\"'=])/(?:Users|home)/[^/\s\"']+/"),
    "internal_server": re.compile(r"\blab-wsx:|(?:\d{1,3}\.){3}\d{1,3}:\d{2,5}\b"),
}
FORBIDDEN_FILES = {"repositories.json", "ai_repositories.json", "assets.jsonl", "snapshot.json"}


def audit() -> dict:
    errors = []
    files_checked = 0
    manifests = [ROOT / "pyproject.toml", *sorted((ROOT / "skills").glob("*/library.json")), *sorted((ROOT / "prompts").glob("*/library.json"))]
    for relative in ("LICENSE", "NOTICE"):
        if not (ROOT / relative).is_file():
            errors.append(f"missing {relative}")
    for manifest_path in manifests:
        if manifest_path == ROOT / "pyproject.toml":
            continue
        manifest = json.loads(manifest_path.read_text())
        module_dir = manifest_path.parent
        name = manifest["name"]
        if not manifest.get("license"):
            errors.append(f"{name}: missing license")
        license_path = module_dir / manifest.get("license_file", "LICENSE")
        if not license_path.is_file():
            errors.append(f"{name}: missing license file")
        if manifest.get("upstream"):
            for field in ("upstream_commit", "upstream_path"):
                if not manifest.get(field):
                    errors.append(f"{name}: missing {field}")
        for entrypoint in manifest.get("entrypoints", []):
            entry = (module_dir / entrypoint).resolve()
            if not entry.is_relative_to(module_dir.resolve()) or not entry.is_file():
                errors.append(f"{name}: invalid entrypoint {entrypoint}")
    for path in ROOT.rglob("*"):
        if not path.is_file() or any(part in SKIP_PARTS for part in path.relative_to(ROOT).parts):
            continue
        relative = path.relative_to(ROOT)
        files_checked += 1
        if path.name in FORBIDDEN_FILES:
            errors.append(f"forbidden inventory file: {relative}")
            continue
        if path.suffix.lower() in {".png", ".jpg", ".jpeg", ".gif", ".pdf", ".zip", ".gz", ".pyc"}:
            continue
        try:
            text = path.read_text()
        except UnicodeDecodeError:
            continue
        for label, pattern in SENSITIVE_PATTERNS.items():
            if pattern.search(text):
                errors.append(f"{relative}: sensitive pattern {label}")
    return {"ok": not errors, "files_checked": files_checked, "errors": sorted(set(errors))}


if __name__ == "__main__":
    result = audit()
    print(json.dumps(result, ensure_ascii=False, indent=2))
    raise SystemExit(0 if result["ok"] else 1)
