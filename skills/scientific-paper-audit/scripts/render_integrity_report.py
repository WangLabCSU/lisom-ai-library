#!/usr/bin/env python3
"""Render a formal Chinese research-integrity self-audit report to PDF."""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import tempfile
import time
from html import escape
from pathlib import Path

import fitz
from jinja2 import Environment, FileSystemLoader, select_autoescape


SKILL_ROOT = Path(__file__).resolve().parent.parent


def require_text(report: dict, key: str) -> None:
    value = report.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"report.{key} must be non-empty text")


def validate_report(report: dict) -> None:
    for key in ("title_cn", "title_en", "journal", "doi", "article_type", "author_role", "role_basis"):
        require_text(report, key)
    for key in ("report_id", "review_date", "boundary"):
        require_text(report, key)
    pages = report.get("pages")
    if isinstance(pages, bool) or not isinstance(pages, int) or pages < 0:
        raise ValueError("report.pages must be a non-negative integer")
    year = report.get("year")
    if isinstance(year, bool) or not isinstance(year, (str, int)) or not str(year).strip():
        raise ValueError("report.year must be non-empty text or an integer")
    if not isinstance(report.get("evidence"), list) or any(not isinstance(row, dict) for row in report["evidence"]):
        raise ValueError("report.evidence must be an array of objects")
    integrity = report.get("integrity")
    if not isinstance(integrity, dict):
        raise ValueError("report.integrity must be an object")
    for key in ("overall_label", "headline", "summary"):
        if not isinstance(integrity.get(key), str) or not integrity[key].strip():
            raise ValueError(f"report.integrity.{key} must be non-empty text")
    for key in ("checks", "resources", "unverifiable"):
        value = integrity.get(key, [])
        if not isinstance(value, list):
            raise ValueError(f"report.integrity.{key} must be an array")
        expected = str if key == "unverifiable" else dict
        if any(not isinstance(item, expected) for item in value):
            raise ValueError(f"report.integrity.{key} has an invalid item type")
    for index, row in enumerate(report["evidence"]):
        if not isinstance(row.get("quote"), str) or not row["quote"].strip():
            raise ValueError(f"report.evidence[{index}].quote must be non-empty text")
        page = row.get("page")
        if isinstance(page, bool) or not isinstance(page, int) or page < 1:
            raise ValueError(f"report.evidence[{index}].page must be a positive integer")
    for index, check in enumerate(integrity.get("checks", [])):
        for key in ("item", "check", "status", "evidence", "note"):
            if not isinstance(check.get(key), str):
                raise ValueError(f"report.integrity.checks[{index}].{key} must be text")
    for index, resource in enumerate(integrity.get("resources", [])):
        for key in ("name", "label", "url", "access", "status"):
            if not isinstance(resource.get(key), str):
                raise ValueError(f"report.integrity.resources[{index}].{key} must be text")
    for key in ("organization", "department", "report_context"):
        if key in report and (not isinstance(report[key], str) or (key != "department" and not report[key].strip())):
            raise ValueError(f"report.{key} must be non-empty text when provided")


def find_chrome() -> str:
    candidates = [
        os.environ.get("CHROME_BIN", ""),
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "/Applications/Chromium.app/Contents/MacOS/Chromium",
        shutil.which("google-chrome") or "",
        shutil.which("chromium") or "",
        shutil.which("chromium-browser") or "",
    ]
    for candidate in candidates:
        if candidate and Path(candidate).exists():
            return candidate
    raise RuntimeError("Google Chrome/Chromium not found; set CHROME_BIN.")


def slugify(value: str) -> str:
    value = re.sub(r"[^\w\u4e00-\u9fff-]+", "_", value, flags=re.UNICODE)
    value = re.sub(r"_+", "_", value).strip("_")
    return value[:90] or "report"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("json", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--name")
    parser.add_argument("--force", action="store_true", help="replace existing HTML/PDF for this report")
    args = parser.parse_args()

    report = json.loads(args.json.read_text(encoding="utf-8"))
    validate_report(report)

    report.setdefault("review_date", "")
    report.setdefault("report_id", "")
    report.setdefault("boundary", "仅审查所提供的 PDF 正文与可见补充材料。")
    report.setdefault("organization", "科研诚信与数据真实性自查")
    report.setdefault("department", "")
    report.setdefault("report_context", "本报告为基于指定材料的科研诚信与数据真实性自查，由 AI 辅助生成，供作者或指定机构自查使用。")

    args.out = args.out.resolve()
    args.out.mkdir(parents=True, exist_ok=True)
    stem = slugify(args.name or report.get("title_en") or report.get("title_cn") or "report")
    html_path = args.out / f"{stem}.html"
    pdf_path = args.out / f"{stem}.pdf"
    if not args.force and (html_path.exists() or html_path.is_symlink() or pdf_path.exists() or pdf_path.is_symlink()):
        raise ValueError(f"refusing to overwrite existing report: {html_path} or {pdf_path}; use --force explicitly")

    css = (SKILL_ROOT / "assets" / "integrity_report.css").read_text(encoding="utf-8")
    css = css.replace("{{ report_id }}", escape(report["report_id"], quote=True))
    header = " · ".join(filter(None, (report["organization"], report["department"])))
    css = css.replace("{{ report_header }}", escape(header, quote=True))

    env = Environment(
        loader=FileSystemLoader(str(SKILL_ROOT / "assets")),
        autoescape=select_autoescape(["html", "xml"]),
    )
    template = env.get_template("integrity_report.html")
    html = template.render(r=report, css=css)
    html_path.write_text(html, encoding="utf-8")

    chrome = find_chrome()
    last_error = None
    for attempt in range(1, 4):
        pdf_path.unlink(missing_ok=True)
        with tempfile.TemporaryDirectory(prefix="integrity_audit_") as tmp:
            cmd = [
                chrome,
                "--headless=new",
                "--disable-gpu",
                "--no-sandbox",
                "--no-pdf-header-footer",
                f"--user-data-dir={Path(tmp) / 'chrome-profile'}",
                f"--print-to-pdf={pdf_path}",
                html_path.resolve().as_uri(),
            ]
            result = subprocess.run(
                cmd,
                check=False,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
            )
        if result.returncode == 0 and pdf_path.exists():
            break
        last_error = result.stderr.strip() or f"Chrome exit status {result.returncode}"
        if attempt < 3:
            time.sleep(1.5)
    else:
        raise RuntimeError(f"Chrome failed to render {html_path}: {last_error}")

    with fitz.open(pdf_path) as doc:
        if len(doc) == 0:
            raise RuntimeError("Chrome produced an empty PDF")
        page_char_counts = [len(page.get_text()) for page in doc]
        empty_pages = [index for index, count in enumerate(page_char_counts, start=1) if count < 20]
        if empty_pages:
            raise RuntimeError(f"PDF pages have too little selectable text: {empty_pages}")
        print(f"Wrote {pdf_path} ({len(doc)} pages, chars/page={page_char_counts})")
    print(f"Wrote {html_path}")


if __name__ == "__main__":
    main()
