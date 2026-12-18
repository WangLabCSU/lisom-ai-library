import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MODULE = ROOT / "skills" / "parse-recovery"


class ParseGuardTests(unittest.TestCase):
    def run_script(self, script, environment):
        return subprocess.run(
            ["bash", str(MODULE / "scripts" / script)],
            capture_output=True,
            text=True,
            env=environment,
            timeout=15,
        )

    def test_install_hook_and_uninstall_in_isolated_directory(self):
        with tempfile.TemporaryDirectory() as directory:
            claude_dir = Path(directory) / "claude"
            claude_dir.mkdir()
            (claude_dir / "settings.json").write_text(json.dumps({"permissions": {"allow": ["Read"]}}))
            (claude_dir / "CLAUDE.md").write_text("# Existing rules\n")
            environment = {**os.environ, "CLAUDE_CONFIG_DIR": str(claude_dir), "HOME": directory}

            installed = self.run_script("install.sh", environment)
            self.assertEqual(installed.returncode, 0, installed.stderr)
            hook = claude_dir / "hooks" / "parse_fail_guard.sh"
            self.assertTrue(hook.is_file())
            self.assertTrue(os.access(hook, os.X_OK))
            settings = json.loads((claude_dir / "settings.json").read_text())
            self.assertEqual(settings["permissions"]["allow"], ["Read"])
            hook_commands = [item["command"] for entry in settings["hooks"]["UserPromptSubmit"] for item in entry["hooks"]]
            self.assertEqual(hook_commands, [str(hook.resolve())])
            self.assertIn("Tool-call robustness", (claude_dir / "CLAUDE.md").read_text())

            repeated = self.run_script("install.sh", environment)
            self.assertEqual(repeated.returncode, 0, repeated.stderr)
            settings = json.loads((claude_dir / "settings.json").read_text())
            self.assertEqual(len(settings["hooks"]["UserPromptSubmit"]), 1)

            transcript = Path(directory) / "session.jsonl"
            events = [
                {"type": "assistant", "message": {"model": "<synthetic>", "content": "tool call could not be parsed"}},
                {"type": "assistant", "message": {"model": "<synthetic>", "content": "tool call could not be parsed"}},
            ]
            transcript.write_text("\n".join(json.dumps(event) for event in events) + "\n")
            hook_result = subprocess.run(
                [str(hook)], input=json.dumps({"transcript_path": str(transcript)}),
                capture_output=True, text=True, env=environment, timeout=10,
            )
            self.assertEqual(hook_result.returncode, 0, hook_result.stderr)
            self.assertIn("AUTOMATED GUARD", hook_result.stdout)

            removed = self.run_script("uninstall.sh", environment)
            self.assertEqual(removed.returncode, 0, removed.stderr)
            self.assertFalse(hook.exists())
            self.assertFalse((claude_dir / "skills" / "parse-recovery").exists())
            settings = json.loads((claude_dir / "settings.json").read_text())
            self.assertEqual(settings["permissions"]["allow"], ["Read"])
            self.assertNotIn("Tool-call robustness", (claude_dir / "CLAUDE.md").read_text())

    def test_hook_ignores_missing_or_invalid_transcript(self):
        hook = MODULE / "hooks" / "parse_fail_guard.sh"
        for payload in ("{}", "not-json"):
            result = subprocess.run(
                [str(hook)], input=payload, capture_output=True, text=True, timeout=10,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout, "")

    def test_hook_reports_observations_without_causal_or_rate_claims(self):
        with tempfile.TemporaryDirectory() as directory:
            transcript = Path(directory) / "session.jsonl"
            events = [
                {"type": "assistant", "message": {"model": "other-model", "usage": {"input_tokens": 500000}}},
                {"type": "user", "message": {"content": "tool call could not be parsed"}},
                {"type": "assistant", "message": {"model": "other-model", "content": "tool call could not be parsed"}},
            ]
            transcript.write_text("\n".join(json.dumps(event) for event in events) + "\n")
            result = subprocess.run(
                [str(MODULE / "hooks" / "parse_fail_guard.sh")],
                input=json.dumps({"transcript_path": str(transcript)}),
                capture_output=True, text=True, timeout=10,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("upstream cause is not established", result.stdout)
            self.assertIn("not a validated failure threshold", result.stdout)
            for claim in ("server-side", "failure rate rises", "~10x", "GLM streaming truncation"):
                self.assertNotIn(claim, result.stdout)

    def test_hook_does_not_warn_about_context_without_failures(self):
        with tempfile.TemporaryDirectory() as directory:
            transcript = Path(directory) / "session.jsonl"
            transcript.write_text(json.dumps({
                "type": "assistant",
                "message": {"model": "other-model", "usage": {"input_tokens": 500000}, "content": "ok"},
            }) + "\n")
            result = subprocess.run(
                [str(MODULE / "hooks" / "parse_fail_guard.sh")],
                input=json.dumps({"transcript_path": str(transcript)}),
                capture_output=True, text=True, timeout=10,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout, "")

    def test_installer_rejects_invalid_settings_and_unmanaged_files(self):
        with tempfile.TemporaryDirectory() as directory:
            claude_dir = Path(directory) / "claude"
            claude_dir.mkdir()
            environment = {**os.environ, "CLAUDE_CONFIG_DIR": str(claude_dir), "HOME": directory}
            settings = claude_dir / "settings.json"
            settings.write_text("{invalid json")
            refused = self.run_script("install.sh", environment)
            self.assertNotEqual(refused.returncode, 0)
            self.assertEqual(settings.read_text(), "{invalid json")

            settings.write_text("{}")
            skill = claude_dir / "skills" / "parse-recovery" / "SKILL.md"
            skill.parent.mkdir(parents=True)
            skill.write_text("user-owned")
            refused = self.run_script("install.sh", environment)
            self.assertNotEqual(refused.returncode, 0)
            self.assertEqual(skill.read_text(), "user-owned")

    def test_uninstall_preserves_unknown_files_and_modified_content(self):
        with tempfile.TemporaryDirectory() as directory:
            claude_dir = Path(directory) / "claude"
            claude_dir.mkdir()
            environment = {**os.environ, "CLAUDE_CONFIG_DIR": str(claude_dir), "HOME": directory}
            installed = self.run_script("install.sh", environment)
            self.assertEqual(installed.returncode, 0, installed.stderr)
            unknown = claude_dir / "skills" / "parse-recovery" / "notes.txt"
            unknown.write_text("keep")
            hook = claude_dir / "hooks" / "parse_fail_guard.sh"
            hook.write_text("modified")
            removed = self.run_script("uninstall.sh", environment)
            self.assertNotEqual(removed.returncode, 0)
            self.assertEqual(hook.read_text(), "modified")
            self.assertEqual(unknown.read_text(), "keep")


if __name__ == "__main__":
    unittest.main()
