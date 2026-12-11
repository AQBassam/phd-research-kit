#!/usr/bin/env python3
"""check_latex.py — compile the Arabic template with a bilingual biblatex bibliography and check the result.

Needs XeLaTeX, biber and pdftotext (CI installs them on Ubuntu; see .github/workflows/tests.yml).
Exit 0 = the document compiled, every citation resolved, and the bibliography shows the Arabic and English entries.
"""
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass

HERE = Path(__file__).resolve().parent
DOC = "arabic-biblatex"
for tool in ("xelatex", "biber", "pdftotext"):
    if not shutil.which(tool):
        sys.exit(f"check_latex.py: {tool} not found (install TeX Live with XeLaTeX, biber and poppler-utils)")
work = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(tempfile.mkdtemp(prefix="phdkit_latex_"))
work.mkdir(parents=True, exist_ok=True)
for f in (DOC + ".tex", "arabic.bib"):
    shutil.copy(HERE / f, work / f)


def run(cmd):
    p = subprocess.run(cmd, cwd=work, capture_output=True, text=True, encoding="utf-8", errors="replace")
    print(f"$ {' '.join(cmd)} → exit {p.returncode}")
    if p.returncode:
        print(p.stdout[-4000:], p.stderr[-2000:])
        sys.exit(f"FAIL: {cmd[0]} failed")


x = ["xelatex", "-interaction=nonstopmode", "-halt-on-error", DOC]
run(x); run(["biber", DOC]); run(x); run(x)
log = (work / (DOC + ".log")).read_text(encoding="utf-8", errors="replace")
problems = []
for pat in (r"Citation .* undefined", r"There were undefined references", r"Please \(re\)run Biber", r"Missing character"):
    if re.search(pat, log):
        problems.append("log: " + re.search(pat, log).group(0))
blg = (work / (DOC + ".blg")).read_text(encoding="utf-8", errors="replace")
if re.search(r"^\[\d+\] .*ERROR", blg, re.M):
    problems.append("biber errors: " + "; ".join(re.findall(r"ERROR - (.*)", blg)[:3]))
subprocess.run(["pdftotext", "-layout", DOC + ".pdf", "out.txt"], cwd=work, check=True)
text = (work / "out.txt").read_text(encoding="utf-8", errors="replace")
print("---- PDF text ----\n" + text + "\n------------------")
for need in ("Smith", "Example Studies", "2021", "2020", "2019"):
    if need not in text:
        problems.append(f"PDF text lacks '{need}'")
# Arabic words may be extracted in visual order by pdftotext: accept either logical or reversed order
for word in ("الحارثي", "الكندي", "المراجع"):
    if word not in text and word[::-1] not in text:
        problems.append(f"PDF text lacks the Arabic word '{word}'")
if problems:
    print("FAIL:\n  " + "\n  ".join(problems))
    sys.exit(1)
print(f"OK: {DOC}.pdf compiled with biber; citations resolved; Arabic and English entries in the bibliography ({work})")
