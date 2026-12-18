import json
import hashlib
import os
import subprocess
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MODULE = ROOT / "skills" / "parse-recovery"
STATE_NAME = ".lisom-parse-guard-install.json"


class ParseGuardSafetyTests(unittest.TestCase):
    def run_parse(self, script, config_dir):
        environment = {**os.environ, "CLAUDE_CONFIG_DIR": str(config_dir)}
        return subprocess.run(
            ["bash", str(MODULE / "scripts" / script)],
            capture_output=True,
            text=True,
            env=environment,
            timeout=15,
        )

    def install(self, config_dir):
        installed = self.run_parse("install.sh", config_dir)
        self.assertEqual(installed.returncode, 0, installed.stderr)

    def test_symlinked_parent_is_not_used_for_install_or_uninstall(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            config = root / "claude"
            external = root / "external"
            config.mkdir()
            external.mkdir()
            (config / "hooks").symlink_to(external, target_is_directory=True)

            installed = self.run_parse("install.sh", config)
            self.assertNotEqual(installed.returncode, 0)
            self.assertIn("symlinked config path", installed.stderr)
            self.assertFalse((external / "parse_fail_guard.sh").exists())

            (config / "hooks").unlink()
            self.install(config)
            (config / "hooks").rename(config / "real-hooks")
            (config / "hooks").symlink_to(external, target_is_directory=True)
            removed = self.run_parse("uninstall.sh", config)
            self.assertNotEqual(removed.returncode, 0)
            self.assertIn("symlinked config path", removed.stderr)
            self.assertTrue((config / "real-hooks" / "parse_fail_guard.sh").exists())

    def test_symlinked_state_is_not_read(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            config = root / "claude"
            config.mkdir()
            external_state = root / "state.json"
            external_state.write_text("not-json")
            (config / STATE_NAME).symlink_to(external_state)
            removed = self.run_parse("uninstall.sh", config)
            self.assertNotEqual(removed.returncode, 0)
            self.assertIn("symlinked config path", removed.stderr)
            self.assertNotIn("invalid JSON", removed.stderr)
            self.assertEqual(external_state.read_text(), "not-json")

    def test_uninstall_preserves_user_content_after_managed_block(self):
        with tempfile.TemporaryDirectory() as directory:
            config = Path(directory) / "claude"
            config.mkdir()
            self.install(config)
            claude = config / "CLAUDE.md"
            with claude.open("a", encoding="utf-8") as handle:
                handle.write("\n# User notes\nKEEP THIS\n")
            removed = self.run_parse("uninstall.sh", config)
            self.assertEqual(removed.returncode, 0, removed.stderr)
            self.assertEqual(claude.read_text(), "\n# User notes\nKEEP THIS\n")

    def test_uninstall_refuses_moved_or_modified_block(self):
        for mutation in ("moved", "modified"):
            with self.subTest(mutation=mutation), tempfile.TemporaryDirectory() as directory:
                config = Path(directory) / "claude"
                config.mkdir()
                self.install(config)
                claude = config / "CLAUDE.md"
                original = claude.read_text()
                changed = "# User prefix\n" + original if mutation == "moved" else original.replace("several causes", "Other endpoint")
                claude.write_text(changed)
                removed = self.run_parse("uninstall.sh", config)
                self.assertNotEqual(removed.returncode, 0)
                self.assertIn("CLAUDE.md", removed.stderr)
                self.assertEqual(claude.read_text(), changed)
                self.assertTrue((config / "hooks" / "parse_fail_guard.sh").exists())

    def test_uninstall_reports_malformed_hooks_without_traceback(self):
        with tempfile.TemporaryDirectory() as directory:
            config = Path(directory) / "claude"
            config.mkdir()
            self.install(config)
            settings = config / "settings.json"
            settings.write_text(json.dumps({"hooks": []}))
            removed = self.run_parse("uninstall.sh", config)
            self.assertNotEqual(removed.returncode, 0)
            self.assertIn("hooks must be an object", removed.stderr)
            self.assertNotIn("Traceback", removed.stderr)
            self.assertEqual(json.loads(settings.read_text()), {"hooks": []})
            self.assertTrue((config / "hooks" / "parse_fail_guard.sh").exists())

    def test_reinstall_migrates_legacy_block_and_uninstall_removes_it(self):
        with tempfile.TemporaryDirectory() as directory:
            config = Path(directory) / "claude"
            config.mkdir()
            self.install(config)
            legacy = """# Tool-call robustness (GLM backend)

The GLM endpoint sometimes truncates streaming tool calls and misreports them
as complete, which surfaces as "tool call could not be parsed". Keep tool args
small to stay under the failure ceiling:

- Never emit Bash commands with inline heredocs longer than ~40 lines. Write
  the script to a file with the Write tool first, then run it.
- One tool call per message when emitting large arguments; do not batch a long
  Bash call with other long calls in the same turn.
- Prefer `Write` for any content over ~50 lines; prefer short parameter values
  everywhere else.
"""
            claude = config / "CLAUDE.md"
            claude.write_text(legacy)
            state_path = config / STATE_NAME
            state = json.loads(state_path.read_text())
            state["claude_block_sha256"] = hashlib.sha256(legacy.encode()).hexdigest()
            state["claude_block_start"] = 0
            state["claude_separator"] = ""
            state_path.write_text(json.dumps(state))
            reinstalled = self.run_parse("install.sh", config)
            self.assertEqual(reinstalled.returncode, 0, reinstalled.stderr)
            self.assertEqual(claude.read_text().count("# Tool-call robustness"), 1)
            self.assertIn("(parse failures)", claude.read_text())
            removed = self.run_parse("uninstall.sh", config)
            self.assertEqual(removed.returncode, 0, removed.stderr)
            self.assertEqual(claude.read_text(), "")

    def test_uninstall_rejects_malformed_state_without_traceback(self):
        with tempfile.TemporaryDirectory() as directory:
            config = Path(directory) / "claude"
            config.mkdir()
            self.install(config)
            state = config / STATE_NAME
            state.write_text(json.dumps({"version": 1, "files": []}))
            removed = self.run_parse("uninstall.sh", config)
            self.assertNotEqual(removed.returncode, 0)
            self.assertIn("Invalid installation state", removed.stderr)
            self.assertNotIn("Traceback", removed.stderr)
            self.assertTrue((config / "hooks" / "parse_fail_guard.sh").exists())


if __name__ == "__main__":
    unittest.main()
