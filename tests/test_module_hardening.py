import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import mock_open, patch


ROOT = Path(__file__).resolve().parents[1]
PARSE = ROOT / "skills" / "parse-recovery"
BIOINFO = ROOT / "skills" / "bioinfo-daily"


def load_script(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class ModuleHardeningTests(unittest.TestCase):
    def run_parse(self, script, config_dir):
        environment = {**os.environ, "CLAUDE_CONFIG_DIR": str(config_dir)}
        return subprocess.run(
            ["bash", str(PARSE / "scripts" / script)],
            capture_output=True,
            text=True,
            env=environment,
            timeout=15,
        )

    def test_parse_install_preserves_existing_and_rejects_invalid_json(self):
        with tempfile.TemporaryDirectory() as directory:
            config = Path(directory)
            skill = config / "skills" / "parse-recovery"
            skill.mkdir(parents=True)
            (skill / "notes.txt").write_text("user notes")
            (config / "settings.json").write_text("{invalid json")
            installed = self.run_parse("install.sh", config)
            self.assertNotEqual(installed.returncode, 0)
            self.assertIn("invalid JSON", installed.stderr)
            self.assertEqual((config / "settings.json").read_text(), "{invalid json")
            self.assertEqual((skill / "notes.txt").read_text(), "user notes")

    def test_parse_install_refuses_existing_skill_and_uninstall_preserves_user_files(self):
        with tempfile.TemporaryDirectory() as directory:
            config = Path(directory)
            skill = config / "skills" / "parse-recovery"
            skill.mkdir(parents=True)
            (skill / "SKILL.md").write_text("user skill")
            self.assertNotEqual(self.run_parse("install.sh", config).returncode, 0)
            self.assertEqual((skill / "SKILL.md").read_text(), "user skill")
            self.assertNotEqual(self.run_parse("uninstall.sh", config).returncode, 0)
            self.assertEqual((skill / "SKILL.md").read_text(), "user skill")

    def test_parse_install_and_uninstall_only_owned_content(self):
        with tempfile.TemporaryDirectory() as directory:
            config = Path(directory)
            (config / "settings.json").write_text(json.dumps({"permissions": {"allow": ["Read"]}}))
            (config / "CLAUDE.md").write_text("# Existing rules\n")
            installed = self.run_parse("install.sh", config)
            self.assertEqual(installed.returncode, 0, installed.stderr)
            (config / "skills" / "parse-recovery" / "notes.txt").write_text("keep")
            removed = self.run_parse("uninstall.sh", config)
            self.assertEqual(removed.returncode, 0, removed.stderr)
            self.assertEqual((config / "skills" / "parse-recovery" / "notes.txt").read_text(), "keep")
            self.assertEqual((config / "CLAUDE.md").read_text(), "# Existing rules\n")
            settings = json.loads((config / "settings.json").read_text())
            self.assertEqual(settings, {"permissions": {"allow": ["Read"]}})

    def test_parse_reinstall_refuses_locally_modified_owned_file(self):
        with tempfile.TemporaryDirectory() as directory:
            config = Path(directory)
            self.assertEqual(self.run_parse("install.sh", config).returncode, 0)
            (config / "skills" / "parse-recovery" / "SKILL.md").write_text("local edit")
            repeated = self.run_parse("install.sh", config)
            self.assertNotEqual(repeated.returncode, 0)
            self.assertIn("modified file", repeated.stderr)
            self.assertEqual((config / "skills" / "parse-recovery" / "SKILL.md").read_text(), "local edit")

    def test_pubmed_failures_do_not_become_empty_success(self):
        for filename in ("pubmed_search.py", "pubmed_fetch.py"):
            with self.subTest(script=filename):
                module = load_script(filename.replace(".", "_"), BIOINFO / "scripts" / filename)
                module.NCBI_API_KEY = "test-key"
                with patch.object(module.requests, "get", side_effect=RuntimeError("network down")), patch(
                    "builtins.print"
                ):
                    with self.assertRaisesRegex(RuntimeError, "PubMed search failed"):
                        module.search_pubmed("cancer", "2026/12/16", raise_on_error=True)

    def test_pubmed_main_fails_without_writing_empty_report(self):
        for filename in ("pubmed_search.py", "pubmed_fetch.py"):
            with self.subTest(script=filename):
                module = load_script(filename.replace(".", "_") + "_main", BIOINFO / "scripts" / filename)
                module.NCBI_API_KEY = "test-key"
                with patch.object(module.requests, "get", side_effect=RuntimeError("network down")), patch(
                    "builtins.print"
                ), patch("builtins.open", mock_open()) as opened:
                    self.assertEqual(module.main(), 1)
                opened.assert_not_called()

    def test_pubmed_key_is_optional_and_not_sent_when_empty(self):
        for filename in ("pubmed_search.py", "pubmed_fetch.py"):
            with self.subTest(script=filename):
                module = load_script(filename.replace(".", "_") + "_optional", BIOINFO / "scripts" / filename)
                module.NCBI_API_KEY = ""
                response = unittest.mock.Mock()
                response.json.return_value = {"esearchresult": {"idlist": []}}
                with patch.object(module.requests, "get", return_value=response) as request:
                    self.assertEqual(module.search_pubmed("cancer", "2026/12/16"), [])
                self.assertNotIn("api_key", request.call_args.kwargs["params"])

    def test_journal_filter_uses_exact_names_not_substrings(self):
        for filename in ("pubmed_search.py", "pubmed_fetch.py"):
            with self.subTest(script=filename):
                module = load_script(filename.replace(".", "_") + "_journals", BIOINFO / "scripts" / filename)
                articles = [
                    {"journal": "Bioscience reports", "title": "Not selected"},
                    {"journal": "Nature", "title": "Selected"},
                    {"journal": "Proc Natl Acad Sci U S A", "title": "PNAS alias"},
                ]
                self.assertEqual(
                    [article["title"] for article in module.filter_high_impact(articles)],
                    ["Selected", "PNAS alias"],
                )

    def test_module_permissions_and_portable_contracts(self):
        bioinfo = json.loads((BIOINFO / "library.json").read_text())
        for component in bioinfo["components"]:
            self.assertIn("filesystem", component["permissions"])
        pancan = (ROOT / "skills" / "pancan-cnsig-team" / "SKILL.md").read_text()
        for forbidden in (".zcode/agents", "GLM-5.3-Flash", "Flash-first", "Nature Communications quality"):
            self.assertNotIn(forbidden, pancan)
        workflow = (ROOT / "prompts" / "r-news-changelog-workflow" / "workflow.yml").read_text()
        self.assertNotIn("actions/checkout@v4", workflow)
        self.assertNotIn("actions/upload-artifact@v4", workflow)
        catalog = json.loads((ROOT / "mcp" / "catalog.json").read_text())
        filesystem = next(item for item in catalog["servers"] if item["name"] == "filesystem")
        self.assertNotIn("upstream_commit", filesystem)
        self.assertTrue(filesystem["package_integrity"].startswith("sha512-"))
        self.assertEqual(filesystem["package_version"], "2.4.3")


if __name__ == "__main__":
    unittest.main()
