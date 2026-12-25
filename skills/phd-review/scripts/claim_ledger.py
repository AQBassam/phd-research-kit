#!/usr/bin/env python3
"""claim_ledger.py — the claim ledger: one row per checkable claim, shared by literature, writing and review.

  python3 claim_ledger.py init  --out claim_ledger.csv     # header only; never overwrites
  python3 claim_ledger.py check claim_ledger.csv           # rules below; exit 1 when a row breaks one

The script reads the file and reports. It never edits a row and never fills an empty cell.

Columns
  claim_id              unique (C1, C2 …)
  location              chapter / section / paragraph
  claim                 the claim in the student's words (never raw participant text, R9)
  type                  number | attribution | fact | definition | result | interpretation
  source                the reference, or the analysis output a result comes from
  source_status         does the source exist: verified | unverified | output (the student's own analysis) | empty
  locator               page, paragraph, table
  verdict               does the source support the claim (fact-check-protocol.md §5), or empty = not checked
  evidence_note         short paraphrase of what the source says
  student_confirmation  filled by the student only (R11); Claude leaves it empty
"""
import argparse
import csv
import io
import re
import sys
for _stream in (sys.stdout, sys.stderr):  # UTF-8 output on Windows consoles and pipes (P-01)
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass
from collections import Counter
from pathlib import Path

VERSION = "1.13.0"
COLUMNS = ["claim_id", "location", "claim", "type", "source", "source_status", "locator", "verdict",
           "evidence_note", "student_confirmation"]
TYPES = ("number", "attribution", "fact", "definition", "result", "interpretation")
STATUSES = ("verified", "unverified", "output")
VERDICTS = {
    "supported": "مدعوم",
    "minor_distortion": "تحريف طفيف",
    "major_distortion": "تحريف جوهري",
    "not_in_source": "غير موجود في المصدر",
    "source_not_accessible": "تعذّر الوصول إلى المصدر",
    "source_not_found": "لم يُعثر على المصدر",
}
READ_THE_SOURCE = ("supported", "minor_distortion", "major_distortion", "not_in_source")  # need a source that exists
NEED_LOCATOR = ("supported", "minor_distortion", "major_distortion")
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
LONG_NUMBER = re.compile(r"(?<![\w./-])\d{8,}(?![\w./-])")  # phone or civil-ID shaped; a DOI has / or . around it
MISSING = re.compile(r"^\[?\s*(missing|ناقص)\b.*|^\[p\.\s*\?.*", re.I)


def stop(msg):
    print(f"STOP: {msg}", file=sys.stderr)
    sys.exit(2)


def empty(value):
    return not value or bool(MISSING.match(value))


def key(value):
    return re.sub(r"[\s-]+", "_", value.strip().casefold())


def verdict_key(value):
    """English key, or the Arabic label of the protocol; None when it is neither."""
    if not value.strip():
        return ""
    for k, ar in VERDICTS.items():
        if key(value) == k or value.strip() == ar:
            return k
    return None


def read(path):
    p = Path(path)
    if not p.is_file():
        stop(f"file not found: {p}")
    try:
        text = p.read_bytes().decode("utf-8-sig")
    except UnicodeDecodeError:
        stop(f"{p.name} is not UTF-8. In Excel: Save As → «CSV UTF-8 (Comma delimited)».")
    head = text.split("\n", 1)[0]
    delimiter = ";" if head.count(";") > head.count(",") else ","  # Excel in some locales writes ';'
    reader = csv.DictReader(io.StringIO(text, newline=""), delimiter=delimiter)
    names = [(n or "").strip().casefold() for n in (reader.fieldnames or [])]
    lacking = [c for c in COLUMNS if c not in names]
    if lacking:
        stop(f"{p.name} lacks the column(s): {', '.join(lacking)}")
    reader.fieldnames = names
    rows = []
    for row in reader:
        if None in row:
            stop(f"line {reader.line_num}: more cells than columns (a comma inside a cell needs quotes)")
        row = {k: (v or "").strip() for k, v in row.items()}
        if any(row.values()):
            rows.append(row)
    return rows


def check(rows):
    errors, warnings, gaps = [], [], []
    ids = Counter(r["claim_id"] for r in rows if r["claim_id"])
    for n, r in enumerate(rows, 1):
        who = r["claim_id"] or f"row {n}"
        if not r["claim_id"]:
            errors.append(f"{who}: claim_id is empty")
        elif ids[r["claim_id"]] > 1 and f"{who}: duplicate claim_id" not in errors:
            errors.append(f"{who}: duplicate claim_id")
        if not r["claim"]:
            errors.append(f"{who}: claim is empty")
        kind, status, verdict = key(r["type"]), key(r["source_status"]), verdict_key(r["verdict"])
        if kind not in TYPES:
            errors.append(f"{who}: unknown type «{r['type']}» (one of: {', '.join(TYPES)})")
        if status and status not in STATUSES and not empty(r["source_status"]):
            errors.append(f"{who}: unknown source_status «{r['source_status']}» (one of: {', '.join(STATUSES)})")
        if verdict is None:
            errors.append(f"{who}: unknown verdict «{r['verdict']}» (one of: {', '.join(VERDICTS)}, or empty)")
        elif verdict and kind == "interpretation":
            errors.append(f"{who}: an interpretation is the student's own view and takes no verdict")
        if verdict in READ_THE_SOURCE:
            if empty(r["source"]):
                errors.append(f"{who}: verdict «{verdict}» with no source")
            if status not in ("verified", "output"):
                errors.append(f"{who}: verdict «{verdict}» needs source_status verified or output")
        if verdict in NEED_LOCATOR and empty(r["locator"]):
            errors.append(f"{who}: verdict «{verdict}» with no locator")
        for col in ("claim", "source", "evidence_note", "location"):
            if EMAIL.search(r[col]):
                errors.append(f"{who}: an e-mail address in «{col}»; remove participant or personal data (R9)")
            elif col != "source" and LONG_NUMBER.search(r[col]):
                warnings.append(f"{who}: a number of 8 digits or more in «{col}»; check it is not a phone or ID (R9)")
        if kind != "interpretation":
            lacking = [c for c in ("source", "source_status", "locator") if empty(r[c])]
            if lacking:
                gaps.append(f"{who}: {', '.join(lacking)}")
    return errors, warnings, gaps


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    i = sub.add_parser("init")
    i.add_argument("--out", default="claim_ledger.csv")
    c = sub.add_parser("check")
    c.add_argument("file")
    a = ap.parse_args()
    print(f"Environment: claim_ledger {VERSION}")
    if a.cmd == "init":
        out = Path(a.out)
        try:
            with open(out, "x", encoding="utf-8-sig", newline="") as fh:  # BOM: Excel reads Arabic correctly
                csv.writer(fh).writerow(COLUMNS)
        except FileExistsError:
            stop(f"{out} already exists; it is not overwritten")
        except OSError as e:
            stop(f"could not write {out}: {e.strerror or e}")
        print(f"Created {out} (header only)")
        return 0
    rows = read(a.file)
    errors, warnings, gaps = check(rows)
    verdicts = Counter(verdict_key(r["verdict"]) for r in rows if verdict_key(r["verdict"]))
    checkable = [r for r in rows if key(r["type"]) != "interpretation"]
    unchecked = sum(1 for r in checkable if not r["verdict"])
    print(f"Claims: {len(rows)} · checkable: {len(checkable)} · not checked: {unchecked}"
          f" · not confirmed by the student: {sum(1 for r in rows if not r['student_confirmation'])}")
    for k, n in sorted(verdicts.items()):
        print(f"  {k} ({VERDICTS[k]}): {n}")
    for label, items in (("ERROR", errors), ("WARNING", warnings), ("MISSING", gaps)):
        for item in items:
            print(f"{label} {item}")
    print(f"Result: {len(errors)} error(s), {len(warnings)} warning(s), {len(gaps)} row(s) with missing fields")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
