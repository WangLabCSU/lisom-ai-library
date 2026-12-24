import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "wanglab-learning-roadmap"
ROADMAP = SKILL / "references" / "roadmap.zh-CN.md"
MARKDOWN_LINK = re.compile(r"\[[^\]]*\]\(([^)]+)\)")


def cli(*arguments: str) -> subprocess.CompletedProcess:
    environment = {**os.environ, "PYTHONPATH": str(ROOT / "src"), "LISOM_AI_LIBRARY_ROOT": str(ROOT)}
    return subprocess.run(
        [sys.executable, "-m", "lisom_ai_library", *arguments],
        capture_output=True,
        text=True,
        env=environment,
        timeout=30,
    )


class LearningRoadmapSkillTests(unittest.TestCase):
    def test_manifest_matches_directory_and_contract(self):
        manifest = json.loads((SKILL / "library.json").read_text())
        self.assertEqual(manifest["name"], "wanglab-learning-roadmap")
        self.assertEqual(manifest["version"], "0.1.0")
        self.assertEqual(manifest["maturity"], "usable")
        self.assertEqual(manifest["entrypoints"], ["SKILL.md"])
        self.assertEqual(manifest["permissions"], [])
        self.assertEqual(manifest["license"], "Apache-2.0")
        self.assertEqual(manifest["license_file"], "LICENSE")
        self.assertTrue((SKILL / "SKILL.md").is_file())
        self.assertTrue((SKILL / "README.md").is_file())
        self.assertTrue((SKILL / "LICENSE").is_file())
        self.assertTrue((SKILL / "references" / "plan-template.md").is_file())
        self.assertTrue(ROADMAP.is_file())
        skill_text = (SKILL / "SKILL.md").read_text()
        self.assertIn("name: wanglab-learning-roadmap", skill_text)
        self.assertIn("references/roadmap.zh-CN.md", skill_text)
        self.assertIn("WangLab@CSU基础学习路线图.md", (SKILL / "README.md").read_text())

    def test_roadmap_is_complete_and_contains_no_shared_login_values(self):
        text = ROADMAP.read_text()
        for heading in (
            "# WangLab@CSU基础学习路线图",
            "1. 核心技术路线",
            "2. 辅助技术路线",
            "3. 开发路线",
            "4. 科研思维",
            "5. 肿瘤基础",
            "6. 工具栈速查",
        ):
            self.assertIn(heading, text)
        for milestone in ("M0", "M1", "M2", "M3", "M4", "M5"):
            self.assertIn(milestone, text)
        login_line = next(line for line in text.splitlines() if "学习资料库入口与账号使用" in line)
        self.assertIn("登录凭据请向管理员申请", login_line)
        self.assertNotIn("共享账号", login_line)
        self.assertIsNone(re.search(r"共享账号\s+[A-Za-z0-9_.-]+\s*[，,]\s*密码\s+\S+", text))
        self.assertNotRegex(text, r"\{\{(?:SECRET|PASSWORD)_[A-Za-z0-9_]+\}\}")
        self.assertNotIn("/Users/", text)
        self.assertIn("本文件含有内网入口与账号使用要求", text)

    def test_all_local_markdown_links_resolve_inside_the_package(self):
        for markdown in SKILL.rglob("*.md"):
            text = markdown.read_text()
            for target in MARKDOWN_LINK.findall(text):
                if "://" in target or target.startswith(("#", "mailto:")):
                    continue
                relative = target.split("#", 1)[0]
                resolved = (markdown.parent / relative).resolve()
                with self.subTest(file=markdown.relative_to(SKILL), target=target):
                    self.assertTrue(resolved.is_relative_to(SKILL.resolve()))
                    self.assertTrue(resolved.exists())

    def test_skill_copy_is_standalone_and_preserves_references_after_move(self):
        with tempfile.TemporaryDirectory() as directory:
            copied = Path(directory) / "standalone-skill"
            shutil.copytree(SKILL, copied)
            for required in ("SKILL.md", "README.md", "LICENSE", "references/roadmap.zh-CN.md", "references/plan-template.md"):
                self.assertTrue((copied / required).is_file(), required)
            text = (copied / "references" / "plan-template.md").read_text()
            for state in ("已证实", "进行中", "未证实", "阻塞"):
                self.assertIn(state, text)
            for markdown in copied.rglob("*.md"):
                for target in MARKDOWN_LINK.findall(markdown.read_text()):
                    if "://" in target or target.startswith(("#", "mailto:")):
                        continue
                    relative = target.split("#", 1)[0]
                    self.assertTrue((markdown.parent / relative).resolve().is_file(), target)

    def test_cli_discovers_and_installs_complete_skill(self):
        shown = cli("show", "wanglab-learning-roadmap")
        self.assertEqual(shown.returncode, 0, shown.stderr)
        self.assertIn("Name: wanglab-learning-roadmap", shown.stdout)
        self.assertIn("Version: 0.1.0 (usable)", shown.stdout)
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "skills"
            first = cli("install", "--module", "wanglab-learning-roadmap", "--target", str(target))
            self.assertEqual(first.returncode, 0, first.stderr)
            installed = target / "wanglab-learning-roadmap"
            expected = {str(path.relative_to(SKILL)) for path in SKILL.rglob("*") if path.is_file()}
            actual = {str(path.relative_to(installed)) for path in installed.rglob("*") if path.is_file()}
            self.assertEqual(actual, expected)
            self.assertTrue((installed / "references" / "roadmap.zh-CN.md").is_file())
            self.assertTrue((installed / "references" / "plan-template.md").is_file())
            self.assertEqual([item.name for item in target.iterdir()], ["wanglab-learning-roadmap"])
            second = cli("install", "--module", "wanglab-learning-roadmap", "--target", str(target))
            self.assertNotEqual(second.returncode, 0)
            self.assertIn("Refusing to overwrite", second.stderr)

    def test_repository_docs_index_the_new_skill(self):
        readme = (ROOT / "README.md").read_text()
        catalog = (ROOT / "docs" / "REUSE_CATALOG.md").read_text()
        self.assertIn("wanglab-learning-roadmap", readme)
        self.assertIn("skills/wanglab-learning-roadmap/README.md", readme)
        self.assertIn("wanglab-learning-roadmap", catalog)
        self.assertIn("11 个 Skill", readme)
        self.assertIn("4 个 managed MCP", readme)


if __name__ == "__main__":
    unittest.main()
