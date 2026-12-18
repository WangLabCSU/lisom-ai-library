"""Validate repository structure, links, manifests, and local script syntax."""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from lisom_ai_library.registry import load_catalog_components, load_modules, validate_module


def validate() -> dict:
    errors = []
    markdown_files = sorted(ROOT.rglob("*.md"))
    for path in markdown_files:
        relative = path.relative_to(ROOT)
        if any(part in {".git", ".venv", "__pycache__", "build", "dist"} for part in relative.parts):
            continue
        text = path.read_text(encoding="utf-8")
        for target in re.findall(r"\[[^\]]*\]\(([^)]+)\)", text):
            if "://" in target or target.startswith(("#", "mailto:")):
                continue
            target = target.split("#", 1)[0]
            if target and not (path.parent / target).exists():
                errors.append(f"{relative}: broken link {target}")
        if text.count("```") % 2:
            errors.append(f"{relative}: unclosed code fence")
    for module in load_modules(ROOT):
        errors.extend(validate_module(module, ROOT))
    try:
        load_catalog_components(ROOT)
    except ValueError as error:
        errors.append(str(error))
    for path in sorted(ROOT.rglob("*.py")):
        if any(part in {".git", ".venv", "__pycache__", "build", "dist"} for part in path.relative_to(ROOT).parts):
            continue
        try:
            compile(path.read_text(encoding="utf-8"), str(path), "exec")
        except (SyntaxError, UnicodeError) as error:
            errors.append(f"{path.relative_to(ROOT)}: {error}")
    for path in sorted(ROOT.rglob("*.sh")):
        if any(part in {".git", ".venv"} for part in path.relative_to(ROOT).parts):
            continue
        result = subprocess.run(["bash", "-n", str(path)], capture_output=True, text=True)
        if result.returncode:
            errors.append(f"{path.relative_to(ROOT)}: {result.stderr.strip()}")
    for path in sorted(ROOT.rglob("*.json")):
        if any(part in {".git", ".venv", "__pycache__"} for part in path.relative_to(ROOT).parts):
            continue
        try:
            json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as error:
            errors.append(f"{path.relative_to(ROOT)}: {error}")
    return {
        "ok": not errors,
        "markdown_files": len(markdown_files),
        "modules": len(load_modules(ROOT)),
        "errors": sorted(set(errors)),
    }


if __name__ == "__main__":
    result = validate()
    print(json.dumps(result, ensure_ascii=False, indent=2))
    raise SystemExit(0 if result["ok"] else 1)
