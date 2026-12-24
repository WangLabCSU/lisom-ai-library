import importlib.util
import io
import json
import os
import subprocess
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from lisom_ai_library.cli import render_mcp_config
from lisom_ai_library.registry import load_catalog_components, load_modules, validate_module


SPEC = importlib.util.spec_from_file_location("lisom_catalog_server", ROOT / "mcp" / "servers" / "lisom_catalog" / "server.py")
server = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(server)


def cli(*arguments: str) -> subprocess.CompletedProcess:
    environment = {**os.environ, "PYTHONPATH": str(ROOT / "src"), "LISOM_AI_LIBRARY_ROOT": str(ROOT)}
    return subprocess.run(
        [sys.executable, "-m", "lisom_ai_library", *arguments],
        capture_output=True,
        text=True,
        env=environment,
        timeout=20,
    )


class MCPTests(unittest.TestCase):
    def test_managed_and_reference_mcps_are_separated_and_valid(self):
        modules = [module for module in load_modules(ROOT) if module["kind"] == "mcp"]
        managed = {module["name"] for module in modules if module["management"] == "managed"}
        reference = {module["name"] for module in modules if module["management"] == "reference"}
        self.assertEqual(managed, {"lisom-catalog", "filesystem", "remote-http", "craft-anything"})
        self.assertIn("websearch", reference)
        for module in modules:
            self.assertEqual(validate_module(module, ROOT), [], module["name"])
            self.assertEqual(module["installable"], module["management"] == "managed")

    def test_catalog_and_example_have_no_host_details_or_credentials(self):
        text = (ROOT / "mcp" / "catalog.json").read_text() + (ROOT / "mcp" / "config.example.toml").read_text()
        for forbidden in ("/Users/", "127.0.0.1", "Bearer secret", "{{SECRET_"):
            self.assertNotIn(forbidden, text)
        tomllib.loads((ROOT / "mcp" / "config.example.toml").read_text())

    def test_filesystem_example_matches_pinned_catalog_package(self):
        example = tomllib.loads((ROOT / "mcp" / "config.example.toml").read_text())
        catalog = json.loads((ROOT / "mcp" / "catalog.json").read_text())
        package = next(server for server in catalog["servers"] if server["name"] == "filesystem")
        self.assertEqual(example["mcp_servers"]["filesystem"]["args"], package["args"])

    def test_managed_templates_render_toml_and_preserve_placeholders(self):
        modules = {module["name"]: module for module in load_modules(ROOT) if module["kind"] == "mcp"}
        filesystem = render_mcp_config(modules["filesystem"])
        parsed = tomllib.loads(filesystem)
        self.assertEqual(parsed["mcp_servers"]["filesystem"]["args"][-1], "${LISOM_MCP_ROOT}")
        remote = render_mcp_config(modules["remote-http"])
        parsed = tomllib.loads(remote)
        self.assertEqual(parsed["mcp_servers"]["remote-http"]["url"], "${LISOM_MCP_URL}")
        self.assertEqual(parsed["mcp_servers"]["remote-http"]["http_headers"]["Authorization"], "Bearer ${LISOM_MCP_TOKEN}")

    def test_validation_rejects_nonportable_or_literal_secret_configuration(self):
        modules = {module["name"]: module for module in load_modules(ROOT) if module["kind"] == "mcp"}
        absolute = {**modules["filesystem"], "command": "/usr/local/bin/server"}
        self.assertTrue(any("non-absolute" in error for error in validate_module(absolute, ROOT)))
        literal = {**modules["remote-http"], "http_headers": {"Authorization": "Bearer literal-secret"}}
        self.assertTrue(any("placeholders" in error for error in validate_module(literal, ROOT)))
        reference = {**modules["websearch"], "installable": True}
        self.assertTrue(any("must not be installable" in error for error in validate_module(reference, ROOT)))

    def test_install_mcp_writes_new_fragment_and_refuses_overwrite(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "nested" / "filesystem.toml"
            first = cli("install-mcp", "--module", "filesystem", "--target", str(target))
            self.assertEqual(first.returncode, 0, first.stderr)
            self.assertIn("${LISOM_MCP_ROOT}", tomllib.loads(target.read_text())["mcp_servers"]["filesystem"]["args"])
            original = target.read_text()
            second = cli("install-mcp", "--module", "filesystem", "--target", str(target))
            self.assertNotEqual(second.returncode, 0)
            self.assertIn("Refusing to overwrite", second.stderr)
            self.assertEqual(target.read_text(), original)

    def test_reference_mcp_cannot_be_installed(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "reference.toml"
            result = cli("install-mcp", "--module", "websearch", "--target", str(target))
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("Reference-only", result.stderr)
            self.assertFalse(target.exists())

    def test_mcp_show_displays_management_and_environment(self):
        result = cli("show", "filesystem")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Management: managed", result.stdout)
        self.assertIn("Transport: stdio", result.stdout)
        self.assertIn("Required environment variables: LISOM_MCP_ROOT", result.stdout)

    def test_protocol_initialize_list_search_show_and_errors(self):
        requests = [
            {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}},
            {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
            {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "lisom_search", "arguments": {"query": "pubmed", "kind": "component", "limit": 2}}},
            {"jsonrpc": "2.0", "id": 4, "method": "tools/call", "params": {"name": "lisom_show", "arguments": {"name": "pubmed-search", "kind": "component"}}},
            {"jsonrpc": "2.0", "id": 5, "method": "tools/call", "params": {"name": "lisom_show", "arguments": {"name": "not-present"}}},
            {"jsonrpc": "2.0", "id": 6, "method": "unknown"},
            {"jsonrpc": "2.0", "method": "notifications/initialized"},
        ]
        output = io.StringIO()
        self.assertEqual(server.serve(io.StringIO("\n".join(json.dumps(request) for request in requests) + "\n"), output, ROOT), 0)
        responses = [json.loads(line) for line in output.getvalue().splitlines()]
        self.assertEqual(len(responses), 6)
        self.assertEqual(responses[0]["result"]["serverInfo"]["name"], "lisom-catalog")
        self.assertEqual({tool["name"] for tool in responses[1]["result"]["tools"]}, {"lisom_search", "lisom_show"})
        search = json.loads(responses[2]["result"]["content"][0]["text"])
        self.assertGreaterEqual(search["total"], 1)
        self.assertEqual(search["items"][0]["name"], "pubmed-search")
        shown = json.loads(responses[3]["result"]["content"][0]["text"])
        self.assertEqual(shown["name"], "pubmed-search")
        self.assertTrue(responses[4]["result"]["isError"])
        self.assertEqual(responses[5]["error"]["code"], -32601)

    def test_server_runs_as_independent_stdio_process(self):
        request = {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": "lisom_search", "arguments": {"query": "pdf-evidence", "kind": "component", "limit": 1}}}
        result = subprocess.run(
            [sys.executable, str(ROOT / "mcp" / "servers" / "lisom_catalog" / "server.py")],
            input=json.dumps(request) + "\n",
            capture_output=True,
            text=True,
            env={**os.environ, "LISOM_AI_LIBRARY_ROOT": str(ROOT)},
            timeout=10,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        response = json.loads(result.stdout)
        payload = json.loads(response["result"]["content"][0]["text"])
        self.assertEqual(payload["items"][0]["name"], "pdf-evidence-extractor")

    def test_protocol_accepts_content_length_framing(self):
        request = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "tools/list"}).encode()
        framed = f"Content-Length: {len(request)}\r\n\r\n".encode() + request
        output = io.StringIO()
        self.assertEqual(server.serve(io.BytesIO(framed), output, ROOT), 0)
        header, payload = output.getvalue().split("\r\n\r\n", 1)
        self.assertIn(f"Content-Length: {len(payload.encode('utf-8'))}", header)
        response = json.loads(payload)
        self.assertEqual(response["id"], 1)
        self.assertEqual(len(response["result"]["tools"]), 2)

    def test_initialize_negotiates_supported_and_falls_back_for_newer_version(self):
        requests = [
            {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2024-11-05"}},
            {"jsonrpc": "2.0", "id": 2, "method": "initialize", "params": {"protocolVersion": "2099-01-01"}},
        ]
        output = io.StringIO()
        server.serve(io.StringIO("\n".join(json.dumps(request) for request in requests) + "\n"), output, ROOT)
        responses = [json.loads(line) for line in output.getvalue().splitlines()]
        self.assertEqual(responses[0]["result"]["protocolVersion"], "2024-11-05")
        self.assertEqual(responses[1]["result"]["protocolVersion"], "2024-11-05")

    def test_invalid_utf8_and_truncated_framing_do_not_crash(self):
        for payload in (b"\xff\n", b"Content-Length: 1\r\n\r\n\xff", b"Content-Length: 10\r\n\r\n{}"):
            with self.subTest(payload=payload):
                output = io.StringIO()
                self.assertEqual(server.serve(io.BytesIO(payload), output, ROOT), 0)
                self.assertIn("error", output.getvalue())

    def test_show_tool_resolves_exact_catalog_key(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "catalog").mkdir()
            (root / "skills").mkdir()
            key = "example-demo"
            (root / "catalog" / "ai_components.json").write_text(json.dumps([{
                "key": key, "repository": "example/demo", "type": "skill",
                "path": "skills/demo/SKILL.md", "url": "https://github.com/example/demo/tree/main/skills/demo",
                "description": "Demo external skill", "license": "MIT",
                "license_url": "https://github.com/example/demo/blob/main/LICENSE",
            }]))
            request = {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": "lisom_show", "arguments": {"key": key}}}
            output = io.StringIO()
            server.serve(io.StringIO(json.dumps(request) + "\n"), output, root)
            response = json.loads(output.getvalue())
            self.assertFalse(response["result"]["isError"])
            self.assertEqual(json.loads(response["result"]["content"][0]["text"])["key"], key)

    def test_catalog_list_filters_and_paginates_with_total(self):
        result = cli("list", "--kind", "skill", "--query", "evidence", "--limit", "1", "--json")
        self.assertEqual(result.returncode, 0, result.stderr)
        payload = json.loads(result.stdout)
        self.assertGreater(payload["total"], 1)
        self.assertEqual(len(payload["items"]), 1)
        self.assertEqual(payload["items"][0]["kind"], "skill")
        self.assertIn("path", payload["items"][0])

    def test_catalog_list_limit_zero_is_explicit_and_negative_limit_is_rejected(self):
        metadata = cli("list", "--limit", "0", "--json")
        self.assertEqual(metadata.returncode, 0, metadata.stderr)
        payload = json.loads(metadata.stdout)
        self.assertGreater(payload["total"], 0)
        self.assertEqual(payload["items"], [])
        text = cli("list", "--limit", "0")
        self.assertIn("metadata only", text.stdout)
        invalid = cli("list", "--limit", "-1")
        self.assertEqual(invalid.returncode, 2)
        self.assertIn("must be non-negative", invalid.stderr)

    def test_catalog_agent_names_are_nonempty(self):
        for item in load_catalog_components(ROOT):
            if item["kind"] == "agent":
                self.assertTrue(item["name"], item["key"])

    def test_default_list_contains_only_managed_mcp(self):
        payload = json.loads(cli("list", "--kind", "mcp", "--json").stdout)
        self.assertEqual(payload["total"], 4)
        self.assertTrue(all(item["management"] == "managed" for item in payload["items"]))

    def test_craft_anything_template_only_renders_cli_mcp_command(self):
        modules = {module["name"]: module for module in load_modules(ROOT) if module["kind"] == "mcp"}
        craft = modules["craft-anything"]
        self.assertEqual(craft["maturity"], "experimental")
        self.assertEqual(craft["command"], "craft-anything-cli")
        self.assertEqual(craft["args"], ["mcp"])
        self.assertEqual(craft["required_env"], [])
        rendered = tomllib.loads(render_mcp_config(craft))
        self.assertEqual(rendered["mcp_servers"]["craft-anything"], {"command": "craft-anything-cli", "args": ["mcp"]})

    def test_all_list_table_identifies_repository_and_path(self):
        result = cli("list", "--kind", "skill", "--query", "evidence", "--limit", "1")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("lisom-ai-library:skills/", result.stdout)

    def test_show_all_resolves_key_and_rejects_ambiguous_name(self):
        resolved = cli("show", "pubmed-search", "--source", "all", "--kind", "component", "--json")
        self.assertEqual(resolved.returncode, 0, resolved.stderr)
        self.assertEqual(json.loads(resolved.stdout)["name"], "pubmed-search")
        missing = cli("show", "--source", "all", "--key", "example/missing:skill:SKILL.md", "--json")
        self.assertEqual(missing.returncode, 1)
        self.assertNotEqual(missing.returncode, 0)
        self.assertIn("Unknown", missing.stderr)
        empty = cli("show", "--json")
        self.assertEqual(empty.returncode, 2)
        self.assertIn("requires a module name or --key", empty.stderr)


if __name__ == "__main__":
    unittest.main()
