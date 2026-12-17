import importlib.util
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "skills" / "bioinfo-daily" / "scripts"


def load_script(name):
    spec = importlib.util.spec_from_file_location(name.replace("-", "_"), SCRIPTS / name)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class BioinfoDailyTests(unittest.TestCase):
    def test_entrypoints_execute_help_without_network_or_output_files(self):
        for name in ("pubmed_search.py", "pubmed_fetch.py"):
            result = subprocess.run(
                [sys.executable, str(SCRIPTS / name), "--help"],
                capture_output=True,
                text=True,
                timeout=10,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("usage:", result.stdout)

    def test_http_errors_do_not_expose_credentials(self):
        for name, function, args in (
            ("pubmed_search.py", "search_pubmed", ("cancer", "2026/12/16")),
            ("pubmed_fetch.py", "fetch_article_details", (["123"],)),
        ):
            module = load_script(name)
            module.NCBI_EMAIL = "private@example.test"
            module.NCBI_API_KEY = "private-api-key"
            with patch.object(module.requests, "get", side_effect=module.requests.HTTPError("https://example.test?api_key=private-api-key")):
                with patch("builtins.print") as output:
                    function = getattr(module, function)
                    self.assertEqual(function(*args), [] if function.__name__ == "search_pubmed" else [])
            printed = " ".join(str(call) for call in output.call_args_list)
            self.assertNotIn("private-api-key", printed)
            self.assertNotIn("private@example.test", printed)

    def test_detail_http_errors_do_not_expose_credentials(self):
        module = load_script("pubmed_search.py")
        module.NCBI_EMAIL = "private@example.test"
        module.NCBI_API_KEY = "private-api-key"
        with patch.object(module.requests, "get", side_effect=module.requests.HTTPError("https://example.test?api_key=private-api-key")):
            with patch("builtins.print") as output:
                self.assertEqual(module.fetch_article_details(["123"]), [])
        printed = " ".join(str(call) for call in output.call_args_list)
        self.assertNotIn("private-api-key", printed)
        self.assertNotIn("private@example.test", printed)

    def test_fetch_main_returns_zero_after_writing_output(self):
        module = load_script("pubmed_fetch.py")
        module.NCBI_API_KEY = "test-key"
        with tempfile.TemporaryDirectory() as directory:
            with patch.object(module, "get_yesterday_date", return_value="2026/12/16"), patch.object(
                module, "search_pubmed", return_value=[]
            ), patch.object(module, "filter_high_impact", return_value=[]), patch(
                "builtins.open", unittest.mock.mock_open()
            ), patch("builtins.print"):
                result = module.main()
            self.assertEqual(result, 0)

    def test_shell_wrapper_is_portable_and_location_independent(self):
        with tempfile.TemporaryDirectory() as directory:
            fake_bin = Path(directory)
            python = fake_bin / "python3"
            python.write_text("#!/bin/sh\nprintf '2026/12/16\\n'\n")
            python.chmod(0o755)
            environment = {**os.environ, "PATH": str(fake_bin) + os.pathsep + os.environ["PATH"], "NCBI_EMAIL": "test@example.test", "NCBI_API_KEY": "test-key"}
            script = ROOT / "skills" / "bioinfo-daily" / "scripts" / "generate_daily.sh"
            result = subprocess.run(["bash", "-n", str(script)], capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            result = subprocess.run(["bash", str(script)], capture_output=True, text=True, env=environment, timeout=10)
            self.assertNotIn("command not found", result.stderr)
            self.assertNotIn("No such file or directory", result.stderr)

    def test_reading_hint_is_not_a_scientific_quality_score(self):
        module = load_script("pubmed_search.py")
        article = {"title": "A novel breakthrough", "abstract": "", "journal": "Nature"}
        hint = module.calculate_innovation_score(article)
        self.assertGreater(hint, 0)
        summary = module.generate_summary([{**article, "innovation_score": hint}])
        self.assertIn("非质量或创新性评价", summary)
        self.assertNotIn("亮点研究", summary)

    def test_daily_output_does_not_label_journal_tier_or_importance(self):
        module = load_script("pubmed_search.py")
        article = {
            "title": "A cancer study",
            "abstract": "",
            "journal": "Nature",
            "categories": {"🧬 生物信息学"},
            "category": "🧬 生物信息学",
            "first_author": "Doe",
            "year": "2026",
            "pmid": "123",
            "innovation_score": 100,
        }
        report = module.generate_daily_report([article], "2026/12/16")
        for label in ("【顶刊】", "重要研究进展", "高影响力文献"):
            self.assertNotIn(label, report)
        self.assertIn("选定期刊文献", report)


if __name__ == "__main__":
    unittest.main()
