"""Discover versioned modules without importing optional capability dependencies."""

from __future__ import annotations

import json
import os
import re
from pathlib import Path


REQUIRED_FIELDS = {"name", "version", "maturity", "description", "permissions", "entrypoints"}
NAME_PATTERN = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
VERSION_PATTERN = re.compile(r"\d+\.\d+\.\d+(?:[-+][0-9A-Za-z.-]+)?")
ENV_PLACEHOLDER = re.compile(r"\$\{([A-Z_][A-Z0-9_]*)\}")
ENV_NAME_PATTERN = re.compile(r"[A-Z_][A-Z0-9_]*")
LOCAL_ABSOLUTE_PATH = re.compile(r"(?:^|[\s\"'=])/(?:Users|home|Applications|tmp)/")
COMPONENT_KINDS = {"skill", "component", "mcp", "agent", "prompt", "workflow", "notebook"}


def find_root(start: Path | None = None) -> Path:
    configured = os.environ.get("LISOM_AI_LIBRARY_ROOT")
    if configured:
        path = Path(configured).expanduser().resolve()
        if (path / "catalog").is_dir() and (path / "skills").is_dir():
            return path
    start = start or Path(__file__).resolve()
    for parent in (start, *start.parents):
        if (parent / "catalog").is_dir() and (parent / "skills").is_dir():
            return parent
    raise FileNotFoundError("Cannot locate lisom-ai-library root; set LISOM_AI_LIBRARY_ROOT to a library checkout")


def load_modules(root: Path | None = None) -> list[dict]:
    root = find_root() if root is None else root
    modules = []
    for manifest_path in sorted((root / "skills").glob("*/library.json")):
        module = json.loads(manifest_path.read_text())
        module["manifest"] = str(manifest_path.relative_to(root))
        module["path"] = str(manifest_path.parent.relative_to(root))
        module["kind"] = "skill"
        modules.append(module)
        for component in module.get("components", []):
            modules.append(
                {
                    **component,
                    "version": module["version"],
                    "maturity": module["maturity"],
                    "kind": "component",
                    "parent": module["name"],
                    "path": module["path"],
                    "manifest": module["manifest"],
                }
            )
        module["components"] = [
            {
                **component,
                "version": module["version"],
                "maturity": module["maturity"],
                "kind": "component",
                "parent": module["name"],
                "path": module["path"],
                "manifest": module["manifest"],
            }
            for component in module.get("components", [])
        ]
    for manifest_path in sorted((root / "prompts").glob("*/library.json")):
        module = json.loads(manifest_path.read_text())
        module["manifest"] = str(manifest_path.relative_to(root))
        module["path"] = str(manifest_path.parent.relative_to(root))
        module.setdefault("kind", "prompt")
        if module["kind"] not in {"prompt", "workflow", "agent"}:
            raise ValueError(f"Unsupported prompt asset kind in {manifest_path}: {module['kind']}")
        modules.append(module)
    mcp_path = root / "mcp" / "catalog.json"
    if mcp_path.exists():
        for server in json.loads(mcp_path.read_text()).get("servers", []):
            management = server.get("management", "managed")
            installable = server.get("installable", management == "managed")
            modules.append(
                {
                    "name": server["name"],
                    "version": server.get("version", "0.1.0" if management == "managed" else "external"),
                    "maturity": server.get("maturity", "stable" if management == "managed" else "configuration-only"),
                    "description": server.get("description", f"MCP {server['transport']} server"),
                    "permissions": server.get("permissions", ["network"] if server["transport"] == "http" else ["process"]),
                    "entrypoints": [],
                    "kind": "mcp",
                    "path": "mcp/config.example.toml" if management == "managed" else "mcp/catalog.json",
                    "manifest": "mcp/catalog.json",
                    "management": management,
                    "installable": installable,
                    "transport": server["transport"],
                    "command": server.get("command"),
                    "args": server.get("args", []),
                    "url": server.get("url"),
                    "env": server.get("env", {}),
                    "http_headers": server.get("http_headers", {}),
                    "required_env": server.get("required_env", []),
                    "host": server.get("host"),
                    "enabled": server.get("enabled", True),
                    "upstream": server.get("upstream"),
                }
            )
    names = [module["name"] for module in modules]
    duplicates = sorted({name for name in names if names.count(name) > 1})
    if duplicates:
        raise ValueError(f"Duplicate module/component names: {', '.join(duplicates)}")
    return modules


def load_catalog_components(root: Path | None = None) -> list[dict]:
    root = find_root() if root is None else root
    catalog_path = root / "catalog" / "ai_components.json"
    if not catalog_path.exists():
        return []
    components = []
    for item in json.loads(catalog_path.read_text()):
        kind = item.get("type")
        if kind not in COMPONENT_KINDS:
            continue
        path = Path(item.get("path", ""))
        if kind == "skill":
            name = path.parent.name
        elif path.name in {"AGENTS.md", "CLAUDE.md"}:
            name = item.get("repository", "catalog").rsplit("/", 1)[-1]
        else:
            name = path.stem
        components.append(
            {
                **item,
                "name": name,
                "kind": kind,
                "version": item.get("version", "reference"),
                "maturity": item.get("maturity", "reference-only"),
                "manifest": "catalog/ai_components.json",
                "source_kind": "catalog",
            }
        )
    return components


def is_safe_relative_path(value: object) -> bool:
    if not isinstance(value, str) or not value:
        return False
    path = Path(value)
    return not path.is_absolute() and ".." not in path.parts


def validate_module(module: dict, root: Path) -> list[str]:
    errors = []
    missing = REQUIRED_FIELDS - module.keys()
    if missing:
        errors.append(f"{module.get('name', 'unknown')}: missing {sorted(missing)}")
        return errors
    if module["kind"] == "mcp":
        return validate_mcp_module(module)
    name = module["name"]
    if not isinstance(name, str) or not NAME_PATTERN.fullmatch(name):
        errors.append(f"Invalid module name: {name!r}")
    if not isinstance(module["version"], str) or not VERSION_PATTERN.fullmatch(module["version"]):
        errors.append(f"{name}: version must be semantic: {module['version']!r}")
    if not isinstance(module["description"], str) or not module["description"].strip():
        errors.append(f"{name}: description must be non-empty text")
    if not isinstance(module["permissions"], list) or not all(isinstance(item, str) for item in module["permissions"]):
        errors.append(f"{name}: permissions must be a string list")
    if not isinstance(module["entrypoints"], list) or not module["entrypoints"]:
        errors.append(f"{name}: entrypoints must be a non-empty string list")
        return errors
    if not all(is_safe_relative_path(item) for item in module["entrypoints"]):
        errors.append(f"{name}: entrypoints must be safe relative paths")
        return errors
    if module["kind"] in {"skill", "component", "prompt", "workflow", "agent"}:
        skill_dir = root / module["path"]
        if not is_safe_relative_path(module["path"]):
            errors.append(f"{name}: path must be a safe relative path")
            return errors
        if module["kind"] in {"skill", "component"} and not (skill_dir / "SKILL.md").is_file():
            errors.append(f"{module['name']}: SKILL.md missing")
        for entrypoint in module["entrypoints"]:
            entrypoint_path = skill_dir / entrypoint
            if not entrypoint_path.is_file():
                errors.append(f"{name}: entrypoint missing: {entrypoint}")
            elif entrypoint_path.suffix == ".py":
                try:
                    compile(entrypoint_path.read_text(), str(entrypoint_path), "exec")
                except (SyntaxError, UnicodeError) as error:
                    errors.append(f"{name}: invalid Python entrypoint {entrypoint}: {error}")
    return errors


def validate_mcp_module(module: dict) -> list[str]:
    errors = []
    name = module.get("name", "unknown")
    if not isinstance(name, str) or not NAME_PATTERN.fullmatch(name):
        errors.append(f"Invalid MCP name: {name!r}")
    management = module.get("management")
    if management not in {"managed", "reference"}:
        errors.append(f"{name}: management must be managed or reference")
    if management == "managed":
        version = module.get("version")
        if not isinstance(version, str) or not VERSION_PATTERN.fullmatch(version):
            errors.append(f"{name}: managed MCP version must be semantic: {version!r}")
        if module.get("installable") is not True:
            errors.append(f"{name}: managed MCP must be installable")
    elif management == "reference" and module.get("installable") is not False:
        errors.append(f"{name}: reference MCP must not be installable")
    if not isinstance(module.get("description"), str) or not module["description"].strip():
        errors.append(f"{name}: description must be non-empty text")
    transport = module.get("transport")
    if transport not in {"stdio", "http"}:
        errors.append(f"{name}: transport must be stdio or http")
        return errors
    command = module.get("command")
    url = module.get("url")
    if transport == "stdio":
        if command is not None and (
            not isinstance(command, str) or not command.strip() or Path(command).is_absolute() or LOCAL_ABSOLUTE_PATH.search(command)
        ):
            errors.append(f"{name}: stdio command must be a portable non-absolute executable")
        if command is None and management == "managed":
            errors.append(f"{name}: managed stdio MCP requires a command")
        if url is not None:
            errors.append(f"{name}: stdio transport must not define url")
    else:
        if url is not None and (
            not isinstance(url, str)
            or not (re.fullmatch(r"https?://[^\s]+", url) or ENV_PLACEHOLDER.fullmatch(url))
        ):
            errors.append(f"{name}: HTTP transport requires an HTTP(S) url")
        if url is None and management == "managed":
            errors.append(f"{name}: managed HTTP MCP requires a url")
        if command is not None:
            errors.append(f"{name}: HTTP transport must not define command")
    arguments = module.get("args")
    if not isinstance(arguments, list) or not all(isinstance(argument, str) for argument in arguments):
        errors.append(f"{name}: args must be a string list")
    for field in ("env", "http_headers"):
        values = module.get(field)
        if not isinstance(values, dict) or not all(
            isinstance(key, str)
            and key
            and isinstance(value, str)
            and (ENV_PLACEHOLDER.fullmatch(value) or (field == "http_headers" and key.casefold() == "authorization" and ENV_PLACEHOLDER.fullmatch(value.removeprefix("Bearer "))))
            for key, value in values.items()
        ):
            errors.append(f"{name}: {field} values must be full environment placeholders")
    required_env = module.get("required_env")
    if not isinstance(required_env, list) or not all(
        isinstance(variable, str) and ENV_NAME_PATTERN.fullmatch(variable) for variable in required_env
    ):
        errors.append(f"{name}: required_env must be a list of environment variable names")
    if not isinstance(module.get("permissions"), list) or not all(isinstance(item, str) for item in module["permissions"]):
        errors.append(f"{name}: permissions must be a string list")
    if management == "managed":
        serialized = json.dumps({key: module.get(key) for key in ("command", "args", "url", "env", "http_headers")})
        if LOCAL_ABSOLUTE_PATH.search(serialized):
            errors.append(f"{name}: managed MCP configuration must not contain host absolute paths")
    return errors
