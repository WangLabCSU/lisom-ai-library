import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
UPSTREAM = "https://github.com/WangLabCSU/medical-research-skills"
UPSTREAM_COMMIT = "80ff0086d9367fb727d4fb1f229c0273841ab5fc"
SKILLS = (
    "evidence-level-ranker",
    "study-design-identifier",
    "paper-to-claim-verifier",
    "reference-integrity-checker",
    "reporting-guideline-compliance-checker",
)
FORBIDDEN_EXTENSIONS = {".py", ".sh", ".js", ".ts", ".exe", ".so", ".dylib", ".pem", ".key"}
SENSITIVE_PATTERNS = (
    re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{20,}\b"),
    re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    re.compile(r"(?i)authorization[\"']?\s*[:=]\s*[\"']?bearer\s+[A-Za-z0-9._~+/=-]{16,}"),
    re.compile(r"(?i)(?:api[_-]?key|password|secret|access[_-]?token)\s*[:=]\s*[\"'][A-Za-z0-9_+/=-]{16,}[\"']"),
)


class CuratedSkillsTests(unittest.TestCase):
    def test_each_skill_is_registered_with_provenance_and_license(self):
        for name in SKILLS:
            with self.subTest(skill=name):
                skill_dir = ROOT / "skills" / name
                manifest = json.loads((skill_dir / "library.json").read_text())
                self.assertEqual(manifest["name"], name)
                self.assertEqual(manifest["version"], "0.1.0")
                self.assertEqual(manifest["maturity"], "usable")
                self.assertEqual(manifest["entrypoints"], ["SKILL.md"])
                self.assertEqual(manifest["permissions"], [])
                self.assertEqual(manifest["license"], "MIT")
                self.assertEqual(manifest["upstream"], UPSTREAM)
                self.assertEqual(manifest["upstream_commit"], UPSTREAM_COMMIT)
                self.assertEqual(manifest["license_file"], "LICENSE")
                self.assertTrue(manifest["upstream_path"].endswith(name))
                self.assertTrue(manifest["upstream_path"].startswith("awesome-med-research-skills/"))
                self.assertEqual(manifest["curation"]["status"], "reviewed")
                self.assertTrue((skill_dir / "SKILL.md").is_file())
                self.assertTrue((skill_dir / "LICENSE").is_file())
                license_text = (skill_dir / "LICENSE").read_text()
                self.assertIn("MIT License", license_text)
                self.assertIn("Copyright (c) 2026 AIpoch", license_text)
                self.assertIn("Permission is hereby granted", license_text)

    def test_all_referenced_modules_are_present(self):
        for name in SKILLS:
            with self.subTest(skill=name):
                skill_dir = ROOT / "skills" / name
                for markdown in skill_dir.rglob("*.md"):
                    for reference in re.findall(r"references/[A-Za-z0-9_.-]+", markdown.read_text()):
                        self.assertTrue((skill_dir / reference).is_file(), f"{name}: missing {reference}")

    def test_curated_skills_have_no_executable_or_sensitive_payload(self):
        for name in SKILLS:
            with self.subTest(skill=name):
                skill_dir = ROOT / "skills" / name
                for path in skill_dir.rglob("*"):
                    if not path.is_file():
                        continue
                    self.assertNotIn(path.suffix.lower(), FORBIDDEN_EXTENSIONS)
                    self.assertNotIn(path.name, {".env", "id_rsa", "credentials.json"})
                    text = path.read_text()
                    for pattern in SENSITIVE_PATTERNS:
                        self.assertIsNone(pattern.search(text), f"{name}: sensitive content in {path.name}")

    def test_evidence_ranker_exposes_the_documented_adaptation(self):
        manifest = json.loads((ROOT / "skills" / "evidence-level-ranker" / "library.json").read_text())
        self.assertTrue(any("Corrected three reference paths" in item for item in manifest["curation"]["adaptations"]))
        skill_text = (ROOT / "skills" / "evidence-level-ranker" / "SKILL.md").read_text()
        self.assertIn("Library adaptation", skill_text)

    def test_each_skill_installs_independently(self):
        environment = {**os.environ, "PYTHONPATH": str(ROOT / "src")}
        for name in SKILLS:
            with self.subTest(skill=name), tempfile.TemporaryDirectory() as directory:
                target = Path(directory) / "skills"
                result = subprocess.run(
                    [
                        sys.executable,
                        "-m",
                        "lisom_ai_library",
                        "install",
                        "--module",
                        name,
                        "--target",
                        str(target),
                    ],
                    capture_output=True,
                    text=True,
                    env=environment,
                    timeout=30,
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                installed = target / name
                self.assertTrue((installed / "SKILL.md").is_file())
                self.assertTrue((installed / "library.json").is_file())
                self.assertTrue((installed / "LICENSE").is_file())
                self.assertEqual(
                    {str(path.relative_to(installed)) for path in installed.rglob("*") if path.is_file()},
                    {
                        str(path.relative_to(ROOT / "skills" / name))
                        for path in (ROOT / "skills" / name).rglob("*")
                        if path.is_file()
                    },
                )
                installed_manifest = json.loads((installed / "library.json").read_text())
                self.assertEqual(installed_manifest["name"], name)
                self.assertEqual([item.name for item in target.iterdir()], [name])


if __name__ == "__main__":
    unittest.main()
