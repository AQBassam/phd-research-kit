#!/usr/bin/env python3
"""bib_tools.py — audit, find duplicates in, and tabulate BibTeX / RIS libraries.

Never invents data and never changes who wrote a work:
  - `dedupe` REPORTS duplicate groups by default; it merges only with --apply, and
    then fills empty fields only (author, title, type and year are never altered).
  - Works with the same title but different first author or type are NOT duplicates
    (common for Arab-university theses) and are reported as "same title, different works".

Usage:
  python3 bib_tools.py audit  library.bib|library.ris
  python3 bib_tools.py dedupe library.bib [--apply --out cleaned.bib]   # writes cleaned.bib + merge log
  python3 bib_tools.py matrix library.bib --out matrix.csv
"""
import argparse
import csv
import re
import sys
for _stream in (sys.stdout, sys.stderr):  # UTF-8 output on Windows consoles and pipes (P-01)
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass
import unicodedata
from pathlib import Path

PARSE_NOTES = []

# ---------------------------------------------------------------- reading

def read_text(path):
    raw = Path(path).read_bytes()
    for enc in ("utf-8-sig", "cp1256"):
        try:
            t = raw.decode(enc)
            if enc == "cp1256":
                PARSE_NOTES.append("File decoded as Windows-1256 (not UTF-8). Save it as UTF-8 to avoid problems elsewhere.")
            return t
        except UnicodeDecodeError:
            continue
    PARSE_NOTES.append("File is neither UTF-8 nor Windows-1256; undecodable bytes replaced.")
    return raw.decode("utf-8", errors="replace")


MONTHS = {m: m.capitalize() for m in ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"]}


def parse_value(s, i, macros):
    """Parse a field value starting at s[i]; supports {..}, "..", macros, numbers and # concatenation."""
    parts = []
    n = len(s)
    while True:
        while i < n and s[i] in " \t\r\n":
            i += 1
        if i >= n:
            break
        c = s[i]
        if c == "{":
            depth, j = 1, i + 1
            while j < n and depth:
                if s[j] == "\\":
                    j += 2
                    continue
                if s[j] == "{":
                    depth += 1
                elif s[j] == "}":
                    depth -= 1
                j += 1
            parts.append(s[i + 1:j - 1])
            i = j
        elif c == '"':
            depth, j = 0, i + 1
            while j < n:
                if s[j] == "\\":
                    j += 2
                    continue
                if s[j] == "{":
                    depth += 1
                elif s[j] == "}":
                    depth -= 1
                elif s[j] == '"' and depth == 0:
                    break
                j += 1
            parts.append(s[i + 1:j])
            i = j + 1
        else:
            m = re.match(r"[^\s,#}]+", s[i:])
            tok = m.group(0) if m else ""
            i += len(tok)
            low = tok.lower()
            if low in macros:
                parts.append(macros[low])
            elif low in MONTHS:
                parts.append(MONTHS[low])
            elif tok.isdigit():
                parts.append(tok)
            elif tok:
                parts.append(tok)
                PARSE_NOTES.append(f"Undefined macro '{tok}' kept literally.")
        while i < n and s[i] in " \t\r\n":
            i += 1
        if i < n and s[i] == "#":
            i += 1
            continue
        break
    return re.sub(r"\s+", " ", "".join(parts)).strip(), i


def parse_fields(body, macros):
    fields, i, n = {}, 0, len(body)
    while i < n:
        m = re.match(r"[\s,]*([\w\-:.]+)\s*=\s*", body[i:])
        if not m:
            break
        name = m.group(1).lower()
        i += m.end()
        val, i = parse_value(body, i, macros)
        fields[name] = val
    return fields


def parse_bibtex(text):
    entries, macros = [], {}
    i, n = 0, len(text)
    while True:
        at = text.find("@", i)
        if at == -1:
            break
        m = re.match(r"@(\w+)\s*([{(])", text[at:])
        if not m:
            i = at + 1
            continue
        etype, opener = m.group(1).lower(), m.group(2)
        closer = "}" if opener == "{" else ")"
        j = at + m.end()
        start, depth = j, 0
        in_quote = False
        while j < n:
            c = text[j]
            if c == "\\":
                j += 2
                continue
            if c == '"' and depth == 0:
                in_quote = not in_quote
            elif c == "{":
                depth += 1
            elif c == "}":
                if depth == 0 and closer == "}" and not in_quote:
                    break
                depth -= 1
            elif c == ")" and closer == ")" and depth == 0 and not in_quote:
                break
            j += 1
        body = text[start:j]
        line_no = text.count("\n", 0, at) + 1
        i = j + 1
        if etype == "comment" or etype == "preamble":
            continue
        if etype == "string":
            f = parse_fields(body, macros)
            macros.update({k.lower(): v for k, v in f.items()})
            continue
        key, sep, rest = body.partition(",")
        if re.search(r"[\s=]", key.strip()) or not sep:
            tok = re.match(r"\s*([^\s,={}]+)", body)
            key = tok.group(1) if tok else f"entry_line{line_no}"
            rest = body[tok.end():] if tok else body
            PARSE_NOTES.append(f"Line {line_no}: entry '{key}' has a malformed key (missing comma after the key?). Fix it in the source.")
        fields = parse_fields(rest, macros)
        entries.append({"type": etype, "key": key.strip(), "fields": fields, "line": line_no})
    return entries


RIS_TYPE_MAP = {
    "JOUR": "article", "JFULL": "article", "EJOUR": "article", "MGZN": "article",
    "BOOK": "book", "EBOOK": "book", "EDBOOK": "book", "CHAP": "incollection", "ECHAP": "incollection",
    "THES": "phdthesis", "CONF": "inproceedings", "CPAPER": "inproceedings",
    "RPRT": "report", "ELEC": "online", "WEB": "online", "GEN": "misc",
}
RIS_FIELD_MAP = {
    "TI": "title", "T1": "title", "JO": "journal", "JF": "journal", "JA": "journal",
    "BT": "booktitle", "PY": "year", "Y1": "year", "DA": "year", "VL": "volume",
    "IS": "number", "SP": "_sp", "EP": "_ep", "DO": "doi", "UR": "url",
    "PB": "publisher", "SN": "issn", "AB": "abstract", "KW": "keywords",
    "LA": "language", "CY": "address", "M3": "_m3",
}


def parse_ris(text):
    entries, cur, authors, records_started = [], None, [], 0

    def flush(rec, auths):
        if auths:
            rec["fields"]["author"] = " and ".join(auths)
        f = rec["fields"]
        if "_sp" in f:
            f["pages"] = f.pop("_sp") + ("--" + f.pop("_ep") if f.get("_ep") else "")
        f.pop("_ep", None)
        t2 = f.pop("_t2", None)
        if t2:
            if rec["type"] in ("incollection", "inproceedings"):
                f.setdefault("booktitle", t2)
            elif rec["type"] == "article":
                f.setdefault("journal", t2)
            else:
                f.setdefault("series", t2)
        m3 = f.pop("_m3", "")
        if rec["type"] == "phdthesis" and re.search(r"master|ماجستير|MA\b|MSc|MEd", m3, re.I):
            rec["type"] = "mastersthesis"
        if "year" in f:
            ym = re.search(r"\d{4}", f["year"])
            f["year"] = ym.group(0) if ym else f["year"]
        entries.append(rec)

    for line in text.splitlines():
        m = re.match(r"^([A-Z][A-Z0-9])  -\s?(.*)$", line)
        if not m:
            continue
        tag, val = m.group(1), m.group(2).strip()
        if tag == "TY":
            if cur is not None:
                PARSE_NOTES.append(f"Record {records_started} had no 'ER' tag; closed at the next 'TY'.")
                flush(cur, authors)
            records_started += 1
            cur = {"type": RIS_TYPE_MAP.get(val, "misc"), "key": "", "fields": {}, "line": 0}
            authors = []
        elif cur is None:
            continue
        elif tag == "ER":
            flush(cur, authors)
            cur = None
        elif tag in ("AU", "A1"):
            authors.append(val)
        elif tag in ("A2", "ED"):
            cur["fields"]["editor"] = (cur["fields"].get("editor", "") + " and " + val).strip(" and")
        elif tag == "T2":
            cur["fields"]["_t2"] = val
        elif tag in RIS_FIELD_MAP:
            name = RIS_FIELD_MAP[tag]
            if name == "keywords" and name in cur["fields"]:
                cur["fields"][name] += "; " + val
            elif name not in cur["fields"]:
                cur["fields"][name] = val
    if cur is not None:
        PARSE_NOTES.append(f"Last record ({records_started}) had no closing 'ER' tag; it was kept — check it is complete.")
        flush(cur, authors)
    for idx, e in enumerate(entries, 1):
        e["key"] = make_key(e, idx)
    PARSE_NOTES.append(f"RIS: {records_started} record(s) found, {len(entries)} parsed.")
    return entries


def load(path):
    text = read_text(path)
    if path.lower().endswith(".ris") or re.search(r"^TY  - ", text, re.M):
        return parse_ris(text)
    return parse_bibtex(text)

# ---------------------------------------------------------------- names

AR = "؀-ۿ"
AR_PARTICLES = {"أبو", "ابو", "أبي", "ابي", "آل", "ال", "بن", "ابن", "بنت", "عبد", "أم"}
EN_PARTICLES = {"van", "von", "de", "der", "den", "da", "di", "del", "della", "la", "le", "du", "dos", "das", "bin", "al", "el"}


def split_authors(s):
    return [a.strip() for a in re.split(r"\s+and\s+", s or "") if a.strip()]


def surname(a):
    a = a.strip()
    if a.startswith("{") and a.endswith("}"):
        return a.strip("{}").strip()  # corporate author
    a = a.replace("،", ",")
    if "," in a:
        return a.split(",")[0].strip().strip("{}")
    words = a.strip("{}").split()
    if len(words) == 1:
        return words[0]
    parts = particles = AR_PARTICLES if re.search(f"[{AR}]", a) else EN_PARTICLES
    sur = [words[-1]]
    k = len(words) - 2
    while k >= 1 and words[k].lower() in parts:
        sur.insert(0, words[k])
        k -= 1
    return " ".join(sur)


def is_arabic(s):
    return bool(re.search(f"[{AR}]", s or ""))


def make_key(e, idx):
    au = split_authors(e["fields"].get("author", ""))
    s = surname(au[0]) if au else "anon"
    s = re.sub(r"[^\w]", "", s) or "anon"
    return f"{s}{e['fields'].get('year', 'nd')}_{idx}"

# ---------------------------------------------------------------- normalise

AR_DIACRITICS = re.compile(r"[ؐ-ًؚ-ٰٟۖ-ۭـ]")


def norm_text(t):
    t = re.sub(r"[{}\\$]", "", t or "")
    t = AR_DIACRITICS.sub("", t)
    t = re.sub("[إأآٱ]", "ا", t)
    t = t.replace("ى", "ي").replace("ة", "ه").replace("ؤ", "و").replace("ئ", "ي")
    t = unicodedata.normalize("NFKD", t)
    t = "".join(c for c in t if not unicodedata.combining(c)).lower()
    t = re.sub(r"[^\w\s]", " ", t)
    t = re.sub(r"\bال(?=\w)", "", t)
    return re.sub(r"\s+", " ", t).strip()


def norm_doi(d):
    d = (d or "").strip().lower()
    d = re.sub(r"^(https?://)?(www\.)?(dx\.)?doi\.org/", "", d)
    d = re.sub(r"^doi:\s*", "", d)
    return d.rstrip(".,;")


def first_author_key(e):
    au = split_authors(e["fields"].get("author", "") or e["fields"].get("editor", ""))
    return norm_text(surname(au[0])) if au else ""


TYPE_FAMILY = {"article": "article", "inproceedings": "proc", "conference": "proc", "book": "book",
               "incollection": "chapter", "inbook": "chapter", "phdthesis": "thesis", "mastersthesis": "thesis",
               "techreport": "report", "report": "report", "misc": "misc", "online": "misc"}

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
    "report": ["author|institution", "title", "year"],
    "misc": ["author|institution|organization", "title", "year"],
    "online": ["author|organization", "title", "year|urldate", "url"],
}
RECOMMENDED = {"article": ["doi", "number"], "incollection": ["doi"], "inproceedings": ["doi", "pages"],
               "online": ["urldate"]}


def has(f, spec):
    return any(f.get(x, "").strip() for x in spec.split("|"))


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
        if f.get("pages") and re.search(r"\d\s*-\s*\d", f["pages"]) and "--" not in f["pages"]:
            problems.append("pages use a single hyphen (BibTeX expects '--')")
        if f.get("title") and f["title"].isupper() and len(f["title"]) > 12:
            problems.append("title in ALL CAPS")
        if t not in REQUIRED:
            problems.append(f"entry type '@{t}' not checked (unknown type)")
        if missing or rec or problems:
            issues.append({"key": e["key"], "type": t, "missing": missing, "recommended": rec, "problems": problems})
    return issues


def find_groups(entries):
    """Return (duplicate_groups, same_title_different_works)."""
    by_doi, dup_groups, seen = {}, [], set()
    for i, e in enumerate(entries):
        d = norm_doi(e["fields"].get("doi"))
        if d:
            by_doi.setdefault(d, []).append(i)
    for idxs in by_doi.values():
        if len(idxs) > 1:
            dup_groups.append(("same DOI", idxs))
            seen.update(idxs)
    by_title = {}
    for i, e in enumerate(entries):
        t = norm_text(e["fields"].get("title"))
        if len(t) >= 10:
            by_title.setdefault(t, []).append(i)
    same_title = []
    for idxs in by_title.values():
        if len(idxs) < 2:
            continue
        buckets = {}
        for i in idxs:
            e = entries[i]
            k = (e["fields"].get("year", "")[:4], first_author_key(e), TYPE_FAMILY.get(e["type"], e["type"]))
            buckets.setdefault(k, []).append(i)
        for k, b in buckets.items():
            b = [i for i in b if i not in seen]
            if len(b) > 1:
                dup_groups.append(("same title + year + first author + type", b))
                seen.update(b)
        if len(buckets) > 1:
            same_title.append(idxs)
    return dup_groups, same_title


def merge(entries, groups):
    log, drop = [], set()
    protected = {"author", "editor", "title", "year"}
    for reason, g in groups:
        g_sorted = sorted(g, key=lambda i: -sum(1 for v in entries[i]["fields"].values() if v))
        keep = entries[g_sorted[0]]
        for i in g_sorted[1:]:
            other = entries[i]
            for k, v in other["fields"].items():
                if not v:
                    continue
                cur = keep["fields"].get(k, "")
                if not cur and k not in protected:
                    keep["fields"][k] = v
                    log.append(f"{keep['key']}: filled '{k}' from {other['key']}")
                elif cur and (norm_doi(cur) != norm_doi(v) if k == "doi" else norm_text(cur) != norm_text(v)):
                    log.append(f"{keep['key']}: CONFLICT on '{k}' — kept «{cur[:60]}», ignored «{v[:60]}» from {other['key']}")
            drop.add(i)
            log.append(f"{other['key']} removed as duplicate of {keep['key']} ({reason})")
    return [e for i, e in enumerate(entries) if i not in drop], log

# ---------------------------------------------------------------- output

FIELD_ORDER = ["author", "editor", "title", "journal", "booktitle", "year", "volume", "number", "pages",
               "publisher", "school", "institution", "address", "doi", "url", "urldate", "issn", "language",
               "keywords", "abstract"]


def to_bibtex(entries):
    out = []
    for e in entries:
        f = e["fields"]
        keys = [k for k in FIELD_ORDER if f.get(k)] + sorted(k for k in f if k not in FIELD_ORDER and f[k])
        lines = [f"@{e['type']}{{{e['key']},"] + [f"  {k} = {{{f[k]}}}," for k in keys]
        lines[-1] = lines[-1].rstrip(",")
        lines.append("}")
        out.append("\n".join(lines))
    return "\n\n".join(out) + "\n"


MATRIX_COLS = ["ID", "Citation", "Year", "Country / context", "Aim / RQ", "Theory / framework", "Design",
               "Sample", "Instruments", "Analysis", "Key findings", "Limitations", "Evidence level",
               "Theme(s)", "Relevance to RQ", "Source status"]


def short_cite(e):
    f = e["fields"]
    authors = split_authors(f.get("author", "") or f.get("editor", ""))
    ar = is_arabic(" ".join(authors))
    surs = [surname(a) for a in authors]
    if not surs:
        who = "[missing: author]"
    elif len(surs) == 1:
        who = surs[0]
    elif len(surs) == 2:
        who = f"{surs[0]} و{surs[1]}" if ar else f"{surs[0]} & {surs[1]}"
    else:
        who = f"{surs[0]} وآخرون" if ar else f"{surs[0]} et al."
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
    ap.add_argument("--apply", action="store_true", help="dedupe: actually merge and write a cleaned file")
    a = ap.parse_args()
    if not Path(a.file).exists():
        sys.exit(f"File not found: {a.file}")
    entries = load(a.file)
    for n_ in PARSE_NOTES:
        print("NOTE: " + n_)
    if not entries:
        sys.exit("No entries parsed. Is this a valid .bib or .ris file?")
    groups, same_title = find_groups(entries)

    def show_groups():
        if groups:
            print("\nDuplicate groups:")
            for reason, g in groups:
                print(f"  - [{reason}] " + " = ".join(entries[i]["key"] for i in g))
                for fld in ("author", "title", "year", "journal"):
                    vals = {entries[i]["key"]: entries[i]["fields"].get(fld, "") for i in g}
                    if len({norm_text(v) for v in vals.values() if v}) > 1:
                        print(f"      differs on '{fld}': " + " | ".join(f"{k}: «{v if fld == 'author' else v[:80]}»" for k, v in vals.items() if v))
        if same_title:
            print("\nSame title, DIFFERENT works (different author, year or type) — not duplicates, keep both:")
            for g in same_title:
                print("  - " + " | ".join(f"{entries[i]['key']} ({surname(split_authors(entries[i]['fields'].get('author',''))[0]) if entries[i]['fields'].get('author') else '?'}, {entries[i]['type']})" for i in g))

    if a.command == "audit":
        issues = audit(entries)
        n_ar = sum(1 for e in entries if is_arabic(e["fields"].get("title", "")))
        print(f"Entries: {len(entries)}  (Arabic titles: {n_ar}, other: {len(entries) - n_ar})")
        print(f"Entries with issues: {len(issues)}")
        for it in issues:
            print(f"- {it['key']} [{it['type']}]")
            if it["missing"]:
                print(f"    missing required: {', '.join(it['missing'])}")
            if it["recommended"]:
                print(f"    missing recommended: {', '.join(it['recommended'])}")
            for p in it["problems"]:
                print(f"    problem: {p}")
        show_groups()
    elif a.command == "dedupe":
        show_groups()
        if not groups:
            print("No duplicates found.")
            return
        if not a.apply:
            print("\nReport only. Rerun with --apply to merge (empty fields are filled; author/title/year never change).")
            return
        kept, log = merge(entries, groups)
        out = a.out or re.sub(r"\.\w+$", "", a.file) + "_deduped.bib"
        Path(out).write_text(to_bibtex(kept), encoding="utf-8")
        logp = re.sub(r"\.\w+$", "", out) + "_merge_log.txt"
        Path(logp).write_text("\n".join(log) + "\n", encoding="utf-8")
        print(f"\n{len(entries)} entries -> {len(kept)}. Written: {out}\nMerge log: {logp}")
        for l in log:
            print("  " + l)
    elif a.command == "matrix":
        out = a.out or re.sub(r"\.\w+$", "", a.file) + "_matrix.csv"
        write_matrix(entries, out)
        print(f"Matrix skeleton with {len(entries)} rows written: {out}")


if __name__ == "__main__":
    main()
