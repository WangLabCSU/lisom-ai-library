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
    def test_security_policy_defines_private_reporting(self):
        policy = (ROOT / "SECURITY.md").read_text()
        self.assertIn("Private vulnerability reporting", policy)
        self.assertIn("先立即轮换或吊销", policy)

    def test_scientific_use_guide_is_linked_and_defines_validation_boundary(self):
        guide = (ROOT / "docs" / "SCIENTIFIC_USE.md").read_text()
        self.assertIn("不表示科学准确性已经基准验证", guide)
        self.assertIn("Cochrane RoB 2", guide)
        self.assertIn("P 值不衡量效应大小", guide)
        self.assertIn("docs/SCIENTIFIC_USE.md", (ROOT / "README.md").read_text())

    def test_integrity_template_uses_bounded_conclusion(self):
        template = (ROOT / "skills" / "scientific-paper-audit" / "assets" / "integrity_report.html").read_text()
        self.assertIn("不构成数据真实性证明或学术不端认定", template)
        self.assertIn("{{ r.integrity.summary }}", template)
        self.assertNotIn("未发现虚构数据集", template)
        self.assertNotIn("未发现数据来源、样本计数", template)
        self.assertNotIn("未发现论文造假、数据造假", template)

    def test_scientific_skill_is_self_contained_and_legacy_score_is_labeled(self):
        skill = (ROOT / "skills" / "scientific-paper-audit" / "SKILL.md").read_text()
        legacy = (ROOT / "skills" / "scientific-paper-audit" / "assets" / "report.html").read_text()
        self.assertNotIn("`docs/SCIENTIFIC_USE.md`", skill)
        self.assertIn("requires independent human review", skill)
        self.assertIn("未经验证的编辑启发式", legacy)

    def test_integrity_renderer_does_not_invent_a_positive_conclusion(self):
        try:
            import jinja2
        except ImportError:
            self.skipTest("jinja2 is an optional document dependency")
        assets = ROOT / "skills" / "scientific-paper-audit" / "assets"
        environment = jinja2.Environment(
            loader=jinja2.FileSystemLoader(assets),
            autoescape=jinja2.select_autoescape(["html", "xml"]),
        )
        report = {
            "title_cn": "测试",
            "title_en": "Test",
            "review_date": "2026-12-17",
            "boundary": "测试范围",
            "report_id": "test",
            "integrity": {
                "overall_label": "发现矛盾，需要复核",
                "headline": "发现可定位矛盾",
                "summary": "第 3 页样本量与表 1 不一致，需要作者解释。",
                "checks": [{
                    "item": "样本量",
                    "check": "正文与表格",
                    "status": "不一致",
                    "status_class": "warn",
                    "evidence": "第 3 页",
                    "note": "需要复核",
                }],
            },
        }
        rendered = environment.get_template("integrity_report.html").render(r=report, css="")
        self.assertIn("发现可定位矛盾", rendered)
        self.assertIn("第 3 页样本量与表 1 不一致", rendered)
        self.assertIn("无法核实事项", rendered)
        self.assertNotIn("中南大学", rendered)
        for invented_conclusion in (
            "未发现数据来源、样本计数",
            "未发现虚构数据集",
            "所列数据来源、样本计数、统计结果和公开资源入口可相互对应",
        ):
            self.assertNotIn(invented_conclusion, rendered)

    def test_integrity_report_renders_user_context_and_unverifiable_items(self):
        try:
            import jinja2
        except ImportError:
            self.skipTest("jinja2 is an optional document dependency")
        assets = ROOT / "skills" / "scientific-paper-audit" / "assets"
        environment = jinja2.Environment(
            loader=jinja2.FileSystemLoader(assets),
            autoescape=jinja2.select_autoescape(["html", "xml"]),
        )
        report = {
            "title_cn": "测试", "title_en": "Test", "organization": "示例研究院",
            "department": "数据科学部", "report_context": "内部复核",
            "integrity": {"checks": [], "resources": [], "unverifiable": ["原始图像"]},
        }
        rendered = environment.get_template("integrity_report.html").render(r=report, css="")
        self.assertIn("示例研究院", rendered)
        self.assertIn("数据科学部", rendered)
        self.assertIn("内部复核", rendered)
        self.assertIn("原始图像", rendered)
        self.assertNotIn("中南大学", rendered)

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
