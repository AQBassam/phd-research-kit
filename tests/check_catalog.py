#!/usr/bin/env python3
"""check_catalog.py — consistency of the natural-style catalogue.

Checks that every pattern in shared/natural-style-patterns.csv compiles, uses a known language
tag, and has an id documented in shared/natural-style.md; and that the catalogue does not contain
any wording that promises evasion of AI detection.
"""
import csv
import re
import sys
for _stream in (sys.stdout, sys.stderr):  # UTF-8 output on Windows consoles and pipes (P-01)
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
doc = (ROOT / "shared" / "natural-style.md").read_text(encoding="utf-8")
documented = set(re.findall(r"^\| ([A-E]\d+) \|", doc, re.M))
fails = 0
rows = list(csv.DictReader(open(ROOT / "shared" / "natural-style-patterns.csv", encoding="utf-8")))
for n, r in enumerate(rows, 2):
    try:
        re.compile(r["pattern"])
    except re.error as e:
        print(f"FAIL row {n} ({r['id']}): pattern does not compile: {e}"); fails += 1
    if r["lang"] not in ("ar", "en", "any"):
        print(f"FAIL row {n}: lang '{r['lang']}'"); fails += 1
    if r["id"] not in documented:
        print(f"FAIL row {n}: id {r['id']} not documented in natural-style.md"); fails += 1
    if not r["label"].strip() or not r["fix"].strip():
        print(f"FAIL row {n}: empty label or fix"); fails += 1
for bad in (r"undetectable", r"bypass(?:es)? (?:AI )?detect", r"لا يُكتشف(?! ?»)", r"human score"):
    for m in re.finditer(bad, doc, re.I):
        line = doc[:m.start()].count("\n") + 1
        ctx = doc[max(0, m.start() - 120): m.end() + 40]
        if not re.search(r"[«\"]|not|never|no |لا |R10|§9", ctx):
            print(f"FAIL natural-style.md:{line}: evasion wording without a refusal context"); fails += 1
print(f"Catalogue: {len(rows)} patterns, {len({r['id'] for r in rows})} ids, {len(documented)} documented ids; "
      f"{'OK' if not fails else str(fails) + ' problem(s)'}")
sys.exit(1 if fails else 0)
