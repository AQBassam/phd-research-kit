#!/usr/bin/env python3
"""reference_audit.py — cross-check in-text citations against the reference list.

Handles Arabic and English author-date citations (APA/Chicago style) and
numeric citations (IEEE/Vancouver). Reads .docx (no dependencies), .txt, .md.

Usage:
  python3 reference_audit.py chapter.docx
  python3 reference_audit.py chapter.txt --refs references.txt
  python3 reference_audit.py thesis.docx --style numeric

Reports: citations with no reference entry, references never cited, year
mismatches, and et al./«وآخرون» usage on references with 1–2 authors.
It matches on first-author surname + year, so treat results as a checklist
for a human pass, not a final verdict.
"""
import argparse
import re
import sys
import zipfile
from collections import defaultdict
from pathlib import Path

AR = "؀-ۿ"
REF_HEADINGS = re.compile(
    r"^\s*(references|reference list|bibliography|works cited|"
    r"المراجع|قائمة المراجع|المصادر والمراجع|المراجع والمصادر)\s*:?\s*$", re.I)
SUBHEADINGS = re.compile(
    r"^\s*(المراجع العربية|المراجع الأجنبية|المراجع الإنجليزية|arabic references|"
    r"english references|foreign references|references \(english\)|أولاً.*|ثانياً.*)\s*:?\s*$", re.I)
STOP_HEADINGS = re.compile(r"^\s*(appendix|appendices|الملاحق|ملحق)\b", re.I)
AR_STOPWORDS = {"عام", "العام", "سنة", "في", "منذ", "حتى", "عامي", "خلال", "دراسة", "تقرير"}
EN_STOPWORDS = {"In", "Since", "From", "Until", "By", "During", "Table", "Figure", "See", "The", "Year"}


# ---------------------------------------------------------------- reading

def read_text(path):
    p = Path(path)
    if p.suffix.lower() == ".docx":
        with zipfile.ZipFile(p) as z:
            xml = z.read("word/document.xml").decode("utf-8")
        paras = []
        for para in re.findall(r"<w:p[ >].*?</w:p>", xml, re.S):
            para = re.sub(r"<w:tab/>", "\t", para)
            para = re.sub(r"<w:br/>", "\n", para)
            texts = re.findall(r"<w:t(?:\s[^>]*)?>(.*?)</w:t>", para, re.S)
            paras.append("".join(texts))
        text = "\n".join(paras)
        for a, b in (("&amp;", "&"), ("&lt;", "<"), ("&gt;", ">"), ("&quot;", '"'), ("&apos;", "'")):
            text = text.replace(a, b)
        return text
    return p.read_text(encoding="utf-8-sig", errors="replace")


def split_body_refs(text):
    lines = text.splitlines()
    idx = None
    for i, ln in enumerate(lines):
        if REF_HEADINGS.match(ln):
            idx = i  # take the LAST matching heading (ToC may list it earlier)
    if idx is None:
        return text, []
    return "\n".join(lines[:idx]), lines[idx + 1:]


def clean_ref_lines(lines):
    refs = []
    for ln in lines:
        if STOP_HEADINGS.match(ln):
            break
        s = ln.strip()
        if not s or SUBHEADINGS.match(s) or len(s) < 15:
            continue
        refs.append(s)
    return refs


# ---------------------------------------------------------------- normalise

def norm_name(s):
    s = re.sub(r"[ً-ٰٟـ]", "", s or "")
    s = re.sub("[إأآٱ]", "ا", s).replace("ى", "ي").replace("ة", "ه")
    s = s.lower().strip(" ,،.;؛()[]")
    s = re.sub(r"^ال(?=\S)", "", s)
    s = re.sub(r"^(van|von|de|del|der|da|di|le|la|al|el)[\s\-]+", "", s)
    return s


def is_ar(s):
    return bool(re.search(f"[{AR}]", s))


# ---------------------------------------------------------------- in-text (author-date)

YEAR = r"(?:1[89]\d{2}|20\d{2})[a-z]?|n\.d\.|د\.ت"


def first_author_of(author_text):
    t = author_text.strip()
    t = re.sub(r"^(e\.g\.,?|i\.e\.,?|see also|see|cf\.|انظر|ينظر|مثل|راجع)\s+", "", t, flags=re.I)
    t = t.strip(" ,،;؛")
    etal = bool(re.search(r"et al\.?|وآخرون|وآخرين|وزملاؤه|وزملائه", t))
    two = bool(re.search(r"\s(&|and)\s|\sو(?!آخر|زمل)\S", t))
    first = re.split(r"\s+(?:&|and)\s+|\s+et al\.?|\s+وآخر\S*|\s+وزمل\S*|\s+و(?=\S)", t)[0]
    first = first.strip(" ,،;؛")
    return first, etal, two


def intext_author_date(body):
    cites = []
    # parenthetical: ( ... 2020 ... ; ... )
    for m in re.finditer(r"\(([^()]{3,400}?)\)", body):
        inner = m.group(1)
        if not re.search(YEAR, inner):
            continue
        for part in re.split(r"[;؛]", inner):
            ym = list(re.finditer(YEAR, part))
            if not ym:
                continue
            author_txt = part[:ym[0].start()]
            if not re.search(f"[A-Za-z{AR}]", author_txt):
                continue  # year only, e.g. "(2020)" – handled by narrative pass
            first, etal, two = first_author_of(author_txt)
            if not first or len(first) > 60:
                continue
            for y in ym:
                cites.append({"author": first, "year": y.group(0), "etal": etal, "two": two,
                              "raw": part.strip(), "pos": m.start()})
    # narrative: Smith (2020) / Smith and Lee (2020) / الحارثي وآخرون (2020)
    pat_en = re.compile(r"([A-Z][\w'’\-]+(?:\s+(?:and|&)\s+[A-Z][\w'’\-]+|\s+et al\.)?)\s*\(((?:" + YEAR + r")(?:,\s*(?:" + YEAR + r"))*)[^)]*\)")
    pat_ar = re.compile(r"([" + AR + r"]+(?:\s+و[" + AR + r"]+)?)\s*\(((?:" + YEAR + r")(?:[,،]\s*(?:" + YEAR + r"))*)[^)]*\)")
    for pat, stops in ((pat_en, EN_STOPWORDS), (pat_ar, AR_STOPWORDS)):
        for m in pat.finditer(body):
            first, etal, two = first_author_of(m.group(1))
            if first in stops or norm_name(first) in {norm_name(s) for s in stops}:
                continue
            for y in re.findall(YEAR, m.group(2)):
                cites.append({"author": first, "year": y, "etal": etal, "two": two,
                              "raw": m.group(0), "pos": m.start()})
    return cites


def parse_ref_author_date(ref):
    s = ref.replace("،", ",")
    first = re.split(r",|\.\s|\(", s, maxsplit=1)[0].strip()
    ym = re.search(r"\((" + YEAR + r")[^)]*\)", ref) or re.search(YEAR, ref)
    year = ym.group(1) if ym and ym.lastindex else (ym.group(0) if ym else "")
    head = ref[:ym.start()] if ym else ref
    if is_ar(head):
        n_auth = len(re.findall(r"[،,]\s*و(?!آخر)\S", head)) + 1
    else:
        n_initials = len(re.findall(r"[A-Z][\w'’\-]+,\s+(?:[A-Z]\.[\s\-]*)+", head))
        n_amp = len(re.findall(r"&|\band\b", head)) + 1
        n_auth = max(n_initials, n_amp)
    if re.search(r"et al|وآخرون", head):
        n_auth = 3
    return {"author": first, "year": year, "n_auth": n_auth, "raw": ref}


def audit_author_date(body, refs):
    cites = intext_author_date(body)
    parsed = [parse_ref_author_date(r) for r in refs]
    ref_index = defaultdict(list)
    for i, r in enumerate(parsed):
        ref_index[norm_name(r["author"])].append(i)

    cited_refs, missing, year_mismatch, etal_issue = set(), [], [], []
    seen = set()
    for c in cites:
        key = (norm_name(c["author"]), c["year"])
        if key in seen:
            continue
        seen.add(key)
        cands = ref_index.get(key[0], [])
        exact = [i for i in cands if parsed[i]["year"] == c["year"]]
        if exact:
            cited_refs.update(exact)
            r = parsed[exact[0]]
            if c["etal"] and r["n_auth"] <= 2:
                etal_issue.append((c, r))
        elif cands:
            year_mismatch.append((c, [parsed[i] for i in cands]))
            cited_refs.update(cands)
        else:
            missing.append(c)
    uncited = [parsed[i] for i in range(len(parsed)) if i not in cited_refs]
    return {"n_cites": len(seen), "n_refs": len(parsed), "missing": missing,
            "uncited": uncited, "year_mismatch": year_mismatch, "etal": etal_issue}


# ---------------------------------------------------------------- numeric

def expand_nums(s):
    out = []
    for part in re.split(r"[,،]", s):
        part = part.strip()
        m = re.fullmatch(r"(\d+)\s*[-–—]\s*(\d+)", part)
        if m:
            a, b = int(m.group(1)), int(m.group(2))
            if 0 < b - a < 100:
                out.extend(range(a, b + 1))
        elif part.isdigit():
            out.append(int(part))
    return out


def audit_numeric(body, refs):
    order = []
    for m in re.finditer(r"\[(\d+(?:\s*[-–—,،]\s*\d+)*)\]", body):
        for n in expand_nums(m.group(1)):
            if n not in order:
                order.append(n)
    ref_nums = {}
    for r in refs:
        m = re.match(r"^\s*\[?(\d+)[\].)]\s*", r)
        if m:
            ref_nums[int(m.group(1))] = r
    missing = [n for n in order if n not in ref_nums]
    uncited = [ref_nums[n] for n in sorted(ref_nums) if n not in order]
    out_of_order = [n for i, n in enumerate(order) if n != i + 1][:10]
    return {"n_cites": len(order), "n_refs": len(ref_nums), "missing": missing,
            "uncited": uncited, "out_of_order": out_of_order}


# ---------------------------------------------------------------- report

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("file")
    ap.add_argument("--refs", help="separate reference-list file")
    ap.add_argument("--style", choices=["author-date", "numeric", "auto"], default="auto")
    a = ap.parse_args()

    text = read_text(a.file)
    if a.refs:
        body, ref_lines = text, read_text(a.refs).splitlines()
    else:
        body, ref_lines = split_body_refs(text)
    refs = clean_ref_lines(ref_lines)
    if not refs:
        sys.exit("No reference list found. Add a 'References' / 'المراجع' heading or pass --refs.")

    style = a.style
    if style == "auto":
        numeric_hits = len(re.findall(r"\[\d+(?:\s*[-–,]\s*\d+)*\]", body))
        style = "numeric" if numeric_hits > 5 and sum(bool(re.match(r"^\s*\[?\d+[\].)]", r)) for r in refs) > len(refs) / 2 else "author-date"

    print(f"Style: {style}")
    if style == "numeric":
        r = audit_numeric(body, refs)
        print(f"Distinct citation numbers in text: {r['n_cites']} | numbered references: {r['n_refs']}\n")
        print(f"[1] Cited but not in list ({len(r['missing'])}): {r['missing'] or 'none'}")
        print(f"[2] In list but never cited ({len(r['uncited'])}):")
        for x in r["uncited"]:
            print(f"    - {x[:140]}")
        if r["out_of_order"]:
            print(f"[3] Numbers not in order of first appearance (IEEE/Vancouver expect sequential): first offenders {r['out_of_order']}")
        return

    r = audit_author_date(body, refs)
    print(f"Distinct in-text citations: {r['n_cites']} | reference entries: {r['n_refs']}\n")
    print(f"[1] Cited in text but NOT in reference list ({len(r['missing'])}):")
    for c in r["missing"]:
        print(f"    - {c['author']}, {c['year']}   ← \"{c['raw'][:80]}\"")
    print(f"\n[2] Year mismatch between text and list ({len(r['year_mismatch'])}):")
    for c, cands in r["year_mismatch"]:
        print(f"    - text: {c['author']}, {c['year']}  | list: " + "; ".join(f"{x['author']}, {x['year']}" for x in cands))
    print(f"\n[3] In reference list but NEVER cited ({len(r['uncited'])}):")
    for x in r["uncited"]:
        print(f"    - {x['raw'][:140]}")
    if r["etal"]:
        print(f"\n[4] et al./وآخرون used for a reference with 1–2 authors ({len(r['etal'])}):")
        for c, x in r["etal"]:
            print(f"    - {c['raw'][:60]}  → {x['raw'][:80]}")
    print("\nNote: matching uses first-author surname + year. Review flagged items manually;"
          " compound or transliterated names can cause false flags.")


if __name__ == "__main__":
    main()
