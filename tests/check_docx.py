#!/usr/bin/env python3
"""check_docx.py — runs apa_stats.py with --docx and checks the Word file it writes (1.8.0, F1).

Usage:  check_docx.py OUT.docx [apa_stats.py arguments …]

Checks, using the standard library only (zipfile + xml):
  - every body cell that holds a number appears in the printed output (the Word file shows no number the run did
    not print; the «*» significance stars, the «1. » row numbers of a correlation matrix and «—» are set aside);
  - APA 7 layout: «Table N»/«جدول N» in bold, the title in italics, horizontal rules only (top and bottom of the
    table and below the header row, no vertical lines);
  - right to left (w:bidi on paragraphs, w:bidiVisual on tables) exactly when --lang ar.
Prints «DOCX OK: N table(s)» or «DOCX FAIL: …» lines and exits 1 on failure.
"""
import re
import subprocess
import sys
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
STATS = Path(__file__).resolve().parents[1] / "skills/phd-analysis/scripts/apa_stats.py"
HIDDEN = dict.fromkeys(map(ord, "‎‏‪‫‬"), None)


def text(el):
    return "".join(t.text or "" for t in el.iter(W + "t")).translate(HIDDEN).replace("‑", "-")


def runs(p):
    out = []
    for r in p.iter(W + "r"):
        rpr = r.find(W + "rPr")
        out.append((text(r), rpr is not None and rpr.find(W + "b") is not None,
                    rpr is not None and rpr.find(W + "i") is not None))
    return out


def main():
    out_docx, args = sys.argv[1], sys.argv[2:]
    p = subprocess.run([sys.executable, "-I", str(STATS)] + args + ["--docx", out_docx],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    printed = p.stdout + p.stderr
    sys.stdout.write(printed)
    if p.returncode != 0:
        print(f"DOCX FAIL: apa_stats.py exited {p.returncode}")
        sys.exit(1)
    arabic = "--lang" in args and args[args.index("--lang") + 1] == "ar"
    problems = []
    with zipfile.ZipFile(out_docx) as z:
        body = ET.fromstring(z.read("word/document.xml")).find(W + "body")
    blocks = list(body)
    tables = [i for i, el in enumerate(blocks) if el.tag == W + "tbl"]
    if not tables:
        problems.append("no table in the Word file")
    for n, i in enumerate(tables, 1):
        tbl = blocks[i]
        num, title = blocks[i - 2], blocks[i - 1]
        want = ("جدول " if arabic else "Table ") + str(n)
        if text(num) != want or not all(b for t, b, _ in runs(num) if t.strip()):
            problems.append(f"table {n}: the number line is not «{want}» in bold")
        if not all(it for t, _, it in runs(title) if t.strip()):
            problems.append(f"table {n}: the title is not in italics")
        tblpr = tbl.find(W + "tblPr")
        borders = {el.tag[len(W):]: el.get(W + "val") for el in tblpr.find(W + "tblBorders")}
        if borders != {"top": "single", "bottom": "single", "left": "nil", "right": "nil",
                       "insideH": "nil", "insideV": "nil"}:
            problems.append(f"table {n}: borders are not APA horizontal rules: {borders}")
        rows = tbl.findall(W + "tr")
        for tc in rows[0].findall(W + "tc"):
            b = tc.find(f"{W}tcPr/{W}tcBorders/{W}bottom")
            if b is None or b.get(W + "val") != "single":
                problems.append(f"table {n}: no rule below the header row")
                break
        if (tblpr.find(W + "bidiVisual") is not None) != arabic:
            problems.append(f"table {n}: right-to-left table setting does not match --lang")
        for r in rows[1:]:
            for tc in r.findall(W + "tc"):
                v = text(tc).strip().rstrip("*")
                v = re.sub(r"^\d+\. ", "", v)
                if v in ("", "—") or not re.search(r"\d", v):  # labels (group, measure names) are not numbers
                    continue
                if v not in printed:
                    problems.append(f"table {n}: cell «{v}» is not in the printed output")
    paras = body.findall(W + "p")
    has_bidi = any(p_.find(f"{W}pPr/{W}bidi") is not None for p_ in paras)
    if has_bidi != arabic:
        problems.append("paragraph direction does not match --lang")
    if problems:
        for m in problems:
            print("DOCX FAIL: " + m)
        sys.exit(1)
    print(f"DOCX OK: {len(tables)} table(s), " + ("right to left" if arabic else "left to right"))


if __name__ == "__main__":
    main()
