#!/usr/bin/env python3
"""Render a scientific-paper audit JSON file to HTML and PDF."""

from __future__ import annotations

import argparse
import json
import math
import os
import re
import shutil
import subprocess
import tempfile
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


def grade_for(score: float) -> str:
    if score >= 85:
        return "A"
    if score >= 70:
        return "B"
    if score >= 55:
        return "C"
    return "D"


def slugify(value: str) -> str:
    value = re.sub(r"[^\w\u4e00-\u9fff-]+", "_", value, flags=re.UNICODE)
    value = re.sub(r"_+", "_", value).strip("_")
    return value[:90] or "report"


def prepare(report: dict) -> dict:
    scores = report.get("scores", [])
    if not scores:
        raise ValueError("report.scores must contain at least one scored dimension")
    weighted = sum(float(s["value"]) * float(s.get("weight", 0)) for s in scores)
    weight_sum = sum(float(s.get("weight", 0)) for s in scores)
    if weight_sum:
        weighted = weighted / weight_sum
    report.setdefault("overall_score", round(weighted, 1))
    report["overall_score"] = round(float(report["overall_score"]), 1)
    report.setdefault("grade", grade_for(report["overall_score"]))
    report["score_angle"] = max(0, min(100, report["overall_score"]))
    for score in scores:
        value = float(score["value"])
        weight = float(score.get("weight", 0))
        if not math.isfinite(value) or not 0 <= value <= 100:
            raise ValueError("legacy score values must be finite numbers between 0 and 100")
        if not math.isfinite(weight) or weight < 0:
            raise ValueError("legacy score weights must be finite non-negative numbers")
        score["color"] = score_color(value)
    report["finding_counts"] = {
        priority: sum(1 for f in report.get("findings", []) if f.get("priority") == priority)
        for priority in ("P0", "P1", "P2")
    }
    report.setdefault("review_date", "")
    report.setdefault("report_id", "")
    report.setdefault("boundary", "仅审查所提供的 PDF 正文及可见材料。")
    report.setdefault("study", {})
    report.setdefault("figure_audit", {})
    for key in ("data_inventory", "data_audit", "stats_audit", "repro_audit"):
        for item in report.get(key, []):
            item.setdefault("status_class", status_class(item.get("status", "")))
    for item in report.get("figure_audit", {}).get("checks", []):
        item.setdefault("status_class", status_class(item.get("status", "")))
    return report


def score_color(value: float) -> str:
    if value >= 85:
        return "#167d6d"
    if value >= 70:
        return "#3a6ea5"
    if value >= 55:
        return "#b7791f"
    return "#b04444"


def status_class(status: str) -> str:
    return {
        "已核验": "pass",
        "部分满足": "partial",
        "待补强": "risk",
        "需作者确认": "partial",
        "不适用": "na",
    }.get(status, "na")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("json", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--name")
    parser.add_argument("--keep-html", action="store_true")
    parser.add_argument("--force", action="store_true", help="replace existing legacy HTML/PDF")
    args = parser.parse_args()

    report = prepare(json.loads(args.json.read_text(encoding="utf-8")))
    args.out.mkdir(parents=True, exist_ok=True)
    stem = slugify(args.name or report.get("title_en") or report.get("title_cn") or "report")
    html_path = args.out / f"{stem}.html"
    pdf_path = args.out / f"{stem}.pdf"
    if not args.force and (html_path.exists() or html_path.is_symlink() or pdf_path.exists() or pdf_path.is_symlink()):
        raise ValueError(f"refusing to overwrite existing legacy report: {html_path} or {pdf_path}; use --force explicitly")

    env = Environment(
        loader=FileSystemLoader(str(SKILL_ROOT / "assets")),
        autoescape=select_autoescape(["html", "xml"]),
    )
    template = env.get_template("report.html")
    html = template.render(
        r=report,
        css=(SKILL_ROOT / "assets" / "report.css").read_text(encoding="utf-8"),
    )
    html_path.write_text(html, encoding="utf-8")

    chrome = find_chrome()
    with tempfile.TemporaryDirectory(prefix="paper_audit_") as tmp:
        user_data = Path(tmp) / "chrome-profile"
        cmd = [
            chrome,
            "--headless=new",
            "--disable-gpu",
            "--no-sandbox",
            "--no-pdf-header-footer",
            f"--user-data-dir={user_data}",
            f"--print-to-pdf={pdf_path}",
            html_path.resolve().as_uri(),
        ]
        subprocess.run(cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)

    with fitz.open(pdf_path) as doc:
        if len(doc) == 0:
            raise RuntimeError("Chrome produced an empty PDF")
        page_char_counts = [len(page.get_text()) for page in doc]
        empty_pages = [index for index, count in enumerate(page_char_counts, start=1) if count < 20]
        if empty_pages:
            raise RuntimeError(f"PDF pages have too little selectable text: {empty_pages}")
        print(f"Wrote {pdf_path} ({len(doc)} pages, chars/page={page_char_counts})")
    print(f"Wrote {html_path}")
    print("Note: --keep-html is retained for CLI compatibility; HTML is always retained for auditability.")


if __name__ == "__main__":
    main()
