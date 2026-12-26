#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""One-time patcher: move Reverse Verification from card to README."""

import re
import sys
from pathlib import Path

SCRIPT = Path(r"C:\Users\user\imarch-registry_doc\_tools\build_registry.py")

if not SCRIPT.exists():
    print(f"ERROR: not found: {SCRIPT}")
    sys.exit(1)

text = SCRIPT.read_text(encoding="utf-8")
original = text

# 1. Remove "reverse = build_reverse_verification(base_id)" from build_card
new_text = re.sub(r'^[ \t]*reverse = build_reverse_verification\(base_id\)[ \t]*\n', '', text, flags=re.MULTILINE)
if new_text != text:
    print("  [1/3] removed 'reverse = ...' from build_card")
    text = new_text
else:
    print("  [1/3] SKIP — 'reverse = ...' not found (already removed?)")

# 2. Remove "{reverse}\n\n" from card template
new_text = re.sub(r'\{reverse\}\n\n', '', text)
if new_text != text:
    print("  [2/3] removed '{reverse}' from card template")
    text = new_text
else:
    print("  [2/3] SKIP — '{reverse}' not found (already removed?)")

# 3. README write now includes reverse block
target3 = '(dest / "README.md").write_text(transformed, encoding="utf-8")'
replacement3 = '(dest / "README.md").write_text(transformed.rstrip() + "\\n\\n" + build_reverse_verification(base_id), encoding="utf-8")'
if target3 in text:
    text = text.replace(target3, replacement3)
    print("  [3/3] README now includes reverse block")
else:
    print("  [3/3] SKIP — README write line not found (already patched?)")

if text == original:
    print("\nNothing changed — script may already be patched.")
    sys.exit(0)

SCRIPT.write_text(text, encoding="utf-8")
print(f"\nPatched: {SCRIPT}")
print("\nVerify with:")
print(f'  Select-String -Path "{SCRIPT}" -Pattern "reverse"')