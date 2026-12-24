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

    def test_verify_handles_pep508_and_separates_strict_dependency_failures(self):
        import contextlib
        import io
        import lisom_ai_library.cli as cli

        module = {
            "name": "demo", "kind": "skill", "version": "0.1.0", "maturity": "experimental",
            "description": "Demo", "permissions": [], "entrypoints": ["SKILL.md"],
            "python_dependencies": ["requests>=2.31"], "external_requirements": ["R"],
        }
        for strict in (False, True):
            with self.subTest(strict=strict), patch.object(cli, "find_root", return_value=ROOT), patch.object(
                cli, "load_modules", return_value=[module]
            ), patch.object(cli, "validate_module", return_value=[]), patch.object(
                cli.metadata, "version", side_effect=cli.metadata.PackageNotFoundError
            ), patch.object(cli.shutil, "which", return_value=None), contextlib.redirect_stdout(io.StringIO()) as output:
                code = cli.command_verify(type("Args", (), {"module": None, "strict_dependencies": strict})())
            payload = json.loads(output.getvalue())
            self.assertEqual(code, 1 if strict else 0)
            self.assertEqual(payload["strict_dependencies"], strict)
            if strict:
                self.assertTrue(any("requests>=2.31" in error for error in payload["errors"]))
                self.assertTrue(any("external requirement missing" in error for error in payload["errors"]))
            else:
                self.assertEqual(payload["errors"], [])
                self.assertTrue(any("requests>=2.31" in warning for warning in payload["warnings"]))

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

    def test_invalid_configured_root_does_not_silently_fall_back(self):
        with tempfile.TemporaryDirectory() as directory:
            previous = __import__("os").environ.get("LISOM_AI_LIBRARY_ROOT")
            __import__("os").environ["LISOM_AI_LIBRARY_ROOT"] = directory
            try:
                from lisom_ai_library.registry import find_root
                with self.assertRaisesRegex(FileNotFoundError, "not a complete library checkout"):
                    find_root()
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

            def fail_second(source, destination, *args, **kwargs):
                calls.append(destination)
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

    def test_manifest_field_types_and_maturity_are_validated(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            skill = root / "skills" / "demo"
            skill.mkdir(parents=True)
            (skill / "SKILL.md").write_text("---\nname: demo\ndescription: Demo\n---\n")
            module = {
                "name": "demo", "version": "0.1.0", "maturity": "experimental",
                "description": "Demo", "permissions": [], "entrypoints": ["SKILL.md"],
                "path": "skills/demo", "kind": "skill",
            }
            self.assertEqual(validate_module(module, root), [])
            for field, value in (
                ("maturity", "nonsense"),
                ("python_dependencies", None),
                ("external_requirements", "browser"),
                ("optional_external_requirements", [1]),
                ("license", None),
            ):
                with self.subTest(field=field):
                    self.assertTrue(validate_module({**module, field: value}, root))

    def test_component_parent_is_required(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            skill = root / "skills" / "demo"
            skill.mkdir(parents=True)
            (skill / "SKILL.md").write_text("Demo")
            component = {
                "name": "runner", "version": "0.1.0", "maturity": "experimental",
                "description": "Run", "permissions": [], "entrypoints": ["SKILL.md"],
                "path": "skills/demo", "kind": "component",
            }
            self.assertTrue(any("parent" in error for error in validate_module(component, root)))

    def test_symlink_module_and_entrypoint_are_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "skills").mkdir()
            outside = root / "outside"
            outside.mkdir()
            (outside / "SKILL.md").write_text("Demo")
            (root / "skills" / "demo").symlink_to(outside, target_is_directory=True)
            module = {
                "name": "demo", "version": "0.1.0", "maturity": "experimental",
                "description": "Demo", "permissions": [], "entrypoints": ["SKILL.md"],
                "path": "skills/demo", "kind": "skill",
            }
            self.assertTrue(any("symlink" in error for error in validate_module(module, root)))

    def test_catalog_structure_errors_are_friendly(self):
        from lisom_ai_library.registry import load_catalog_components

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "catalog").mkdir()
            catalog = root / "catalog" / "ai_components.json"
            for payload, message in (
                ({"not": "a list"}, "JSON array"),
                ([1], "must be an object"),
                ([{"type": "skill", "path": 42}], "key must be non-empty text"),
            ):
                with self.subTest(payload=payload):
                    catalog.write_text(json.dumps(payload))
                    with self.assertRaisesRegex(ValueError, message):
                        load_catalog_components(root)

    def test_external_skill_catalog_is_discoverable_but_not_maintained(self):
        from lisom_ai_library.registry import load_catalog_components

        components = load_catalog_components(ROOT)
        self.assertGreaterEqual(len(components), 15)
        self.assertEqual({item["maturity"] for item in components}, {"reference-only"})
        self.assertEqual({item["repository"] for item in components}, {
            "anthropics/skills", "openai/skills", "K-Dense-AI/scientific-agent-skills", "wshobson/agents",
            "KnowifyLab/Understand-Anything", "xzx34/PaperDraw",
        })
        for item in components:
            with self.subTest(key=item["key"]):
                self.assertEqual(item["source_kind"], "catalog")
                self.assertFalse(item["installable"])
                self.assertEqual(item["permissions"], ["network", "process", "filesystem"])
                self.assertEqual(item["entrypoints"], [item["path"]])
                self.assertEqual(len(item["upstream_commit"]), 40)
                self.assertNotIn("parent", item)

    def test_root_skill_md_entry_uses_repository_name_and_root_url(self):
        from lisom_ai_library.registry import load_catalog_components

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "catalog").mkdir()
            sha = "a" * 40
            (root / "catalog" / "ai_components.json").write_text(json.dumps([{
                "key": "demo-root-skill", "repository": "example/PaperDemo", "type": "skill",
                "path": "SKILL.md", "url": f"https://github.com/example/PaperDemo/tree/{sha}",
                "upstream_commit": sha, "description": "Root skill", "license": "Apache-2.0",
                "license_url": f"https://github.com/example/PaperDemo/blob/{sha}/LICENSE",
            }]))
            components = load_catalog_components(root)
        self.assertEqual(components[0]["name"], "paperdemo")
        self.assertEqual(components[0]["entrypoints"], ["SKILL.md"])

    def test_external_catalog_validation_rejects_unsafe_or_misleading_entries(self):
        from lisom_ai_library.registry import load_catalog_components

        valid = {
            "key": "demo-skill", "repository": "example/demo", "type": "skill",
            "path": "skills/demo/SKILL.md", "url": "https://github.com/example/demo/tree/main/skills/demo",
            "description": "Demo", "license": "MIT",
            "license_url": "https://github.com/example/demo/blob/main/LICENSE",
        }
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "catalog").mkdir()
            catalog = root / "catalog" / "ai_components.json"
            for field, value, message in (
                ("key", "Invalid Key", "invalid key"),
                ("key", "example/demo:skill", "invalid key"),
                ("repository", "not-a-repository", "owner/repo"),
                ("url", "https://example.test/demo", "GitHub URL"),
                ("url", "https://github.com/example/demo", "match repository"),
                ("url", "https://github.com/example/other/tree/main/skills/demo", "match repository"),
                ("path", "../outside/SKILL.md", "safe relative path"),
                ("path", "skills/demo/README.md", "SKILL.md"),
                ("path", "skills/other/SKILL.md", "upstream path"),
                ("maturity", "stable", "reference-only"),
                ("upstream_commit", "main", "full Git SHA"),
                ("upstream_commit", "a" * 40, "match upstream_commit"),
                ("description", "", "non-empty text"),
                ("license_url", "file:///tmp/LICENSE", "GitHub URL"),
                ("upstream_commit", 123, "full Git SHA"),
                ("tasks", "reading", "must be an array"),
                ("collection", [], "must be text"),
                ("reviewed_at", 123, "must be text"),
            ):
                with self.subTest(field=field, value=value):
                    catalog.write_text(json.dumps([{**valid, field: value}]))
                    with self.assertRaisesRegex(ValueError, message):
                        load_catalog_components(root)
            catalog.write_text(json.dumps([valid, valid]))
            with self.assertRaisesRegex(ValueError, "keys must be unique"):
                load_catalog_components(root)

    def test_external_catalog_cli_search_show_and_install_boundary(self):
        environment = {**__import__("os").environ, "PYTHONPATH": str(ROOT / "src")}
        listed = subprocess.run(
            [sys.executable, "-m", "lisom_ai_library", "list", "--source", "all", "--kind", "skill", "--query", "文献", "--json"],
            capture_output=True, text=True, env=environment,
        )
        self.assertEqual(listed.returncode, 0, listed.stderr)
        self.assertIn("literature-review", listed.stdout)
        shown = subprocess.run(
            [sys.executable, "-m", "lisom_ai_library", "show", "--source", "all", "--key", "anthropic-pdf"],
            capture_output=True, text=True, env=environment,
        )
        self.assertEqual(shown.returncode, 0, shown.stderr)
        self.assertIn("Reference only", shown.stdout)
        self.assertIn("License URL", shown.stdout)
        with tempfile.TemporaryDirectory() as directory:
            installed = subprocess.run(
                [sys.executable, "-m", "lisom_ai_library", "install", "--module", "literature-review", "--target", directory],
                capture_output=True, text=True, env=environment,
            )
            self.assertNotEqual(installed.returncode, 0)
            self.assertIn("Unknown installable", installed.stderr)

    def test_install_filters_local_artifacts_and_preserves_env_example(self):
        import lisom_ai_library.cli as cli

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            skill = root / "skills" / "demo"
            skill.mkdir(parents=True)
            (skill / "SKILL.md").write_text("Demo")
            for name in (".env", ".env.local", "secret.pem", "private.key", ".DS_Store", ".env.example", "id_rsa", "credentials.json", "token.txt", "secret.env"):
                (skill / name).write_text(name)
            (skill / "__pycache__").mkdir()
            (skill / "__pycache__" / "demo.pyc").write_text("cache")
            (skill / "linked-secret").symlink_to(skill / ".env")
            target = root / "installed"
            with patch("lisom_ai_library.cli.find_root", return_value=root), patch(
                "lisom_ai_library.cli.load_modules",
                return_value=[{
                    "name": "demo", "version": "0.1.0", "maturity": "experimental",
                    "description": "Demo", "permissions": [], "entrypoints": ["SKILL.md"],
                    "path": "skills/demo", "kind": "skill",
                }],
            ):
                code = cli.command_install(type("Args", (), {"module": "demo", "all": False, "target": target})())
            self.assertEqual(code, 0)
            self.assertTrue((target / "demo" / ".env.example").is_file())
            for name in (".env", ".env.local", "secret.pem", "private.key", ".DS_Store", "__pycache__", "linked-secret", "id_rsa", "credentials.json", "token.txt", "secret.env"):
                self.assertFalse((target / "demo" / name).exists())

    def test_malformed_module_manifests_raise_value_error(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            skill = root / "skills" / "demo"
            skill.mkdir(parents=True)
            manifest = skill / "library.json"
            for payload in ([], {"components": {}}, {"components": [1]}):
                with self.subTest(payload=payload):
                    manifest.write_text(json.dumps(payload))
                    with self.assertRaises(ValueError):
                        load_modules(root)

    def test_install_race_preserves_existing_directory(self):
        import lisom_ai_library.cli as cli

        with tempfile.TemporaryDirectory() as directory:
            target = (Path(directory) / "installed").resolve()
            modules = [module for module in load_modules(ROOT) if module["name"] == "evidence-level-ranker"]
            real_copytree = __import__("shutil").copytree
            destination = target / "evidence-level-ranker"

            def create_after_preflight(source, path, *args, **kwargs):
                if Path(path).name == "payload":
                    destination.mkdir()
                    (destination / "preexisting.txt").write_text("do not delete")
                return real_copytree(source, path, *args, **kwargs)

            with patch("lisom_ai_library.cli.shutil.copytree", side_effect=create_after_preflight), patch("lisom_ai_library.cli.find_root", return_value=ROOT), patch(
                "lisom_ai_library.cli.load_modules", return_value=modules
            ):
                code = cli.command_install(type("Args", (), {"module": "evidence-level-ranker", "all": False, "target": target})())
            self.assertEqual(code, 1)
            self.assertEqual((destination / "preexisting.txt").read_text(), "do not delete")

    def test_install_race_does_not_write_through_replacement_symlink(self):
        import os
        import shutil
        import lisom_ai_library.cli as cli

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            outside = root / "outside"
            outside.mkdir()
            (outside / "keep.txt").write_text("keep")
            target = root / "installed"
            destination = target / "evidence-level-ranker"
            real_copytree = shutil.copytree

            def replace_with_symlink(source, path, *args, **kwargs):
                if Path(path).name == "payload":
                    destination.symlink_to(outside, target_is_directory=True)
                return real_copytree(source, path, *args, **kwargs)

            modules = [module for module in load_modules(ROOT) if module["name"] == "evidence-level-ranker"]
            with patch("lisom_ai_library.cli.shutil.copytree", side_effect=replace_with_symlink), patch(
                "lisom_ai_library.cli.find_root", return_value=ROOT
            ), patch("lisom_ai_library.cli.load_modules", return_value=modules):
                code = cli.command_install(type("Args", (), {"module": "evidence-level-ranker", "all": False, "target": target})())
            self.assertEqual(code, 1)
            self.assertEqual(sorted(path.name for path in outside.iterdir()), ["keep.txt"])
            self.assertTrue(destination.is_symlink())

    def test_rollback_does_not_delete_replacement_symlink_or_directory(self):
        import shutil
        import lisom_ai_library.cli as cli

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            outside = root / "outside"
            outside.mkdir()
            (outside / "keep.txt").write_text("keep")
            target = root / "installed"
            destination = target / "first"
            original = next(module for module in load_modules(ROOT) if module["name"] == "evidence-level-ranker")
            modules = [
                {**original, "name": "first"},
                {**original, "name": "second"},
            ]
            real_copytree = shutil.copytree
            real_publish = cli.publish_directory
            copied = []

            def copy_then_replace(source, path, *args, **kwargs):
                if Path(path).name == "payload":
                    copied.append(Path(path).name)
                    if len(copied) == 2:
                        raise OSError("simulated second copy failure")
                return real_copytree(source, path, *args, **kwargs)

            def publish_then_replace(staging, target):
                real_publish(staging, target)
                shutil.rmtree(target)
                target.symlink_to(outside, target_is_directory=True)

            with patch("lisom_ai_library.cli.shutil.copytree", side_effect=copy_then_replace), patch(
                "lisom_ai_library.cli.publish_directory", side_effect=publish_then_replace
            ), patch("lisom_ai_library.cli.find_root", return_value=ROOT), patch(
                "lisom_ai_library.cli.load_modules", return_value=modules
            ):
                code = cli.command_install(type("Args", (), {"module": None, "all": True, "target": target})())
            self.assertEqual(code, 1)
            self.assertEqual((outside / "keep.txt").read_text(), "keep")
            self.assertTrue(destination.is_symlink())

            target = root / "installed-directory"
            destination = target / "first"
            copied.clear()

            def replace_with_directory(staging, target):
                real_publish(staging, target)
                shutil.rmtree(target)
                real_copytree(outside, target)

            with patch("lisom_ai_library.cli.shutil.copytree", side_effect=copy_then_replace), patch(
                "lisom_ai_library.cli.publish_directory", side_effect=replace_with_directory
            ), patch("lisom_ai_library.cli.find_root", return_value=ROOT), patch(
                "lisom_ai_library.cli.load_modules", return_value=modules
            ):
                code = cli.command_install(type("Args", (), {"module": None, "all": True, "target": target})())
            self.assertEqual(code, 1)
            self.assertEqual((destination / "keep.txt").read_text(), "keep")

    def test_install_parent_file_errors_are_clean(self):
        import contextlib
        import io
        import lisom_ai_library.cli as cli

        with tempfile.TemporaryDirectory() as directory:
            blocker = Path(directory) / "blocker"
            blocker.write_text("file")
            with contextlib.redirect_stderr(io.StringIO()) as stderr:
                code = cli.command_install(type("Args", (), {
                    "module": "evidence-level-ranker", "all": False, "target": blocker / "child",
                })())
            self.assertEqual(code, 1)
            self.assertNotIn("Traceback", stderr.getvalue())

    def test_install_mcp_parent_file_errors_are_clean(self):
        import contextlib
        import io
        import lisom_ai_library.cli as cli

        with tempfile.TemporaryDirectory() as directory:
            blocker = Path(directory) / "blocker"
            blocker.write_text("file")
            with contextlib.redirect_stderr(io.StringIO()) as stderr:
                code = cli.command_install_mcp(type("Args", (), {
                    "module": "filesystem", "target": blocker / "config.toml",
                })())
            self.assertEqual(code, 1)
            self.assertTrue(stderr.getvalue())
            self.assertNotIn("Traceback", stderr.getvalue())


if __name__ == "__main__":
    unittest.main()
