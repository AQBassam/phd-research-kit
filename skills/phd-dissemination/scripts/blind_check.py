#!/usr/bin/env python3
"""blind_check.py — find what identifies the author in a manuscript prepared for blind review.

Reads a .docx (or .txt/.md for the text checks only) and reports:
  - file metadata: author, last-modified-by, company, manager (docProps/core.xml, app.xml)
  - names in tracked changes and comments (w:ins/w:del/w:comment authors)
  - text in headers and footers
  - the names, institutions or grant numbers you pass with --names
  - self-identifying phrases in Arabic and English («في دراستنا السابقة»، "our previous study", "the author's
    earlier work"), acknowledgement and funding sections, ethics approval numbers
It never edits the original. With --clean OUT.docx it writes a copy with the metadata fields blanked;
tracked changes, comments and the text itself are left for the author to resolve, because removing them
can change the manuscript.

Usage:
  python3 blind_check.py manuscript.docx --names "بسام|Abu Qasida|Sultan Qaboos University"
  python3 blind_check.py manuscript.docx --clean manuscript_blind.docx
"""
import argparse
import re
import sys
for _stream in (sys.stdout, sys.stderr):  # UTF-8 output on Windows consoles and pipes (P-01)
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass
import zipfile
from pathlib import Path

SELF_PHRASES = [
    r"(?:دراست|بحث|عمل|ورقت)(?:نا|ي)\s+(?:السابق|السابقة|الاخرى|المنشورة)",
    r"(?:دراسة|بحث)\s+الباحث(?:ة)?\s+(?:السابق|السابقة)", r"(?:اطروحة|رسالة)\s+الباحث",
    r"كما\s+(?:اوضحنا|بينا|ذكرنا|وجدنا)\s+(?:في|سابقا)", r"(?:سبق|سبق\s+لنا)\s+ان\s+(?:اوضحنا|بينا|نشرنا)",
    r"\bour (?:previous|earlier|prior) (?:study|studies|work|paper|research|findings)\b", r"\bour own (?:previous|earlier|prior|published) ",
    r"\bthe (?:present )?authors?'?s? (?:previous|earlier|prior|own) (?:work|study|studies|research)\b",
    r"\bwe (?:have )?previously (?:reported|showed|shown|found|argued|demonstrated|published)\b",
    r"\b(?:as|we) (?:showed|reported|argued) (?:previously|earlier|elsewhere)\b", r"\bin (?:my|our) (?:thesis|dissertation)\b",
]
HEADINGS = [r"شكر\s+وتقدير", r"الشكر\s+والتقدير", r"كلمة\s+شكر", r"acknowledg(?:e)?ments?", r"funding(?: statement| information)?",
            r"التمويل", r"الدعم\s+المالي", r"تضارب\s+المصالح", r"conflicts? of interest", r"ethics(?: approval)?(?: statement)?"]
NUMBERED = [r"(?:رقم\s+(?:الموافقة|المنحة|المشروع|الترخيص))\s*[:：]?\s*[A-Za-z0-9٠-٩/\-]*\d",
            r"\b(?:grant|award|approval|protocol|project)\s+(?:no\.?|number|#)\s*[:#]?\s*[A-Za-z0-9/\-]*\d",
            r"\b(?:this|the present|the current|our) (?:work|study|research|project|paper|article) (?:was|is) (?:\w+ )?(?:supported|funded|sponsored)\b",
            r"(?:اجريت|نفذت)\s+هذه\s+(?:الدراسه|البحث|الدراسة)\s+(?:بدعم|بتمويل)", r"(?:هذه\s+(?:الدراسه|الدراسة)|هذا\s+البحث)\s+(?:مدعوم|ممول)",
            r"\bwe (?:thank|are grateful to|acknowledge)\b", r"(?:نشكر|نتقدم\s+بالشكر|يتقدم\s+الباحث(?:ه|ة)?\s+بالشكر|يشكر\s+الباحث)"]
CORE_FIELDS = ("dc:creator", "cp:lastModifiedBy", "dc:title", "dc:subject", "dc:description", "cp:keywords", "cp:category")
APP_FIELDS = ("Company", "Manager")
CHANGE_TAGS = r"ins|del|moveFrom|moveTo|rPrChange|pPrChange|sectPrChange|tblPrChange|trPrChange|tcPrChange|numberingChange"


def norm(t):
    """Arabic-insensitive matching: drop diacritics/tatweel, unify hamza forms, ى/ي, ة/ه; drop zero-width marks."""
    t = re.sub(r"[ً-ٰٟـ​-‏⁠﻿]", "", t)
    return t.translate(str.maketrans({"أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا", "ى": "ي", "ة": "ه", "ؤ": "و", "ئ": "ي"}))


def unxml(x):
    for a_, b_ in (("&amp;", "&"), ("&lt;", "<"), ("&gt;", ">"), ("&quot;", '"'), ("&apos;", "'")):
        x = x.replace(a_, b_)
    return x


def paragraphs(xml):
    return [unxml("".join(re.findall(r"<w:t(?:\s[^>]*)?>(.*?)</w:t>", px, re.S)))
            for px in re.findall(r"<w:p[ >].*?</w:p>", xml, re.S)]


def main():
    ap = argparse.ArgumentParser(description="Blind-review check for a manuscript.")
    ap.add_argument("file")
    ap.add_argument("--names", default="", help="names, institutions, grant numbers to search for, separated by |")
    ap.add_argument("--clean", help="write a copy with identifying document properties blanked")
    a = ap.parse_args()
    p = Path(a.file)
    if not p.exists():
        sys.exit(f"STOP: file not found: {p}")
    findings = []
    texts = []          # (where, paragraph text)
    meta_values = []    # (where, value) searched for names
    if p.suffix.lower() == ".docx":
        try:
            z = zipfile.ZipFile(p)
            names = z.namelist()
        except zipfile.BadZipFile:
            sys.exit(f"STOP: {p.name} is not a readable Word file.")
        rd = lambda n: z.read(n).decode("utf-8", "replace")
        for meta, fields in (("docProps/core.xml", CORE_FIELDS), ("docProps/app.xml", APP_FIELDS)):
            if meta in names:
                x = rd(meta)
                for f in fields:
                    m = re.search(rf"<{f}[^>]*>(.*?)</{f}>", x, re.S)
                    if m and m.group(1).strip():
                        v = unxml(m.group(1).strip())
                        meta_values.append((f.split(":")[-1], v))
                        findings.append(("document properties", f"{f.split(':')[-1]} = «{v[:80]}»",
                                         "blank it (--clean) or via File → Info → Inspect Document"))
        if "docProps/custom.xml" in names:
            for nm, v in re.findall(r'<property[^>]*name="([^"]*)"[^>]*>.*?<vt:\w+>(.*?)</vt:\w+>', rd("docProps/custom.xml"), re.S):
                if v.strip():
                    meta_values.append((f"custom:{nm}", unxml(v)))
                    findings.append(("custom properties", f"{nm} = «{unxml(v)[:80]}»", "remove it (--clean) or via Inspect Document"))
        parts = [n for n in names if re.match(r"word/(document|footnotes|endnotes|comments|header\d*|footer\d*)\.xml$", n)]
        authors = set()
        for n in parts:
            x = rd(n)
            authors |= set(re.findall(rf'<w:(?:{CHANGE_TAGS})\b[^>]*w:author="([^"]+)"', x))
            label = {"document": "body", "footnotes": "footnote", "endnotes": "endnote", "comments": "comment"}.get(
                re.sub(r"\d+$", "", n.split("/")[-1][:-4]), n.split("/")[-1][:-4])
            if label == "comment":
                ca = sorted(set(re.findall(r'<w:comment\b[^>]*w:author="([^"]+)"', x)))
                if ca:
                    findings.append(("comments", "by " + ", ".join(ca), "delete all comments"))
                    meta_values += [("comment author", c) for c in ca]
            paras = [t for t in paragraphs(x) if t.strip()]
            if label.startswith(("header", "footer")) and paras and \
                    not re.fullmatch(r"(?:page|of|صفحة|من|\d+|[٠-٩]+|\W)*", " ".join(paras), re.I):
                findings.append(("header/footer", f"{label}: «{' '.join(paras)[:80]}»", "check it does not name the author or institution"))
            texts += [(label, t) for t in paras]
        if authors:
            findings.append(("tracked changes", "by " + ", ".join(sorted(authors)), "accept or reject all changes before submission"))
            meta_values += [("change author", x_) for x_ in authors]
    else:
        texts = [("body", t) for t in p.read_text(encoding="utf-8-sig", errors="replace").split("\n") if t.strip()]
    terms = [t.strip() for t in a.names.split("|") if t.strip()]
    nterms = [(t, norm(t).lower()) for t in terms]
    for where, v in meta_values:
        for t, nt in nterms:
            if nt in norm(v).lower():
                findings.append(("named term", f"[{where}] «{t}» in «{v[:80]}»", "blank the property (--clean) or change it"))
    count = {}
    for where, line in texts:
        count[where] = count.get(where, 0) + 1
        loc = f"{where} ¶{count[where]}" if where == "body" else where
        nl = norm(line)
        for t, nt in nterms:
            if nt in nl.lower():
                findings.append(("named term", f"{loc}: «{t}» in «{line.strip()[:90]}»", "remove or replace with «[حُجب للتحكيم]» / [blinded]"))
        if any(re.search(norm(rx), nl, re.I) for rx in SELF_PHRASES):
            findings.append(("self-reference", f"{loc}: «{line.strip()[:90]}»",
                             "cite your earlier work in the third person, or as «[المؤلف، السنة]» per journal policy"))
        short = len(line.split()) <= 5
        if (short and any(re.fullmatch(rf"\s*{norm(h)}\s*[:.]?\s*", nl, re.I) for h in HEADINGS)) or \
                any(re.search(norm(rx), nl, re.I) for rx in NUMBERED):
            findings.append(("acknowledgement/funding/approval", f"{loc}: «{line.strip()[:90]}»",
                             "move to the title page or remove for review, per the journal"))
    print(f"Blind-review check: {p.name}")
    if not findings:
        print("  Nothing identifying found by these checks. Also check figures, the file name, and self-citations in the reference list.")
    for kind, what, fix in findings:
        print(f"  [{kind}] {what}\n      → {fix}")
    print(f"\n{len(findings)} item(s). The check reads the body, footnotes, endnotes, comments, headers, footers and document"
          " properties. It cannot see text inside images or judge how often you cite yourself; review those by hand.")
    if a.clean:
        if p.suffix.lower() != ".docx":
            sys.exit("STOP: --clean works on .docx only.")
        out = Path(a.clean)
        if out.exists() and out.resolve() == p.resolve():
            sys.exit("STOP: --clean must write a new file, not overwrite the original.")
        with zipfile.ZipFile(p) as zin, zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zout:
            for item in zin.infolist():
                data = zin.read(item.filename)
                if item.filename in ("docProps/core.xml", "docProps/app.xml"):
                    x = data.decode("utf-8", "replace")
                    for f in CORE_FIELDS + APP_FIELDS:
                        x = re.sub(rf"(<{f}[^>]*>)(.*?)(</{f}>)", r"\1\3", x, flags=re.S)
                    data = x.encode("utf-8")
                elif item.filename == "docProps/custom.xml":
                    x = data.decode("utf-8", "replace")
                    x = re.sub(r"(<vt:\w+>)(.*?)(</vt:\w+>)", r"\1\3", x, flags=re.S)
                    data = x.encode("utf-8")
                zout.writestr(item, data)
        print(f"Written: {out} (document and custom properties blanked; tracked changes, comments, footnotes and text unchanged"
              " — resolve those in Word)")
    sys.exit(1 if findings else 0)


if __name__ == "__main__":
    main()
