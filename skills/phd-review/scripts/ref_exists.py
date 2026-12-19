#!/usr/bin/env python3
"""ref_exists.py — does every entry in a reference list exist? (Crossref, OpenAlex, Semantic Scholar)

Ideas adapted (no code copied) from RefChecker (MIT, Mark Russinovich) and the CheckIfExist
approach (MIT, Diletta Abbonato): see ATTRIBUTIONS.md.

Input : a reference list or a whole chapter as .docx / .txt / .md (the list after a «المراجع» /
        "References" heading, or the whole file if there is no heading), or a .bib / .ris library.
Lookup: the DOI first. Without a DOI (or when the DOI does not resolve), a title search in
        Crossref, then OpenAlex, then Semantic Scholar. A candidate matches when
          - normalised title similarity >= 0.90 (difflib ratio; the threshold is printed),
          - the first author's surname agrees,
          - the year agrees within ±1,
          - for references citing 3+ authors, at least 60% of them are among the found authors
            (RefChecker's author-overlap rule).
Verdicts (no score):
  VERIFIED           found, and the cited details agree (the source that matched is named)
  METADATA_MISMATCH  found, but some cited details differ: the fields are listed
                     (year, title, authors, venue, DOI) with what the index holds
  UNCONFIRMED        the DOI resolves, but its title and authors are in another script (an Arabic entry whose
                     record is in English, or the reverse), so nothing but the year can be compared: open the DOI
                     and confirm it is the work cited; nothing is suggested from that record
  NOT_FOUND          not found in any index that answered: the sources and exact queries are listed
  UNREACHABLE        a network failure prevented the check: this is never a verdict on the reference

Arabic references: the international indexes cover Arabic journals poorly. An Arabic entry that is
not found is reported as "not found in international indexes; check دار المنظومة / المنهل / معرفة /
the journal site", and is never called suspicious.

DOI link: separate from the verdict. A work can be listed by an index while the DOI printed for it was never
registered (the doi.org link gives 404). Each cited DOI, and each different DOI an index gives, is asked at
doi.org (handle API): "works" (registered; the landing page itself is not opened) · "does not resolve" ·
"cut off" (ends in - or /, as after a line wrap) · "not checked" (no usable answer). When only a shorter reading
of the written DOI is registered (/full, .pdf, ?download=), doi_read_as holds it and the screen says so.
The retracted column is yes · no · not checked (Semantic Scholar) · DOI's work retracted (a wrong DOI). Correction and concern notices are read from Crossref records only.

The script never edits the reference list (R1). Every suggested correction is labelled with the
index it came from, and must be checked against the source itself before it is used.

Network: api.crossref.org, api.openalex.org, api.semanticscholar.org, doi.org. Global options go BEFORE
the file name: --mailto (polite pool), --s2-key (or SEMANTIC_SCHOLAR_API_KEY), --fixtures DIR
(offline replay), --save-fixtures DIR (keep every response for audit).

  python3 ref_exists.py --mailto you@uni.edu chapter.docx --out ref_exists.csv
  python3 ref_exists.py --mailto you@uni.edu library.bib --out ref_exists.csv
"""
import argparse
import csv
import difflib
import html
import os
import platform
import re
import sys
for _stream in (sys.stdout, sys.stderr):  # UTF-8 output on Windows consoles and pipes (P-01)
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass
import unicodedata
import urllib.parse
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1] / "phd-literature" / "scripts"))
import reference_audit as ra  # noqa: E402  (reference-list parsing)
import lit_search as ls  # noqa: E402  (HTTP client, polite pool, fixtures, retraction rule)
import bib_tools as bt  # noqa: E402  (.bib/.ris parsing and normalisation)

VERSION = "1.12.0"
TITLE_MIN = 0.90          # title similarity needed to call a candidate the same work
TITLE_NEAR = 0.75         # a near title with agreeing author and year -> METADATA_MISMATCH (title)
AUTHOR_OVERLAP_MIN = 0.60  # RefChecker: < 60% of cited authors found = suspicious (3+ cited authors)
S2 = "https://api.semanticscholar.org/graph/v1"
HANDLES = "https://doi.org/api/handles"
NOTICE_RX = re.compile(r"correct|errat|corrigend|concern|addend|clarif", re.I)
S2_FIELDS = "title,year,authors,venue,externalIds"
CR_SELECT = "DOI,title,author,issued,published-print,published-online,container-title,type,updated-by,update-to"
OA_SELECT = "id,doi,display_name,publication_year,authorships,primary_location,is_retracted"
DOI_RX = re.compile(r"\b(10\.\d{4,9}/[^\s\"]+)", re.I)


def clean_doi(d):
    """Remove what is written around a DOI and is not part of it: LaTeX escapes, a Markdown link or bold, a
    database tag such as [doi], a «doi:» prefix (AL-05)."""
    d = re.sub(r"\{?\\([_%&#$])\}?", r"\1", (d or "").strip())
    d = re.sub(r"^doi\s*[: ]\s*(?=10\.)", "", d, flags=re.I)
    d = d.split("](")[0]
    if re.search(r"%[0-9a-fA-F]{2}", d):  # a link copied from a browser or printed by this script (AL-08)
        d = urllib.parse.unquote(d)
    d = re.sub(r"\s*\[doi\]$", "", d, flags=re.I)
    return re.sub(r"(?:\*+|__+|&gt;?|&lt;?|[。…])+$", "", d).rstrip(".,;:،؛")


def doi_variants(d):
    """Shorter readings tried only when doi.org does not know the DOI as written: URL tails and publisher suffixes."""
    out = []
    for rx in (r"[?&](?:download|utm_\w+|journalCode|cookieSet|role|src|via)=.*$", r"/(?:full|abstract|pdf|epdf|meta)/?$",
               r"\.pdf$", r"_+$"):
        v = re.sub(rx, "", d, flags=re.I)
        if v != d and v not in out:
            out.append(v)
    return out


def doi_url(d):
    return "https://doi.org/" + urllib.parse.quote(d, safe="/():;,@!$&'*+=-._~")


def find_doi(ref):
    """DOI in a free-text entry: %2F-encoded links decoded, trailing punctuation (incl. «،») and an unbalanced
    closing bracket removed; SICI DOIs with <...> kept (AA-04)."""
    text = urllib.parse.unquote(ref) if "%2f" in ref.lower() else ref
    m = DOI_RX.search(re.sub(r"</?(?:i|b|em|span)[^>]*>", "", text))
    if not m:
        return ""
    d = clean_doi(m.group(1))
    while True:
        d0 = d
        d = d.rstrip(".,;:،؛'’”»")
        if d.endswith(")") and d.count("(") < d.count(")"):
            d = d[:-1]
        if d.endswith("]") and d.count("[") < d.count("]"):
            d = d[:-1]
        if d.endswith(">") and d.count("<") < d.count(">"):
            d = d[:-1]
        if d == d0:
            return clean_doi(d)
ARABIC_HINT = "not found in international indexes; check دار المنظومة / المنهل / معرفة / the journal site"
OUT_COLS = ["ref_no", "entry", "verdict", "matched_source", "mismatched_fields", "details", "suggested_fix",
            "retracted", "sources_searched", "queries", "arabic", "cited_doi", "cited_title", "cited_first_author",
            "cited_year", "manual_check", "doi_link", "index_doi", "index_doi_link", "correction_notices", "doi_read_as"]


# ---------------------------------------------------------------- reading the reference list

def strip_number(ref):
    return re.sub(r"^\s*(\[\d+\]|\(\d+\)|\d+[.)])\s*", "", ref)


def year_of(s):
    m = re.search(r"(?<![\d.])(1[6-9]\d{2}|20\d{2})(?!\d)", s or "")  # 2011a counts as 2011 (AA-02)
    return m.group(1) if m else ""


def title_from_free(ref):
    """Title of a free-text reference: quoted title (IEEE/Vancouver/Chicago), or the sentence after
    the (year) in APA, or the second sentence for Vancouver-style 'Authors. Title. Journal'."""
    body = DOI_RX.sub("", strip_number(ref))
    q = re.search(r"[“\"«]([^”\"»]{12,})[”\"»]", body)
    if q:
        return q.group(1).strip(" ,.،")
    ym = re.search(r"\(\s*(?:" + ra.YEAR + r")[^)]*\)\s*[.,،]?\s*", body)
    if ym:
        rest = body[ym.end():]
        m = re.match(r"(.+?[^A-Z\s][.?!؟])(?=\s|$)", rest)
        t = m.group(1) if m else rest
        return t.strip(" .،,")
    parts = [p.strip() for p in re.split(r"(?<=[^A-Z\s])\.\s+", body) if p.strip()]
    return parts[1].strip(" .،,") if len(parts) > 1 else body.strip(" .،,")


def only_link(ref):
    """An entry that holds nothing but a DOI or a link: no year in parentheses and no word of two letters."""
    rest = DOI_RX.sub("", re.sub(r"(?:https?://\S+|(?:dx\.|www\.)?doi\.org/\S+)", "", strip_number(ref)))
    rest = re.sub(r"[\u064b-\u0652\u0640]", "", re.sub(r"(?i)\bdoi\b", "", rest))
    return not re.search(r"\(\s*(?:" + ra.YEAR + r")", rest) and not re.search(r"[^\W\d_]{2,}", rest)


def authors_from_free(ref):
    """Cited author surnames from the part before the year (APA 'Surname, I.' lists and
    Vancouver 'Surname IN' lists); Arabic 'اللقب، الاسم، واللقب، الاسم' pairs."""
    body = strip_number(ref)
    ym = re.search(r"\(\s*(?:" + ra.YEAR + r")", body)
    head = body[:ym.start()] if ym else re.split(r"\.\s", body, maxsplit=1)[0]
    if ra.is_ar(head):
        parts = [p.strip(" .") for p in re.split(r"[،,]", head) if p.strip(" .")]
        names = []
        for i, p in enumerate(parts):
            p = re.sub(r"^و(?=\S)", "", p) if i else p
            if i % 2 == 0 and not re.search(r"آخر", p):
                names.append(p)
        return names
    apa = re.findall(r"([A-ZÀ-Ý][\w'’\-]+(?:\s+[a-z]{1,4}\s+[A-ZÀ-Ý][\w'’\-]+)?),\s+(?:[A-ZÀ-Ý]\.[\s\-]*)+", head)
    if apa:
        return apa
    van = re.findall(r"([A-ZÀ-Ý][\w'’\-]+)\s+[A-Z]{1,3}(?=[,.]|$)", head)
    return van


LATEX_ACC = {'"': "\u0308", "'": "\u0301", "`": "\u0300", "^": "\u0302", "~": "\u0303", "=": "\u0304",
             ".": "\u0307", "c": "\u0327", "v": "\u030c", "u": "\u0306", "H": "\u030b", "r": "\u030a", "k": "\u0328"}
LATEX_SYM = {"ss": "ß", "o": "ø", "O": "Ø", "ae": "æ", "AE": "Æ", "l": "ł", "L": "Ł", "aa": "å", "AA": "Å", "i": "ı"}


def delatex(s):
    """M{\\"u}ller -> Müller, {\\'e} -> é, {\\ss} -> ß, \\& -> & (AA-06)."""
    s = s or ""
    s = re.sub(r"\\([\"'`^~=.])\s*\{?\s*\\?([A-Za-z])\}?", lambda m: m.group(2) + LATEX_ACC[m.group(1)], s)
    s = re.sub(r"\\([cvuHrk])(?:\s*\{\s*([A-Za-z])\s*\}|\s+([A-Za-z]))",
               lambda m: (m.group(2) or m.group(3)) + LATEX_ACC[m.group(1)], s)  # \v{r} and {\v r} (AB-05)
    s = re.sub(r"\\(ss|ae|AE|aa|AA|o|O|l|L|i)(?![A-Za-z])\s*", lambda m: LATEX_SYM[m.group(1)], s)
    s = re.sub(r"\\([&%$#_])", r"\1", s)
    s = re.sub(r"\\(?:textit|textbf|textsc|textrm|emph|mkbibemph|mbox)\s*", "", s)
    return unicodedata.normalize("NFC", s.replace("{", "").replace("}", ""))


def read_entries(path):
    p = Path(path)
    if not p.exists():
        ls.die(f"file not found: {path}")
    ext = p.suffix.lower()
    out = []
    if ext in (".bib", ".ris"):
        entries = bt.load(str(p))
        for n in bt.PARSE_NOTES:
            print("  Note: " + n)
        for i, e in enumerate(entries, 1):
            f = e["fields"]
            au = [delatex(bt.surname(x)) for x in bt.split_authors(f.get("author", "") or f.get("editor", ""))]
            title = delatex(f.get("title", "")).strip()
            out.append({"ref_no": str(i), "entry": f"@{e['type']}{{{e.get('key', '')}}} {title[:90]}",
                        "doi": bt.norm_doi(clean_doi(f.get("doi", ""))), "title": title, "authors": [a.strip("{} ") for a in au if a],
                        "year": year_of(f.get("year", "")), "venue": delatex(f.get("journal") or f.get("booktitle") or "")})
        return out
    if ext not in (".docx", ".txt", ".md"):
        ls.die("unsupported file type: use .docx, .txt, .md, .bib or .ris (convert PDFs to Word first).")
    try:
        paras, _ = ra.read_doc(str(p))
    except Exception as e:  # damaged .docx
        ls.die(f"{p.name} could not be read ({type(e).__name__}). Re-save it from Word, or save the list as .txt.")
    _, refs_part = ra.split_body_refs(paras)
    refs = ra.clean_refs(refs_part if refs_part else paras)
    for i, ref in enumerate(refs, 1):
        d = find_doi(ref)
        pr = ra.parse_ref(strip_number(ref))
        if only_link(ref):
            out.append({"ref_no": str(i), "entry": ref[:120], "doi": bt.norm_doi(d) if d else "", "title": "",
                        "authors": [], "year": "", "venue": ""})
            continue
        out.append({"ref_no": str(i), "entry": ref[:120], "doi": bt.norm_doi(d) if d else "",
                    "title": title_from_free(ref), "authors": authors_from_free(ref) or ([pr["author"]] if pr["author"] else []),
                    "year": (year_of(pr["year"]) or year_of(re.search(r"\(([^)]*)\)", ref).group(1) if re.search(r"\(([^)]*)\)", ref) else ""))
                    if not re.search("هـ", pr["year"] or "") else "", "venue": "",
                    # a publisher page address (not a doi.org link): its tail is not a mistake in the reference
                    "publisher_url": bool(d) and bool(re.search(
                        r"https?://(?!(?:dx\.|www\.)?doi\.org/)\S*" + re.escape(d), ref, re.I))})
    return out


# ---------------------------------------------------------------- index records -> one shape

def cr_year(m):
    return ls.crossref_year(m)


def clean(s):
    """Crossref titles may carry HTML entities and JATS/HTML tags (&amp;, <i>)."""
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", s or ""))).strip()


def from_crossref(m):
    retr, notice = ls.retraction_flags(m)
    notes = [f"{u.get('type')}: {u.get('DOI') or 'no DOI'}" for u in (m.get("updated-by") or [])
             if NOTICE_RX.search(u.get("type", ""))]
    return {"source": "Crossref", "notices": "; ".join(dict.fromkeys(notes)), "doi": bt.norm_doi(m.get("DOI", "")), "title": clean((m.get("title") or [""])[0]),
            "authors": [a.get("family") or a.get("name") or "" for a in (m.get("author") or [])],
            "year": cr_year(m), "venue": clean((m.get("container-title") or [""])[0]), "retracted": retr, "notice": notice}


def from_openalex(w):
    return {"source": "OpenAlex", "doi": bt.norm_doi(w.get("doi") or ""), "title": w.get("display_name") or "",
            "authors": [bt.surname(a.get("author", {}).get("display_name", "") or "") for a in (w.get("authorships") or [])],
            "year": str(w.get("publication_year") or ""),
            "venue": ((w.get("primary_location") or {}).get("source") or {}).get("display_name", "") or "",
            "retracted": bool(w.get("is_retracted")), "notice": False}


def from_s2(p):
    return {"source": "Semantic Scholar", "doi": bt.norm_doi((p.get("externalIds") or {}).get("DOI", "") or ""),
            "title": p.get("title") or "", "authors": [bt.surname(a.get("name") or "") for a in (p.get("authors") or [])],
            "year": str(p.get("year") or ""), "venue": p.get("venue") or "", "retracted": False, "notice": False}


# ---------------------------------------------------------------- comparing

def tsim(a, b):
    return difflib.SequenceMatcher(None, bt.norm_text(a), bt.norm_text(b)).ratio()


def squash(n):
    t = re.sub(r"[^\w]|_", "", n)
    t = re.sub(r"^(?:al|el|ال)(?=\w{3})", "", t)
    return t


def same_name(a, b):
    x, y = bt.norm_text(a), bt.norm_text(b)
    if not (x and y):
        return False
    if x == y:
        return True
    sx, sy = squash(x), squash(y)
    if sx and sx == sy:  # Al-Balushi = Albalushi, El-Sayed = Elsayed, O'Neil = ONeil (AC-02)
        return True
    # whole name parts only: Smith ≠ Goldsmith, Li ≠ Williams; "Abu Qusaidah" = "Qusaidah" (AA-05, AB-06)
    tx, ty = {squash(t) for t in re.findall(r"\w+", x)}, {squash(t) for t in re.findall(r"\w+", y)}
    small, big = (tx, ty) if len(tx) <= len(ty) else (ty, tx)
    small = {t for t in small if len(t) > 2 and t not in ("abu", "bin", "ibn", "van", "von", "der", "den", "del", "al")} or small
    return bool(small) and small <= big


def overlap(cited, found):
    if not cited:
        return None
    hit = sum(1 for c in cited if any(same_name(c, f) for f in found if f))
    return hit / len(cited)


def compare(ref, rec):
    """List of (field, detail) that differ; empty = agrees."""
    probs = []
    s = tsim(ref["title"], rec["title"])
    nc, nr = bt.norm_text(ref["title"]), bt.norm_text(rec["title"])
    if ref["title"] and s < TITLE_MIN and (
            other_script(ref["title"], rec["title"])  # Arabic title registered in English: not comparable (AB-01)
            or prefix_title(ref, rec)):  # title read up to "?" with author or year agreeing (AC-01)
        pass
    elif ref["title"] and s < TITLE_MIN:
        probs.append(("title", f"title similarity {s:.2f} < {TITLE_MIN:.2f}: index has «{rec['title'][:90]}»"))
    if ref["year"] and rec["year"] and abs(int(ref["year"]) - int(rec["year"])) > 1:
        probs.append(("year", f"cited {ref['year']}, index {rec['year']}"))
    cited = [a for a in ref["authors"] if a]
    found = [a for a in rec["authors"] if a]
    if cited and found:
        if ra.is_ar(cited[0]) != ra.is_ar(" ".join(found)):
            pass  # Arabic name vs transliteration: not comparable by spelling
        elif not same_name(cited[0], found[0]) and not (len(found) > 1 and same_name(cited[0], found[1])):
            probs.append(("authors", f"first author cited «{cited[0]}», index «{found[0]}»"))
        elif len(cited) >= 3:
            ov = overlap(cited, found)
            if ov is not None and ov < AUTHOR_OVERLAP_MIN:
                probs.append(("authors", f"only {ov:.0%} of the {len(cited)} cited authors are among the found authors "
                                         f"(< {AUTHOR_OVERLAP_MIN:.0%}): index lists {', '.join(found[:6])}"))
    if ref.get("venue") and rec.get("venue"):
        v = tsim(ref["venue"], rec["venue"])
        nv, nr = bt.norm_text(ref["venue"]), bt.norm_text(rec["venue"])
        if v < 0.5 and nv not in nr and nr not in nv:
            probs.append(("venue", f"cited «{ref['venue'][:60]}», index «{rec['venue'][:60]}»"))
    if ref["doi"] and rec["doi"] and bt.norm_doi(ref["doi"]) != rec["doi"]:
        probs.append(("DOI", f"cited {ref['doi']}, index {rec['doi']}"))
    if rec.get("notice"):
        probs.append(("DOI", "this DOI is a retraction/withdrawal NOTICE, not the study itself"))
    return probs


def suggestion(rec, fields):
    if not fields:
        return ""
    bits = []
    for f in sorted(set(fields)):
        if f == "year" and rec["year"]:
            bits.append(f"year {rec['year']}")
        elif f == "title":
            bits.append(f"title «{rec['title'][:100]}»")
        elif f == "authors" and rec["authors"]:
            bits.append("authors " + ", ".join(rec["authors"][:6]) + (" …" if len(rec["authors"]) > 6 else ""))
        elif f == "venue" and rec["venue"]:
            bits.append(f"venue «{rec['venue'][:60]}»")
        elif f == "DOI" and rec["doi"]:
            bits.append(f"DOI {rec['doi']}")
    return (f"from {rec['source']} (check against the source before changing anything): " + "; ".join(bits)) if bits else ""


# ---------------------------------------------------------------- lookups

class Checker:
    def __init__(self, fx, s2_key=None):
        self.fx, self.s2h = fx, ({"x-api-key": s2_key} if s2_key else None)

    def doi_link(self, doi):
        """Does https://doi.org/<doi> lead anywhere? Independent of whether any index lists the work (AL-01)."""
        url = f"{HANDLES}/{urllib.parse.quote(doi, safe='/')}"
        if self.fx.fixtures and url not in self.fx.index:
            return "not checked"  # a replay saved before the link check existed
        try:
            data = self.fx.get(url, anonymous=True)
        except ls.Unreachable:
            return "not checked"
        code = 100 if data is None else data.get("responseCode")  # HTTP 404: the handle does not exist
        return {1: "works", 100: "does not resolve", 200: "does not resolve"}.get(code, "not checked")

    def doi_lookup(self, doi, log):
        q = urllib.parse.quote(doi, safe="/")
        for name, call in (("Crossref", lambda: self.fx.get(f"{ls.CROSSREF}/works/{q}")),
                           ("OpenAlex", lambda: self.fx.get(f"{ls.OPENALEX}/works/doi:{q}", {"select": OA_SELECT})),
                           ("Semantic Scholar", lambda: self.fx.get(f"{S2}/paper/DOI:{q}", {"fields": S2_FIELDS}, self.s2h))):
            log.append((name, f"DOI {doi}"))
            try:
                data = call()
            except ls.Unreachable:
                log[-1] = (name, f"DOI {doi} — UNREACHABLE")
                continue
            if data:
                if name == "Crossref":
                    return from_crossref(data.get("message", data))
                return from_openalex(data) if name == "OpenAlex" else from_s2(data)
        return None

    def title_search(self, ref, log):
        """Best candidate per index, in order; returns (record, similarity) of the first close one."""
        title = ref["title"]
        clean = re.sub(r"[,:;|()\[\]!?\"“”«»]", " ", title)
        clean = re.sub(r"\s+", " ", clean).strip()
        best = (None, 0.0)
        for name in ("Crossref", "OpenAlex", "Semantic Scholar"):
            try:
                if name == "Crossref":
                    log.append((name, f"query.bibliographic={title}"))
                    data = self.fx.get(f"{ls.CROSSREF}/works", {"query.bibliographic": title, "rows": 5, "select": CR_SELECT})
                    cands = [from_crossref(m) for m in ((data or {}).get("message") or {}).get("items") or []]
                elif name == "OpenAlex":
                    log.append((name, f"filter=title.search:{clean}"))
                    data = self.fx.get(f"{ls.OPENALEX}/works", {"filter": f"title.search:{clean}", "per-page": 5, "select": OA_SELECT})
                    cands = [from_openalex(w) for w in (data or {}).get("results") or []]
                else:
                    log.append((name, f"paper/search/match?query={title}"))
                    data = self.fx.get(f"{S2}/paper/search/match", {"query": title, "fields": S2_FIELDS}, self.s2h)
                    cands = [from_s2(p) for p in (data or {}).get("data") or []]
            except ls.Unreachable:
                log[-1] = (log[-1][0], log[-1][1] + " — UNREACHABLE")
                continue
            for c in cands:
                s = tsim(title, c["title"])
                if s > best[1]:
                    best = (c, s)
            if best[1] >= TITLE_MIN:
                return best
        return best


def author_agrees(ref, rec):
    cited, found = [a for a in ref["authors"] if a], [a for a in rec["authors"] if a]
    return bool(cited and found) and any(same_name(cited[0], f) for f in found[:2])


def year_agrees(ref, rec):
    return bool(ref["year"] and rec["year"]) and abs(int(ref["year"]) - int(rec["year"])) <= 1


def prefix_title(ref, rec):
    """The cited title is the start of the indexed one (title read up to '?'), and the first author or the year
    agrees too; a shared opening phrase alone is not enough (AC-01)."""
    nc, nr = bt.norm_text(ref["title"]), bt.norm_text(rec["title"])
    return (min(len(nc), len(nr)) >= 15 and (nr.startswith(nc) or nc.startswith(nr))
            and (author_agrees(ref, rec) or year_agrees(ref, rec)))


def comparable(ref, rec):
    """False when neither the title nor the first author can be compared (different scripts or missing)."""
    title_ok = bool(ref["title"] and rec["title"]) and not other_script(ref["title"], rec["title"])
    cited, found = [a for a in ref["authors"] if a], [a for a in rec["authors"] if a]
    author_ok = bool(cited and found) and ra.is_ar(cited[0]) == ra.is_ar(" ".join(found))
    return title_ok or author_ok


def other_script(a, b):
    return bool(a and b) and ra.is_ar(a) != ra.is_ar(b)


def other_work(ref, rec):
    """The DOI's record is a different work only when the title is far off (same script) AND the first author or
    the year disagrees too: a truncated title or an Arabic title registered in English is not enough (AB-01)."""
    if not (ref["title"] and rec["title"]) or len(bt.norm_text(ref["title"])) < 8:
        return False
    if other_script(ref["title"], rec["title"]) or prefix_title(ref, rec):
        return False
    if tsim(ref["title"], rec["title"]) >= TITLE_NEAR:
        return False
    cited, found = [a for a in ref["authors"] if a], [a for a in rec["authors"] if a]
    author_off = bool(cited and found) and ra.is_ar(cited[0]) == ra.is_ar(" ".join(found)) and \
        not any(same_name(cited[0], f) for f in found[:2])
    year_off = bool(ref["year"] and rec["year"]) and abs(int(ref["year"]) - int(rec["year"])) > 1
    return author_off or year_off


def retracted_of(rec):
    """Semantic Scholar holds no retraction data, so its silence is not a «no» (AL-06)."""
    if rec.get("retracted"):
        return "yes"
    return "not checked" if rec["source"] == "Semantic Scholar" else "no"


def check(ref, ck):
    log, row = [], {c: "" for c in OUT_COLS}
    arabic = bt.is_arabic(ref["title"]) or bt.is_arabic(" ".join(ref["authors"]))
    row.update(ref_no=ref["ref_no"], entry=ref["entry"], arabic="yes" if arabic else "no", cited_doi=ref["doi"],
               cited_title=ref["title"][:150], cited_first_author=(ref["authors"] or [""])[0], cited_year=ref["year"])
    rec, via, wrong, read_as = None, "", None, ""
    cited_link = ck.doi_link(ref["doi"]) if ref["doi"] else ""
    if cited_link == "does not resolve":
        for v in doi_variants(ref["doi"]):
            if ck.doi_link(v) == "works":
                if ref.get("publisher_url"):
                    row["cited_doi"] = v
                else:
                    read_as = row["doi_read_as"] = v
                ref, cited_link = dict(ref, doi=v), "works"
                break
        else:
            if ref["doi"].endswith(("-", "/")):  # split by a line wrap in a PDF: not evidence of a broken link
                cited_link = "cut off"
    row["doi_link"] = cited_link
    if ref["doi"]:
        rec = ck.doi_lookup(ref["doi"], log)
        via = "DOI"
        if rec and other_work(ref, rec):
            # the DOI resolves to ANOTHER work: never suggest citing that work; look for the cited one (AA-01)
            wrong, rec = rec, None
    near = None
    if rec is None and ref["title"] and len(bt.norm_text(ref["title"])) >= 8:
        cand, sim = ck.title_search(ref, log)
        if cand and sim >= TITLE_MIN:
            rec, via = cand, "title"
        elif cand and sim >= TITLE_NEAR:
            near = (cand, sim)
    # which index answered is judged per query kind: the title search decides NOT_FOUND when it ran (AB-02)
    order = ["Crossref", "OpenAlex", "Semantic Scholar"]
    title_q = [(n, q) for n, q in log if not q.startswith("DOI")]
    basis = title_q or log
    unreachable = sorted({n for n, q in basis if q.endswith("UNREACHABLE")}, key=order.index)
    answered = sorted({n for n, q in basis if not q.endswith("UNREACHABLE")} - set(unreachable), key=order.index)

    def status(n):
        qs = [q for m, q in log if m == n]
        down = sum(q.endswith("UNREACHABLE") for q in qs)
        return "answered" if not down else ("UNREACHABLE" if down == len(qs) else f"UNREACHABLE for {down} of {len(qs)} queries")
    row["sources_searched"] = "; ".join(f"{n}: {status(n)}" for n in dict.fromkeys(n for n, _ in log))
    row["queries"] = " | ".join(f"{n}: {q}" for n, q in log)

    if rec is None and near:
        cand, sim = near
        probs = compare(ref, cand)
        if not any(f in ("year", "authors") for f, _ in probs):  # same author and year, near title
            rec, via = cand, "near title"
    doi_answered = [n for n, q in log if q.startswith("DOI") and not q.endswith("UNREACHABLE")]
    doi_down = [n for n, q in log if q.startswith("DOI") and q.endswith("UNREACHABLE")]
    wrong_txt = ""
    if wrong:
        wrong_txt = (f"the cited DOI {ref['doi']} belongs to a different work: «{wrong['title'][:90]}» "
                     f"({(wrong['authors'] or ['?'])[0]}, {wrong['year'] or 'n.d.'}) in {wrong['source']}")
        if wrong.get("retracted"):
            wrong_txt += "; that work is RETRACTED or withdrawn"
    if rec is None and wrong:
        det = wrong_txt + "; the cited title was not found in " + ", ".join(answered or ["any index"])
        if unreachable:
            det += f" ({', '.join(unreachable)}: UNREACHABLE, so this search is incomplete)"
        row.update(verdict="METADATA_MISMATCH", mismatched_fields="DOI", details=det,
                   matched_source=f"{wrong['source']} (DOI)", retracted="DOI's work retracted" if wrong.get("retracted") else "not checked",
                   suggested_fix="find the correct DOI from the work you actually read (journal site, the PDF); "
                                 "do not change the rest of the reference to match the DOI's work")
        return row
    if rec is None:
        missing_main = [n for n in ("Crossref", "OpenAlex") if n in unreachable]
        if unreachable and len(set(unreachable) - set(answered)) and not answered:
            row.update(verdict="UNREACHABLE", details="no index could be reached (" + ", ".join(sorted(set(unreachable)))
                       + "): this says nothing about the reference; run again later or from another network")
        elif not ref["doi"] and not ref["title"]:
            row.update(verdict="NOT_FOUND", details="no DOI and no title could be read from this entry: check its format")
        elif missing_main:
            # an index that would normally hold it could not be asked: the check is incomplete, not negative (AA-03)
            row.update(verdict="UNREACHABLE", details="incomplete check: " + ", ".join(missing_main)
                       + " could not be reached; not found in " + (", ".join(answered) or "the others")
                       + ". Run again later before drawing any conclusion")
        else:
            det = ARABIC_HINT if arabic else "not found in " + ", ".join(answered or ["any index"])
            if unreachable and set(unreachable) - set(answered):
                det += f" (not checked in {', '.join(sorted(set(unreachable) - set(answered)))}: UNREACHABLE)"
            if ref["doi"]:
                head = {"does not resolve": "DOI does not resolve at doi.org and has no record in ",
                        "cut off": "the DOI looks cut off in the entry (copy it again); no record of what was read in ",
                        "works": "the DOI link works at doi.org (open it) but there is no record of it in ",
                        "not checked": "no record of the DOI (link not checked at doi.org) in "}[cited_link]
                det = (head + (", ".join(doi_answered) or "any index reached")
                       + (f" ({', '.join(doi_down)}: UNREACHABLE)" if doi_down else "") + "; " + det)
            row.update(verdict="NOT_FOUND", details=det)
        return row

    index_link = ""
    if rec["doi"] and rec["doi"] != bt.norm_doi(ref["doi"]):
        index_link = ck.doi_link(rec["doi"])
        row.update(index_doi=rec["doi"], index_doi_link=index_link)
    row["correction_notices"] = (rec.get("notices") or "none recorded in Crossref") if rec["source"] == "Crossref" \
        else f"not checked (the record is from {rec['source']})"
    if via == "DOI" and not (ref["title"] or ref["authors"] or ref["year"]):
        row.update(verdict="UNCONFIRMED", matched_source=f"{rec['source']} (DOI)", retracted=retracted_of(rec),
                   details=(f"the entry holds only a DOI; it belongs to «{rec['title'][:90]}» ({(rec['authors'] or ['?'])[0]}, "
                            f"{rec['year'] or 'n.d.'}). Give the full reference (authors, year, title) to have it compared"
                            + ("; RETRACTED or withdrawn" if rec.get("retracted") else "")))
        return row
    if via == "DOI" and not comparable(ref, rec):
        # an Arabic entry whose DOI record is in English (or the reverse): only the year could be compared, which
        # proves nothing. Never VERIFIED, and never a suggestion taken from that record (AC-01)
        yr = "" if not (ref["year"] and rec["year"]) else (
            "; the years agree" if year_agrees(ref, rec) else f"; the years differ (cited {ref['year']}, record {rec['year']})")
        row.update(verdict="UNCONFIRMED", matched_source=f"{rec['source']} (DOI)", retracted=retracted_of(rec),
                   details=(f"the DOI resolves to «{rec['title'][:90]}» ({(rec['authors'] or ['?'])[0]}, {rec['year'] or 'n.d.'}); "
                            "its title and authors are in another script, so they cannot be compared automatically" + yr
                            + ". Open the DOI and confirm it is the work you cited"),
                   suggested_fix="none: do not copy anything from this record until you have confirmed it is your source")
        if rec.get("retracted"):
            row["details"] += "; RETRACTED or withdrawn"
        return row
    probs = compare(ref, rec)
    if via != "DOI" and ref["doi"]:
        probs = [x for x in probs if x[0] != "DOI"]
        same = rec["doi"] == bt.norm_doi(ref["doi"])
        if wrong:
            said = wrong_txt
        elif cited_link == "does not resolve":
            said = f"cited DOI {ref['doi']} does not resolve"
        elif cited_link == "cut off":
            said = f"cited DOI {ref['doi']} looks cut off (copy it again)"
        elif same:
            said = ""  # the indexed DOI is the cited one and nothing shows it is broken
        elif cited_link == "works":
            said = f"cited DOI {ref['doi']} resolves at doi.org but the indexes asked hold no record of it"
        else:
            said = f"no record of the cited DOI {ref['doi']} in the indexes asked (link not checked at doi.org)"
        if said:
            probs.append(("DOI", said + (f"; index DOI of the cited work {rec['doi']}" if rec["doi"] else "")))
    fields = list(dict.fromkeys(f for f, _ in probs))
    row["matched_source"] = f"{rec['source']} ({'DOI' if via == 'DOI' else via + ' search'})"
    row["retracted"] = retracted_of(rec)
    if probs:
        row.update(verdict="METADATA_MISMATCH", mismatched_fields=", ".join(fields),
                   details="; ".join(d for _, d in probs),
                   suggested_fix=suggestion(dict(rec, doi="") if index_link == "does not resolve" else rec, fields))
    else:
        row.update(verdict="VERIFIED", details=f"matched in {rec['source']}" + (f" (DOI {rec['doi']})" if rec["doi"] else ""))
        if other_script(ref["title"], rec["title"]):
            row["details"] += (f"; the index gives the title in another language («{rec['title'][:80]}»): matched by DOI, "
                               "first author and year — confirm the title on the journal site")
    if rec.get("retracted"):
        row["details"] += "; RETRACTED or withdrawn: exclude, or cite only as retracted with the notice"
    return row


def link_lines(r):
    """What the student must know about the link and notices, whatever the verdict (AL-01, AL-02)."""
    out = []
    read = r["doi_read_as"]
    for doi, state, label in ((read or r["cited_doi"], r["doi_link"], "cited DOI"), (r["index_doi"], r["index_doi_link"], "index DOI")):
        if state == "works":
            out.append(f"DOI link ({label}): works — {doi_url(doi)}")
        elif state == "does not resolve":
            out.append(f"DOI link ({label}): DOES NOT WORK — {doi_url(doi)} is not registered at doi.org, even if "
                       "it is printed in the PDF or listed by an index (check that this is the whole DOI). "
                       "Say so with the reference; do not give it as a link")
        elif state == "cut off":
            out.append(f"DOI link ({label}): could not read the DOI — «{doi}» looks cut off; copy it again")
        elif state:
            out.append(f"DOI link ({label}): not checked (no usable answer from doi.org in this run) — open {doi_url(doi)} yourself")
    if read:
        out.append(f"DOI AS WRITTEN DOES NOT WORK: the entry reads «{r['cited_doi']}», which is not registered at doi.org. "
                   f"The registered DOI is {read}: if the entry gives a https://doi.org/ link, replace it with {doi_url(read)}")
    notes = r["correction_notices"]
    if notes.startswith(("none", "not checked")):
        out.append(f"Corrections: {notes}")
    elif notes:
        out.append(f"CORRECTION / NOTICE in Crossref: {notes} — read it before citing")
    if r["retracted"] == "not checked" and r["correction_notices"]:
        out.append("Retraction: not checked (Semantic Scholar holds no retraction data)")
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--mailto", help="your e-mail (Crossref and OpenAlex polite pool)")
    ap.add_argument("--s2-key", help="Semantic Scholar API key (or set SEMANTIC_SCHOLAR_API_KEY); optional")
    ap.add_argument("--fixtures", help="answer every request from DIR/index.json (offline replay)")
    ap.add_argument("--save-fixtures", help="save every live response to DIR")
    ap.add_argument("file", help="reference list or chapter (.docx/.txt/.md) or library (.bib/.ris)")
    ap.add_argument("--out", default="ref_exists.csv")
    a = ap.parse_args()
    print(f"Environment: ref_exists {VERSION}, Python {platform.python_version()}"
          + (", offline replay" if a.fixtures else ""))
    src = Path(a.file).resolve()
    if Path(a.out).resolve() == src:
        ls.die("--out would overwrite the reference list. This script never edits it: choose another file name.")
    refs = read_entries(a.file)
    if not refs:
        ls.die("no references found. Put the list under a «المراجع» / 'References' heading, or give a file with one reference per line.")
    if not a.fixtures and not a.mailto:
        print("Note: add --mailto you@university.edu (Crossref and OpenAlex ask for it; requests are faster).")
    fx = ls.Fetcher(a.mailto, None, a.fixtures, a.save_fixtures, soft=True)
    ck = Checker(fx, a.s2_key or os.environ.get("SEMANTIC_SCHOLAR_API_KEY"))
    print(f"Checking {len(refs)} reference(s). Match rule: title similarity ≥ {TITLE_MIN:.2f}, first author, "
          f"year ±1, and ≥ {AUTHOR_OVERLAP_MIN:.0%} author overlap when 3+ authors are cited.\n")
    rows, tally = [], {}
    for ref in refs:
        r = check(ref, ck)
        rows.append(r)
        tally[r["verdict"]] = tally.get(r["verdict"], 0) + 1
        line = f"[{r['ref_no']}] {r['verdict']}"
        if r["matched_source"]:
            line += f" — {r['matched_source']}"
        print(line + f"  {r['entry'][:70]}")
        if r["verdict"] != "VERIFIED":
            print(f"      {r['details']}")
            if r["suggested_fix"]:
                print(f"      Suggested: {r['suggested_fix']}")
            if r["verdict"] == "NOT_FOUND":
                print(f"      Searched: {r['queries'][:300]}")
        elif r["retracted"] == "yes":
            print(f"      {r['details']}")
        for line in link_lines(r):
            print("      " + line)
    with open(a.out, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=OUT_COLS)
        w.writeheader()
        w.writerows(rows)
    print("\nSummary: " + ", ".join(f"{k} {n}" for k, n in sorted(tally.items())) + f"  (requests made: {fx.calls})")
    retr = [r["ref_no"] for r in rows if r["retracted"] == "yes"]
    if retr:
        print(f"RETRACTED: reference(s) {', '.join(retr)}")
    fix = [r["ref_no"] for r in rows if r["doi_read_as"]]
    if fix:
        print(f"DOI TO CORRECT: reference(s) {', '.join(fix)}")
    other = [r["ref_no"] for r in rows if r["retracted"] == "DOI's work retracted"]
    if other:
        print(f"WRONG DOI POINTS TO A RETRACTED WORK: reference(s) {', '.join(other)}")
    for state, label in (("cut off", "DOI CUT OFF"), ("does not resolve", "BROKEN DOI LINK"), ("not checked", "DOI LINK NOT CHECKED")):
        nums = [r["ref_no"] for r in rows if state in (r["doi_link"], r["index_doi_link"])]
        if nums:
            print(f"{label}: reference(s) {', '.join(nums)}")
    print(f"Written: {a.out}  (the reference list itself was not changed)")
    print("A NOT_FOUND entry is 'not found', never 'fabricated': confirm it from the source (library record, "
          "journal site, the PDF) and write where in manual_check.")


if __name__ == "__main__":
    main()
