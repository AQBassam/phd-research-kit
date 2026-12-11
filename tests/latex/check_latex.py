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
shutil.copy(HERE.parent.parent / "skills/phd-dissemination/assets/arabic-kit.lbx", work / "arabic-kit.lbx")  # the file students use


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
# The preamble students copy (latex-arabic.md) must be the one compiled here (AE-09).
doc = (HERE.parent.parent / "skills/phd-dissemination/references/latex-arabic.md").read_text(encoding="utf-8")
blocks = re.findall(r"```latex\n(.*?)```", doc, re.S)
tex = (HERE / (DOC + ".tex")).read_text(encoding="utf-8")
pre = tex[tex.index("\\documentclass"):tex.index("\\begin{document}")].replace("arabic.bib", "references.bib")
if not any(b == pre for b in blocks):
    problems.append("latex-arabic.md's biblatex preamble differs from the compiled tests/latex/arabic-biblatex.tex")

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
# pdftotext cannot extract Amiri's Arabic glyphs reliably, so Arabic is checked in biber's output (.bbl) and the
# citations in the .aux/.log; the PDF itself is uploaded by CI for a visual check.
bbl = (work / (DOC + ".bbl")).read_text(encoding="utf-8", errors="replace")
for fam in ("الحارثي", "البلوشية", "الكندي"):
    if not re.search(r"family=\{" + fam + r"\}", bbl):
        problems.append(f".bbl: family name '{fam}' not parsed (use a Latin comma in the .bib author field)")
if re.search(r"family=\{[^}]*،", bbl):
    problems.append(".bbl: an Arabic comma ended up inside a family name")
if not re.search(r"\\field\{langid\}\{arabic\}", bbl):
    problems.append(".bbl: langid arabic missing")
if re.search(r"Package biblatex Warning: Language 'arabic' not supported", log):
    problems.append("biblatex fell back to English strings for Arabic (arabic-kit.lbx not used)")
# The Arabic strings from arabic-kit.lbx (AE-08): only the one English entry may print "In:" and "pp."; the Arabic
# article entry must print «ص.» (pdftotext gives presentation forms, so normalise with NFKC first).
import unicodedata
flat = re.sub(r"[\u200e\u200f\u202a-\u202e\u2066-\u2069]", "", unicodedata.normalize("NFKC", text))  # drop bidi marks
for s in ("In:", "pp."):
    if flat.count(s) != 1:
        problems.append(f"PDF has '{s}' {flat.count(s)} times; expected once (the English entry): Arabic entries fell back to English strings")
if not re.search(r"ص\s*\.|\.\s*ص", flat):
    problems.append("PDF lacks «ص.» (the Arabic 'pages' string from arabic-kit.lbx)")
if problems:
    print("FAIL:\n  " + "\n  ".join(problems))
    sys.exit(1)
print(f"OK: {DOC}.pdf compiled with biber; citations resolved; Arabic and English entries in the bibliography ({work})")
