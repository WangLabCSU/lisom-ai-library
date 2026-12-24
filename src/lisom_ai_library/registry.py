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
MATURITY_VALUES = {"experimental", "usable-with-dependencies", "usable", "stable", "configuration-only", "reference-only"}


def find_root(start: Path | None = None) -> Path:
    configured = os.environ.get("LISOM_AI_LIBRARY_ROOT")
    if configured:
        path = Path(configured).expanduser().resolve()
        if (path / "catalog").is_dir() and (path / "skills").is_dir():
            return path
        raise FileNotFoundError(f"LISOM_AI_LIBRARY_ROOT is not a complete library checkout: {path}")
    start = start or Path(__file__).resolve()
    for parent in (start, *start.parents):
        if (parent / "catalog").is_dir() and (parent / "skills").is_dir():
            return parent
    raise FileNotFoundError("Cannot locate lisom-ai-library root; set LISOM_AI_LIBRARY_ROOT to a library checkout")


def load_modules(root: Path | None = None) -> list[dict]:
    root = find_root() if root is None else root
    modules = []
    for manifest_path in sorted((root / "skills").glob("*/library.json")):
        try:
            module = json.loads(manifest_path.read_text())
        except (json.JSONDecodeError, UnicodeError) as error:
            raise ValueError(f"Invalid module JSON in {manifest_path}: {error}") from error
        if not isinstance(module, dict):
            raise ValueError(f"Module manifest must be an object: {manifest_path}")
        components = module.get("components", [])
        if not isinstance(components, list) or not all(isinstance(component, dict) for component in components):
            raise ValueError(f"Module components must be an array of objects: {manifest_path}")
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
        try:
            module = json.loads(manifest_path.read_text())
        except (json.JSONDecodeError, UnicodeError) as error:
            raise ValueError(f"Invalid module JSON in {manifest_path}: {error}") from error
        if not isinstance(module, dict):
            raise ValueError(f"Module manifest must be an object: {manifest_path}")
        module["manifest"] = str(manifest_path.relative_to(root))
        module["path"] = str(manifest_path.parent.relative_to(root))
        module.setdefault("kind", "prompt")
        if module["kind"] not in {"prompt", "workflow", "agent"}:
            raise ValueError(f"Unsupported prompt asset kind in {manifest_path}: {module['kind']}")
        modules.append(module)
    mcp_path = root / "mcp" / "catalog.json"
    if mcp_path.exists():
        try:
            mcp_catalog = json.loads(mcp_path.read_text())
        except (json.JSONDecodeError, UnicodeError) as error:
            raise ValueError(f"Invalid MCP catalog JSON in {mcp_path}: {error}") from error
        if not isinstance(mcp_catalog, dict) or not isinstance(mcp_catalog.get("servers", []), list) or not all(
            isinstance(server, dict) for server in mcp_catalog.get("servers", [])
        ):
            raise ValueError("mcp/catalog.json must contain an object with a servers array")
        for server in mcp_catalog.get("servers", []):
            for field in ("name", "transport"):
                if not isinstance(server.get(field), str) or not server[field]:
                    raise ValueError(f"MCP catalog entry requires non-empty {field}")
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
    try:
        items = json.loads(catalog_path.read_text())
    except (json.JSONDecodeError, UnicodeError) as error:
        raise ValueError(f"Invalid catalog JSON in {catalog_path}: {error}") from error
    if not isinstance(items, list):
        raise ValueError("catalog/ai_components.json must contain a JSON array")
    components = []
    for index, item in enumerate(items):
        if not isinstance(item, dict):
            raise ValueError(f"catalog/ai_components.json item {index} must be an object")
        for field in ("key", "repository", "url"):
            if not isinstance(item.get(field), str) or not item[field].strip():
                raise ValueError(f"catalog/ai_components.json item {index} {field} must be non-empty text")
        for field in ("description", "license", "license_url"):
            if not isinstance(item.get(field), str) or not item[field].strip():
                raise ValueError(f"catalog/ai_components.json item {index} {field} must be non-empty text")
        if not re.fullmatch(r"https://github\.com/[^\s]+", item["license_url"]):
            raise ValueError(f"catalog/ai_components.json item {index} license_url must be a GitHub URL")
        if not NAME_PATTERN.fullmatch(item["key"]):
            raise ValueError(f"catalog/ai_components.json item {index} has invalid key: {item['key']!r}")
        repository = item["repository"]
        if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repository):
            raise ValueError(f"catalog/ai_components.json item {index} repository must be owner/repo")
        if not re.fullmatch(r"https://github\.com/[^\s]+", item["url"]):
            raise ValueError(f"catalog/ai_components.json item {index} url must be a GitHub URL")
        source_path = item["url"].removeprefix(f"https://github.com/{repository}/")
        if source_path == item["url"]:
            raise ValueError(f"catalog/ai_components.json item {index} url must match repository")
        source_path = source_path.split("?", 1)[0]
        url_parts = source_path.split("/")
        if url_parts[0] not in {"tree", "blob"} or len(url_parts) < 2 or not url_parts[1]:
            raise ValueError(f"catalog/ai_components.json item {index} url must identify a repository path")
        kind = item.get("type")
        if kind not in COMPONENT_KINDS:
            raise ValueError(f"catalog/ai_components.json item {index} has invalid type: {kind!r}")
        path_value = item.get("path")
        if not isinstance(path_value, str) or not path_value:
            raise ValueError(f"catalog/ai_components.json item {index} path must be non-empty text")
        path = Path(path_value)
        if not is_safe_relative_path(path_value):
            raise ValueError(f"catalog/ai_components.json item {index} path must be a safe relative path")
        commit = item.get("upstream_commit")
        if commit is not None and (not isinstance(commit, str) or not re.fullmatch(r"[0-9a-f]{40}", commit)):
            raise ValueError(f"catalog/ai_components.json item {index} upstream_commit must be a full Git SHA")
        for field in ("tasks",):
            if field in item and not isinstance(item[field], list):
                raise ValueError(f"catalog/ai_components.json item {index} {field} must be an array")
        if "collection" in item and not isinstance(item["collection"], str):
            raise ValueError(f"catalog/ai_components.json item {index} collection must be text")
        if "reviewed_at" in item and not isinstance(item["reviewed_at"], str):
            raise ValueError(f"catalog/ai_components.json item {index} reviewed_at must be text")
        if kind == "skill" and path.name != "SKILL.md":
            raise ValueError(f"catalog/ai_components.json item {index} skill path must end in SKILL.md")
        maturity = item.get("maturity", "reference-only")
        if maturity != "reference-only":
            raise ValueError(f"catalog/ai_components.json item {index} maturity must be reference-only")
        if item.get("upstream_commit") and url_parts[1] != item["upstream_commit"]:
            raise ValueError(f"catalog/ai_components.json item {index} url must match upstream_commit")
        parent_dir = str(path.parent)
        source_directory = "" if parent_dir == "." else parent_dir
        if source_directory and f"/{source_directory}" not in item["url"]:
            raise ValueError(f"catalog/ai_components.json item {index} url must match upstream path")
        if kind == "skill":
            name = path.parent.name or repository.rsplit("/", 1)[-1].lower()
        elif path.name in {"AGENTS.md", "CLAUDE.md"}:
            repository = item.get("repository")
            if not isinstance(repository, str) or not repository.strip():
                raise ValueError(f"catalog/ai_components.json item {index} repository must be non-empty text")
            name = repository.rsplit("/", 1)[-1]
        else:
            name = path.stem
        if not name:
            raise ValueError(f"catalog/ai_components.json item {index} has an empty name")
        components.append(
            {
                **item,
                "name": name,
                "kind": kind,
                "version": item.get("version", "reference"),
                "maturity": maturity,
                "permissions": ["network", "process", "filesystem"],
                "entrypoints": [path_value],
                "installable": False,
                "manifest": "catalog/ai_components.json",
                "source_kind": "catalog",
            }
        )
    keys = [component["key"] for component in components]
    if len(keys) != len(set(keys)):
        raise ValueError("catalog/ai_components.json keys must be unique")
    return components


def is_safe_relative_path(value: object) -> bool:
    if not isinstance(value, str) or not value:
        return False
    path = Path(value)
    return not path.is_absolute() and ".." not in path.parts


def validate_module(module: dict, root: Path) -> list[str]:
    errors = []
    if not isinstance(module, dict):
        return ["module must be an object"]
    missing = REQUIRED_FIELDS - module.keys()
    if missing:
        errors.append(f"{module.get('name', 'unknown')}: missing {sorted(missing)}")
        return errors
    if module["kind"] == "mcp":
        return validate_mcp_module(module)
    name = module["name"]
    if module.get("kind") not in {"skill", "component", "prompt", "workflow", "agent"}:
        errors.append(f"{name}: unsupported module kind {module.get('kind')!r}")
    if not isinstance(module.get("maturity"), str) or module["maturity"] not in MATURITY_VALUES:
        errors.append(f"{name}: invalid maturity {module.get('maturity')!r}")
    for field in ("python_dependencies", "external_requirements", "optional_external_requirements"):
        value = module.get(field, [])
        if not isinstance(value, list) or not all(isinstance(item, str) and item.strip() for item in value):
            errors.append(f"{name}: {field} must be a string list")
    if "license" in module and (not isinstance(module["license"], str) or not module["license"].strip()):
        errors.append(f"{name}: license must be non-empty text")
    if module["kind"] == "component":
        if not isinstance(module.get("parent"), str) or not NAME_PATTERN.fullmatch(module["parent"]):
            errors.append(f"{name}: component parent must be a valid module name")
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
        if not is_safe_relative_path(module["path"]):
            errors.append(f"{name}: path must be a safe relative path")
            return errors
        skill_dir = root / module["path"]
        if module["kind"] in {"skill", "component"} and not (skill_dir / "SKILL.md").is_file():
            errors.append(f"{module['name']}: SKILL.md missing")
        try:
            resolved_dir = skill_dir.resolve()
            resolved_dir.relative_to(root.resolve())
        except (OSError, ValueError):
            errors.append(f"{name}: module path must stay inside the library root")
            return errors
        if any(parent.is_symlink() for parent in (skill_dir, *skill_dir.parents) if parent.is_relative_to(root)):
            errors.append(f"{name}: module path must not be a symlink")
            return errors
        for entrypoint in module["entrypoints"]:
            entrypoint_path = skill_dir / entrypoint
            if entrypoint_path.is_symlink() or any(parent.is_symlink() for parent in entrypoint_path.parents if parent != skill_dir and parent.is_relative_to(skill_dir)):
                errors.append(f"{name}: entrypoint must not traverse a symlink: {entrypoint}")
                continue
            try:
                entrypoint_path.resolve().relative_to(resolved_dir)
            except (OSError, ValueError):
                errors.append(f"{name}: entrypoint must stay inside the module directory: {entrypoint}")
                continue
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
