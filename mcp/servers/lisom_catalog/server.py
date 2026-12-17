"""Read-only stdio MCP server for discovering lisom-ai-library assets."""

from __future__ import annotations

import json
import io
import os
import sys
from pathlib import Path


SERVER_ROOT = Path(__file__).resolve()
for parent in SERVER_ROOT.parents:
    if (parent / "catalog").is_dir() and (parent / "skills").is_dir():
        SERVER_ROOT = parent
        break
configured_root = os.environ.get("LISOM_AI_LIBRARY_ROOT")
if configured_root:
    SERVER_ROOT = Path(configured_root).expanduser().resolve()
source_path = str(SERVER_ROOT / "src")
if source_path not in sys.path:
    sys.path.insert(0, source_path)

from lisom_ai_library.registry import COMPONENT_KINDS, find_root, load_catalog_components, load_modules


PROTOCOL_VERSION = "2024-11-05"
SUPPORTED_PROTOCOL_VERSIONS = ("2024-11-05",)
TOOLS = [
    {
        "name": "lisom_search",
        "description": "Search maintained modules and indexed repository components by text and kind.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Case-insensitive search text."},
                "kind": {"type": "string", "enum": sorted(COMPONENT_KINDS)},
                "limit": {"type": "integer", "minimum": 1, "maximum": 100, "default": 20},
            },
            "required": ["query"],
        },
    },
    {
        "name": "lisom_show",
        "description": "Show the location and reuse metadata for one uniquely named module or component.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "name": {"type": "string"},
                "kind": {"type": "string", "enum": sorted(COMPONENT_KINDS)},
                "key": {"type": "string", "description": "Exact catalog key; takes precedence over name."},
            },
            "required": [],
            "anyOf": [{"required": ["name"]}, {"required": ["key"]}],
        },
    },
]


def text_result(payload: object, is_error: bool = False) -> dict:
    return {"content": [{"type": "text", "text": json.dumps(payload, ensure_ascii=False, indent=2)}], "isError": is_error}


def all_assets(root: Path) -> list[dict]:
    return load_modules(root) + sorted(load_catalog_components(root), key=lambda item: (item["name"], item["kind"], item.get("repository", "")))


def search_assets(root: Path, arguments: dict) -> dict:
    query = arguments.get("query")
    if not isinstance(query, str) or not query.strip():
        raise ValueError("query must be non-empty text")
    kind = arguments.get("kind")
    if kind is not None and kind not in COMPONENT_KINDS:
        raise ValueError(f"kind must be one of {sorted(COMPONENT_KINDS)}")
    limit = arguments.get("limit", 20)
    if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 100:
        raise ValueError("limit must be an integer from 1 to 100")
    needle = query.casefold()
    matches = [
        item for item in all_assets(root)
        if (kind is None or item["kind"] == kind) and needle in json.dumps(item, ensure_ascii=False).casefold()
    ]
    return {"total": len(matches), "items": matches[:limit]}


def show_asset(root: Path, arguments: dict) -> dict:
    key = arguments.get("key")
    if key is not None:
        if not isinstance(key, str) or not key.strip():
            raise ValueError("key must be non-empty text")
        matches = [item for item in all_assets(root) if item.get("key") == key]
        if not matches:
            raise ValueError(f"Unknown catalog key: {key}")
        return matches[0]
    name = arguments.get("name")
    if not isinstance(name, str) or not name.strip():
        raise ValueError("name must be non-empty text")
    kind = arguments.get("kind")
    matches = [item for item in all_assets(root) if item["name"] == name and (kind is None or item["kind"] == kind)]
    if not matches:
        raise ValueError(f"Unknown asset: {name}")
    if len(matches) > 1:
        raise ValueError(f"Asset name is ambiguous; specify kind or key: {name}; candidates: {[item.get('key', item['name']) for item in matches]}")
    return matches[0]


def handle_request(request: object, root: Path) -> dict | None:
    if not isinstance(request, dict) or request.get("jsonrpc") != "2.0":
        return {"jsonrpc": "2.0", "id": None, "error": {"code": -32600, "message": "Invalid Request"}}
    request_id = request.get("id")
    method = request.get("method")
    if request_id is None:
        return None
    if method == "initialize":
        params = request.get("params", {})
        requested_version = params.get("protocolVersion") if isinstance(params, dict) else None
        protocol_version = requested_version if requested_version in SUPPORTED_PROTOCOL_VERSIONS else PROTOCOL_VERSION
        return {
            "jsonrpc": "2.0", "id": request_id,
            "result": {
                "protocolVersion": protocol_version,
                "capabilities": {"tools": {"listChanged": False}},
                "serverInfo": {"name": "lisom-catalog", "version": "0.1.0"},
                "instructions": "Use lisom_search to discover assets and lisom_show to inspect one asset. Read-only; no configuration changes.",
            },
        }
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": request_id, "result": {"tools": TOOLS}}
    if method == "tools/call":
        params = request.get("params", {})
        if not isinstance(params, dict) or not isinstance(params.get("name"), str):
            return {"jsonrpc": "2.0", "id": request_id, "error": {"code": -32602, "message": "Invalid tools/call params"}}
        arguments = params.get("arguments", {})
        if not isinstance(arguments, dict):
            return {"jsonrpc": "2.0", "id": request_id, "error": {"code": -32602, "message": "arguments must be an object"}}
        handlers = {"lisom_search": search_assets, "lisom_show": show_asset}
        handler = handlers.get(params["name"])
        if handler is None:
            return {"jsonrpc": "2.0", "id": request_id, "error": {"code": -32602, "message": "Unknown tool"}}
        try:
            return {"jsonrpc": "2.0", "id": request_id, "result": text_result(handler(root, arguments))}
        except (ValueError, OSError, json.JSONDecodeError) as error:
            return {"jsonrpc": "2.0", "id": request_id, "result": text_result({"error": str(error)}, is_error=True)}
    return {"jsonrpc": "2.0", "id": request_id, "error": {"code": -32601, "message": "Method not found"}}


def write_response(stdout, response: dict, framed: bool) -> None:
    payload = json.dumps(response, ensure_ascii=False)
    if framed:
        encoded = payload.encode("utf-8")
        output = getattr(stdout, "buffer", stdout)
        if isinstance(output, (io.BytesIO, io.BufferedWriter)):
            output.write(f"Content-Length: {len(encoded)}\r\nContent-Type: application/json\r\n\r\n".encode("ascii") + encoded)
        else:
            output.write(f"Content-Length: {len(encoded)}\r\nContent-Type: application/json\r\n\r\n{payload}")
    else:
        stdout.write(payload + "\n")
    stdout.flush()


def serve(stdin=None, stdout=None, root: Path | None = None) -> int:
    stdin = stdin or sys.stdin
    stdout = stdout or sys.stdout
    read_stream = getattr(stdin, "buffer", stdin)
    root = root or find_root()
    while True:
        line = read_stream.readline()
        if not line:
            break
        if not line.strip():
            continue
        if isinstance(line, bytes):
            try:
                line = line.decode("utf-8")
            except UnicodeDecodeError:
                write_response(stdout, {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Parse error"}}, framed=False)
                continue
        if line.lower().startswith("content-length:"):
            try:
                length = int(line.split(":", 1)[1].strip())
                if length < 0:
                    raise ValueError
            except ValueError:
                response = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Invalid Content-Length"}}
            else:
                while True:
                    header = read_stream.readline()
                    if not header or header in {b"\r\n", b"\n", "\r\n", "\n"}:
                        break
                payload = read_stream.read(length)
                if len(payload) != length:
                    write_response(stdout, {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Incomplete Content-Length payload"}}, framed=True)
                    continue
                try:
                    line = payload.decode("utf-8") if isinstance(payload, bytes) else payload
                except UnicodeDecodeError:
                    write_response(stdout, {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Parse error"}}, framed=True)
                    continue
                response = None
            if response is None:
                try:
                    response = handle_request(json.loads(line), root)
                except (json.JSONDecodeError, UnicodeDecodeError):
                    response = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Parse error"}}
            if response is not None:
                write_response(stdout, response, framed=True)
            continue
        try:
            response = handle_request(json.loads(line), root)
        except json.JSONDecodeError:
            response = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Parse error"}}
        if response is not None:
            write_response(stdout, response, framed=False)
    return 0


if __name__ == "__main__":
    raise SystemExit(serve())
