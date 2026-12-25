#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_registry.py — Package a new IMARCH registry document for GitHub.

Source folder (e.g. RN-8888-2026-MKT-261011-011308/):
    RN-8888-2026-MKT-261011-011308.pdf              (heavy, stays local)
    RN-8888-2026-MKT-261011-011308-pass.pdf
    RN-8888-2026-MKT-261011-011308-certificate.pdf
    README.md                                        (already contains the R2 URL)

Usage:
    python build_registry.py <source_folder>
"""

import argparse
import hashlib
import re
import shutil
import sys
from datetime import datetime
from pathlib import Path

DEST_ROOT = Path(r"C:\Users\user\imarch-registry_doc")
LOCAL_CARDS_DIR = "_local-cards"
DEFAULT_TZ = "+03:00"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def parse_date_from_id(doc_id: str) -> str:
    m = re.search(r"-(\d{6})-(\d{6})$", doc_id)
    if not m:
        return datetime.now().strftime(f"%Y-%m-%dT%H:%M:%S{DEFAULT_TZ}")
    d, t = m.group(1), m.group(2)
    try:
        year = 2000 + int(d[0:2])
        month, day = int(d[2:4]), int(d[4:6])
        hh, mm, ss = int(t[0:2]), int(t[2:4]), int(t[4:6])
        return f"{year:04d}-{month:02d}-{day:02d}T{hh:02d}:{mm:02d}:{ss:02d}{DEFAULT_TZ}"
    except ValueError:
        return datetime.now().strftime(f"%Y-%m-%dT%H:%M:%S{DEFAULT_TZ}")


def transform_readme(content: str):
    """Replace every URL (bare or already a markdown link) with
    [Download PDF](url). Returns (transformed_text, list_of_urls)."""
    pattern = re.compile(
        r'\[[^\]]*\]\((https?://[^\)]+)\)'   # existing markdown link
        r'|'
        r'(https?://[^\s)\]<>"\']+)'         # bare URL
    )
    urls = []

    def repl(m):
        url = m.group(1) or m.group(2)
        trailing = ""
        if not m.group(1):  # bare URL — strip trailing punctuation
            while url and url[-1] in ".,;:!?":
                trailing = url[-1] + trailing
                url = url[:-1]
        urls.append(url)
        return f"[Download PDF]({url}){trailing}"

    return pattern.sub(repl, content), urls


def build_card(base_id, hashes, date_iso, doc_link, pass_link, cert_link):
    return f'''---
title: "{base_id}"
date: {date_iso}
draft: false
tags: ["verdictum", "registry-document"]
id_document: "{base_id}"
description: "Document card for {base_id}"
---

# {base_id}

{{{{< steel_button link="{doc_link}" text="DOC" >}}}}
{{{{< steel_button link="{pass_link}" text="PASSPORT" >}}}}
{{{{< steel_button link="{cert_link}" text="CERTIFICATE" >}}}}

<!-- here may be document annotation -->

## Document Hashes (SHA-256)

### DOC — base document
{hashes["base"]}

text

<button onclick="navigator.clipboard.writeText('{hashes["base"]}')">Copy hash</button>

### PASSPORT
{hashes["pass"]}

text

<button onclick="navigator.clipboard.writeText('{hashes["pass"]}')">Copy hash</button>

### CERTIFICATE
{hashes["certificate"]}

text

<button onclick="navigator.clipboard.writeText('{hashes["certificate"]}')">Copy hash</button>
'''


def main():
    ap = argparse.ArgumentParser(description="Package an IMARCH registry document.")
    ap.add_argument("source", help="Source folder name or path (RN-...)")
    ap.add_argument("--dest", default=str(DEST_ROOT), help="Registry repo root")
    ap.add_argument("--cards-dest", default=None,
                    help=f"Where to write the card MD (default: <dest>/{LOCAL_CARDS_DIR})")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    src = Path(args.source)
    if not src.exists():
        for base in (Path.cwd(), Path(args.dest)):
            c = base / args.source
            if c.exists():
                src = c
                break
    if not src.exists():
        print(f"ERROR: source folder not found: {args.source}")
        sys.exit(1)

    src = src.resolve()
    base_id = src.name
    dest = Path(args.dest) / base_id
    cards_dest = Path(args.cards_dest) if args.cards_dest else Path(args.dest) / LOCAL_CARDS_DIR

    base_pdf = src / f"{base_id}.pdf"
    pass_pdf = src / f"{base_id}-pass.pdf"
    cert_pdf = src / f"{base_id}-certificate.pdf"
    readme_src = src / "README.md"

    for p, required in [(pass_pdf, True), (cert_pdf, True), (readme_src, True), (base_pdf, False)]:
        if not p.exists():
            print(f"{'ERROR' if required else 'WARN'}: missing {p.name}")
            if required:
                sys.exit(1)

    hashes = {
        "base": sha256_file(base_pdf) if base_pdf.exists() else "MISSING",
        "pass": sha256_file(pass_pdf),
        "certificate": sha256_file(cert_pdf),
    }
    for k, v in hashes.items():
        print(f"  SHA-256 {k:12s} = {v}")

    readme_text = readme_src.read_text(encoding="utf-8")
    transformed, urls = transform_readme(readme_text)

    if not urls:
        print("ERROR: no URL found in README.md — cannot determine DOC link")
        sys.exit(1)

    doc_link = urls[0]
    print(f"  DOC link: {doc_link}")

    if args.dry_run:
        print("\n[DRY RUN] no changes made.")
        print(f"  would create: {dest}/")
        print(f"  would copy:   {pass_pdf.name}, {cert_pdf.name}")
        print(f"  would write:  {dest}/README.md")
        print(f"  would write:  {cards_dest}/{base_id}.md")
        return

        dest.mkdir(parents=True, exist_ok=True)
    cards_dest.mkdir(parents=True, exist_ok=True)

    if src.resolve() != dest.resolve():
        shutil.copy2(pass_pdf, dest / pass_pdf.name)
        shutil.copy2(cert_pdf, dest / cert_pdf.name)
        print(f"  copied {pass_pdf.name}, {cert_pdf.name}")
    else:
        print(f"  source == destination, skipping copy (files already in place)")

    (dest / "README.md").write_text(transformed, encoding="utf-8")
    print(f"  wrote {dest}/README.md")

    date_iso = parse_date_from_id(base_id)
    card = build_card(
        base_id, hashes, date_iso,
        doc_link=doc_link,
        pass_link=f"./{base_id}-pass.pdf",
        cert_link=f"./{base_id}-certificate.pdf",
    )
    card_path = cards_dest / f"{base_id}.md"
    card_path.write_text(card, encoding="utf-8")
    print(f"  wrote {card_path}  (local only — do NOT push)")

    print(f"\nDone.")
    print(f"  Public (commit): {dest}")
    print(f"  Local card:      {card_path}")


if __name__ == "__main__":
    main()