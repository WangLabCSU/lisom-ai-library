#!/usr/bin/env python3
"""Install or remove only files owned by the parse-recovery module."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import tempfile
from pathlib import Path


MODULE_ROOT = Path(__file__).resolve().parent.parent
STATE_NAME = ".lisom-parse-guard-install.json"
BLOCK_START = "# Tool-call robustness (GLM backend)"
LEGACY_BLOCK = """# Tool-call robustness (GLM backend)

The GLM endpoint sometimes truncates streaming tool calls and misreports them
as complete, which surfaces as "tool call could not be parsed". Keep tool args
small to stay under the failure ceiling:

- Never emit Bash commands with inline heredocs longer than ~40 lines. Write
  the script to a file with the Write tool first, then run it.
- One tool call per message when emitting large arguments; do not batch a long
  Bash call with other long calls in the same turn.
- Prefer `Write` for any content over ~50 lines; prefer short parameter values
  everywhere else.
"""


def digest(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def atomic_write(path: Path, content: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
    try:
        with os.fdopen(descriptor, "wb") as handle:
            handle.write(content)
        os.replace(temporary, path)
    except BaseException:
        Path(temporary).unlink(missing_ok=True)
        raise


def owned_files(config_dir: Path) -> dict[str, Path]:
    skill_dir = config_dir / "skills" / "parse-recovery"
    return {
        "hook": config_dir / "hooks" / "parse_fail_guard.sh",
        "skill": skill_dir / "SKILL.md",
        "manifest": skill_dir / "library.json",
    }


def source_files() -> dict[str, bytes]:
    return {
        "hook": (MODULE_ROOT / "hooks" / "parse_fail_guard.sh").read_bytes(),
        "skill": (MODULE_ROOT / "SKILL.md").read_bytes(),
        "manifest": (MODULE_ROOT / "library.json").read_bytes(),
    }


def read_json_object(path: Path) -> dict:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        raise ValueError(f"Refusing to modify invalid JSON file: {path}") from error
    if not isinstance(value, dict):
        raise ValueError(f"Refusing to modify non-object JSON file: {path}")
    return value


def read_state(path: Path) -> dict:
    state = read_json_object(path)
    if state.get("version") != 1:
        raise ValueError(f"Unsupported installation state: {path}")
    files = state.get("files")
    if not isinstance(files, dict) or set(files) != set(owned_files(path.parent)):
        raise ValueError(f"Invalid installation state: {path}")
    for entry in files.values():
        if not isinstance(entry, dict) or not isinstance(entry.get("sha256"), str) or not entry["sha256"]:
            raise ValueError(f"Invalid installation state: {path}")
    if not isinstance(state.get("hook_command"), str) or not state["hook_command"]:
        raise ValueError(f"Invalid installation state: {path}")
    if not isinstance(state.get("claude_block_sha256"), str):
        raise ValueError(f"Invalid installation state: {path}")
    if "claude_block_start" in state and not isinstance(state["claude_block_start"], int):
        raise ValueError(f"Invalid installation state: {path}")
    if "claude_separator" in state and not isinstance(state["claude_separator"], str):
        raise ValueError(f"Invalid installation state: {path}")
    return state


def ensure_safe_path(config_dir: Path, path: Path) -> None:
    try:
        relative = path.relative_to(config_dir)
    except ValueError as error:
        raise ValueError(f"Refusing to access path outside Claude config: {path}") from error
    current = config_dir
    for part in relative.parts:
        current = current / part
        if current.is_symlink():
            raise ValueError(f"Refusing to access symlinked config path: {current}")
    try:
        path.resolve().relative_to(config_dir.resolve())
    except ValueError as error:
        raise ValueError(f"Refusing to access path outside Claude config: {path}") from error


def block_bounds(text: str, block: str, state: dict) -> tuple[int, int]:
    start = text.find(block)
    if start < 0:
        raise ValueError("Refusing to remove a missing CLAUDE.md robustness block")
    if text.find(block, start + 1) >= 0:
        raise ValueError("Refusing to remove an ambiguous CLAUDE.md robustness block")
    recorded_start = state.get("claude_block_start")
    if recorded_start is not None and recorded_start != start:
        raise ValueError("Refusing to remove a moved CLAUDE.md robustness block")
    return start, start + len(block)


def managed_block(text: str, state: dict) -> str | None:
    current = (MODULE_ROOT / "references" / "CLAUDE-md-snippet.md").read_text(encoding="utf-8").rstrip() + "\n"
    legacy = LEGACY_BLOCK
    for block, expected in (
        (current, state.get("claude_block_sha256")),
        (legacy, state.get("claude_block_sha256")),
    ):
        if expected == digest(block.encode()) and block in text:
            return block
    raise ValueError("Refusing to modify a modified CLAUDE.md robustness block")


def block_start_marker(state: dict) -> str:
    if state.get("claude_block_sha256") == digest(LEGACY_BLOCK.encode()):
        return BLOCK_START
    if state.get("claude_block_sha256") == digest((
        (MODULE_ROOT / "references" / "CLAUDE-md-snippet.md").read_text(encoding="utf-8").rstrip() + "\n"
    ).encode()):
        return "# Tool-call robustness (parse failures)"
    raise ValueError("Refusing to modify a modified CLAUDE.md robustness block")


def install(config_dir: Path) -> None:
    state_path = config_dir / STATE_NAME
    files = owned_files(config_dir)
    settings_path = config_dir / "settings.json"
    claude_path = config_dir / "CLAUDE.md"
    for path in [state_path, settings_path, claude_path, *files.values()]:
        ensure_safe_path(config_dir, path)
    sources = source_files()
    state = read_state(state_path) if state_path.exists() else None

    for name, path in files.items():
        if path.exists() and state is None:
            raise ValueError(f"Refusing to overwrite unmanaged file: {path}")
        if state is not None:
            expected = state.get("files", {}).get(name, {}).get("sha256")
            if not expected or digest(path.read_bytes()) != expected:
                raise ValueError(f"Refusing to overwrite modified file: {path}")
        if path.is_symlink():
            raise ValueError(f"Refusing to modify symlink: {path}")

    if settings_path.is_symlink():
        raise ValueError(f"Refusing to modify symlink: {settings_path}")
    settings = read_json_object(settings_path) if settings_path.exists() else {}
    hooks = settings.setdefault("hooks", {})
    if not isinstance(hooks, dict):
        raise ValueError("Refusing to modify settings.json: hooks must be an object")
    entries = hooks.setdefault("UserPromptSubmit", [])
    if not isinstance(entries, list):
        raise ValueError("Refusing to modify settings.json: UserPromptSubmit must be a list")
    hook_command = str(files["hook"])
    for entry in entries:
        if not isinstance(entry, dict) or not isinstance(entry.get("hooks"), list):
            raise ValueError("Refusing to modify malformed UserPromptSubmit hook entry")
        for hook in entry["hooks"]:
            command = hook.get("command", "") if isinstance(hook, dict) else ""
            if isinstance(command, str) and command.endswith("parse_fail_guard.sh") and command != hook_command:
                raise ValueError("Refusing to modify an existing parse_fail_guard.sh hook")

    if claude_path.is_symlink():
        raise ValueError(f"Refusing to modify symlink: {claude_path}")
    claude_text = claude_path.read_text(encoding="utf-8") if claude_path.exists() else ""
    block = (MODULE_ROOT / "references" / "CLAUDE-md-snippet.md").read_text(encoding="utf-8").rstrip() + "\n"
    block_marker = block.splitlines()[0]
    claude_block_start = state.get("claude_block_start") if state is not None else None
    claude_separator = state.get("claude_separator") if state is not None else None
    claude_needs_write = False
    if BLOCK_START in claude_text or (state and block_start_marker(state) in claude_text):
        if state is None:
            raise ValueError("Refusing to modify an unmanaged CLAUDE.md robustness block")
        installed_block = managed_block(claude_text, state)
        if installed_block != block:
            start, end = block_bounds(claude_text, installed_block, state)
            claude_text = claude_text[:start] + block + claude_text[end:]
            claude_block_start = start
            claude_needs_write = True

    snapshots = {path: path.read_bytes() if path.exists() else None for path in [*files.values(), settings_path, claude_path, state_path]}
    try:
        for name, path in files.items():
            atomic_write(path, sources[name])
        files["hook"].chmod(0o755)
        if not any(
            isinstance(entry, dict) and any(
                isinstance(hook, dict) and hook.get("command") == hook_command for hook in entry.get("hooks", [])
            )
            for entry in entries
        ):
            entries.append({"hooks": [{"type": "command", "command": hook_command, "timeout": 10}]})
        atomic_write(settings_path, (json.dumps(settings, ensure_ascii=False, indent=2) + "\n").encode())
        if block_marker not in claude_text:
            separator = "" if not claude_text or claude_text.endswith("\n") else "\n"
            claude_block_start = len(claude_text) + len(separator) + 1
            claude_separator = separator
            atomic_write(claude_path, (claude_text + separator + "\n" + block).encode())
        elif claude_needs_write:
            atomic_write(claude_path, claude_text.encode())
        state_data = {
            "version": 1,
            "files": {name: {"sha256": digest(sources[name])} for name in files},
            "hook_command": hook_command,
            "claude_block_sha256": digest(block.encode()),
            "claude_block_start": claude_block_start,
            "claude_separator": claude_separator,
        }
        atomic_write(state_path, (json.dumps(state_data, ensure_ascii=False, indent=2) + "\n").encode())
    except BaseException:
        for path, content in snapshots.items():
            if content is None:
                path.unlink(missing_ok=True)
            else:
                atomic_write(path, content)
        raise


def uninstall(config_dir: Path) -> None:
    state_path = config_dir / STATE_NAME
    ensure_safe_path(config_dir, state_path)
    if not state_path.exists():
        raise ValueError(f"No managed installation found: {state_path}")
    state = read_state(state_path)
    files = owned_files(config_dir)
    settings_path = config_dir / "settings.json"
    claude_path = config_dir / "CLAUDE.md"
    for path in [settings_path, claude_path, *files.values()]:
        ensure_safe_path(config_dir, path)
    for name, path in files.items():
        expected = state.get("files", {}).get(name, {}).get("sha256")
        if path.exists() and (not expected or digest(path.read_bytes()) != expected):
            raise ValueError(f"Refusing to remove modified file: {path}")
        if path.is_symlink():
            raise ValueError(f"Refusing to remove symlink: {path}")

    claude_text = claude_path.read_text(encoding="utf-8") if claude_path.exists() else ""
    block = (MODULE_ROOT / "references" / "CLAUDE-md-snippet.md").read_text(encoding="utf-8").rstrip() + "\n"
    block_marker = block_start_marker(state)
    if block_marker in claude_text:
        installed_block = managed_block(claude_text, state)
        block_bounds(claude_text, installed_block, state)

    if settings_path.exists():
        if settings_path.is_symlink():
            raise ValueError(f"Refusing to modify symlink: {settings_path}")
        settings = read_json_object(settings_path)
        hooks = settings.get("hooks", {})
        if not isinstance(hooks, dict):
            raise ValueError("Refusing to modify settings.json: hooks must be an object")
        entries = hooks.get("UserPromptSubmit", [])
        if not isinstance(entries, list) or not all(
            isinstance(entry, dict)
            and isinstance(entry.get("hooks"), list)
            and all(isinstance(hook, dict) for hook in entry["hooks"])
            for entry in entries
        ):
            raise ValueError("Refusing to modify malformed UserPromptSubmit hook entries")
        retained = []
        for entry in entries:
            filtered = [hook for hook in entry.get("hooks", []) if hook.get("command") != state.get("hook_command")]
            if filtered:
                retained.append({**entry, "hooks": filtered})
        if retained:
            hooks["UserPromptSubmit"] = retained
        else:
            hooks.pop("UserPromptSubmit", None)
        if not hooks:
            settings.pop("hooks", None)
        atomic_write(settings_path, (json.dumps(settings, ensure_ascii=False, indent=2) + "\n").encode())

    if claude_path.exists():
        if claude_path.is_symlink():
            raise ValueError(f"Refusing to modify symlink: {claude_path}")
        if block_marker in claude_text:
            start, end = block_bounds(claude_text, installed_block, state)
            separator = state.get("claude_separator")
            prefix_end = start
            if isinstance(separator, str) and claude_text[start - len(separator) - 1:start] == separator + "\n":
                prefix_end = start - len(separator) - 1
            atomic_write(claude_path, (claude_text[:prefix_end] + claude_text[end:]).encode())

    for path in files.values():
        path.unlink(missing_ok=True)
    for directory in (files["skill"].parent, files["hook"].parent):
        try:
            directory.rmdir()
        except OSError:
            pass
    state_path.unlink()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("install", "uninstall"))
    args = parser.parse_args()
    config_dir = Path(os.environ.get("CLAUDE_CONFIG_DIR", Path.home() / ".claude")).expanduser().resolve()
    try:
        (install if args.action == "install" else uninstall)(config_dir)
    except (OSError, ValueError) as error:
        parser.exit(1, f"error: {error}\n")
    print(f"parse-recovery {args.action} completed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
