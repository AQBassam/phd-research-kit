#!/usr/bin/env python3
"""bib_tools.py — audit, deduplicate and tabulate BibTeX / RIS libraries.

Bilingual-aware: Arabic titles are normalised (diacritics, alef/yaa/taa
marbuta variants) before duplicate matching.

Usage:
  python3 bib_tools.py audit  library.bib
  python3 bib_tools.py dedupe library.bib --out cleaned.bib
  python3 bib_tools.py matrix library.ris --out matrix.csv

Never invents data: missing fields are reported, not filled. When duplicates
are merged, empty fields are filled only from the other copy in the same file.
"""
import argparse
import csv
import re
import sys
import unicodedata
from pathlib import Path

# ---------------------------------------------------------------- parsing

RIS_TYPE_MAP = {
    "JOUR": "article", "JFULL": "article", "EJOUR": "article",
    "BOOK": "book", "EBOOK": "book", "CHAP": "incollection", "ECHAP": "incollection",
    "THES": "phdthesis", "CONF": "inproceedings", "CPAPER": "inproceedings",
    "RPRT": "techreport", "ELEC": "misc", "GEN": "misc",
}
RIS_FIELD_MAP = {
    "TI": "title", "T1": "title", "T2": "journal", "JO": "journal", "JF": "journal",
    "BT": "booktitle", "PY": "year", "Y1": "year", "DA": "year", "VL": "volume",
    "IS": "number", "SP": "_sp", "EP": "_ep", "DO": "doi", "UR": "url",
    "PB": "publisher", "SN": "issn", "AB": "abstract", "KW": "keywords",
    "LA": "language", "CY": "address",
}


def parse_bibtex(text):
    entries = []
    i, n = 0, len(text)
    while True:
        at = text.find("@", i)
        if at == -1:
            break
        m = re.match(r"@(\w+)\s*([{(])", text[at:])
        if not m:
            i = at + 1
            continue
        etype = m.group(1).lower()
        if etype in ("comment", "preamble", "string"):
            i = at + m.end()
            continue
        j = at + m.end()
        depth, start = 1, j
        while j < n and depth:
            c = text[j]
            if c in "{(":
                depth += 1
            elif c in "})":
                depth -= 1
            j += 1
        body = text[start:j - 1]
        i = j
        key, _, rest = body.partition(",")
        fields = {}
        k = 0
        while k < len(rest):
            fm = re.match(r"\s*([\w\-:]+)\s*=\s*", rest[k:])
            if not fm:
                break
            name = fm.group(1).lower()
            k += fm.end()
            if k < len(rest) and rest[k] == "{":
                d, s = 1, k + 1
                k += 1
                while k < len(rest) and d:
                    if rest[k] == "{":
                        d += 1
                    elif rest[k] == "}":
                        d -= 1
                    k += 1
                val = rest[s:k - 1]
            elif k < len(rest) and rest[k] == '"':
                s = k + 1
                k += 1
                while k < len(rest) and not (rest[k] == '"' and rest[k - 1] != "\\"):
                    k += 1
                val = rest[s:k]
                k += 1
            else:
                vm = re.match(r"([^,]+)", rest[k:])
                val = vm.group(1).strip() if vm else ""
                k += len(vm.group(1)) if vm else 0
            fields[name] = re.sub(r"\s+", " ", val).strip()
            cm = re.match(r"\s*,?", rest[k:])
            k += cm.end()
        entries.append({"type": etype, "key": key.strip(), "fields": fields})
    return entries


def parse_ris(text):
    entries, cur, authors = [], None, []
    for line in text.splitlines():
        m = re.match(r"^([A-Z][A-Z0-9])  - ?(.*)$", line)
        if not m:
            continue
        tag, val = m.group(1), m.group(2).strip()
        if tag == "TY":
            cur = {"type": RIS_TYPE_MAP.get(val, "misc"), "key": "", "fields": {}}
            authors = []
        elif cur is None:
            continue
        elif tag == "ER":
            if authors:
                cur["fields"]["author"] = " and ".join(authors)
            f = cur["fields"]
            if "_sp" in f:
                f["pages"] = f.pop("_sp") + ("--" + f.pop("_ep") if "_ep" in f else "")
            f.pop("_ep", None)
            if "year" in f:
                ym = re.search(r"\d{4}", f["year"])
                f["year"] = ym.group(0) if ym else f["year"]
            entries.append(cur)
            cur = None
        elif tag in ("AU", "A1", "A2"):
            if tag == "A2":
                cur["fields"]["editor"] = (cur["fields"].get("editor", "") + " and " + val).strip(" and")
            else:
                authors.append(val)
        elif tag in RIS_FIELD_MAP:
            name = RIS_FIELD_MAP[tag]
            if name == "keywords" and name in cur["fields"]:
                cur["fields"][name] += "; " + val
            elif name not in cur["fields"]:
                cur["fields"][name] = val
    for idx, e in enumerate(entries, 1):
        e["key"] = make_key(e, idx)
    return entries


def make_key(e, idx):
    a = e["fields"].get("author", "").split(" and ")[0].replace("،", ",")
    surname = a.split(",")[0].strip().split(" ")[-1] if a else "anon"
    surname = re.sub(r"[^\w]", "", surname) or "anon"
    return f"{surname}{e['fields'].get('year', 'nd')}_{idx}"


def load(path):
    text = Path(path).read_text(encoding="utf-8-sig", errors="replace")
    if path.lower().endswith(".ris") or re.search(r"^TY  - ", text, re.M):
        return parse_ris(text)
    return parse_bibtex(text)

# ---------------------------------------------------------------- normalise

AR_DIACRITICS = re.compile(r"[ؐ-ًؚ-ٰٟۖ-ۭـ]")


def norm_title(t):
    t = t or ""
    t = re.sub(r"[{}\\]", "", t)
    t = AR_DIACRITICS.sub("", t)
    t = re.sub("[إأآٱ]", "ا", t)
    t = t.replace("ى", "ي").replace("ة", "ه").replace("ؤ", "و").replace("ئ", "ي")
    t = unicodedata.normalize("NFKD", t)
    t = "".join(c for c in t if not unicodedata.combining(c))
    t = t.lower()
    t = re.sub(r"[^\w\s]", " ", t)
    t = re.sub(r"\bال(?=\w)", "", t)  # drop Arabic definite article
    return re.sub(r"\s+", " ", t).strip()


def norm_doi(d):
    d = (d or "").strip().lower()
    d = re.sub(r"^(https?://(dx\.)?doi\.org/|doi:\s*)", "", d)
    return d

# ---------------------------------------------------------------- audit

REQUIRED = {
    "article": ["author", "title", "journal", "year", "volume", "pages|eid|articleno"],
    "book": ["author|editor", "title", "publisher", "year"],
    "incollection": ["author", "title", "booktitle", "editor", "publisher", "year", "pages"],
    "inbook": ["author|editor", "title", "publisher", "year", "pages|chapter"],
    "inproceedings": ["author", "title", "booktitle", "year"],
    "phdthesis": ["author", "title", "school|institution|publisher", "year"],
    "mastersthesis": ["author", "title", "school|institution|publisher", "year"],
    "techreport": ["author|institution", "title", "institution|publisher", "year"],
    "misc": ["author|institution|organization", "title", "year"],
    "online": ["author|organization", "title", "year", "url"],
}
RECOMMENDED = {"article": ["doi", "number"], "incollection": ["doi"], "inproceedings": ["doi", "pages"]}


def has(f, spec):
    return any(f.get(x, "").strip() for x in spec.split("|"))


def is_arabic(s):
    return bool(re.search(r"[؀-ۿ]", s or ""))


def audit(entries):
    issues = []
    for e in entries:
        f, t = e["fields"], e["type"]
        req = REQUIRED.get(t, REQUIRED["misc"])
        missing = [s for s in req if not has(f, s)]
        rec = [s for s in RECOMMENDED.get(t, []) if not has(f, s)]
        problems = []
        if f.get("year") and not re.fullmatch(r"\d{4}[a-z]?", f["year"].strip()):
            problems.append(f"year looks malformed: '{f['year']}'")
        if f.get("doi") and not re.match(r"^10\.\d{4,9}/\S+$", norm_doi(f["doi"])):
            problems.append(f"DOI looks malformed: '{f['doi']}'")
        if f.get("pages") and re.search(r"\d+\s*-\s*\d+", f["pages"]) and "--" not in f["pages"]:
            problems.append("pages use single hyphen (BibTeX expects '--')")
        if f.get("title") and f["title"].isupper() and len(f["title"]) > 12:
            problems.append("title in ALL CAPS")
        if missing or rec or problems:
            issues.append({"key": e["key"], "type": t, "missing": missing,
                           "recommended": rec, "problems": problems,
                           "arabic": is_arabic(f.get("title", "") + f.get("author", ""))})
    return issues


def find_duplicates(entries):
    groups, by_doi, by_title = [], {}, {}
    for idx, e in enumerate(entries):
        d = norm_doi(e["fields"].get("doi"))
        t = norm_title(e["fields"].get("title"))
        hit = None
        if d and d in by_doi:
            hit = by_doi[d]
        elif t and len(t) > 15 and t in by_title:
            y1 = e["fields"].get("year", "")[:4]
            y0 = entries[by_title[t][0]]["fields"].get("year", "")[:4]
            if not y1 or not y0 or y1 == y0:
                hit = by_title[t]
        if hit is not None:
            hit.append(idx)
            g = hit
        else:
            g = [idx]
            groups.append(g)
        if d:
            by_doi.setdefault(d, g)
        if t:
            by_title.setdefault(t, g)
    return [g for g in groups if len(g) > 1]


def dedupe(entries):
    dups = find_duplicates(entries)
    drop = set()
    for g in dups:
        g_sorted = sorted(g, key=lambda i: -sum(1 for v in entries[i]["fields"].values() if v))
        keep = entries[g_sorted[0]]
        for i in g_sorted[1:]:
            for k, v in entries[i]["fields"].items():
                if v and not keep["fields"].get(k):
                    keep["fields"][k] = v
            other_auth = entries[i]["fields"].get("author", "")
            if other_auth.count(" and ") > keep["fields"].get("author", "").count(" and "):
                keep["fields"]["author"] = other_auth  # keep the fuller author list
            drop.add(i)
    return [e for i, e in enumerate(entries) if i not in drop], dups

# ---------------------------------------------------------------- output

FIELD_ORDER = ["author", "editor", "title", "journal", "booktitle", "year", "volume",
               "number", "pages", "publisher", "school", "institution", "address",
               "doi", "url", "issn", "language", "keywords", "abstract"]


def to_bibtex(entries):
    out = []
    for e in entries:
        f = e["fields"]
        keys = [k for k in FIELD_ORDER if f.get(k)] + sorted(k for k in f if k not in FIELD_ORDER and f[k])
        lines = [f"@{e['type']}{{{e['key']},"]
        lines += [f"  {k} = {{{f[k]}}}," for k in keys]
        lines[-1] = lines[-1].rstrip(",")
        lines.append("}")
        out.append("\n".join(lines))
    return "\n\n".join(out) + "\n"


MATRIX_COLS = ["ID", "Citation", "Year", "Country / context", "Aim / RQ", "Theory / framework",
               "Design", "Sample", "Instruments", "Analysis", "Key findings", "Limitations",
               "Evidence level", "Theme(s)", "Relevance to RQ", "Source status"]


def short_cite(e):
    f = e["fields"]
    authors = [a.strip() for a in f.get("author", f.get("editor", "")).split(" and ") if a.strip()]
    def sur(a):
        a = a.replace("،", ",")
        return a.split(",")[0].strip() if "," in a else a.split(" ")[-1]
    ar = is_arabic(" ".join(authors))
    if not authors:
        who = "[missing: author]"
    elif len(authors) == 1:
        who = sur(authors[0])
    elif len(authors) == 2:
        who = f"{sur(authors[0])} {'و' if ar else '&'} {sur(authors[1])}"
    else:
        who = f"{sur(authors[0])} {'وآخرون' if ar else 'et al.'}"
    sep = "، " if ar else ", "
    return f"{who}{sep}{f.get('year', '[missing: year]')} — {f.get('title', '[missing: title]')}"


def write_matrix(entries, path):
    with open(path, "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.writer(fh)
        w.writerow(MATRIX_COLS)
        for e in entries:
            row = [""] * len(MATRIX_COLS)
            row[0], row[1], row[2] = e["key"], short_cite(e), e["fields"].get("year", "")
            row[15] = "abstract only" if e["fields"].get("abstract") else "unverified"
            w.writerow(row)

# ---------------------------------------------------------------- cli


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["audit", "dedupe", "matrix"])
    ap.add_argument("file")
    ap.add_argument("--out")
    a = ap.parse_args()

    entries = load(a.file)
    if not entries:
        sys.exit("No entries parsed. Is this a valid .bib or .ris file?")

    if a.command == "audit":
        issues = audit(entries)
        dups = find_duplicates(entries)
        n_ar = sum(1 for e in entries if is_arabic(e["fields"].get("title", "")))
        print(f"Entries: {len(entries)}  (Arabic titles: {n_ar}, other: {len(entries) - n_ar})")
        print(f"Entries with issues: {len(issues)}")
        print(f"Duplicate groups: {len(dups)}\n")
        for it in issues:
            print(f"- {it['key']} [{it['type']}]")
            if it["missing"]:
                print(f"    missing required: {', '.join(it['missing'])}")
            if it["recommended"]:
                print(f"    missing recommended: {', '.join(it['recommended'])}")
            for p in it["problems"]:
                print(f"    problem: {p}")
        if dups:
            print("\nDuplicates:")
            for g in dups:
                print("  - " + " = ".join(entries[i]["key"] for i in g))
    elif a.command == "dedupe":
        kept, dups = dedupe(entries)
        out = a.out or re.sub(r"\.\w+$", "", a.file) + "_deduped.bib"
        Path(out).write_text(to_bibtex(kept), encoding="utf-8")
        print(f"{len(entries)} entries -> {len(kept)} after merging {len(dups)} duplicate groups. Written: {out}")
    elif a.command == "matrix":
        out = a.out or re.sub(r"\.\w+$", "", a.file) + "_matrix.csv"
        write_matrix(entries, out)
        print(f"Matrix skeleton with {len(entries)} rows written: {out}")


if __name__ == "__main__":
    main()
