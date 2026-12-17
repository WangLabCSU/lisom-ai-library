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
from pathlib import Path

import fitz
from jinja2 import Environment, FileSystemLoader, select_autoescape


SKILL_ROOT = Path(__file__).resolve().parent.parent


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
    args = parser.parse_args()

    report = json.loads(args.json.read_text(encoding="utf-8"))
    if "integrity" not in report:
        raise ValueError("report JSON must contain an 'integrity' object")

    report.setdefault("review_date", "")
    report.setdefault("report_id", "")
    report.setdefault("boundary", "仅审查所提供的 PDF 正文与可见补充材料。")

    args.out = args.out.resolve()
    args.out.mkdir(parents=True, exist_ok=True)
    stem = slugify(args.name or report.get("title_en") or report.get("title_cn") or "report")
    html_path = args.out / f"{stem}.html"
    pdf_path = args.out / f"{stem}.pdf"

    css = (SKILL_ROOT / "assets" / "integrity_report.css").read_text(encoding="utf-8")
    css = css.replace("{{ report_id }}", report["report_id"])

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

    doc = fitz.open(pdf_path)
    if len(doc) == 0:
        raise RuntimeError("Chrome produced an empty PDF")
    if len(doc[0].get_text()) < 20:
        raise RuntimeError("PDF first page has too little selectable text")
    print(f"Wrote {pdf_path} ({len(doc)} pages, first-page chars={len(doc[0].get_text())})")
    print(f"Wrote {html_path}")


if __name__ == "__main__":
    main()
