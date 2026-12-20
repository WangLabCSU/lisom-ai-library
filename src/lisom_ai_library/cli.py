"""Team-facing commands for discovering, verifying, and installing capabilities."""

from __future__ import annotations

import argparse
import ctypes
import json
import os
import re
import shutil
import sys
import tempfile
import tomllib
from importlib import metadata
from pathlib import Path

from . import __version__
from .registry import COMPONENT_KINDS, find_root, load_catalog_components, load_modules, validate_module


def searchable_text(value: object) -> str:
    if isinstance(value, dict):
        return " ".join(searchable_text(item) for item in value.values())
    if isinstance(value, list):
        return " ".join(searchable_text(item) for item in value)
    return str(value or "")


def nonnegative_integer(value: str) -> int:
    try:
        number = int(value)
    except ValueError as error:
        raise argparse.ArgumentTypeError("must be an integer") from error
    if number < 0:
        raise argparse.ArgumentTypeError("must be non-negative")
    return number


def ignore_install_artifacts(directory: str, names: list[str]) -> set[str]:
    ignored = {"__pycache__", ".DS_Store"}
    credential_names = {
        "id_rsa", "id_dsa", "id_ecdsa", "id_ed25519", "credentials", "credentials.json",
        "token", "token.txt", "secrets.json", ".netrc", ".npmrc", ".pypirc",
    }
    credential_suffixes = (".pem", ".key", ".p12", ".pfx", ".env", ".keystore", ".jks")
    for name in names:
        if (Path(directory) / name).is_symlink():
            ignored.add(name)
        elif name in credential_names or name.casefold() in credential_names or name.casefold().endswith(credential_suffixes):
            ignored.add(name)
        elif name.startswith(".env.") and name != ".env.example":
            ignored.add(name)
    return ignored


def publish_directory(staging: Path, destination: Path) -> None:
    if os.name == "nt":
        os.rename(staging, destination)
        return
    library = ctypes.CDLL(None, use_errno=True)
    source = os.fsencode(staging)
    target = os.fsencode(destination)
    if sys.platform == "darwin":
        rename = library.renameatx_np
        rename.argtypes = [ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_char_p, ctypes.c_uint]
        rename.restype = ctypes.c_int
        result = rename(-2, source, -2, target, 0x00000004)
    elif sys.platform.startswith("linux"):
        try:
            rename = library.renameat2
        except AttributeError as error:
            raise OSError("Atomic no-overwrite directory publication requires renameat2 support") from error
        rename.argtypes = [ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_char_p, ctypes.c_uint]
        rename.restype = ctypes.c_int
        result = rename(-2, source, -2, target, 0x00000001)
    else:
        raise OSError("Atomic no-overwrite directory publication is not supported on this platform")
    if result != 0:
        error = ctypes.get_errno()
        raise OSError(error, os.strerror(error), str(destination))


def command_list(args: argparse.Namespace) -> int:
    root = find_root()
    maintained = load_modules(root)
    if args.source == "all":
        modules = list(maintained)
        for component in load_catalog_components(root):
            modules.append(component)
    else:
        modules = [module for module in maintained if module["kind"] != "mcp" or module.get("management") == "managed"]
    if args.kind:
        modules = [module for module in modules if module["kind"] == args.kind]
    if args.query:
        query = args.query.casefold()
        modules = [module for module in modules if query in searchable_text(module).casefold()]
    modules.sort(key=lambda module: (module["kind"], module["name"], module.get("repository", "")))
    total = len(modules)
    offset = max(args.offset, 0)
    limit = args.limit
    page = modules[offset:offset + limit]
    if args.json:
        print(json.dumps({"source": args.source, "total": total, "offset": offset, "limit": limit, "items": page}, ensure_ascii=False, indent=2))
        return 0
    if not page:
        if limit == 0:
            print(f"Showing 0 of {total} matches (offset {offset}); limit 0 requests metadata only.")
            return 0
        print("No matching components.")
        return 0
    for module in page:
        location = module.get("repository") or "lisom-ai-library"
        print(f"{module['kind']:9} {module['name']:34} {location}:{module.get('path', '')}")
        if module.get("key"):
            print(f"           key: {module['key']}")
    print(f"Showing {len(page)} of {total} matches (offset {offset}).")
    return 0


def command_verify(args: argparse.Namespace) -> int:
    root = find_root()
    modules = load_modules(root)
    if args.module:
        selected = {args.module}
        modules = [module for module in modules if module["name"] in selected]
        if not modules:
            errors = [f"Unknown module: {args.module}"]
            print(json.dumps({"ok": False, "modules": 0, "errors": errors}, ensure_ascii=False, indent=2))
            return 1
    errors = []
    warnings = []
    checked_parents = set()
    checked_modules = set()
    for module in modules:
        module_key = (module["kind"], module["name"])
        if module_key in checked_modules:
            continue
        checked_modules.add(module_key)
        errors.extend(validate_module(module, root))
        dependency_errors = []
        check_module_dependencies(module, dependency_errors, warnings)
        (errors if args.strict_dependencies else warnings).extend(dependency_errors)
        if module["kind"] == "skill":
            if module["name"] not in checked_parents:
                checked_parents.add(module["name"])
        elif module["kind"] == "component":
            if module["parent"] in checked_parents:
                continue
            parent = next(item for item in load_modules(root) if item["kind"] == "skill" and item["name"] == module["parent"])
            dependency_errors = []
            check_module_dependencies(parent, dependency_errors, warnings)
            (errors if args.strict_dependencies else warnings).extend(dependency_errors)
            checked_parents.add(module["parent"])
    print(json.dumps({"ok": not errors, "strict_dependencies": args.strict_dependencies, "modules": len(modules), "errors": list(dict.fromkeys(errors)), "warnings": list(dict.fromkeys(warnings))}, ensure_ascii=False, indent=2))
    return 1 if errors else 0


def check_module_dependencies(module: dict, errors: list[str], warnings: list[str]) -> None:
    dependency_errors = []
    for dependency in module.get("python_dependencies", []):
        match = re.match(r"\s*([A-Za-z0-9_.-]+)", dependency)
        distribution = match.group(1) if match else dependency
        try:
            metadata.version(distribution)
        except metadata.PackageNotFoundError:
            dependency_errors.append(f"{module['name']}: Python dependency missing or unavailable: {dependency}")
        except ValueError as error:
            dependency_errors.append(f"{module['name']}: invalid Python dependency {dependency!r}: {error}")
    commands = {
        "Chrome/Chromium": ("google-chrome", "chromium", "chromium-browser"),
        "R": ("R",),
        "SigProfilerAssignment": ("SigProfilerAssignment", "sigprofilerassignment"),
        "SSH": ("ssh",),
        "python3": ("python3",),
    }
    for requirement in module.get("external_requirements", []):
        candidates = next((values for prefix, values in commands.items() if requirement.startswith(prefix)), ())
        if requirement.startswith("Chrome/Chromium") and (
            Path("/Applications/Google Chrome.app").exists() or Path("/Applications/Chromium.app").exists()
        ):
            continue
        if candidates and not any(shutil.which(command) for command in candidates):
            dependency_errors.append(f"{module['name']}: external requirement missing: {requirement}")
        elif not candidates:
            warnings.append(f"{module['name']}: external requirement requires manual confirmation: {requirement}")
    if module["kind"] == "mcp" and module.get("command") and not shutil.which(module["command"]):
        dependency_errors.append(f"{module['name']}: MCP command missing: {module['command']}")
    errors.extend(dependency_errors)


def command_show(args: argparse.Namespace) -> int:
    if not args.module and not args.key:
        print("error: show requires a module name or --key", file=sys.stderr)
        return 2
    root = find_root()
    maintained = load_modules(root)
    candidates = load_catalog_components(root) if args.source == "all" else []
    if args.key:
        candidates = [item for item in candidates if item.get("key") == args.key]
    else:
        candidates = [item for item in candidates if item["name"] == args.module and (not args.kind or item["kind"] == args.kind)]
        candidates.extend(
            item for item in maintained
            if item["name"] == args.module and (not args.kind or item["kind"] == args.kind)
        )
    if not candidates:
        print(f"Unknown module or component: {args.module or args.key}", file=sys.stderr)
        return 1
    if len(candidates) > 1:
        print(f"Ambiguous name: {args.module}; use --kind or --key", file=sys.stderr)
        for candidate in candidates:
            print(f"{candidate['kind']}: {candidate.get('key', candidate['name'])}", file=sys.stderr)
        return 1
    module = candidates[0]
    if module is None:
        print(f"Unknown module: {args.module}", file=sys.stderr)
        return 1
    errors = [] if module.get("source_kind") == "catalog" else validate_module(module, root)
    if errors:
        print("; ".join(errors), file=sys.stderr)
        return 1
    if args.json:
        print(json.dumps(module, ensure_ascii=False, indent=2))
        return 0
    print(f"Name: {module['name']}")
    print(f"Kind: {module['kind']}")
    print(f"Version: {module['version']} ({module['maturity']})")
    print(f"Path: {module['path']}")
    if module.get("parent"):
        print(f"Parent module: {module['parent']}")
    print(f"Description: {module['description']}")
    print(f"Permissions: {', '.join(module['permissions']) or 'none declared'}")
    print(f"Entrypoints: {', '.join(module['entrypoints']) or 'configuration only'}")
    if module.get("source_kind") == "catalog":
        print("Reference only: source is not bundled, installed, executed, or validated by this library.")
    if module["kind"] == "mcp":
        print(f"Management: {module['management']}")
        print(f"Transport: {module['transport']}")
        print(f"Installable: {'yes' if module['installable'] else 'no'}")
        if module.get("host"):
            print(f"Host: {module['host']}")
        print(f"Required environment variables: {', '.join(module['required_env']) or 'none'}")
        if module.get("upstream"):
            print(f"Upstream: {module['upstream']}")
    if module.get("upstream_commit"):
        print(f"Upstream commit: {module['upstream_commit']}")
    if module.get("license"):
        print(f"License: {module['license']}")
    if module.get("license_url"):
        print(f"License URL: {module['license_url']}")
    if module.get("python_dependencies"):
        print(f"Python dependencies: {', '.join(module['python_dependencies'])}")
    if module.get("external_requirements"):
        print(f"Required externally: {', '.join(module['external_requirements'])}")
    if module.get("optional_external_requirements"):
        print(f"Optional externally: {', '.join(module['optional_external_requirements'])}")
    if module.get("url"):
        print(f"Source URL: {module['url']}")
    if module.get("key"):
        print(f"Catalog key: {module['key']}")
    if module.get("source_kind") == "catalog":
        print("Usage and pinned-copy commands: docs/EXTERNAL_SKILLS.md")
    return 0


def toml_string(value: str) -> str:
    return json.dumps(value, ensure_ascii=False)


def render_mcp_config(module: dict) -> str:
    errors = validate_module(module, find_root())
    if errors:
        raise ValueError("; ".join(errors))
    if module["kind"] != "mcp" or not module["installable"]:
        raise ValueError(f"MCP is not an installable managed module: {module['name']}")
    lines = [
        "# Merge this fragment manually into the target client's MCP configuration.",
        "# Keep credentials in environment variables; never commit resolved values.",
        "# ${NAME} placeholders require client-side expansion; otherwise resolve them locally.",
        f"[mcp_servers.{module['name']}]",
    ]
    if module["transport"] == "stdio":
        lines.append(f"command = {toml_string(module['command'])}")
        if module.get("args"):
            lines.append(f"args = [{', '.join(toml_string(argument) for argument in module['args'])}]")
    else:
        lines.append(f"url = {toml_string(module['url'])}")
    if not module.get("enabled", True):
        lines.append("enabled = false")
    for field in ("env", "http_headers"):
        values = module.get(field, {})
        if values:
            lines.extend(["", f"[mcp_servers.{module['name']}.{field}]"])
            lines.extend(f"{toml_string(key)} = {toml_string(value)}" for key, value in values.items())
    rendered = "\n".join(lines) + "\n"
    tomllib.loads(rendered)
    return rendered


def command_install_mcp(args: argparse.Namespace) -> int:
    root = find_root()
    module = next((item for item in load_modules(root) if item["name"] == args.module and item["kind"] == "mcp"), None)
    if module is None:
        print(f"Unknown MCP: {args.module}", file=sys.stderr)
        return 1
    errors = validate_module(module, root)
    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1
    if not module["installable"]:
        print(f"Reference-only MCP cannot be installed: {args.module}", file=sys.stderr)
        return 1
    rendered = render_mcp_config(module)
    target = args.target.expanduser().resolve()
    if target.exists() or target.is_symlink():
        print(f"Refusing to overwrite: {target}", file=sys.stderr)
        return 1
    created = False
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("x", encoding="utf-8") as handle:
            created = True
            handle.write(rendered)
    except FileExistsError:
        print(f"Refusing to overwrite: {target}", file=sys.stderr)
        return 1
    except OSError as error:
        if created:
            target.unlink(missing_ok=True)
        print(f"Could not write MCP fragment: {error}", file=sys.stderr)
        return 1
    print(f"Installed managed MCP fragment: {module['name']} -> {target}")
    return 0


def command_install(args: argparse.Namespace) -> int:
    root = find_root()
    all_modules = load_modules(root)
    installable_kinds = {"skill", "component", "prompt", "workflow", "agent"}
    modules = [module for module in all_modules if module["kind"] in installable_kinds]
    if args.module:
        modules = [module for module in all_modules if module["name"] == args.module and module["kind"] in installable_kinds]
        if not modules:
            print(f"Unknown installable skill, component, prompt, workflow, or agent: {args.module}", file=sys.stderr)
            return 1
    if args.all or args.module:
        pass
    elif not modules:
        return 1
    else:
        print("Specify --module NAME or --all", file=sys.stderr)
        return 2
    target = args.target.expanduser().resolve()
    installations = []
    seen = set()
    for module in modules:
        errors = validate_module(module, root)
        if errors:
            print("\n".join(errors), file=sys.stderr)
            return 1
        destination = target / module.get("parent", module["name"])
        if destination in seen:
            continue
        if destination.exists() or destination.is_symlink():
            print(f"Refusing to overwrite: {destination}", file=sys.stderr)
            return 1
        seen.add(destination)
        installations.append((module, destination))
    installed = []
    installed_identities = {}
    for module, destination in installations:
        staging_parent = None
        staging = None
        try:
            destination.parent.mkdir(parents=True, exist_ok=True)
            staging_parent = Path(tempfile.mkdtemp(prefix=".lisom-install-", dir=destination.parent))
            staging = staging_parent / "payload"
            shutil.copytree(
                root / module["path"],
                staging,
                ignore=ignore_install_artifacts,
            )
            if destination.exists() or destination.is_symlink():
                raise FileExistsError(str(destination))
            staging_fd = os.open(staging, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0))
            staging_identity = os.fstat(staging_fd)
            publish_directory(staging, destination)
            published_identity = destination.lstat()
            if (staging_identity.st_dev, staging_identity.st_ino) != (published_identity.st_dev, published_identity.st_ino):
                os.close(staging_fd)
                raise OSError(f"Published directory identity changed unexpectedly: {destination}")
        except FileExistsError:
            print(f"Refusing to overwrite: {destination}", file=sys.stderr)
            rollback_installations(installed, installed_identities)
            return 1
        except (OSError, shutil.Error):
            rollback_installations(installed, installed_identities)
            print("Installation failed; created module directories were rolled back", file=sys.stderr)
            return 1
        finally:
            if staging_parent is not None:
                shutil.rmtree(staging_parent, ignore_errors=True)
        installed.append(destination)
        installed_identities[destination] = staging_fd
        print(f"Installed {module['name']} {module['version']} -> {destination}")
        if module["kind"] == "component":
            print(f"Component entrypoints: {', '.join(module['entrypoints'])}")
        if module["kind"] == "workflow":
            print("Workflow copied for review; it was not executed.")
    for descriptor in installed_identities.values():
        os.close(descriptor)
    return 0


def rollback_installations(installed: list[Path], identities: dict) -> None:
    for partial in installed:
        try:
            current = partial.lstat()
            original = os.fstat(identities[partial])
            if (current.st_dev, current.st_ino) != (original.st_dev, original.st_ino):
                continue
            if partial.is_dir() and not partial.is_symlink():
                shutil.rmtree(partial)
        except OSError:
            continue
    for descriptor in identities.values():
        os.close(descriptor)


def command_doctor(args: argparse.Namespace) -> int:
    try:
        root = str(find_root())
    except FileNotFoundError:
        root = None
    checks = {
        "python": sys.version.split()[0],
        "root": root,
        "git": shutil.which("git"),
        "gh": shutil.which("gh"),
        "ready": root is not None,
    }
    print(json.dumps(checks, indent=2))
    return 0 if root is not None else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="lisom-ai", description=__doc__)
    parser.add_argument("--version", action="version", version=__version__)
    commands = parser.add_subparsers(dest="command", required=True)
    list_cmd = commands.add_parser("list", help="List maintained modules or all indexed components")
    list_cmd.add_argument("--json", action="store_true")
    list_cmd.add_argument("--source", choices=("maintained", "all"), default="maintained")
    list_cmd.add_argument("--kind", choices=sorted(COMPONENT_KINDS))
    list_cmd.add_argument("--query")
    list_cmd.add_argument("--limit", type=nonnegative_integer, default=100, help="Maximum items to return; 0 requests only the total.")
    list_cmd.add_argument("--offset", type=nonnegative_integer, default=0)
    list_cmd.set_defaults(func=command_list)
    verify_cmd = commands.add_parser("verify", help="Verify manifests and dependencies")
    verify_cmd.add_argument("--module")
    verify_cmd.add_argument("--strict-dependencies", action="store_true", help="Fail when declared external dependencies are missing")
    verify_cmd.set_defaults(func=command_verify)
    show_cmd = commands.add_parser("show", help="Show one module or component and its reuse boundary")
    show_cmd.add_argument("module", nargs="?")
    show_cmd.add_argument("--source", choices=("maintained", "all"), default="maintained")
    show_cmd.add_argument("--kind", choices=sorted(COMPONENT_KINDS))
    show_cmd.add_argument("--key")
    show_cmd.add_argument("--json", action="store_true")
    show_cmd.set_defaults(func=command_show)
    install_cmd = commands.add_parser("install", help="Copy a selected reusable asset without executing it")
    selection = install_cmd.add_mutually_exclusive_group(required=True)
    selection.add_argument("--module")
    selection.add_argument("--all", action="store_true")
    install_cmd.add_argument("--target", type=Path, default=Path("~/.agents/skills"))
    install_cmd.set_defaults(func=command_install)
    install_mcp_cmd = commands.add_parser("install-mcp", help="Write a managed MCP TOML fragment without modifying existing configuration")
    install_mcp_cmd.add_argument("--module", required=True)
    install_mcp_cmd.add_argument("--target", type=Path, required=True)
    install_mcp_cmd.set_defaults(func=command_install_mcp)
    doctor_cmd = commands.add_parser("doctor", help="Show environment prerequisites")
    doctor_cmd.set_defaults(func=command_doctor)
    return parser


def main() -> int:
    args = build_parser().parse_args()
    try:
        return args.func(args)
    except (FileNotFoundError, ValueError, json.JSONDecodeError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
