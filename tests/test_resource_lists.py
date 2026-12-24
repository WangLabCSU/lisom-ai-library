import json
import re
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class ResourceListTests(unittest.TestCase):
    def setUp(self):
        self.resources = json.loads((ROOT / "catalog" / "resource_lists.json").read_text())
        self.reviews = json.loads((ROOT / "catalog" / "resource_reviews.json").read_text())

    def test_resource_lists_have_complete_unique_reference_records(self):
        required = {
            "id", "name", "category", "url", "description", "use_when", "entrypoints",
            "repository", "default_branch", "upstream_commit", "license", "license_url",
            "reviewed_at", "status", "notes",
        }
        identifiers = [item["id"] for item in self.resources]
        self.assertEqual(len(identifiers), len(set(identifiers)))
        self.assertIn("wanglabcsu-curated-list", identifiers)
        self.assertIn("understand-anything", identifiers)
        for item in self.resources:
            with self.subTest(resource=item["id"]):
                self.assertTrue(required <= item.keys())
                self.assertRegex(item["id"], r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
                self.assertRegex(item["repository"], r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")
                self.assertRegex(item["upstream_commit"], r"^[0-9a-f]{40}$")
                self.assertEqual(item["status"], "reference-only")
                self.assertNotIn("installable", item)
                self.assertTrue(item["entrypoints"])
                for entry in item["entrypoints"]:
                    self.assertTrue(entry["label"])
                    self.assertTrue(entry["url"].startswith("https://github.com/"))

    def test_resource_pr_review_keeps_decision_and_unverified_boundaries(self):
        review = self.reviews[0]
        self.assertEqual(review["pull_request"], 1)
        self.assertEqual(review["decision"], "approve-with-comments")
        self.assertEqual(review["risk"], "low")
        self.assertEqual(review["files_changed"], 1)
        self.assertEqual(review["additions"], 1)
        self.assertEqual(review["deletions"], 0)
        self.assertRegex(review["head_sha"], r"^[0-9a-f]{40}$")
        self.assertRegex(review["base_sha"], r"^[0-9a-f]{40}$")
        self.assertTrue(review["verified"])
        self.assertTrue(review["limitations"])
        self.assertTrue(any("自荐" in limitation for limitation in review["limitations"]))
        self.assertTrue(any("隐私" in limitation for limitation in review["limitations"]))

    def test_resource_navigation_is_not_advertised_as_installable(self):
        readme = (ROOT / "README.md").read_text()
        guide = (ROOT / "docs" / "RESOURCE_LISTS.md").read_text()
        self.assertIn("catalog/resource_lists.json", guide)
        self.assertIn("Curated-List", readme)
        self.assertIn("不能交给 `lisom-ai install`", readme)
        self.assertIn("不镜像、不自动安装、不执行", guide)

    def test_resource_links_are_markdown_targets(self):
        for item in self.resources:
            with self.subTest(resource=item["id"]):
                self.assertRegex(item["url"], re.compile(r"^https://github\.com/[^\s]+$"))
                self.assertRegex(item["license_url"], re.compile(r"^https://github\.com/[^\s]+$"))

    def test_understand_anything_is_indexed_with_reuse_boundaries(self):
        resource = next(item for item in self.resources if item["id"] == "understand-anything")
        self.assertEqual(resource["repository"], "KnowifyLab/Understand-Anything")
        self.assertEqual(resource["license"], "MIT")
        self.assertIn("token", resource["notes"])
        self.assertIn("Understand Anything", (ROOT / "README.md").read_text())
        components = json.loads((ROOT / "catalog" / "ai_components.json").read_text())
        skill = next(item for item in components if item["key"] == "understand-anything-codebase-graph")
        self.assertEqual(skill["maturity"], "reference-only")
        self.assertEqual(skill["upstream_commit"], resource["upstream_commit"])
        self.assertIn("完整插件", skill["description"])

    def test_paperdraw_is_indexed_with_harness_cost_and_license_boundaries(self):
        resource = next(item for item in self.resources if item["id"] == "paperdraw")
        self.assertEqual(resource["repository"], "xzx34/PaperDraw")
        self.assertEqual(resource["license"], "Apache-2.0")
        self.assertIn("token", resource["notes"])
        self.assertIn("OFL", resource["notes"])
        self.assertIn("PaperDraw", (ROOT / "README.md").read_text())
        components = json.loads((ROOT / "catalog" / "ai_components.json").read_text())
        skill = next(item for item in components if item["key"] == "paperdraw-research-figures")
        self.assertEqual(skill["maturity"], "reference-only")
        self.assertEqual(skill["path"], "SKILL.md")
        self.assertEqual(skill["upstream_commit"], resource["upstream_commit"])
        self.assertIn("完整 harness", skill["description"])

    def test_artcraft_and_craft_anything_are_prominent_reference_entries(self):
        craft = next(item for item in self.resources if item["id"] == "craft-anything")
        artcraft = next(item for item in self.resources if item["id"] == "artcraft")
        self.assertEqual(craft["repository"], "storytold/craft-anything")
        self.assertEqual(craft["license"], "MIT OR Apache-2.0")
        self.assertIn("Codex 适配器", craft["notes"])
        self.assertIn("Clean room 不是操作系统沙箱", craft["notes"])
        self.assertEqual(artcraft["repository"], "storytold/artcraft")
        self.assertEqual(artcraft["license"], "Apache-2.0")
        readme = (ROOT / "README.md").read_text()
        guide = (ROOT / "docs" / "ARTCRAFT.md").read_text()
        self.assertIn("https://getartcraft.com/", readme)
        self.assertIn("https://getartcraft.com/apps/craft-anything", readme)
        self.assertIn("docs/ARTCRAFT.md", readme)
        self.assertIn("https://getartcraft.com/apps/craft-anything", guide)
        self.assertIn("尚未在真实安装环境验证", guide)
        self.assertIn("不是操作系统沙箱", guide)


if __name__ == "__main__":
    unittest.main()
