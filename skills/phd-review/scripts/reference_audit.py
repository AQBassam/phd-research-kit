#!/usr/bin/env python3
"""reference_audit.py — cross-check in-text citations against the reference list.

Author-date (APA/Chicago, Arabic and English) and numeric (IEEE [1], [2]–[4];
Vancouver (1), superscripts in Word). Reads .docx (body, tables, footnotes,
endnotes, auto-numbered lists), .txt and .md.

Matching is reference-list-driven: each in-text citation is matched against the
first-author names parsed from the reference list, so corporate authors
(وزارة التربية والتعليم، Ministry of Education, UNESCO) and compound names
(أبو زيد، عبد الله، آل سعيد، van der Berg, García-López) are handled.

Usage:
  python3 reference_audit.py chapter.docx
  python3 reference_audit.py chapter.txt --refs references.txt
  python3 reference_audit.py thesis.docx --style numeric

Output is a checklist for a human pass, not a verdict.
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

AR = "؀-ۿ"
YEAR = r"(?:1[345]\d{2}هـ)|(?:1[6-9]\d{2}|20\d{2})[a-z]?|n\.d\.|د\.ت\.?|in press|قيد النشر"
REF_HEADINGS = re.compile(
    r"^\s*(references|reference list|bibliography|works cited|المراجع|قائمة المراجع|المصادر والمراجع|المراجع والمصادر)\s*:?\s*$", re.I)
SUBHEADINGS = re.compile(
    r"^\s*(المراجع العربية|المراجع الأجنبية|المراجع الإنجليزية|arabic references|english references|"
    r"foreign references|references \(english\)|أولاً\s*[:：-].*|ثانياً\s*[:：-].*)\s*:?\s*$", re.I)
STOP_HEADINGS = re.compile(r"^\s*(appendix|appendices|الملاحق|ملحق)\b", re.I)
EN_STOP = {"in", "since", "from", "until", "by", "during", "table", "figure", "see", "the", "year", "years", "n",
           "fall", "spring", "summer", "winter", "before", "after", "approx", "circa", "about", "around", "e.g", "i.e"}
AR_STOP = {"عام", "العام", "سنة", "منذ", "حتى", "في", "عامي", "خلال", "رؤية", "خطة", "استراتيجية", "الفترة", "مرحلة", "قبل", "بعد"}


# ---------------------------------------------------------------- reading

def numbered_styles(z):
    if "word/styles.xml" not in z.namelist():
        return set()
    sx = z.read("word/styles.xml").decode("utf-8")
    out = set()
    for st in re.findall(r"<w:style\b.*?</w:style>", sx, re.S):
        sid = re.search(r'w:styleId="([^"]+)"', st)
        if sid and "<w:numPr" in st:
            out.add(sid.group(1))
    return out


def docx_paragraphs(xml, num_styles=frozenset()):
    """Return list of (text, is_numbered) with superscript digits turned into [n] markers."""
    out = []
    for para in re.findall(r"<w:p[ >].*?</w:p>|<w:p/>", xml, re.S):
        ps = re.search(r'<w:pStyle w:val="([^"]+)"', para)
        numbered = "<w:numPr" in para or bool(ps and ps.group(1) in num_styles)
        buf = []
        for run in re.findall(r"<w:r[ >].*?</w:r>", para, re.S):
            sup = 'w:vertAlign w:val="superscript"' in run
            pieces = re.findall(r"<w:t(?:\s[^>]*)?>(.*?)</w:t>|(<w:br/>)|(<w:tab/>)", run, re.S)
            txt = "".join(t if t else ("\n" if br else "\t") for t, br, tb in pieces)
            if sup and re.fullmatch(r"\s*\d+(?:\s*[-–,]\s*\d+)*\s*", txt):
                txt = f"[{txt.strip()}]"
            buf.append(txt)
        text = "".join(buf)
        for a, b in (("&amp;", "&"), ("&lt;", "<"), ("&gt;", ">"), ("&quot;", '"'), ("&apos;", "'")):
            text = text.replace(a, b)
        out.append((text.replace("\n", " "), numbered))
    return out


def read_doc(path):
    p = Path(path)
    if not p.exists():
        sys.exit(f"File not found: {path}")
    if p.suffix.lower() == ".docx":
        with zipfile.ZipFile(p) as z:
            body = docx_paragraphs(z.read("word/document.xml").decode("utf-8"), numbered_styles(z))
            notes = []
            for part in ("word/footnotes.xml", "word/endnotes.xml"):
                if part in z.namelist():
                    notes += [t for t, _ in docx_paragraphs(z.read(part).decode("utf-8"))]
        return body, notes
    if p.suffix.lower() not in (".txt", ".md"):
        sys.exit("Unsupported file type: use .docx, .txt or .md (convert PDFs to Word first).")
    return [(ln, False) for ln in p.read_text(encoding="utf-8-sig", errors="replace").splitlines()], []


def split_body_refs(paras):
    idx = None
    for i, (t, _) in enumerate(paras):
        if REF_HEADINGS.match(t):
            idx = i
    if idx is None:
        return paras, []
    return paras[:idx], paras[idx + 1:]


def clean_refs(paras):
    refs, n_auto = [], 0
    for t, numbered in paras:
        if STOP_HEADINGS.match(t):
            break
        s = t.strip()
        if not s or SUBHEADINGS.match(s) or len(s) < 15:
            continue
        if numbered:
            n_auto += 1
            s = f"[{n_auto}] {s}"
        refs.append(s)
    return refs


# ---------------------------------------------------------------- normalise

def norm_year(y):
    """'1440 هـ' and '1440هـ' are the same year."""
    return re.sub(r"(\d)\s+ه", r"\1ه", norm(y))  # norm() drops the tatweel: 1440هـ → 1440ه


def norm(s):
    s = re.sub(r"[ً-ٰٟـ]", "", s or "")
    s = re.sub("[إأآٱ]", "ا", s).replace("ى", "ي").replace("ة", "ه")
    s = s.replace("’", "'").lower()
    s = re.sub(r"[\"“”«»]", "", s)
    return re.sub(r"\s+", " ", s).strip(" ,،.;؛")


# ---------------------------------------------------------------- Hijri ↔ Gregorian (Umm al-Qura)
# Gregorian date of 1 Muharram for 1343–1500 AH (Umm al-Qura), generated with hijridate 2.6.0 (MIT,
# see ATTRIBUTIONS.md) and cross-checked with ICU 78 (islamic-umalqura): identical for 1420–1451 AH; before
# 1420 AH they differ by up to 2 days, and after 1451 AH by 1 day in some years, so the year span below allows a 2-day margin. A Hijri year
# spans two Gregorian years in most cases (1440 AH ≈ 2018–2019); a citation with either year is accepted.
HIJRI_FIRST, HIJRI_LAST_END = 1343, "20771116"
HIJRI_STARTS = ("19240801 19250723 19260711 19270701 19280619 19290608 19300528 19310519 19320507 19330426 19340415 "
    "19350405 19360324 19370314 19380302 19390220 19400209 19410128 19420118 19430107 19431227 19441216 "
    "19451205 19461125 19471114 19481102 19491023 19501013 19511002 19520921 19530910 19540830 19550820 "
    "19560808 19570728 19580718 19590707 19600625 19610614 19620603 19630524 19640512 19650501 19660421 "
    "19670411 19680330 19690319 19700309 19710226 19720216 19730204 19740124 19750113 19760102 19761222 "
    "19771211 19781201 19791120 19801109 19811028 19821018 19831007 19840926 19850915 19860905 19870825 "
    "19880813 19890802 19900723 19910712 19920701 19930621 19940610 19950530 19960518 19970507 19980427 "
    "19990417 20000406 20010326 20020315 20030304 20040221 20050210 20060131 20070120 20080110 20081229 "
    "20091218 20101207 20111126 20121115 20131104 20141025 20151014 20161002 20170921 20180911 20190831 "
    "20200820 20210809 20220730 20230719 20240707 20250626 20260616 20270606 20280525 20290514 20300503 "
    "20310423 20320411 20330401 20340321 20350311 20360228 20370216 20380205 20390126 20400115 20410104 "
    "20411224 20421214 20431203 20441121 20451110 20461031 20471020 20481009 20490928 20500917 20510906 "
    "20520826 20530815 20540805 20550725 20560714 20570703 20580622 20590611 20600531 20610520 20620510 "
    "20630430 20640418 20650407 20660327 20670316 20680305 20690223 20700212 20710201 20720121 20730109 "
    "20731230 20741219 20751209 20761127").split()


def _ymd(s):
    import datetime
    return datetime.date(int(s[:4]), int(s[4:6]), int(s[6:]))


def hijri_span(h):
    """Gregorian years that Hijri year h overlaps (with a 2-day margin), or None outside 1343–1500 AH."""
    import datetime
    i = h - HIJRI_FIRST
    if not 0 <= i < len(HIJRI_STARTS):
        return None
    start = _ymd(HIJRI_STARTS[i])
    end = (_ymd(HIJRI_STARTS[i + 1]) if i + 1 < len(HIJRI_STARTS) else _ymd(HIJRI_LAST_END) + datetime.timedelta(days=1))
    m = datetime.timedelta(days=2)
    return set(range((start - m).year, (end - datetime.timedelta(days=1) + m).year + 1))


def hijri_canon(s):
    """One written form for a Hijri year: «١٤٤٠ هـ», «1440ه», «1440هـــ», «1440 AH», «1440H» → «1440هـ»;
    a dual date «1440هـ/2019م» keeps the Hijri year. Arabic-Indic digits in a Hijri year become 0–9."""
    s = re.sub(r"[١٢٣٤٥٦٧٨٩٠]{4}(?=\s*ه)", lambda m: m.group(0).translate(str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")), s or "")
    # a range with ه on both years («1438ه - 1440ه») is one range, not two citations (AH-03)
    s = re.sub(r"\b(1[345]\d{2})\s*هـ*\s*[-–]\s*(1[345]\d{2})\s*هـ*(?![ء-يٱ-ۓ])", r"\1-\2هـ", s)
    s = re.sub(r"\b(1[345]\d{2})\s*(?:هـ*|ه)(?![ء-يٱ-ۓ])", r"\1هـ", s)  # «،» «؛» may follow (AF-01)
    s = re.sub(r"\b(1[345]\d{2})\s*(?:A\.?H\.?|H)(?![A-Za-z])", r"\1هـ", s)
    s = re.sub(r"(1[345]\d{2}هـ)\s*[/\-–]\s*(?:1[6-9]|20)\d{2}\s*(?:مـ*)?(?![ء-ي\d])", r"\1", s)  # «2019مـ» too (AG-03)
    return re.sub(r"\b(?:1[6-9]|20)\d{2}\s*مـ*\s*[/\-–]\s*(1[345]\d{2}هـ)", r"\1", s)  # «2019م/1440هـ» (AF-04)


def original_form(raw, text):
    """The citation as the student wrote it: undo hijri_canon() for display (AF-05)."""
    if "هـ" not in raw:
        return raw
    var = r"(?:[\d١٢٣٤٥٦٧٨٩٠]{4}\s*(?:هـ*|ه|A\.?H\.?|H)(?:\s*[/\-–]\s*\d{4}\s*(?:مـ*)?)?|\d{4}\s*مـ*\s*[/\-–]\s*[\d١٢٣٤٥٦٧٨٩٠]{4}\s*(?:هـ*|ه|A\.?H\.?|H))"
    pat = re.sub(r"1[345]\d{2}هـ", lambda m: "\x00", raw)
    pat = re.escape(pat).replace("\x00", var).replace("\\x00", var)
    m = re.search(pat.replace(r"\ ", r"\s+"), text or "")
    return m.group(0) if m else raw


def hijri_year(y):
    m = re.fullmatch(r"(1[345]\d{2})\s?هـ?", y or "")
    return int(m.group(1)) if m else None


def show_year(y):
    return re.sub(r"(\d)ه$", r"\1هـ", y or "")


def hijri_note(years):
    """'(1440 AH ≈ 2018–2019)' notes for the Hijri years in the list, or the out-of-table warning."""
    out = []
    for x in years:
        h = hijri_year(x)
        if h:
            sp = hijri_span(h)
            out.append(f"{h} AH ≈ {min(sp)}–{max(sp)}" if sp else
                       f"{h} AH is outside the Umm al-Qura table 1343–1500 AH: not converted")
    return f"  ({'; '.join(out)})" if out else ""


def calendar_match(a, b):
    """True when one year is Hijri and the other is a Gregorian year that the Hijri year overlaps."""
    for h, g in ((a, b), (b, a)):
        hy, gm = hijri_year(h), re.fullmatch(r"(1[6-9]\d{2}|20\d{2})", g or "")
        if hy and gm:
            span = hijri_span(hy)
            return bool(span and int(gm.group(1)) in span)
    return False


# ---------------------------------------------------------------- author-date

def parse_ref(ref):
    raw, ref = ref, hijri_canon(ref)
    ym = re.search(r"\((" + YEAR + r")[^)]*\)", ref)
    if not ym:
        ym2 = re.search(r"[\s,،.](" + YEAR + r")[.,،]", ref)
        year = ym2.group(1) if ym2 else ""
        head = ref[:ym2.start()] if ym2 else ref
    else:
        year, head = ym.group(1), ref[:ym.start()]
    head = head.strip()
    first = re.split(r"[,،]", head, maxsplit=1)[0].strip(" .")
    if is_ar(head):
        n_auth = len(re.findall(r"[،,]\s*و(?!آخر)\S", head)) + 1
    else:
        initials = len(re.findall(r"[A-ZÀ-Ý][\w'’\-]+(?:\s+[a-z]+)*,\s+(?:[A-ZÀ-Ý]\.[\s\-]*)+", head))
        n_auth = max(initials, len(re.findall(r"&|\band\b", head)) + 1)
    if re.search(r"et al|وآخرون", head):
        n_auth = 3
    return {"key": norm(first), "author": first, "year": norm_year(year), "n_auth": n_auth, "raw": raw}


def is_ar(s):
    return bool(re.search(f"[{AR}]", s or ""))


TAIL = r"(?:\s+(?:et al\.?|واخرون|واخرين|وزملاوه|وزملاؤه|وزملائه|(?:and|&)\s+\S+(?:\s+\S+){0,2})|\s*و\s*\S+(?:\s+\S+)?)?"


def match_author(text, refs, mode):
    """mode 'start': text begins with the author; mode 'end': text ends with the author (+tail)."""
    t = norm(text)
    best = None
    for i, r in enumerate(refs):
        k = r["key"]
        if not k:
            continue
        if mode == "start":
            m = re.match(re.escape(k) + TAIL + r"\s*$", t)
        else:
            m = re.search(r"(?:^|\s|(?<=[وفبل]))" + re.escape(k) + TAIL + r"\s*$", t)
        if m and (best is None or len(k) > len(refs[best]["key"])):
            best = i
    if best is None:
        return None, False
    etal = bool(re.search(r"et al|واخر|وزمل", t[t.rfind(refs[best]["key"]):]))
    return best, etal


def looks_like_name(text):
    t = text.strip()
    if not t or re.search(r"[=<>%\d]", t) or len(t.split()) > 8:
        return False
    first = norm(t.split()[0]).strip(".")
    if is_ar(t):
        return first not in {norm(w) for w in AR_STOP}
    return t[0].isupper() and first not in EN_STOP


def extract_citations(body_text, refs):
    body_text = hijri_canon(body_text)
    found = []          # (ref_index or None, year, etal, raw, confidence)
    # 1) parenthetical: (Author, 2020; Other, 2019a, p. 4)
    for m in re.finditer(r"\(([^()]{2,400})\)", body_text):
        inner = m.group(1)
        if not re.search(YEAR, inner):
            continue
        if re.fullmatch(r"\s*(?:" + YEAR + r")(?:\s*[,،]\s*(?:" + YEAR + r"))*(?:\s*[,،]\s*(?:p|pp|ص)\.?\s*[\d–\-]+)?\s*", inner):
            continue  # year-only parentheses → narrative pass
        for part in re.split(r"[;؛]", inner):
            years = re.findall(YEAR, part)
            if not years:
                continue
            ytxt = part[:re.search(YEAR, part).start()]
            ytxt = re.sub(r"^\s*(e\.g\.,?|i\.e\.,?|see also|see|cf\.|انظر|ينظر|راجع|مثل|للمزيد)\s*[:：]?\s*", "", ytxt, flags=re.I)
            ytxt = ytxt.strip(" ,،")
            if not ytxt:
                continue
            idx, etal = match_author(ytxt, refs, "start")
            if idx is None and not looks_like_name(ytxt):
                continue
            for y in years:
                found.append((idx, norm(y), etal, part.strip(), "high", ytxt))
    # 2) narrative: Name (2020)
    text_ = body_text.replace("et al.", "et al")
    for m in re.finditer(r"\(\s*((?:" + YEAR + r")(?:\s*[,،]\s*(?:" + YEAR + r"))*)(?:\s*[,،]\s*(?:p|pp|ص)\.?\s*[\d–\-]+)?\s*\)", text_):
        before = text_[max(0, m.start() - 160):m.start()]
        before = re.split(r"[.!?؟\n:;؛()]\s", before)[-1]
        window = " ".join(before.split()[-10:])
        if not window:
            continue
        idx, etal = match_author(window, refs, "end")
        years = re.findall(YEAR, m.group(1))
        last = window.split()[-1] if window.split() else ""
        if idx is None:
            cand = " ".join(window.split()[-3:])
            if not looks_like_name(last) or (not is_ar(last) and not last[:1].isupper()):
                continue
            for y in years:
                found.append((None, norm(y), False, f"{cand} ({m.group(1)})", "low", cand))
        else:
            for y in years:
                found.append((idx, norm(y), etal, f"{refs[idx]['author']} ({m.group(1)})", "high", refs[idx]["author"]))
    return found


def audit_author_date(body_text, ref_lines):
    refs = [parse_ref(r) for r in ref_lines]
    unparsed = [r["raw"] for r in refs if not r["year"]]
    cites = [(i, y, e, original_form(raw, body_text), c, w) for i, y, e, raw, c, w in extract_citations(body_text, refs)]
    ct = body_text  # quoted as written, so the student can search for it (AH-03)
    ranges, prev = [], 0
    d4 = "[0-9١٢٣٤٥٦٧٨٩٠]{4}"
    for m in re.finditer(d4 + r"\s*(?:هـ*)?\s*[-–]\s*" + d4 + r"\s*هـ*(?![ء-يٱ-ۓ])", ct):
        if hijri_year(re.split(r"\s*[-–]\s*", hijri_canon(m.group(0)))[-1]) is None:
            continue
        ctx = ct[max(prev, m.start() - 30):m.end() + 1].split("\n")[-1].strip()
        prev = m.end() + 1
        if ctx not in ranges:
            ranges.append(ctx)
    unparsed = unparsed + ["(in the text) …" + x for x in ranges]  # Hijri ranges: not audited (AG-04)
    by_key = {}
    for i, r in enumerate(refs):
        by_key.setdefault(r["key"], []).append(i)
    cited, missing, possible, mismatch, etal_issue, seen, calendar = set(), [], [], [], [], set(), []
    for idx, y, etal, raw, conf, who in cites:
        sig = (idx if idx is not None else norm(who), y)
        if sig in seen:
            continue
        seen.add(sig)
        if idx is None:
            (missing if conf == "high" else possible).append((who, y, raw))
            continue
        y = norm_year(y)
        same = [i for i in by_key[refs[idx]["key"]] if refs[i]["year"] == y]
        if not same:
            same = [i for i in by_key[refs[idx]["key"]] if calendar_match(refs[i]["year"], y)]
            if same:
                calendar.append((refs[idx]["author"], y, [refs[i]["year"] for i in same]))
        if same:
            cited.update(same)
            if etal and refs[same[0]]["n_auth"] <= 2:
                etal_issue.append((raw, refs[same[0]]["raw"]))
        else:
            mismatch.append((refs[idx]["author"], y, [refs[i]["year"] for i in by_key[refs[idx]["key"]]]))
    uncited = [r["raw"] for i, r in enumerate(refs) if i not in cited and r["year"]]
    return {"n_cites": len(seen), "n_refs": len(refs), "missing": missing, "possible": possible,
            "mismatch": mismatch, "uncited": uncited, "etal": etal_issue, "unparsed": unparsed, "calendar": calendar}


# ---------------------------------------------------------------- numeric

def expand(s):
    out = []
    for part in re.split(r"[,،]", s):
        part = part.strip()
        m = re.fullmatch(r"(\d+)\s*[-–—]\s*(\d+)", part)
        if m:
            a, b = int(m.group(1)), int(m.group(2))
            if 0 < b - a < 200:
                out.extend(range(a, b + 1))
        elif part.isdigit():
            out.append(int(part))
    return out


NUM_INNER = r"\d{1,3}(?:\s*[-–—,،]\s*\d{1,3})*"


def numeric_citations(body):
    order, mixed = [], []
    body2 = re.sub(r"\[(\d{1,3})\]\s*[–—-]\s*\[(\d{1,3})\]", r"[\1-\2]", body)
    brackets = re.findall(r"\[(" + NUM_INNER + r")\]", body2)
    parens = re.findall(r"(?<![\w])\((" + NUM_INNER + r")\)", body2)
    use = brackets if brackets else parens
    if brackets and parens:
        mixed = parens
    for grp in use:
        for n in expand(grp):
            if n not in order:
                order.append(n)
    return order, mixed, len(brackets) + len(parens)


def audit_numeric(body, refs):
    order, mixed, _ = numeric_citations(body)
    ref_nums = {}
    for r in refs:
        m = re.match(r"^\s*[\[(]?(\d{1,3})[\].)]\s*", r)
        if m:
            ref_nums[int(m.group(1))] = r
    first_bad = next((n for i, n in enumerate(order) if n != i + 1), None)
    return {"n_cites": len(order), "n_refs": len(ref_nums), "n_lines": len(refs),
            "missing": [n for n in order if n not in ref_nums],
            "uncited": [ref_nums[n] for n in sorted(ref_nums) if n not in order],
            "first_out_of_order": first_bad, "mixed": mixed}


# ---------------------------------------------------------------- report

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("file")
    ap.add_argument("--refs", help="separate reference-list file")
    ap.add_argument("--style", choices=["author-date", "numeric", "auto"], default="auto")
    a = ap.parse_args()

    paras, notes = read_doc(a.file)
    if a.refs:
        body_p, ref_p = paras, read_doc(a.refs)[0]
    else:
        body_p, ref_p = split_body_refs(paras)
    refs = clean_refs(ref_p)
    if not refs:
        sys.exit("No reference list found. Add a 'References' / 'المراجع' heading or pass --refs.")
    body = "\n".join(t for t, _ in body_p) + "\n" + "\n".join(notes)

    style = a.style
    if style == "auto":
        order, _, hits = numeric_citations(body)
        numbered = sum(bool(re.match(r"^\s*[\[(]?\d{1,3}[\].)]", r)) for r in refs)
        style = "numeric" if hits >= 3 and numbered >= len(refs) / 2 else "author-date"
    print(f"File: {a.file} | style: {style} | reference entries: {len(refs)}"
          + (f" | footnotes/endnotes read: {len(notes)}" if notes else ""))

    if style == "numeric":
        r = audit_numeric(body, refs)
        if r["n_refs"] < r["n_lines"] / 2:
            sys.exit(f"Only {r['n_refs']} of {r['n_lines']} reference lines carry a number — cannot audit numerically. "
                     "Check the list format or use --style author-date.")
        print(f"Distinct citation numbers in text: {r['n_cites']} | numbered references: {r['n_refs']}\n")
        print(f"[1] Cited but not in list ({len(r['missing'])}): {r['missing'] or 'none'}")
        print(f"[2] In list but never cited ({len(r['uncited'])}):")
        for x in r["uncited"]:
            print(f"    - {x[:140]}")
        if r["first_out_of_order"]:
            print(f"[3] First appearance not sequential from [{r['first_out_of_order']}] "
                  "(IEEE/Vancouver number sources in order of first citation)")
        if r["mixed"]:
            print(f"[4] Mixed numeric forms: parenthesised numbers also found {r['mixed'][:5]} — check whether they are citations.")
        return

    r = audit_author_date(body, refs)
    if r["unparsed"]:
        print(f"NOTE: {len(r['unparsed'])} reference(s) or Hijri year range(s) without a single recognisable year — not audited:")
        for x in r["unparsed"][:5]:
            print(f"    - {x[:120]}")
    print(f"Distinct in-text citations: {r['n_cites']} | reference entries: {r['n_refs']}\n")
    print(f"[1] Cited in text but NOT in reference list ({len(r['missing'])}):")
    for who, y, raw in r["missing"]:
        print(f"    - {who}, {show_year(y)}   ← \"{raw[:80]}\"")
    print(f"\n[2] Year mismatch (author found, year differs) ({len(r['mismatch'])}):")
    for who, y, ys in r["mismatch"]:
        print(f"    - text: {who}, {show_year(y)} | list has: {', '.join(show_year(x) for x in ys)}" + hijri_note([y] + list(ys)))
    print(f"\n[3] In reference list but NEVER cited ({len(r['uncited'])}):")
    for x in r["uncited"]:
        print(f"    - {x[:140]}")
    if r["etal"]:
        print(f"\n[4] et al./وآخرون used for a reference with 1–2 authors (APA 7: name both authors) ({len(r['etal'])}):")
        for raw, ref in r["etal"]:
            print(f"    - {raw[:60]}  → {ref[:80]}")
    if r["possible"]:
        print(f"\n[5] Possible narrative citations not matched to any reference — check manually ({len(r['possible'])}):")
        for who, y, raw in r["possible"]:
            print(f"    - {raw[:80]}")
    if r.get("calendar"):
        print(f"\n[6] Matched across calendars (Hijri ↔ Gregorian, Umm al-Qura) — confirm it is the same edition "
              f"and use one calendar consistently ({len(r['calendar'])}):")
        for who, y, rys in r["calendar"]:
            notes = []
            for ry in rys:
                hy = hijri_year(ry) or hijri_year(y)
                span = sorted(hijri_span(hy) or [])
                notes.append(f"{hy} AH overlaps {span[0]}–{span[-1]}")
            amb = (" — AMBIGUOUS: the citation fits more than one entry; say which edition is meant"
                   if len(rys) > 1 else "")
            print(f"    - text: {who}, {show_year(y)} | list has: {' or '.join(show_year(x) for x in rys)} "
                  f"({'; '.join(notes)}){amb}")
    print("\nMatching is by first-author name + year against the reference list. Review flagged items manually.")


if __name__ == "__main__":
    main()
