import importlib.util
import json
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("audit_public", ROOT / "scripts" / "audit_public.py")
audit_public = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(audit_public)


class PublicReleaseTests(unittest.TestCase):
    def test_public_tree_passes_audit(self):
        result = audit_public.audit()
        self.assertTrue(result["ok"], result["errors"])

    def test_private_inventory_files_are_forbidden(self):
        with tempfile.TemporaryDirectory() as directory:
            previous = audit_public.ROOT
            audit_public.ROOT = Path(directory)
            try:
                root = Path(directory)
                (root / "LICENSE").write_text("license")
                (root / "NOTICE").write_text("notice")
                (root / "pyproject.toml").write_text("[project]\n")
                (root / "skills").mkdir()
                (root / "prompts").mkdir()
                (root / "repositories.json").write_text("[]")
                result = audit_public.audit()
                self.assertIn("forbidden inventory file: repositories.json", result["errors"])
            finally:
                audit_public.ROOT = previous

    def test_manifest_requires_license_and_provenance(self):
        with tempfile.TemporaryDirectory() as directory:
            previous = audit_public.ROOT
            audit_public.ROOT = Path(directory)
            try:
                root = Path(directory)
                (root / "LICENSE").write_text("license")
                (root / "NOTICE").write_text("notice")
                (root / "pyproject.toml").write_text("[project]\n")
                module = root / "skills" / "demo"
                module.mkdir(parents=True)
                (root / "prompts").mkdir()
                (module / "SKILL.md").write_text("# Demo")
                (module / "library.json").write_text(json.dumps({
                    "name": "demo", "license": "MIT", "upstream": "https://example.test/demo",
                    "entrypoints": ["SKILL.md"],
                }))
                result = audit_public.audit()
                self.assertTrue(any("missing license file" in error for error in result["errors"]))
                self.assertTrue(any("missing upstream_commit" in error for error in result["errors"]))
                self.assertTrue(any("missing upstream_path" in error for error in result["errors"]))
            finally:
                audit_public.ROOT = previous


if __name__ == "__main__":
    unittest.main()
