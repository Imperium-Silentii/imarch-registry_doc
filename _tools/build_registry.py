#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_registry.py — Package a new IMARCH registry document for GitHub.

Source folder (e.g. RN-8888-2026-MKT-261011-011308/):
    RN-8888-2026-MKT-261011-011308.pdf              (heavy, stays local / R2)
    RN-8888-2026-MKT-261011-011308-pass.pdf
    RN-8888-2026-MKT-261011-011308-certificate.pdf
    README.md                                        (contains the R2 URL)

Usage:
    python build_registry.py <source_folder> [metadata options]

Metadata options are all optional. If not provided, TODO_* placeholders
are written to the card — fill them in manually afterwards.

--hash-vault is optional: if omitted, the hash_vault_sha256 line is
omitted from the card frontmatter entirely.
"""

import argparse
import hashlib
import re
import shutil
import sys
import time
from datetime import datetime
from pathlib import Path

# ─── CONFIG ──────────────────────────────────────────────────────────────────
DEST_ROOT = Path(r"C:\Users\user\imarch-registry_doc")
LOCAL_CARDS_DIR = "_local-cards"
DEFAULT_TZ = "+03:00"

GITHUB_BLOB = "https://github.com/Imperium-Silentii/imarch-registry_doc/blob/main"
SITE_BASE = "https://imarch.ltd"

LANGUAGES = [
    ("LA", "Latina"),
    ("AR", "العربية (Arabic)"),
    ("ZH", "中文 (Chinese)"),
    ("EN", "English"),
    ("FR", "Français (French)"),
    ("RU", "Русский (Russian)"),
    ("ES", "Español (Spanish)"),
    ("UK", "Українська (Ukrainian)"),
]


# ─── HELPERS ─────────────────────────────────────────────────────────────────
def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def safe_copy(src, dst, retries=5, delay=2):
    """Copy with retries on WinError 32 (file locked by another process)."""
    for attempt in range(retries):
        try:
            shutil.copy2(src, dst)
            return
        except PermissionError:
            if attempt == retries - 1:
                raise
            print(f"  file locked, waiting {delay}s... (attempt {attempt + 1}/{retries})")
            time.sleep(delay)


def parse_date_from_id(doc_id: str) -> str:
    """Extract date from ID like RN-8888-2026-MKT-261011-011308 → ISO timestamp."""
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
    """Replace every URL (bare or markdown link) with [Download PDF](url)."""
    pattern = re.compile(
        r'\[[^\]]*\]\((https?://[^\)]+)\)'
        r'|'
        r'(https?://[^\s)\]<>"\']+)'
    )
    urls = []

    def repl(m):
        url = m.group(1) or m.group(2)
        trailing = ""
        if not m.group(1):
            while url and url[-1] in ".,;:!?":
                trailing = url[-1] + trailing
                url = url[:-1]
        urls.append(url)
        return f"[Download PDF]({url}){trailing}"

    return pattern.sub(repl, content), urls


def build_reverse_verification(base_id: str) -> str:
    slug = base_id.lower()
    rows = []
    for i, (code, lang) in enumerate(LANGUAGES, 1):
        url = f"{SITE_BASE}/{code.lower()}/docs/archivum/{slug}/"
        rows.append(f"| {i} | **{code}** | {lang} | {url} |")
    table = "\n".join(rows)
    return (
        "## Reverse Verification (Site Cards)\n\n"
        "| # | Code | Language | Verification Card URL |\n"
        "| :--- | :--- | :--- | :--- |\n"
        f"{table}\n"
    )


def build_card(base_id, hashes, date_iso, doc_link, pass_link, cert_link, meta):
    slug = base_id.lower()
    site_ru = f"/ru/docs/archivum/{slug}/"
    reverse = build_reverse_verification(base_id)

    # Optional vault hash line — omitted if not provided
    hash_vault_line = ""
    if meta.get("hash_vault"):
        hash_vault_line = f'hash_vault_sha256: "{meta["hash_vault"]}"\n'

    return f'''---
title: "{base_id}"
date: {date_iso}
draft: false
tags: ["verdictum", "registry-document", "imarch", "documents"]
id_document: "{base_id}"
doc_id: "{meta['doc_id']}"
registry_code: "{meta['registry_code']}"
author: "{meta['author']}"
status: "{meta['status']}"
license: "{meta['license']}"
description: "{meta['description']}"
hash_doc_sha256: "{hashes['base']}"
hash_passport_sha256: "{hashes['pass']}"
hash_certificate_sha256: "{hashes['certificate']}"
{hash_vault_line}---

<!-- ===== DOCUMENT CARD ===== -->

{{{{< square-image 
     src="/images/boutique/diploma-1.webp" 
     alt="IMARCH Registry Card"
     class="fade-in-up" >}}}}

<div style="background: linear-gradient(145deg, #f8f3ec, #eee8df); border: 1.5px solid #c0b09a; border-radius: 20px; padding: clamp(1.2rem, 4vw, 2.2rem); margin: 1.5rem auto; box-shadow: 0 4px 15px rgba(0,0,0,0.04); max-width: 100%; box-sizing: border-box;">
<div style="display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 0.5rem; border-bottom: 1px solid #d5c8b6; padding-bottom: 0.85rem; margin-bottom: 1.25rem;">
<span style="display: inline-block; font-size: 0.7rem; font-weight: 700; text-transform: uppercase; letter-spacing: 1.5px; color: #fdfaf5; background: #2c2416; padding: 0.3rem 0.85rem; border-radius: 6px;">{meta['status']} · REGISTRY ACT</span>
<span style="font-family: monospace; font-size: 0.8rem; font-weight: 700; color: #6a5a4a;">ID: {base_id}</span>
</div>
<div style="text-align: left; margin-bottom: 1.5rem;">
<h3 style="margin: 0 0 0.6rem 0; font-size: clamp(1.2rem, 3.5vw, 1.55rem); font-weight: 800; color: #2c2416; letter-spacing: 0.3px;">ПАСПОРТ ЦИФРОВОГО АРТЕФАКТА</h3>
<div style="font-size: 0.85rem; color: #4a3a2a; line-height: 1.6; background: rgba(255,255,255,0.45); padding: 0.85rem 1rem; border-radius: 12px; border: 1px solid #e0d6c8;">
<strong>Registry ID:</strong> {base_id}<br>
<strong>Document ID:</strong> {meta['doc_id']}<br>
<strong>Verification Marker:</strong> {meta['registry_code']}<br>
<strong>Author:</strong> {meta['author']}<br>
<strong>Status:</strong> {meta['status']} · <code>{meta['license']}</code><br>
<strong>Date:</strong> {date_iso}
</div>
</div>

<!-- ===== NAVIGATION ===== -->
{{{{< steel_button link="{site_ru}" text="Читать на сайте" margin="0.5rem" style="background: #4a3a2a;" >}}}}

<div style="background: #fdfaf5; border: 1px solid #d5c8b6; border-radius: 16px; padding: clamp(1rem, 3vw, 1.5rem); margin: 1.5rem 0; text-align: center;">
<span style="font-size: clamp(2rem, 5vw, 2.6rem); display: block; margin-bottom: 0.4rem;">📑</span>
<div style="font-size: clamp(1.1rem, 3.5vw, 1.4rem); font-weight: 800; color: #2c2416; margin-bottom: 0.4rem;">{base_id}</div>
<div style="font-size: clamp(0.9rem, 2.5vw, 1rem); color: #4a3a2a; margin-bottom: 1.2rem; line-height: 1.5;">
{meta['description']}
</div>
<div style="display: flex; justify-content: center; flex-wrap: wrap; gap: 0.6rem;">
<a href="{doc_link}" style="display: inline-block; background: #2c2416; color: #ffffff; font-weight: 700; padding: 0.7rem 1.4rem; border-radius: 40px; text-decoration: none;">DOC (R2 PDF)</a>
<a href="{pass_link}" style="display: inline-block; background: #b18b56; color: #ffffff; font-weight: 700; padding: 0.7rem 1.4rem; border-radius: 40px; text-decoration: none;">PASSPORT</a>
<a href="{cert_link}" style="display: inline-block; background: #6a5a4a; color: #ffffff; font-weight: 700; padding: 0.7rem 1.4rem; border-radius: 40px; text-decoration: none;">CERTIFICATE</a>
</div>
</div>

<div style="background: rgba(177, 139, 86, 0.08); border-left: 4px solid #b18b56; padding: 1rem 1.5rem; margin: 1.5rem 0; border-radius: 0 12px 12px 0; text-align: left;">
<p style="margin: 0; font-size: 0.9rem; color: #4a3a2a; line-height: 1.5;">
<strong>Аннотация артефакта</strong><br>

{meta['annotation']}
</p>
<p style="margin: 0.3rem 0 0 0; font-size: 0.8rem; color: #6a5a4a;">Лицензия метаданных: {meta['license']}.</p>
</div>

{{{{< document-card
emoji="📑"
title="{base_id}"
description="{meta['description']}"
discussion="{doc_link}"
passport="./{base_id}-pass.pdf"
certificate="./{base_id}-certificate.pdf"
hash="{hashes['base']}"
hash2="{hashes['pass']}"
hash3="{hashes['certificate']}"
tag="VERDICTUM"
>}}}}

{reverse}

{{{{< steel_button link="/ru/docs/archivum/" text="Вернуться в Архив" margin="0.5rem" style="background: #4a3a2a;" >}}}}

&nbsp;

{{{{< persona-socials >}}}}

<div style="width: 100%; text-align: center; margin: 2rem 0 1.5rem 0;">
<hr style="border: none; height: 1px; background: linear-gradient(to right, transparent, #b18b56, transparent);" />
</div>

&nbsp;

<p style="text-align: center;">Post</p>

<div align="center"> <a href="mailto:info@imarch.ltd"> <img class="imarch-icon" src="/images/ikons/silver/email.png" alt="Email"> </a> </div>

&nbsp;

<p style="text-align: center; margin-top: 2rem;"><a href="#top">⬆ Top</a></p>
'''


def main():
    ap = argparse.ArgumentParser(description="Package an IMARCH registry document.")
    ap.add_argument("source", help="Source folder name or path (RN-...)")
    ap.add_argument("--dest", default=str(DEST_ROOT), help="Registry repo root")
    ap.add_argument("--cards-dest", default=None,
                    help=f"Where to write the card MD (default: <dest>/{LOCAL_CARDS_DIR})")
    ap.add_argument("--dry-run", action="store_true")

    # Metadata (all optional — placeholders if not provided)
    ap.add_argument("--doc-id", default="TODO_DOC_ID", help="Document ID, e.g. RN-0044-GD-0001")
    ap.add_argument("--registry-code", default="TODO_REGISTRY_CODE", help="Verification marker")
    ap.add_argument("--author", default="TODO_AUTHOR", help="Author")
    ap.add_argument("--status", default="TODO_STATUS", help="Status")
    ap.add_argument("--license", default="TODO_LICENSE", help="License")
    ap.add_argument("--description", default="TODO_DESCRIPTION", help="Description")
    ap.add_argument("--hash-vault", default="", help="Vault SHA-256 (optional; omitted if empty)")
    ap.add_argument("--annotation", default="TODO_ANNOTATION", help="Annotation text")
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

    meta = {
        "doc_id": args.doc_id,
        "registry_code": args.registry_code,
        "author": args.author,
        "status": args.status,
        "license": args.license,
        "description": args.description,
        "hash_vault": args.hash_vault,
        "annotation": args.annotation,
    }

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
        safe_copy(pass_pdf, dest / pass_pdf.name)
        safe_copy(cert_pdf, dest / cert_pdf.name)
        print(f"  copied {pass_pdf.name}, {cert_pdf.name}")
    else:
        print("  source == destination, skipping copy (files already in place)")

    (dest / "README.md").write_text(transformed, encoding="utf-8")
    print(f"  wrote {dest}/README.md")

    date_iso = parse_date_from_id(base_id)
    pass_link = f"{GITHUB_BLOB}/{base_id}/{base_id}-pass.pdf"
    cert_link = f"{GITHUB_BLOB}/{base_id}/{base_id}-certificate.pdf"

    card = build_card(
        base_id, hashes, date_iso,
        doc_link=doc_link,
        pass_link=pass_link,
        cert_link=cert_link,
        meta=meta,
    )
    card_path = cards_dest / f"{base_id}.md"
    card_path.write_text(card, encoding="utf-8")
    print(f"  wrote {card_path}  (local only — do NOT push)")
    print(f"\n  NOTE: fill in any TODO_* placeholders in the card before publishing.")
    print(f"\nDone.")
    print(f"  Public (commit): {dest}")
    print(f"  Local card:      {card_path}")


if __name__ == "__main__":
    main()