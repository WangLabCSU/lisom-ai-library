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
                result = module.main(Path(directory))
            self.assertEqual(result, 0)

    def test_shell_wrapper_is_portable_and_location_independent(self):
        scripts = (
            ROOT / "skills" / "bioinfo-daily" / "cron_wrapper.sh",
            ROOT / "skills" / "bioinfo-daily" / "scripts" / "generate_daily.sh",
        )
        for script in scripts:
            with self.subTest(script=script):
                environment = {key: value for key, value in os.environ.items() if key not in {"NCBI_EMAIL", "NCBI_API_KEY"}}
                result = subprocess.run(["bash", str(script), "--help"], capture_output=True, text=True, env=environment, timeout=10)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn("--output-dir", result.stdout)
                self.assertIn("usage:", result.stdout)
        for script in scripts:
            result = subprocess.run(["bash", "-n", str(script)], capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)

    def test_successful_search_writes_to_fresh_output_directory(self):
        module = load_script("pubmed_search.py")
        with tempfile.TemporaryDirectory() as directory, patch.object(module, "get_yesterday_date", return_value="2026/12/16"), patch.object(
            module, "search_pubmed", return_value=[]
        ), patch.object(module.time, "sleep"), patch("builtins.print"):
            self.assertEqual(module.main(Path(directory)), 0)
            runs = list(Path(directory).iterdir())
            self.assertEqual(len(runs), 1)
            self.assertTrue((runs[0] / "bioinfo_daily_20261216.txt").is_file())
            self.assertTrue((runs[0] / "bioinfo_daily_20261216.md").is_file())

    def test_successful_fetch_writes_to_fresh_output_directory(self):
        module = load_script("pubmed_fetch.py")
        with tempfile.TemporaryDirectory() as directory, patch.object(module, "get_yesterday_date", return_value="2026/12/16"), patch.object(
            module, "search_pubmed", return_value=[]
        ), patch.object(module.time, "sleep"), patch("builtins.print"):
            self.assertEqual(module.main(Path(directory)), 0)
            runs = list(Path(directory).iterdir())
            self.assertEqual(len(runs), 1)
            self.assertTrue((runs[0] / "bioinfo_raw_20261216.json").is_file())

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

    def test_inline_xml_markup_does_not_truncate_title_or_abstract(self):
        xml = b"""<PubmedArticleSet><PubmedArticle><MedlineCitation><Article>
        <ArticleTitle>A <i>BRCA1</i> study</ArticleTitle>
        <Abstract><AbstractText>A <b>useful</b> abstract</AbstractText></Abstract>
        <Journal><Title>Nature</Title></Journal>
        </Article></MedlineCitation><MedlineCitation><PMID>123</PMID></MedlineCitation><PubmedData><ArticleIdList><ArticleId IdType="doi">10.1234/test</ArticleId></ArticleIdList></PubmedData></PubmedArticle></PubmedArticleSet>"""
        for name in ("pubmed_search.py", "pubmed_fetch.py"):
            with self.subTest(script=name):
                module = load_script(name)
                response = unittest.mock.Mock()
                response.content = xml
                with patch.object(module.requests, "get", return_value=response):
                    article = module.fetch_article_details(["123"], raise_on_error=True)[0]
                self.assertEqual(article["title"], "A BRCA1 study")
                self.assertEqual(article["abstract"], "A useful abstract")

    def test_highlights_are_explicit_keyword_hints(self):
        module = load_script("pubmed_search.py")
        article = {"title": "Cancer study", "abstract": "CAR-T checkpoint", "categories": {"🦠 肿瘤免疫"}}
        hint = module.generate_highlight_v2(article)
        self.assertIn("关键词", hint)
        self.assertNotIn("揭示", hint)
        self.assertNotIn("开发", hint)


if __name__ == "__main__":
    unittest.main()
