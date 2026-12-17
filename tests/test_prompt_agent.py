import json
import re
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PROMPTS = ROOT / "prompts"
SEMVER = re.compile(r"^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)(?:-[0-9A-Za-z.-]+)?(?:\+[0-9A-Za-z.-]+)?$")
SECRET_PATTERNS = (
    re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}\b"),
    re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    re.compile(r"Bearer\s+[A-Za-z0-9._~+/=-]{16,}"),
    re.compile(r"/Users/[^\s`\"']+"),
)


class PromptAgentTests(unittest.TestCase):
    def load_manifests(self):
        paths = sorted(PROMPTS.glob("*/library.json"))
        self.assertGreaterEqual(len(paths), 3)
        return [(path, json.loads(path.read_text())) for path in paths]

    def test_prompt_manifests_are_complete_and_safe(self):
        required = {
            "name", "kind", "version", "maturity", "description", "permissions",
            "entrypoints", "python_dependencies", "external_requirements",
            "license", "upstream", "upstream_commit", "upstream_path",
            "update_policy",
        }
        for path, manifest in self.load_manifests():
            with self.subTest(module=manifest.get("name")):
                self.assertTrue(required.issubset(manifest))
                self.assertEqual(manifest["name"], path.parent.name)
                self.assertIn(manifest["kind"], {"prompt", "agent", "workflow"})
                self.assertRegex(manifest["version"], SEMVER)
                self.assertRegex(manifest["upstream_commit"], r"^[0-9a-f]{40}$")
                self.assertTrue(manifest["entrypoints"])
                for entrypoint in manifest["entrypoints"]:
                    relative = Path(entrypoint)
                    self.assertFalse(relative.is_absolute())
                    self.assertNotIn("..", relative.parts)
                    self.assertTrue((path.parent / relative).is_file())
                self.assertTrue((path.parent / "README.md").is_file())
                self.assertTrue((path.parent / "LICENSE").is_file())

    def test_permissions_match_execution_boundaries(self):
        expected = {
            "r-news-changelog": set(),
            "r-news-changelog-workflow": {"filesystem", "network", "process"},
            "blind-skill-comparator": {"filesystem"},
            "skill-output-grader": {"filesystem"},
        }
        for _, manifest in self.load_manifests():
            with self.subTest(module=manifest["name"]):
                self.assertEqual(set(manifest["permissions"]), expected[manifest["name"]])

    def test_imported_text_has_no_secrets_or_personal_paths(self):
        for path, _ in self.load_manifests():
            for text_path in path.parent.rglob("*"):
                if not text_path.is_file() or text_path.name == "LICENSE":
                    continue
                text = text_path.read_text()
                for pattern in SECRET_PATTERNS:
                    with self.subTest(file=str(text_path.relative_to(ROOT))):
                        self.assertIsNone(pattern.search(text))

    def test_changelog_prompt_keeps_required_contract(self):
        text = (PROMPTS / "r-news-changelog" / "prompt.md").read_text()
        for placeholder in ("PACKAGE", "VERSION", "COMMITS", "CHANGED_FILES", "DIFF_STAT"):
            self.assertIn("{{" + placeholder + "}}", text)
        self.assertIn("# {{PACKAGE}} {{VERSION}}", text)
        self.assertIn("## NEW FEATURES", text)
        self.assertIn("Do not invent information", text)

    def test_workflow_is_review_only_and_has_no_push_step(self):
        text = (PROMPTS / "r-news-changelog-workflow" / "workflow.yml").read_text()
        self.assertIn("permissions:\n  contents: read", text)
        self.assertIn("actions/upload-artifact@ea165f8d65b6e75b540449e92b4886f43607fa02", text)
        self.assertNotIn("git push", text)
        self.assertNotIn("DEEPSEEK_API_KEY", text)
        self.assertIn("REVIEWED_MODEL_NAME", text)
        self.assertIn("REVIEWED_API_HOST", text)

    def test_agents_keep_blindness_and_evidence_contracts(self):
        comparator = (PROMPTS / "blind-skill-comparator" / "AGENT.md").read_text()
        grader = (PROMPTS / "skill-output-grader" / "AGENT.md").read_text()
        self.assertIn("Stay blind", comparator)
        self.assertIn('**winner**: "A", "B", or "TIE"', comparator)
        self.assertIn("burden of proof", grader)
        self.assertIn("Critique the Evals", grader)
        self.assertIn("genuine task completion", grader)

    def test_pancan_components_have_standalone_entrypoints(self):
        manifest = json.loads((ROOT / "skills/pancan-cnsig-team/library.json").read_text())
        components = {component["name"]: component for component in manifest["components"]}
        expected = {
            "stage-gates": "references/stage-gates.md",
            "team-roles": "references/team-roles.md",
        }
        for name, entrypoint in expected.items():
            with self.subTest(component=name):
                self.assertEqual(components[name]["entrypoints"], [entrypoint])
                self.assertNotEqual(entrypoint, "SKILL.md")
                self.assertTrue((ROOT / "skills/pancan-cnsig-team" / entrypoint).is_file())
        stage_text = (ROOT / "skills/pancan-cnsig-team" / expected["stage-gates"]).read_text()
        role_text = (ROOT / "skills/pancan-cnsig-team" / expected["team-roles"]).read_text()
        for stage in range(8):
            self.assertIn(f"S{stage}", stage_text)
        self.assertIn("may veto a gate", role_text)
        self.assertIn("do not approve their own", role_text)


if __name__ == "__main__":
    unittest.main()
