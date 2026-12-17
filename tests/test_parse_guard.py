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
            self.assertEqual(hook_commands, [str(hook)])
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


if __name__ == "__main__":
    unittest.main()
