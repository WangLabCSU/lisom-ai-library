import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from lisom_ai_library.registry import is_safe_relative_path, load_modules, validate_module


class RegistryTests(unittest.TestCase):
    def test_components_are_independently_discoverable(self):
        components = [module for module in load_modules(ROOT) if module["kind"] == "component"]
        names = {module["name"] for module in components}
        self.assertIn("pubmed-search", names)
        self.assertIn("pdf-evidence-extractor", names)
        self.assertIn("stage-gates", names)

    def test_registered_modules_are_valid(self):
        errors = []
        for module in load_modules(ROOT):
            errors.extend(validate_module(module, ROOT))
        self.assertEqual(errors, [])

    def test_mcp_registration_does_not_require_semantic_version(self):
        mcp = next(module for module in load_modules(ROOT) if module["kind"] == "mcp")
        self.assertEqual(validate_module(mcp, ROOT), [])

    def test_rejects_unsafe_entrypoint(self):
        self.assertFalse(is_safe_relative_path("../secret.py"))
        self.assertFalse(is_safe_relative_path("/tmp/secret.py"))
        self.assertTrue(is_safe_relative_path("scripts/run.py"))

    def test_install_preflights_all_destinations(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "skills"
            target.mkdir()
            (target / "bioinfo-daily").mkdir()
            environment = {**__import__("os").environ, "PYTHONPATH": str(ROOT / "src")}
            result = subprocess.run(
                [sys.executable, "-m", "lisom_ai_library", "install", "--all", "--target", str(target)],
                capture_output=True,
                text=True,
                env=environment,
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertFalse((target / "zhuge-perspective").exists())

    def test_verify_rejects_syntax_error_in_entrypoint(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            skill = root / "skills" / "broken-skill"
            skill.mkdir(parents=True)
            (skill / "SKILL.md").write_text("---\nname: broken-skill\ndescription: Broken\n---\n")
            (skill / "run.py").write_text("this is not valid python !!!")
            module = {
                "name": "broken-skill",
                "version": "0.1.0",
                "maturity": "experimental",
                "description": "Broken",
                "permissions": [],
                "entrypoints": ["run.py"],
                "path": "skills/broken-skill",
                "kind": "skill",
            }
            errors = validate_module(module, root)
            self.assertTrue(any("invalid Python entrypoint" in error for error in errors))

    def test_configured_root_overrides_editable_source_tree(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "catalog").mkdir()
            (root / "skills").mkdir()
            previous = __import__("os").environ.get("LISOM_AI_LIBRARY_ROOT")
            __import__("os").environ["LISOM_AI_LIBRARY_ROOT"] = str(root)
            try:
                from lisom_ai_library.registry import find_root
                self.assertEqual(find_root().resolve(), root.resolve())
            finally:
                if previous is None:
                    __import__("os").environ.pop("LISOM_AI_LIBRARY_ROOT", None)
                else:
                    __import__("os").environ["LISOM_AI_LIBRARY_ROOT"] = previous

    def test_missing_entrypoint_is_reported(self):
        modules = load_modules(ROOT)
        skill = next(module for module in modules if module["kind"] == "skill")
        skill["entrypoints"] = ["missing.py"]
        self.assertTrue(validate_module(skill, ROOT))

    def test_verify_unknown_module_fails_cleanly(self):
        environment = {**__import__("os").environ, "PYTHONPATH": str(ROOT / "src")}
        result = subprocess.run(
            [sys.executable, "-m", "lisom_ai_library", "verify", "--module", "not-a-module"],
            capture_output=True,
            text=True,
            env=environment,
        )
        self.assertEqual(result.returncode, 1)
        self.assertIn("Unknown module", result.stdout)

    def test_install_is_independent_and_refuses_overwrite(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "skills"
            command = [sys.executable, "-m", "lisom_ai_library", "install", "--module", "scientific-paper-audit", "--target", str(target)]
            environment = {**__import__("os").environ, "PYTHONPATH": str(ROOT / "src")}
            first = subprocess.run(command, capture_output=True, text=True, env=environment)
            self.assertEqual(first.returncode, 0, first.stderr)
            self.assertTrue((target / "scientific-paper-audit" / "library.json").is_file())
            self.assertTrue((target / "scientific-paper-audit" / "SKILL.md").is_file())
            self.assertFalse((target / "pancan-cnsig-team").exists())
            second = subprocess.run(command, capture_output=True, text=True, env=environment)
            self.assertNotEqual(second.returncode, 0)
            self.assertIn("Refusing to overwrite", second.stderr)

    def test_manifest_json_is_readable(self):
        for path in (ROOT / "skills").glob("*/library.json"):
            self.assertIn("name", json.loads(path.read_text()))

    def test_prompt_assets_are_discovered_and_installable_without_execution(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "catalog").mkdir()
            (root / "skills").mkdir()
            asset = root / "prompts" / "review-prompt"
            asset.mkdir(parents=True)
            (asset / "SKILL.md").write_text("---\nname: review-prompt\ndescription: Review\n---\n")
            (asset / "library.json").write_text(json.dumps({
                "name": "review-prompt", "version": "0.1.0", "maturity": "stable",
                "kind": "prompt", "description": "Review", "permissions": [],
                "entrypoints": ["SKILL.md"],
            }))
            module = load_modules(root)[0]
            self.assertEqual(module["kind"], "prompt")
            self.assertEqual(validate_module(module, root), [])
            target = root / "installed"
            environment = {**__import__("os").environ, "PYTHONPATH": str(ROOT / "src"), "LISOM_AI_LIBRARY_ROOT": str(root)}
            result = subprocess.run(
                [sys.executable, "-m", "lisom_ai_library", "install", "--module", "review-prompt", "--target", str(target)],
                capture_output=True, text=True, env=environment,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertTrue((target / "review-prompt" / "library.json").is_file())

    def test_component_can_be_selected_for_install(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "skills"
            command = [sys.executable, "-m", "lisom_ai_library", "install", "--module", "pubmed-search", "--target", str(target)]
            environment = {**__import__("os").environ, "PYTHONPATH": str(ROOT / "src")}
            result = subprocess.run(command, capture_output=True, text=True, env=environment)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("Component entrypoints", result.stdout)
            self.assertTrue((target / "bioinfo-daily" / "scripts" / "pubmed_search.py").is_file())
            self.assertFalse((target / "zhuge-perspective").exists())
            help_result = subprocess.run(
                [sys.executable, str(target / "bioinfo-daily" / "scripts" / "pubmed_search.py"), "--help"],
                capture_output=True,
                text=True,
                timeout=10,
            )
            self.assertEqual(help_result.returncode, 0, help_result.stderr)

    def test_duplicate_component_names_are_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for name in ("first", "second"):
                skill = root / "skills" / name
                skill.mkdir(parents=True)
                (skill / "SKILL.md").write_text(f"---\nname: {name}\ndescription: Test\n---\n")
                (skill / "library.json").write_text(json.dumps({
                    "name": name, "version": "0.1.0", "maturity": "experimental",
                    "description": "Test", "permissions": [], "entrypoints": ["SKILL.md"],
                    "components": [{"name": "duplicate", "description": "Test", "entrypoints": ["SKILL.md"], "permissions": []}],
                }))
            with self.assertRaisesRegex(ValueError, "Duplicate module/component names"):
                load_modules(root)

    def test_install_rolls_back_created_directories_on_copy_failure(self):
        import lisom_ai_library.cli as cli

        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "skills"
            calls = []

            def fail_second(source, destination):
                calls.append(destination)
                destination.mkdir(parents=True)
                (destination / "partial.txt").write_text("partial")
                if len(calls) == 2:
                    raise OSError("simulated copy failure")

            with patch.object(cli.shutil, "copytree", side_effect=fail_second):
                code = cli.command_install(type("Args", (), {
                    "module": None, "all": True, "target": target,
                })())
            self.assertEqual(code, 1)
            self.assertFalse((target / "bioinfo-daily").exists())
            self.assertFalse((target / "pancan-cnsig-team").exists())


if __name__ == "__main__":
    unittest.main()
