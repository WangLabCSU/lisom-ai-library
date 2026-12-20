import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "skills" / "scientific-paper-audit" / "scripts"


def load_script(name):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / name)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class ExtractPaperTests(unittest.TestCase):
    def make_pdf(self, path, text=""):
        fitz = __import__("fitz")
        with fitz.open() as document:
            page = document.new_page()
            if text:
                page.insert_text((72, 72), text)
            document.save(path)

    def run_extractor(self, pdf, output, *extra):
        return subprocess.run(
            [sys.executable, str(SCRIPTS / "extract_paper.py"), str(pdf), "--out", str(output), *extra],
            capture_output=True, text=True, timeout=20,
        )

    def test_rejects_negative_quote_length_before_creating_output(self):
        with tempfile.TemporaryDirectory() as directory:
            pdf = Path(directory) / "paper.pdf"
            self.make_pdf(pdf, "A scientific paper")
            output = Path(directory) / "output"
            result = self.run_extractor(pdf, output, "--max-quote", "-1")
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("non-negative", result.stderr)
            self.assertFalse(output.exists())

    def test_extracts_candidates_without_treating_them_as_verified(self):
        try:
            import fitz
        except ImportError:
            self.skipTest("PyMuPDF is optional")
        with tempfile.TemporaryDirectory() as directory:
            pdf = Path(directory) / "paper.pdf"
            self.make_pdf(pdf, "Abstract Methods Data availability DOI 10.1234/example GSE12345")
            output = Path(directory) / "output"
            result = self.run_extractor(pdf, output)
            self.assertEqual(result.returncode, 0, result.stderr)
            extracted = json.loads((output / "extract.json").read_text())
            self.assertEqual(extracted["doi_candidates"], ["10.1234/example"])
            self.assertEqual(extracted["accession_candidates"], ["GSE12345"])
            self.assertTrue(any("not verified" in warning for warning in extracted["extraction_warnings"]))
            self.assertTrue((output / "full_text.txt").is_file())

    def test_refuses_existing_outputs_and_does_not_change_them(self):
        try:
            import fitz
        except ImportError:
            self.skipTest("PyMuPDF is optional")
        with tempfile.TemporaryDirectory() as directory:
            pdf = Path(directory) / "paper.pdf"
            self.make_pdf(pdf, "A scientific paper")
            output = Path(directory) / "output"
            output.mkdir()
            full_text = output / "full_text.txt"
            full_text.write_text("keep")
            result = self.run_extractor(pdf, output)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("refusing to overwrite", result.stderr)
            self.assertEqual(full_text.read_text(), "keep")
            self.assertFalse((output / "extract.json").exists())

    def test_image_only_pdf_fails_with_ocr_warning(self):
        try:
            import fitz
        except ImportError:
            self.skipTest("PyMuPDF is optional")
        with tempfile.TemporaryDirectory() as directory:
            pdf = Path(directory) / "scanned.pdf"
            self.make_pdf(pdf)
            output = Path(directory) / "output"
            result = self.run_extractor(pdf, output)
            self.assertEqual(result.returncode, 2, result.stderr)
            self.assertIn("OCR", result.stderr)
            extracted = json.loads((output / "extract.json").read_text())
            self.assertTrue(any("image-only" in warning for warning in extracted["extraction_warnings"]))

    def test_partial_scan_fails_and_lists_pages_without_text(self):
        try:
            import fitz
        except ImportError:
            self.skipTest("PyMuPDF is optional")
        with tempfile.TemporaryDirectory() as directory:
            pdf = Path(directory) / "partial.pdf"
            with fitz.open() as document:
                document.new_page().insert_text((72, 72), "Selectable text")
                document.new_page()
                document.save(pdf)
            output = Path(directory) / "output"
            result = self.run_extractor(pdf, output)
            self.assertEqual(result.returncode, 2, result.stderr)
            self.assertIn("[2]", result.stderr)
            extracted = json.loads((output / "extract.json").read_text())
            self.assertEqual(extracted["pages_without_text"], [2])


class RendererTests(unittest.TestCase):
    def valid_report(self):
        return {
            "title_cn": "测试", "title_en": "Test", "journal": "Journal",
            "year": "2026", "doi": "10.1234/test", "article_type": "Original research",
            "author_role": "Author", "role_basis": "Title page", "pages": 1,
            "report_id": "test", "review_date": "2026-12-18", "boundary": "PDF only",
            "evidence": [{"page": 1, "section": "Methods", "quote": "Methods text"}],
            "integrity": {
                "overall_label": "范围有限", "headline": "标题", "summary": "摘要",
                "checks": [{"item": "样本", "check": "计数", "status": "符合", "evidence": "p.1", "note": "一致"}],
                "resources": [], "unverifiable": ["原始数据"],
            },
        }

    def test_integrity_report_validation_rejects_bad_shapes_and_nan(self):
        renderer = load_script("render_integrity_report.py")
        self.assertIsNone(renderer.validate_report(self.valid_report()))
        for path, value in (
            (("title_cn",), ""),
            (("pages",), True),
            (("evidence",), {}),
            (("integrity", "checks"), {}),
            (("integrity", "resources"), [{"name": "missing fields"}]),
        ):
            with self.subTest(path=path):
                report = self.valid_report()
                target = report
                for key in path[:-1]:
                    target = target[key]
                target[path[-1]] = value
                with self.assertRaises(ValueError):
                    renderer.validate_report(report)
        legacy = load_script("render_report.py")
        for field, value in (("value", float("nan")), ("weight", -1)):
            with self.subTest(field=field):
                report = {"scores": [{"value": 80, "weight": 1, field: value}]}
                with self.assertRaises(ValueError):
                    legacy.prepare(report)

    def test_renderers_refuse_existing_output_before_launching_chrome(self):
        for name, report in (
            ("render_integrity_report.py", self.valid_report()),
            ("render_report.py", {"title_cn": "Legacy", "scores": [{"name": "x", "value": 80, "weight": 1}]}),
        ):
            with self.subTest(renderer=name), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                report_path = root / "report.json"
                report_path.write_text(json.dumps(report))
                (root / "Test.html").write_text("keep")
                renderer = load_script(name)
                with patch.object(sys, "argv", [name, str(report_path), "--out", str(root), "--name", "Test"]), patch.object(
                    renderer, "find_chrome"
                ) as chrome:
                    with self.assertRaisesRegex(ValueError, "refusing to overwrite"):
                        renderer.main()
                    chrome.assert_not_called()
                self.assertEqual((root / "Test.html").read_text(), "keep")

    def test_all_pdf_pages_require_selectable_text(self):
        try:
            import fitz
        except ImportError:
            self.skipTest("PyMuPDF is optional")
        renderer = load_script("render_integrity_report.py")
        with tempfile.TemporaryDirectory() as directory:
            pdf = Path(directory) / "report.pdf"
            with fitz.open() as document:
                first = document.new_page()
                first.insert_text((72, 72), "Selectable first page text")
                document.new_page()
                document.save(pdf)
            chrome = "/fake/chrome"

            def fake_run(args, **kwargs):
                output = next(arg.split("=", 1)[1] for arg in args if arg.startswith("--print-to-pdf="))
                Path(output).write_bytes(pdf.read_bytes())
                return subprocess.CompletedProcess(args, 0, "", "")

            with patch.object(renderer, "find_chrome", return_value=chrome), patch.object(renderer.subprocess, "run", side_effect=fake_run), patch(
                "builtins.print"
            ), self.assertRaisesRegex(RuntimeError, r"\[2\]"):
                report = self.valid_report()
                with tempfile.TemporaryDirectory() as source:
                    source_path = Path(source) / "report.json"
                    source_path.write_text(json.dumps(report))
                    with patch.object(sys, "argv", ["render", str(source_path), "--out", directory, "--name", "Test"]):
                        renderer.main()


if __name__ == "__main__":
    unittest.main()
