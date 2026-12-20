#!/usr/bin/env python3
"""Extract review-relevant text and locators from a scientific PDF."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

import fitz


SECTION_PATTERNS = {
    "abstract": r"\babstract\b",
    "methods": r"\b(methods?|materials? and methods?|methodology)\b",
    "results": r"\bresults?\b",
    "discussion": r"\bdiscussion\b",
    "conclusion": r"\bconclusions?\b",
    "data_availability": r"\b(data availability|availability of data|data sharing|data and code availability)\b",
    "code_availability": r"\b(code availability|software availability|availability and implementation)\b",
    "statistics": r"\b(statistical analysis|statistics|statistical methods)\b",
    "ethics": r"\b(ethics approval|ethical approval|consent to participate)\b",
    "conflict": r"\b(conflict of interest|competing interests?|declaration of interests?)\b",
    "funding": r"\bfunding\b",
    "ai_use": r"\b(use of ai|generative ai|large language model|chatgpt)\b",
    "supplementary": r"\b(supplementary|supporting information|additional file)\b",
    "limitations": r"\blimitations?\b",
}


def clean(text: str) -> str:
    text = text.replace("\u00ad", "")
    text = re.sub(r"[ \t]+\n", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def locate(text: str, pattern: str, radius: int = 420) -> list[dict]:
    hits = []
    for match in re.finditer(pattern, text, re.IGNORECASE):
        start = max(0, match.start() - 100)
        end = min(len(text), match.end() + radius)
        hits.append(
            {
                "start": match.start(),
                "heading": match.group(0),
                "excerpt": clean(text[start:end]).replace("\n", " ")[:900],
            }
        )
        if len(hits) >= 8:
            break
    return hits


def count_captions(page_text: str) -> dict:
    fig = re.findall(r"(?im)^\s*(?:fig(?:ure)?\.?\s*\d+[A-Za-z]?)\b", page_text)
    tab = re.findall(r"(?im)^\s*(?:table\s*\d+[A-Za-z]?)\b", page_text)
    return {"figures": len(fig), "tables": len(tab)}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("pdf", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--max-quote", type=int, default=900)
    args = parser.parse_args()
    if args.max_quote < 0:
        parser.error("--max-quote must be non-negative")

    source = args.pdf.resolve()
    output = args.out.resolve()
    for name in ("full_text.txt", "extract.json"):
        target = output / name
        if target == source:
            parser.error("output files must not overwrite the input PDF")
        if target.exists() or target.is_symlink():
            parser.error(f"refusing to overwrite existing output: {target}")

    with fitz.open(source) as doc:
        metadata = doc.metadata or {}
        pages = []
        page_map = []
        for index, page in enumerate(doc, start=1):
            text = clean(page.get_text("text"))
            pages.append(text)
            page_map.append(
                {
                    "page": index,
                    "chars": len(text),
                    "images": len(page.get_images(full=True)),
                    "captions": count_captions(text),
                }
            )
        page_count = len(doc)

    full = "\n\n".join(f"===== PDF PAGE {i} =====\n{t}" for i, t in enumerate(pages, 1))
    output.mkdir(parents=True, exist_ok=True)
    full_text_path = output / "full_text.txt"
    try:
        with full_text_path.open("x", encoding="utf-8") as handle:
            handle.write(full)
    except FileExistsError:
        raise SystemExit(f"Refusing to overwrite existing output: {full_text_path}")

    section_hits = {}
    for name, pattern in SECTION_PATTERNS.items():
        found = locate(full, pattern)
        for hit in found:
            prefix = full[: hit["start"]]
            hit["pdf_page"] = prefix.count("===== PDF PAGE ") or 1
            hit["excerpt"] = hit["excerpt"][: args.max_quote]
        section_hits[name] = found

    doi_candidates = sorted(
        set(re.findall(r"10\.\d{4,9}/[^\s\"'<>()\[\],;]+", full[:30000]))
    )
    accession_candidates = sorted(
        set(
            re.findall(
                r"\b(?:GSE\d{3,}|PRJNA\d+|PRJEB\d+|EGA\d+|dbGaP\s*\d+|phs\d+|SRP\d+|HRA\d+)\b",
                full,
                re.IGNORECASE,
            )
        )
    )

    pages_without_text = [page["page"] for page in page_map if page["chars"] == 0]
    warnings = ["DOI and accession values are regex candidates, not verified identifiers."]
    if pages_without_text:
        if len(pages_without_text) == page_count:
            warnings.append(
                "No selectable text was found. The PDF may be scanned or image-only; OCR and human review are required."
            )
        else:
            warnings.append(
                f"Pages without selectable text: {pages_without_text}. OCR and human review are required before audit conclusions."
            )

    result = {
        "source_pdf": str(source),
        "sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
        "metadata": metadata,
        "page_count": page_count,
        "pages_without_text": pages_without_text,
        "extraction_warnings": warnings,
        "doi_candidates": doi_candidates[:12],
        "accession_candidates": accession_candidates[:80],
        "section_hits": section_hits,
        "page_map": page_map,
        "total_caption_counts": {
            "figures": sum(p["captions"]["figures"] for p in page_map),
            "tables": sum(p["captions"]["tables"] for p in page_map),
        },
    }
    extract_path = output / "extract.json"
    try:
        with extract_path.open("x", encoding="utf-8") as handle:
            json.dump(result, handle, ensure_ascii=False, indent=2)
    except FileExistsError:
        raise SystemExit(f"Refusing to overwrite existing output: {extract_path}")

    print(f"Wrote {output / 'full_text.txt'}")
    print(f"Wrote {output / 'extract.json'}")
    print(
        f"Pages={page_count} chars={len(full)} figures~{result['total_caption_counts']['figures']} "
        f"tables~{result['total_caption_counts']['tables']} accessions={len(accession_candidates)}"
    )
    for warning in result["extraction_warnings"]:
        print(f"WARNING: {warning}", file=sys.stderr)
    if pages_without_text:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
