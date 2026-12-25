#!/usr/bin/env python3
"""thesis_format.py — read-only check of a thesis .docx against a university profile.

It reads the Word file and the rules in shared/university-profiles/<id>.json and reports, per rule,
PASS / FAIL / REVIEW (needs your eyes) / NOT CHECKED. It never edits the file, never fills a page, and never
writes a declaration, signature or authorisation for the student (R11). The similarity percentage is only
recorded from the number you give it (--similarity, copied from your official report); it is never computed and
nothing is tested against any detector (R10).

What it checks (each only when the profile defines the rule; a rule the profile leaves empty is NOT CHECKED):
  front matter present, in the profile's order · chapters present, in order · body word count against the degree
  minimum and ceiling (max_words) · each chapter on a new page (chapter_new_page) · abstract length limits ·
  page size (A4, A5, B5 = ISO 176×250 mm, Letter, or custom cm) and margins (including the binding side) · body font and size · line spacing · text colour ·
  page-number formats and a PAGE field · abstracts: no citations or table/figure references, numbers agree
  between the Arabic and English abstracts · the similarity ceiling.
Not checked (say so to the student): cover and spine, title-page sizes, accuracy of the lists of tables and
figures, table and figure formatting, the citation style, signatures, anything inside images or text boxes.

Known limits: a table of contents typed by hand with no dot leaders, no tab and no page number cannot be told
from real headings (build it with Word's References → Table of Contents); a heading the profile's patterns do not
know is reported as missing, so check the wording of the profile against your own chapter titles.

Usage:
  python3 thesis_format.py thesis.docx --profile squ --degree phd --lang ar [--similarity 14.5] [--skip-chapters]
  python3 thesis_format.py --list-profiles
Standard library only. Exit 0 when a report was produced, 2 for unusable input.
"""
import argparse
import json
import math
import re
import sys
import zipfile
import xml.etree.ElementTree as ET
from collections import Counter
from functools import lru_cache
from pathlib import Path

for _stream in (sys.stdout, sys.stderr):  # UTF-8 output on Windows consoles and pipes
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass

VERSION = "1.14.0"
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
PROFILES = Path(__file__).resolve().parents[3] / "shared" / "university-profiles"
TWIPS_CM = 566.929
HIDDEN = dict.fromkeys(map(ord, "‎‏‪‫‬‭‮\u200b\u200c\u200d\ufeff\u061c\u2066\u2067\u2068\u2069"), None)
DIAC = re.compile("[\u064b-\u065f\u0670\u0640]")
DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹٫", "01234567890123456789.")
ORDINAL = (r"(?:ال(?:اول|ثاني|ثالث|رابع|خامس|سادس|سابع|ثامن|تاسع|عاشر|(?:حادي|ثاني|ثالث|رابع|خامس|سادس|سابع|ثامن|تاسع) عشر)|"
           r"\(?\d+\)?|[ivxl]+|one|two|three|four|"
           r"five|six|seven|eight|nine|ten|first|second|third|fourth|fifth|sixth|seventh|eighth|ninth|tenth)")
CHAPTER_RX = re.compile(rf"^(?:الفصل|chapter)\s*[:\-]?\s*{ORDINAL}(?![\w])")
SENTENCE_AFTER = re.compile(rf"^(?:الفصل|chapter)\s*[:\-]?\s*{ORDINAL}\s+(?:من|في|على|كان|هو|هي|ان|حيث|الذي|التي|of|in|was|is|the|and)\b")
TOC_STYLE = re.compile(r"(?i)^toc ?\d")
TOC_TAB = re.compile(r"\t\s*(?:\d+|[ivxlc]+|[أ-ي])\s*$", re.I)
TOC_LEADER = re.compile(r"(?:\.{3,}|…|·{3,}|_{3,}|(?:\. ){3,})\s*(?:\d{1,4}|[ivxlc]{1,6}|[أ-ي])\s*$", re.I)
CAPTION_TABLE = re.compile(r"^(?:ال)?جدول\s*(?:رقم)?\s*\(?\d|^table\s*\(?\d")
CAPTION_FIGURE = re.compile(r"^(?:ال)?شكل\s*(?:رقم)?\s*\(?\d|^figure\s*\(?\d|^fig\.\s*\d")


class ProfileError(ValueError):
    pass


def norm(s):
    """Normalise text for matching: no diacritics or tatweel, ا for أإآٱ, ي for ى, ه for ة, Western digits, lower case."""
    s = DIAC.sub("", s.translate(HIDDEN)).translate(DIGITS)
    s = re.sub("[أإآٱ]", "ا", s).replace("ى", "ي").replace("ة", "ه")
    return re.sub(r"[\s\u00a0]+", " ", s).strip().lower()


@lru_cache(maxsize=None)
def rx(pattern):
    """Profile patterns are written already normalised (see _template.json); they are used as given, case-insensitive."""
    return re.compile(pattern, re.I)


class Result:
    def __init__(self):
        self.rows = []

    def add(self, status, key, msg):
        self.rows.append((status, key, msg))


# ---------------------------------------------------------------- reading the .docx


def _read(zf, name):
    try:
        return ET.fromstring(zf.read(name))
    except (KeyError, ET.ParseError):
        return None


def _val(el, tag, attr="val"):
    if el is None:
        return None
    c = el.find(W + tag)
    return None if c is None else c.get(W + attr)


def twips(v):
    """Word measure → twips. Accepts 1417, 2.5cm, 25mm, 1in, 72pt; a negative value (Word's 'exact') is read by size."""
    if v is None:
        return 0
    m = re.fullmatch(r"\s*(-?\d+(?:\.\d+)?)\s*(mm|cm|in|pt|pc|pi)?\s*", str(v))
    if not m:
        return 0
    n, unit = abs(float(m.group(1))), m.group(2)
    return n * {None: 1, "cm": TWIPS_CM, "mm": TWIPS_CM / 10, "in": 1440, "pt": 20, "pc": 240, "pi": 240}[unit]


class Doc:
    def __init__(self, path):
        with zipfile.ZipFile(path) as zf:
            self.body = _read(zf, "word/document.xml")
            self.styles = _read(zf, "word/styles.xml")
            self.settings = _read(zf, "word/settings.xml")
            self.footers = [e for e in (_read(zf, n) for n in zf.namelist() if re.match(r"word/(footer|header)\d*\.xml$", n))
                            if e is not None]
        if self.body is None:
            raise ValueError("word/document.xml is missing or unreadable")
        self.root = self.body.find(W + "body")
        if self.root is None:
            raise ValueError("no w:body in word/document.xml (Strict Open XML? in Word use Save As → Word Document (*.docx))")
        self.style_by_id, self.default_p, self.default_c = {}, None, None
        self.defaults_rpr = self.defaults_ppr = None
        if self.styles is not None:
            dd = self.styles.find(W + "docDefaults")
            if dd is not None:
                self.defaults_rpr = dd.find(f"{W}rPrDefault/{W}rPr")
                self.defaults_ppr = dd.find(f"{W}pPrDefault/{W}pPr")
            for st in self.styles.findall(W + "style"):
                sid = st.get(W + "styleId")
                self.style_by_id[sid] = st
                if st.get(W + "default") in ("1", "true", "on"):
                    if st.get(W + "type") == "paragraph" and self.default_p is None:
                        self.default_p = sid
                    if st.get(W + "type") == "character" and self.default_c is None:
                        self.default_c = sid
        self.paras = []
        self._fld_depth, self._toc_depth = 0, None
        self._walk(self.root, False)
        self.sections = []
        self._sections()
        self.mirror = self.settings is not None and self.settings.find(W + "mirrorMargins") is not None
        self.gutter_top = self.settings is not None and self.settings.find(W + "gutterAtTop") is not None
        self.has_tables = any(p["caption"] == "table" for p in self.paras)
        self.has_figures = any(p["caption"] == "figure" for p in self.paras)
        self.raw_tables = self.root.find(f".//{W}tbl") is not None
        self.raw_figures = self.root.find(f".//{W}drawing") is not None or self.root.find(f".//{W}pict") is not None

    def _walk(self, el, in_table):
        for ch in el:
            if ch.tag == W + "p":
                self.paras.append(self._para(ch, in_table))
            elif ch.tag == W + "tbl":
                self._walk(ch, True)
            elif ch.tag in (W + "sdt", W + "sdtContent", W + "tr", W + "tc", W + "customXml", W + "ins"):
                self._walk(ch, in_table or ch.tag == W + "tc")

    def _style_chain(self, sid):
        out, seen = [], set()
        while sid and sid not in seen and sid in self.style_by_id:
            seen.add(sid)
            st = self.style_by_id[sid]
            out.append(st)
            sid = _val(st, "basedOn")
        return out

    @staticmethod
    def _runs(el):
        """Runs that hold live text: not inside deleted or moved-away tracked changes, and not descending into runs
        (a text box lives inside a run, so its text is never read as body text)."""
        for ch in el:
            if ch.tag in (W + "del", W + "moveFrom"):
                continue
            if ch.tag == W + "r":
                yield ch
            else:
                yield from Doc._runs(ch)

    def _track_fields(self, p):
        """True when the paragraph lies inside (or starts) a TOC field: begin … instrText 'TOC …' … end."""
        inside = False
        for e in p.iter():
            if e.tag == W + "fldChar":
                t = e.get(W + "fldCharType")
                if t == "begin":
                    self._fld_depth += 1
                elif t == "end":
                    self._fld_depth -= 1
                    if self._toc_depth is not None and self._fld_depth < self._toc_depth:
                        self._toc_depth = None
            elif e.tag == W + "t" and self._toc_depth is not None and (e.text or "").strip():
                inside = True  # text written while the contents field is open
            elif e.tag == W + "instrText" and self._toc_depth is None and (e.text or "").strip().upper().startswith("TOC"):
                self._toc_depth = self._fld_depth
                inside = True
            elif e.tag == W + "fldSimple" and (e.get(W + "instr") or "").strip().upper().startswith("TOC"):
                inside = True
        return inside

    def _para(self, p, in_table):
        ppr = p.find(W + "pPr")
        sid = _val(ppr, "pStyle") or self.default_p
        chain = self._style_chain(sid)
        sname = (_val(chain[0], "name") or "") if chain else ""
        runs, text, tabbed = [], "", ""
        for r in self._runs(p):
            t = "".join((x.text or "") if x.tag == W + "t" else " " for x in r
                        if x.tag in (W + "t", W + "tab", W + "br", W + "cr")).translate(HIDDEN)
            tabbed += "".join(("\t" if x.tag == W + "tab" else (x.text or "")) for x in r if x.tag in (W + "t", W + "tab")).translate(HIDDEN)
            if t:
                text += t
                runs.append((t, self._rpr(r, chain)))
        level = self._level(ppr, chain, sname, sid)
        in_field = self._track_fields(p)
        if in_field and level is not None and not (TOC_STYLE.match(sid or "") or TOC_STYLE.match(sname)):
            in_field, self._toc_depth = False, None  # a real heading inside a field: the field was never closed
        anchor = any((h.get(W + "anchor") or "").startswith("_Toc") for h in p.iter(W + "hyperlink"))
        n = norm(text)
        toc = bool(TOC_STYLE.match(sid or "")) or bool(TOC_STYLE.match(sname)) or in_field or anchor \
            or bool(TOC_TAB.search(tabbed)) or bool(TOC_LEADER.search(text)) \
            or any(i.text and re.match(r"\s*PAGEREF", i.text) for i in p.iter(W + "instrText"))
        pbb = False
        for x in [ppr] + [st.find(W + "pPr") for st in chain]:  # the first layer that defines it wins (direct beats style)
            e = x.find(W + "pageBreakBefore") if x is not None else None
            if e is not None:
                pbb = e.get(W + "val") not in ("0", "false", "off")
                break
        lead = trail = False  # a live page break before any text / after all the text (deleted runs are skipped)
        seen_text = False
        for r in self._runs(p):
            for x in r:
                if x.tag == W + "br" and x.get(W + "type") == "page":
                    lead = lead or not seen_text
                    trail = True
                elif x.tag == W + "t" and (x.text or "").strip():
                    seen_text, trail = True, False
        pagebr = lead or trail
        caption = "table" if CAPTION_TABLE.match(n) else "figure" if CAPTION_FIGURE.match(n) else None
        return {"text": text, "n": n, "in_table": in_table, "toc": toc, "level": level, "heading": level is not None,
                "pbb": pbb, "pagebr": pagebr, "br_lead": lead, "br_trail": trail, "runs": runs, "spacing": self._spacing(ppr, chain), "sect": ppr.find(W + "sectPr") if ppr is not None else None,
                "caption": None if toc else caption}

    @staticmethod
    def _level(ppr, chain, sname, sid):
        m = re.match(r"(?i)(?:heading|عنوان)\s*(\d)", sname) or re.match(r"(?i)heading(\d)", sid or "")
        if m:
            return int(m.group(1))
        for x in [ppr] + [s.find(W + "pPr") for s in chain]:
            v = _val(x, "outlineLvl")
            if v is not None and v.isdigit() and int(v) < 9:
                return int(v) + 1
        return None

    def _rpr(self, r, pchain):
        """Effective font, size and colour of a run: run → character style → paragraph style (the default one when
        none is named) → document defaults. In each layer a theme font beats an explicit one, as in Word."""
        rp = r.find(W + "rPr")
        rstyle = _val(rp, "rStyle") or self.default_c
        layers = [rp] + [s.find(W + "rPr") for s in self._style_chain(rstyle)] + [s.find(W + "rPr") for s in pchain] + [self.defaults_rpr]
        layers = [x for x in layers if x is not None]

        def font(plain, theme):
            for x in layers:
                c = x.find(W + "rFonts")
                if c is None:
                    continue
                if c.get(W + theme):
                    return "theme:" + c.get(W + theme)
                v = c.get(W + plain) or (c.get(W + "hAnsi") if plain == "ascii" else None)
                if v:
                    return v
            return None

        def first(tag):
            for x in layers:
                c = x.find(W + tag)
                if c is not None and c.get(W + "val") is not None:
                    return c.get(W + "val")
            return None
        szcs, sz, col = first("szCs"), first("sz"), first("color")
        return {"cs": font("cs", "cstheme"), "ascii": font("ascii", "asciiTheme"),
                "szcs": int(szcs) / 2 if szcs and szcs.isdigit() else None,
                "sz": int(sz) / 2 if sz and sz.isdigit() else None, "color": (col or "auto").lower()}

    def _spacing(self, ppr, pchain):
        layers = [ppr] + [s.find(W + "pPr") for s in pchain] + [self.defaults_ppr]
        for x in layers:
            if x is None:
                continue
            sp = x.find(W + "spacing")
            if sp is not None and sp.get(W + "line"):
                try:
                    return int(float(sp.get(W + "line"))), sp.get(W + "lineRule") or "auto"
                except ValueError:
                    return None
        return None

    def _sections(self):
        for i, p in enumerate(self.paras):
            if p["sect"] is not None:
                self.sections.append((i, p["sect"]))
        last = self.root.find(W + "sectPr")
        if last is not None:
            self.sections.append((len(self.paras), last))


# ---------------------------------------------------------------- the profile

SIZES = {"A4": (11906, 16838), "A5": (8391, 11906), "B5": (9979, 14175), "LETTER": (12240, 15840)}


def page_size(v):
    """(width, height, label) in twips from «A4» or {"width_cm":…, "height_cm":…}; None when the profile sets no size."""
    if v is None:
        return None
    if isinstance(v, str) and v.upper() in SIZES:
        return (*SIZES[v.upper()], v.upper())
    if isinstance(v, dict):
        extra = [k for k in v if k not in ("width_cm", "height_cm")]
        if extra:
            raise ProfileError(f"page.size: unknown key {extra[0]!r} (use width_cm and height_cm)")
        try:
            if any(isinstance(v[k], bool) or not isinstance(v[k], (int, float)) for k in ("width_cm", "height_cm")):
                raise TypeError
            w, h = float(v["width_cm"]), float(v["height_cm"])
        except (KeyError, TypeError, ValueError):
            raise ProfileError("page.size needs numbers width_cm and height_cm")
        if not (math.isfinite(w) and math.isfinite(h) and 5 <= w <= 60 and 5 <= h <= 60):
            raise ProfileError("page.size: width_cm and height_cm must be between 5 and 60")
        return round(w * TWIPS_CM), round(h * TWIPS_CM), f"{w:g}×{h:g} سم"
    raise ProfileError(f"page.size must be one of {', '.join(SIZES)} or an object with width_cm and height_cm, found {v!r}")



def _num(v, name):
    if v is None or (isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)):
        return v
    raise ProfileError(f"{name} must be a number or null, found {v!r}")


def _patterns(lst, name):
    if lst is None:
        return []
    if not isinstance(lst, list) or not all(isinstance(x, str) for x in lst):
        raise ProfileError(f"{name} must be a list of strings")
    for x in lst:
        try:
            rx(x)
        except re.error as e:
            raise ProfileError(f"{name}: bad pattern {x!r} ({e})")
    return lst


def load_profile(path):
    """Read and validate a profile; nulls and empty lists mean «this rule is not defined» (reported NOT CHECKED)."""
    try:
        d = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise ProfileError(f"cannot read profile {path}: {e}")
    if not isinstance(d, dict):
        raise ProfileError("a profile is a JSON object")
    d.setdefault("id", Path(path).stem)
    d.setdefault("name_ar", d["id"])
    d.setdefault("name_en", d["id"])
    for k in ("front_matter", "chapters"):
        items = d.get(k)
        if items is None:
            d[k] = []
            continue
        if not isinstance(items, list) or not all(isinstance(i, dict) for i in items):
            raise ProfileError(f"{k} must be a list of objects")
        for i in items:
            key = "key" if k == "front_matter" else "role"
            if not isinstance(i.get(key), str):
                raise ProfileError(f"every item of {k} needs a text {key!r}")
            i["patterns"] = _patterns(i.get("patterns"), f"{k}.{i[key]}.patterns")
            i.setdefault("label_ar", i[key])
            i.setdefault("label_en", i[key])
    d["chapter_order"] = d.get("chapter_order") or []
    if not isinstance(d["chapter_order"], list):
        raise ProfileError("chapter_order must be a list")
    d["references_patterns"] = _patterns(d.get("references_patterns"), "references_patterns")
    _num(d.get("similarity_max_percent"), "similarity_max_percent")
    mw = d.get("min_words")
    mw = {} if mw is None else mw
    if not isinstance(mw, dict):
        raise ProfileError("min_words must be an object")
    for k, v in mw.items():
        _num(v, f"min_words.{k}")
        if v is not None and v <= 0:
            raise ProfileError(f"min_words.{k} must be above zero (use null for no rule)")
    d["min_words"] = mw
    pg = d.get("page")
    if pg is not None:
        if not isinstance(pg, dict):
            raise ProfileError("page must be an object")
        m = pg.get("margins_cm") or {}
        if not isinstance(m, dict):
            raise ProfileError("page.margins_cm must be an object")
        for k, v in m.items():
            _num(v, f"page.margins_cm.{k}")
        pg["margins_cm"] = m
        bs = pg.get("binding_side") or {}
        if not isinstance(bs, dict):
            raise ProfileError("page.binding_side must be an object")
        pg["binding_side"] = bs
        page_size(pg.get("size"))
    for k in ("max_words",):
        mx = d.get(k)
        mx = {} if mx is None else mx
        if not isinstance(mx, dict):
            raise ProfileError(f"{k} must be an object")
        for kk, v in mx.items():
            if kk not in ("masters", "phd"):
                raise ProfileError(f"{k}.{kk}: unknown degree (use masters or phd)")
            _num(v, f"{k}.{kk}")
            if v is not None and v <= 0:
                raise ProfileError(f"{k}.{kk} must be above zero (use null for no rule)")
            lo = (d.get("min_words") or {}).get(kk)
            if v is not None and lo is not None and v < lo:
                raise ProfileError(f"{k}.{kk} ({v}) is below min_words.{kk} ({lo})")
        d[k] = mx
    if d.get("word_count_note") is not None and not isinstance(d["word_count_note"], str):
        raise ProfileError("word_count_note must be text or null")
    al = d.get("abstract_limits")
    al = {} if al is None else al
    if not isinstance(al, dict):
        raise ProfileError("abstract_limits must be an object")
    for kk, lim in al.items():
        lim = {} if lim is None else lim
        al[kk] = lim
        if kk not in ("abstract_ar", "abstract_en", "default"):
            raise ProfileError(f"abstract_limits.{kk}: unknown key (use abstract_ar, abstract_en or default)")
        if not isinstance(lim, dict):
            raise ProfileError(f"abstract_limits.{kk} must be an object")
        for b in lim:
            if b not in ("min_words", "max_words"):
                raise ProfileError(f"abstract_limits.{kk}.{b}: unknown key (use min_words or max_words)")
        for b in ("min_words", "max_words"):
            _num(lim.get(b), f"abstract_limits.{kk}.{b}")
            if lim.get(b) is not None and lim[b] <= 0:
                raise ProfileError(f"abstract_limits.{kk}.{b} must be above zero (use null for no rule)")
        if lim.get("min_words") is not None and lim.get("max_words") is not None and lim["min_words"] > lim["max_words"]:
            raise ProfileError(f"abstract_limits.{kk}: min_words is above max_words")
    d["abstract_limits"] = al
    if d.get("chapter_new_page") is not None and not isinstance(d["chapter_new_page"], bool):
        raise ProfileError("chapter_new_page must be true, false or null")
    for k in ("fonts", "line_spacing", "page_numbering"):
        v = d.get(k)
        if v is not None and not isinstance(v, dict):
            raise ProfileError(f"{k} must be an object")
        d[k] = v or {}
    for lang, f in d["fonts"].items():
        if f is not None:
            if not isinstance(f, dict):
                raise ProfileError(f"fonts.{lang} must be an object")
            _num(f.get("body_pt"), f"fonts.{lang}.body_pt")
    for lang, v in d["line_spacing"].items():
        _num(v, f"line_spacing.{lang}")
    for lang, pn in d["page_numbering"].items():
        if pn is not None:
            if not isinstance(pn, dict) or not all(isinstance(pn.get(k) or [], list) for k in ("front", "main")):
                raise ProfileError(f"page_numbering.{lang} needs lists «front» and «main»")
            if not pn.get("front") or not pn.get("main"):
                d["page_numbering"][lang] = None
    return d


# ---------------------------------------------------------------- the checks


def short_match(para, patterns, maxlen=90):
    if para["toc"] or para["in_table"] or not para["n"]:
        return False
    n = para["n"].rstrip(" :：.-")
    return len(n) <= maxlen and any(rx(p).search(n) for p in patterns)


ROLE_PRIORITY = ["framework", "literature", "method", "discussion", "conclusion", "results", "intro"]
APPENDIX = re.compile(r"^(?:ال)?(?:ملحق|ملاحق|appendix|appendices)\b")
CONJ = re.compile(r"(?:(?<=\s)و(?=\S)|\band\b|&|[،,/])", re.I)


def roles_of(n, chapters):
    """Roles a chapter heading carries. More than one only when a conjunction stands BETWEEN the words of two roles
    («الإطار النظري والدراسات السابقة», «Results and Discussion», «النتائج والتوصيات»); «Literature on Teaching Methods
    and Strategies» is literature only, because the «and» comes after both words."""
    start = {}
    for c in chapters:
        hits = [m.start() for x in c["patterns"] for m in [rx(x).search(n)] if m]
        if hits:
            start[c["role"]] = min(hits)
    roles = list(start)
    if len(roles) > 1:
        lo, hi = min(start.values()), max(start.values())
        joined = any(lo <= m.start() <= hi for m in CONJ.finditer(n))
        if not joined:
            if "discussion" in roles and "results" in roles:
                roles.remove("results")  # «مناقشة نتائج الدراسة» discusses the results
            if "conclusion" in roles and "results" in roles:
                roles.remove("results")  # «ملخص النتائج» closes the thesis
            if len(roles) > 1:
                roles = sorted(roles, key=lambda r: ROLE_PRIORITY.index(r) if r in ROLE_PRIORITY else 99)[:1]
    if len(roles) > 1 and "intro" in roles:
        roles.remove("intro")
    return roles


def find_chapters(doc, prof):
    """{role: paragraph index}, set of roles whose only heading has no body text after it (maybe a contents line)."""
    chapters = prof.get("chapters") or []
    if not chapters:
        return {}, set()
    front_pats = [x for it in prof.get("front_matter") or [] for x in it["patterns"]]
    refs = prof.get("references_patterns") or []

    def usable(p):
        return not (p["toc"] or p["in_table"] or not p["n"] or len(p["n"]) > 150)

    # the chapter search stops at the reference list: an appendix after it may carry any keyword
    def is_ref(p):
        return not p["in_table"] and bool(refs) and short_match(p, refs, 60)

    first_cand = next((i for i, p in enumerate(doc.paras) if usable(p) and (CHAPTER_RX.match(p["n"]) or p["heading"])), None)
    # the last reference heading (a thesis by publication has one per chapter), or the first appendix, whichever is earlier
    ref_hits = [i for i in range((first_cand or 0) + 1, len(doc.paras)) if is_ref(doc.paras[i])]
    app_hits = [i for i in range((first_cand or 0) + 1, len(doc.paras))
                if doc.paras[i]["heading"] and not doc.paras[i]["in_table"] and APPENDIX.match(doc.paras[i]["n"])]
    refs_idx = min([ref_hits[-1] if ref_hits else len(doc.paras)] + app_hits[:1])

    def cands(strict):
        out = []
        for i, p in enumerate(doc.paras[:refs_idx]):
            if not usable(p):
                continue
            if strict:
                if CHAPTER_RX.match(p["n"]) and len(p["n"]) <= 110 and not SENTENCE_AFTER.match(p["n"]) \
                        and (p["heading"] or not p["text"].rstrip().endswith((".", "۔"))):
                    out.append(i)
            elif p["heading"] and not short_match(p, front_pats) and not short_match(p, refs):
                out.append(i)
        return out

    def title_of(i):
        """The heading text; when «الفصل الأول» stands alone the next short paragraph is its title."""
        n = doc.paras[i]["n"].rstrip(" :：")
        nxt = next((q for q in doc.paras[i + 1:i + 3] if q["n"] and not q["in_table"]), None)
        if CHAPTER_RX.fullmatch(n) and nxt and not nxt["toc"] and len(nxt["n"]) <= 150 and not CHAPTER_RX.match(nxt["n"]):
            return n + " " + nxt["n"].rstrip(" :：")
        return n

    def with_roles(idx):
        return [(i, roles_of(title_of(i), chapters)) for i in idx]

    pairs = [(i, r) for i, r in with_roles(cands(True)) if r]
    if not pairs:  # headings that do not begin «الفصل»/«Chapter» (e.g. auto-numbered): style-based, top heading level only
        pairs = [(i, r) for i, r in with_roles(cands(False)) if r]
        if pairs:
            top = min(doc.paras[i]["level"] or 9 for i, _ in pairs)
            pairs = [(i, r) for i, r in pairs if (doc.paras[i]["level"] or 9) == top]

    def has_body(i):
        nxt = [q for q in doc.paras[i + 1:i + 60] if not q["in_table"]][:8]  # table cells do not use up the window
        return any(len(q["text"]) >= 120 and not q["toc"] and not q["heading"] for q in nxt)
    found, unconfirmed = {}, set()
    by_role = {}
    for i, rs in pairs:
        for r in rs:
            by_role.setdefault(r, []).append(i)
    for r, idxs in by_role.items():
        good = [i for i in idxs if has_body(i)]
        found[r] = good[0] if good else idxs[0]
        if not good:
            unconfirmed.add(r)
    return found, unconfirmed


def check_front(doc, prof, res, first_chapter):
    items = prof.get("front_matter") or []
    if not items:
        res.add("NOT CHECKED", "front matter", "الملف لا يحدد الصفحات التمهيدية")
        return {}
    limit = first_chapter if first_chapter is not None else min(len(doc.paras), 250)
    pos = {}
    for it in items:
        for i in range(limit):
            if short_match(doc.paras[i], it["patterns"]):
                pos[it["key"]] = i
                break
    for it in items:
        label, req = it["label_ar"], it.get("required")
        k = "front: " + it["key"]
        if not it["patterns"]:
            res.add("NOT CHECKED", k, f"{label}: الملف لا يحدد كيف أبحث عنها")
        elif it["key"] in pos:
            res.add("PASS", k, f"موجودة: {label}")
        elif req is True:
            res.add("FAIL", k, f"لم أجد: {label} (قبل الفصل الأول)")
        elif req in ("if_tables", "if_figures"):
            needed = doc.has_tables if req == "if_tables" else doc.has_figures
            raw = doc.raw_tables if req == "if_tables" else doc.raw_figures
            what = "جداول" if req == "if_tables" else "أشكال"
            if needed:
                res.add("FAIL", k, f"لم أجد: {label} والملف فيه {what} بعناوين مرقمة")
            elif raw:
                res.add("REVIEW", k, f"لم أجد: {label}؛ في الملف {what} بلا عناوين مرقمة («جدول 1»، «شكل 1»)، فلا أعرف إن كان الفهرس لازماً")
            else:
                res.add("PASS", k, f"{label}: غير لازمة، لا {what} في الملف")
        else:
            res.add("PASS", k, f"{label}: غير موجودة، وهي اختيارية")
    expected = [it["key"] for it in items if it["key"] in pos]
    actual = sorted(expected, key=lambda k: pos[k])
    if expected != actual:
        res.add("REVIEW", "front order", "ترتيب الصفحات التمهيدية يخالف ترتيب الملف: وجدتُ " + " ← ".join(actual))
    return pos


def starts_page(doc, i):
    """True when paragraph i opens a new page: page-break-before on it or its style, a page break before its text, a page
    break after the text of the previous non-blank paragraph, or a section break before it whose NEW section is not
    «continuous» (the type lives in the sectPr of the section that begins, i.e. the next one)."""
    p = doc.paras[i]
    if p["pbb"] or p["br_lead"]:
        return True
    j = i - 1
    while j >= 0:
        q = doc.paras[j]
        if q["br_trail"]:
            return True
        if q["sect"] is not None:
            nxt = next((sp for idx, sp in doc.sections if idx >= i), None)
            t = nxt.find(W + "type") if nxt is not None else None
            if t is None or t.get(W + "val") != "continuous":
                return True
        if q["n"] and not q["toc"]:
            return False
        j -= 1
    return True


def check_chapter_pages(doc, prof, res, skip, found):
    want = prof.get("chapter_new_page")
    if not want:
        return  # an optional rule: it appears in the report only when the profile sets it
    if skip or not found:
        return res.add("NOT CHECKED", "chapter pages", "لا فصول محددة لأفحص بدايتها")
    bad = [c["label_ar"] for c in prof["chapters"] if c["role"] in found and not starts_page(doc, found[c["role"]])]
    if bad:
        return res.add("FAIL", "chapter pages", "فصول لا تبدأ في صفحة جديدة: " + "، ".join(bad) + " (لم أجد فاصل صفحة ولا فاصل قسم قبلها)")
    res.add("PASS", "chapter pages", f"كل الفصول الموجودة ({len(found)}) تبدأ في صفحة جديدة")


def check_chapters(doc, prof, res, skip, found, unconfirmed):
    chs = prof.get("chapters") or []
    if skip:
        return res.add("NOT CHECKED", "chapters", "الفصول لم تُفحص بطلبك (--skip-chapters): برنامج له دليل كليته")
    if not chs:
        return res.add("NOT CHECKED", "chapters", "الملف لا يحدد الفصول")
    for c in chs:
        k = "chapter: " + c["role"]
        if c["role"] in found and c["role"] in unconfirmed:
            res.add("REVIEW", k, f"وجدتُ عنواناً لـ {c['label_ar']} دون نص بعده؛ قد يكون سطر فهرس مكتوباً يدوياً")
        elif c["role"] in found:
            res.add("PASS", k, f"فصل موجود: {c['label_ar']}")
        elif c.get("required"):
            res.add("FAIL", k, f"لم أجد عنوان فصل: {c['label_ar']} (قد يكون العنوان بصيغة لا يعرفها ملف الجامعة، أو مدمجاً مع فصل آخر)")
        else:
            res.add("PASS", k, f"{c['label_ar']}: غير موجود، وهو اختياري")
    want = [r for r in prof.get("chapter_order", []) if r in found]
    got = sorted(want, key=lambda r: found[r])
    if want != got:
        res.add("FAIL", "chapter order", "ترتيب الفصول يخالف الملف: وجدتُ " + " ← ".join(got))


def words_in(paras):
    return sum(1 for p in paras if not p["in_table"] and not p["toc"] for t in p["text"].split() if re.search(r"\w", t))


def check_words(doc, prof, res, found, front_pos, degree, skip):
    need = (prof.get("min_words") or {}).get(degree or "")
    cap = (prof.get("max_words") or {}).get(degree or "")
    if not need and not cap:
        return res.add("NOT CHECKED", "word count", "اذكر الدرجة (--degree masters|phd)" if not degree
                       else "الملف لا يحدد حداً أدنى ولا أعلى لهذه الدرجة")
    estimate = False
    if found:
        start = min(found.values())
        last = max(found.values())
    elif skip and front_pos:
        start = max(front_pos.values()) + 1
        last = start
        estimate = True
    else:
        return res.add("NOT CHECKED", "word count", "لم أحدد بداية المتن (لا فصول ولا صفحات تمهيدية)")
    end = len(doc.paras)
    for i in range(last + 1, len(doc.paras)):
        p = doc.paras[i]
        if p["heading"] or len(p["n"]) <= 40:
            if short_match(p, prof.get("references_patterns") or [], 60):
                end = i
                break
    n = words_in(doc.paras[start:end])
    note = "؛ يعدّ الكلمات خارج الجداول، " + ("بعد آخر صفحة تمهيدية (تقدير؛ لا فصول محددة)" if estimate else "بين أول فصل وقائمة المصادر")
    if end == len(doc.paras):
        note += "، ولم أجد قائمة المصادر فعدّدتُ حتى نهاية الملف (يشمل المراجع والملاحق، فتحقق)"
    if cap:
        note += "؛ لا أقرأ الحواشي السفلية ولا مربعات النص، فإن كانت الجامعة تحسبها فأضفها بنفسك"
    if prof.get("word_count_note"):
        note += "؛ " + prof["word_count_note"]
    over, under = bool(cap) and n > cap, bool(need) and n < need
    status = "FAIL" if over or under else "PASS"
    near = any(b and abs(n - b) <= 0.1 * b for b in (need, cap))
    if (estimate and near) or (end == len(doc.paras) and (status == "PASS" or over)):
        status = "REVIEW"  # an estimate, or the count ran to the end of the file (references and appendices included)
    bounds = (f"والحد الأدنى {need:,} والأعلى {cap:,}" if need and cap else f"والحد الأدنى {need:,}" if need else f"والحد الأعلى {cap:,}")
    res.add(status, "word count", f"{n:,} كلمة في المتن، {bounds} ({degree}){note}")


def cm(t):
    return round(t / TWIPS_CM, 2)


def check_page(doc, prof, res, lang):
    pg = prof.get("page")
    if not pg:
        return res.add("NOT CHECKED", "page setup", "الملف لا يحدد الصفحة والهوامش")
    if not doc.sections:
        return res.add("REVIEW", "page setup", "لا إعدادات صفحة (sectPr) في الملف؛ يستخدم Word مقاسه الافتراضي، فتحقق من Layout → Margins")
    m = pg.get("margins_cm") or {}
    if pg.get("size") is None and not any(v is not None for v in m.values()):
        return res.add("NOT CHECKED", "page setup", "الملف لا يحدد الصفحة والهوامش")
    bad, notes, ok = [], [], 0
    for idx, (_, sp) in enumerate(doc.sections, 1):
        sz, mar = sp.find(W + "pgSz"), sp.find(W + "pgMar")
        if mar is None:
            notes.append(f"القسم {idx}: لا هوامش مكتوبة (يستخدم Word الافتراضي)")
            continue
        g = lambda a: twips(mar.get(W + a))
        gut = g("gutter")
        top, bottom, left, right = g("top"), g("bottom"), g("left"), g("right")
        if doc.gutter_top:
            top += gut
        elif sp.find(W + "rtlGutter") is not None:
            right += gut
        else:
            left += gut
        probs, tol = [], 0.12
        if m.get("top") is not None and abs(cm(top) - m["top"]) > tol:
            probs.append(f"أعلى {cm(top)} سم (المطلوب {m['top']})")
        if m.get("bottom") is not None and abs(cm(bottom) - m["bottom"]) > tol:
            probs.append(f"أسفل {cm(bottom)} سم (المطلوب {m['bottom']})")
        if m.get("outer") is not None and m.get("binding") is not None:
            pair, want = sorted([cm(left), cm(right)]), sorted([m["outer"], m["binding"]])
            if any(abs(a - b) > tol for a, b in zip(pair, want)):
                probs.append(f"الجانبان {cm(left)} و{cm(right)} سم (المطلوب {m['outer']} و{m['binding']})")
            elif not doc.mirror:
                side = (pg.get("binding_side") or {}).get(lang)
                bind = right if side == "right" else left
                if side and abs(cm(bind) - m["binding"]) > tol:
                    probs.append(f"جهة التجليد ({'اليمين' if side == 'right' else 'اليسار'}) {cm(bind)} سم (المطلوب {m['binding']})")
        want_size = page_size(pg.get("size"))
        if want_size:
            if sz is None or not sz.get(W + "w"):
                notes.append(f"القسم {idx}: لم يُكتب المقاس في الملف (Word يفترض غالباً Letter)، فلم أفحصه")
            else:
                w, h = twips(sz.get(W + "w")), twips(sz.get(W + "h"))
                if sz.get(W + "orient") == "landscape":
                    w, h = h, w
                if abs(w - want_size[0]) > 85 or abs(h - want_size[1]) > 85:
                    probs.append(f"المقاس {cm(w)}×{cm(h)} سم لا يطابق {want_size[2]}")
        if probs:
            bad.append(f"القسم {idx}: " + "؛ ".join(probs))
        else:
            ok += 1
    what = "المقاس والهوامش" if any(v is not None for v in m.values()) else "المقاس فقط (الملف لا يحدد الهوامش)"
    if bad:
        res.add("FAIL", "page setup", " | ".join(bad))
    elif notes or not ok:
        res.add("REVIEW", "page setup", f"{what} مطابقة في {ok} قسم؛ " + "؛ ".join(notes))
    else:
        res.add("PASS", "page setup", f"{what} مطابقة في {ok} قسم/أقسام" + ("؛ الهوامش معكوسة (mirror)، فُحص الجانبان معاً" if doc.mirror else "")
                + ("؛ التجليد في أعلى الصفحة (gutterAtTop) فأضيف إلى الهامش العلوي" if doc.gutter_top else ""))


def body_paras(doc, start):
    for p in doc.paras[start:]:
        if p["in_table"] or p["toc"] or p["heading"] or len(p["text"]) < 120:
            continue
        yield p


def check_fonts(doc, prof, res, lang, start):
    f = (prof.get("fonts") or {}).get(lang) or {}
    if not f.get("name") and not f.get("body_pt"):
        return res.add("NOT CHECKED", "body font", "الملف لا يحدد الخط لهذه اللغة")
    cnt = Counter()
    for p in body_paras(doc, start):
        for t, r in p["runs"]:
            ar = len(re.findall("[\u0600-\u06ff]", t))
            la = len(re.findall("[A-Za-z]", t))
            if lang == "ar" and ar:
                cnt[(r["cs"] or "?", r["szcs"] or r["sz"])] += ar
            elif lang == "en" and la:
                cnt[(r["ascii"] or "?", r["sz"])] += la
    tot = sum(cnt.values())
    if not tot:
        return res.add("NOT CHECKED", "body font", "لم أجد فقرات متن طويلة (120 حرفاً فأكثر) لأقيس خطها")
    (name, size), n = cnt.most_common(1)[0]
    share = n / tot
    desc = f"الخط الغالب في المتن: {name} حجم {size if size is not None else '؟'} ({share:.0%} من الحروف)"
    if str(name).startswith("theme:") or name == "?":
        return res.add("REVIEW", "body font", desc + " — الخط يأتي من سمة Word ولا أستطيع تحديده؛ تحقق في Word")
    ok_name = not f.get("name") or name.lower() == f["name"].lower()
    ok_size = not f.get("body_pt") or (size is not None and abs(size - f["body_pt"]) < 0.01)
    if ok_name and ok_size:
        res.add("PASS" if share >= 0.9 else "REVIEW", "body font", desc + ("" if share >= 0.9 else " — أقل من 90%؛ في المتن خطوط أخرى"))
    else:
        res.add("FAIL", "body font", desc + f"؛ المطلوب {f.get('name')} حجم {f.get('body_pt')}")


def check_spacing(doc, prof, res, lang, start):
    want = (prof.get("line_spacing") or {}).get(lang)
    if want is None:
        return res.add("NOT CHECKED", "line spacing", "الملف لا يحدد تباعد الأسطر")
    cnt = Counter()
    for p in body_paras(doc, start):
        sp = p["spacing"]
        cnt[("auto", round(sp[0] / 240, 2)) if sp and sp[1] == "auto" else (sp[1], sp[0]) if sp else ("auto", 1.0)] += 1
    if not cnt:
        return res.add("NOT CHECKED", "line spacing", "لم أجد فقرات متن طويلة")
    (rule, val), n = cnt.most_common(1)[0]
    if rule != "auto":
        return res.add("REVIEW", "line spacing", f"التباعد «{rule}» ثابت بالنقاط ({val/20} pt)؛ لا يقارن بـ {want} أسطر، تحقق في Word")
    ok = abs(val - want) < 0.06
    res.add("PASS" if ok else "FAIL", "line spacing", f"التباعد الغالب {val} أسطر في {n} فقرة من {sum(cnt.values())}، والمطلوب {want}")


def check_color(doc, prof, res):
    if prof.get("text_color") != "black":
        return res.add("NOT CHECKED", "text colour", "الملف لا يشترط لوناً")
    n = total = 0
    for p in doc.paras:
        if p["in_table"]:
            continue
        for t, r in p["runs"]:
            total += len(t)
            if r["color"] not in ("auto", "000000", "000"):
                n += len(t)
    if not total:
        return res.add("NOT CHECKED", "text colour", "لا نص في الملف لأفحص لونه")
    res.add("REVIEW" if n else "PASS", "text colour",
            f"{n} حرفاً بلون غير الأسود خارج الجداول (مسموح في الأشكال فقط؛ الروابط الزرقاء تظهر هنا)" if n else "الخط أسود في كل المتن")


PAGE_FIELD = re.compile(r"^\s*PAGE\b(?!REF)", re.I)  # «PAGE», not NUMPAGES or PAGEREF


def has_page_field(part):
    return any(PAGE_FIELD.match(e.text or "") for e in part.iter(W + "instrText")) \
        or any(PAGE_FIELD.match(e.get(W + "instr") or "") for e in part.iter(W + "fldSimple"))


def check_numbering(doc, prof, res, lang):
    pn = (prof.get("page_numbering") or {}).get(lang)
    if not pn:
        return res.add("NOT CHECKED", "page numbering", "الملف لا يحدد ترقيم الصفحات")
    fmts = [_val(sp, "pgNumType", "fmt") or "decimal" for _, sp in doc.sections]
    field = any(has_page_field(f) for f in doc.footers)
    msgs, st = [], "PASS"
    if not fmts:
        return res.add("REVIEW", "page numbering", "لا أقسام في الملف؛ تحقق من صيغة الترقيم في Word")
    if not field:
        st = "REVIEW"
        msgs.append("لا حقل PAGE في الترويسة/التذييل")
    front_i = [i for i, f in enumerate(fmts) if f in pn["front"]]
    main_i = [i for i, f in enumerate(fmts) if f in pn["main"]]
    if not front_i:
        st = "REVIEW"
        msgs.append(f"لم أجد قسماً بصيغة الصفحات التمهيدية ({'/'.join(pn['front'])})")
    if not main_i:
        st = "REVIEW"
        msgs.append("لم أجد قسماً بترقيم المتن العشري")
    if front_i and main_i and min(front_i) > min(main_i):
        st = "REVIEW"
        msgs.append("ترتيب الأقسام معكوس: ترقيم المتن العشري يسبق ترقيم الصفحات التمهيدية")
    res.add(st, "page numbering", ("صيغ الترقيم في الأقسام: " + ", ".join(fmts)) + ("؛ " + "؛ ".join(msgs) if msgs else ""))


CITE = re.compile(r"\(\s*[^()]{0,80}?(?<![\d/])(?:19|20)\d\d\s*[a-zم]?(?:\s*,?\s*(?:p|pp|ص)\.?\s*\d+(?:\s*[-–]\s*\d+)?)?\s*\)", re.I)
YEAR_RANGE = re.compile(r"\(\s*(?:19|20)\d\d\s*[/\-–]\s*(?:19|20)?\d\d\s*\)")
TABREF = re.compile(r"(?:^|[^\w])(?:ال)?(?:جدول|شكل)\s*(?:رقم)?\s*\(?\d|(?:^|[^\w])(?:table|figure|fig\.)\s*\(?\d", re.I)


def abstract_text(doc, key_patterns, stop_idx):
    for i, p in enumerate(doc.paras[:stop_idx]):
        if short_match(p, key_patterns):
            out = []
            for q in doc.paras[i + 1:stop_idx]:
                if q["in_table"] or q["toc"]:
                    continue
                if q["n"] and len(q["n"]) <= 60 and q["heading"]:
                    break
                if q["n"] and len(q["n"]) <= 40 and re.search(r"^(ال)?(فهرس|قائمه|مستخلص|ملخص|abstract|table of|contents|list of)", q["n"]):
                    break
                out.append(q["text"])
                if len(out) > 40:
                    break
            return " ".join(out)
    return None


def numbers(text):
    t = text.translate(DIGITS)
    t = re.sub(r"(?<=\d)[,،](?=\d{3}\b)", "", t)
    return set(re.findall(r"\d+(?:\.\d+)?", t))


def wc(text):
    """Words that hold a letter or digit (punctuation-only and tatweel-only tokens are not words)."""
    return sum(1 for w in text.split() if re.search(r"[^\W_\u0640]", w))


def check_abstracts(doc, prof, res, first_chapter):
    fm = {it["key"]: it["patterns"] for it in prof.get("front_matter") or []}
    if "abstract_ar" not in fm or "abstract_en" not in fm:
        if any(v is not None for lim in (prof.get("abstract_limits") or {}).values() for v in lim.values()):
            res.add("NOT CHECKED", "abstract length", "الملف يحدد حدوداً للمستخلص لكنه لا يحدد صفحتيه، فلا أعرف أين أبحث")
        return res.add("NOT CHECKED", "abstracts", "الملف لا يحدد صفحتي المستخلص")
    stop = first_chapter if first_chapter is not None else min(len(doc.paras), 250)
    texts = {k: abstract_text(doc, fm[k], stop) for k in ("abstract_ar", "abstract_en")}
    for k, t in texts.items():
        lab = "المستخلص العربي" if k == "abstract_ar" else "المستخلص الإنجليزي"
        al = prof.get("abstract_limits") or {}
        own, dflt = al.get(k) or {}, al.get("default") or {}
        lo = own["min_words"] if own.get("min_words") is not None else dflt.get("min_words")  # each bound falls back to «default» on its own
        hi = own["max_words"] if own.get("max_words") is not None else dflt.get("max_words")
        cnt = wc(t) if t else 0
        if t and (lo or hi):
            bad = (lo and cnt < lo) or (hi and cnt > hi)
            rng = f"{lo or 0}–{hi}" if lo and hi else f"لا يقل عن {lo}" if lo else f"لا يزيد على {hi}"
            res.add("FAIL" if bad else "PASS", "abstract length: " + k, f"{lab}: {cnt} كلمة، والمطلوب {rng} (يُحسب ما بين العنوان وأول عنوان تالٍ)")
        if not t or cnt < 20:
            res.add("NOT CHECKED", k, f"لم أستخرج نص {lab}" if not t else f"{lab} قصير ({cnt} كلمة)؛ لم أفحص استشهاداته ولا أرقامه")
            continue
        tt = YEAR_RANGE.sub(" ", t.translate(DIGITS))
        hits = []
        if CITE.search(tt):
            hits.append("استشهاد بين قوسين بسنة")
        if TABREF.search(norm(t)):
            hits.append("إشارة إلى جدول أو شكل")
        res.add("REVIEW" if hits else "PASS", k, f"{lab}: {cnt} كلمة" + ("؛ " + " و".join(hits) + " (الدليل يمنعهما)" if hits else "؛ لا استشهادات ولا إشارات إلى جداول"))
    if all(texts.values()):
        a, b = numbers(texts["abstract_ar"]), numbers(texts["abstract_en"])
        if a ^ b:
            res.add("REVIEW", "abstract parity", "أرقام ليست في المستخلصين معاً: " + "، ".join(sorted(a ^ b)) + " (يجب أن يكون الإنجليزي ترجمة مطابقة)")
        else:
            res.add("PASS", "abstract parity", "الأرقام في المستخلصين متطابقة (هذا لا يثبت تطابق المعنى)")


def check_similarity(prof, res, value):
    cap = prof.get("similarity_max_percent")
    if cap is None:
        return res.add("NOT CHECKED", "similarity", "الملف لا يحدد حداً للتشابه")
    if value is None:
        return res.add("NOT CHECKED", "similarity", f"أعطِني النسبة من تقرير الجامعة الرسمي (--similarity)؛ الحد {cap}%. لا أحسبها ولا أختبر النص على أي كاشف")
    res.add("PASS" if value <= cap else "FAIL", "similarity", f"النسبة التي أدخلتَها {value}% والحد {cap}%؛ منقولة من تقريرك لا محسوبة هنا")


# ---------------------------------------------------------------- main


def resolve_profile(name):
    p = Path(name)
    cands = [p] if p.suffix else []
    cands.append(PROFILES / (p.name if p.suffix == ".json" else p.name + ".json"))
    for c in cands:
        if c.is_file():
            return c
    return cands[0] if cands else PROFILES / (name + ".json")


def list_profiles():
    for f in sorted(PROFILES.glob("*.json")):
        if f.name.startswith("_"):
            continue
        try:
            d = json.loads(f.read_text(encoding="utf-8"))
            print(f"{d.get('id', f.stem)}\t{d.get('name_ar', '')} / {d.get('name_en', '')}\tverified_with_university={d.get('verified_with_university')}")
        except (OSError, ValueError, AttributeError):
            print(f"{f.stem}\t(unreadable profile)")


def percent(s):
    v = float(s)
    if not math.isfinite(v) or not 0 <= v <= 100:
        raise argparse.ArgumentTypeError("--similarity is a percentage between 0 and 100")
    return v


def main(argv=None):
    ap = argparse.ArgumentParser(description="Read-only check of a thesis .docx against a university profile")
    ap.add_argument("docx", nargs="?")
    ap.add_argument("--profile", help="profile id (e.g. squ) or a path to a .json profile")
    ap.add_argument("--degree", choices=["masters", "phd"])
    ap.add_argument("--lang", choices=["ar", "en"], help="thesis language (default: guessed from the text)")
    ap.add_argument("--similarity", type=percent, help="similarity percentage (0–100) copied from your official report")
    ap.add_argument("--skip-chapters", action="store_true", help="for programmes the university exempts from the chapter structure")
    ap.add_argument("--list-profiles", action="store_true")
    a = ap.parse_args(argv)
    if a.list_profiles:
        return list_profiles() or 0
    if not a.docx or not a.profile:
        ap.error("need a .docx file and --profile")
    try:
        prof = load_profile(resolve_profile(a.profile))
    except ProfileError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 2
    path = Path(a.docx)
    if path.suffix.lower() != ".docx" or not path.is_file():
        print("ERROR: give an existing .docx file (save .doc/.pdf as .docx first)", file=sys.stderr)
        return 2
    try:
        doc = Doc(path)
    except (zipfile.BadZipFile, ValueError, OSError, ET.ParseError, RuntimeError, NotImplementedError) as e:
        print(f"ERROR: cannot read {path.name} as a Word file: {e}", file=sys.stderr)
        return 2
    sample = " ".join(p["text"] for p in doc.paras[:400])
    lang = a.lang or ("ar" if len(re.findall("[\u0600-\u06ff]", sample)) > len(re.findall("[A-Za-z]", sample)) else "en")
    res = Result()
    found, unconfirmed = ({}, set()) if a.skip_chapters else find_chapters(doc, prof)
    first = min(found.values()) if found else None
    front_pos = check_front(doc, prof, res, first)
    check_chapters(doc, prof, res, a.skip_chapters, found, unconfirmed)
    start = first if first is not None else (max(front_pos.values()) + 1 if front_pos else 0)
    check_words(doc, prof, res, found, front_pos, a.degree, a.skip_chapters)
    check_chapter_pages(doc, prof, res, a.skip_chapters, found)
    check_page(doc, prof, res, lang)
    check_fonts(doc, prof, res, lang, start)
    check_spacing(doc, prof, res, lang, start)
    check_color(doc, prof, res)
    check_numbering(doc, prof, res, lang)
    check_abstracts(doc, prof, res, first)
    check_similarity(prof, res, a.similarity)

    print(f"thesis_format.py {VERSION} · ملف الجامعة: {prof.get('name_ar')} ({prof.get('id')}) · اللغة: {lang}"
          f"{' · الدرجة: ' + a.degree if a.degree else ''}")
    if not prof.get("verified_with_university"):
        print("تنبيه: هذا الملف مبني على نسخة من الدليل لم تُؤكَّد مع الجامعة. قواعد الجامعة الحالية تتقدم عليه.")
    elif prof.get("verified_note"):
        print("المصدر: " + str(prof["verified_note"]))
    if prof.get("apa_note"):
        print("APA: " + prof["apa_note"])
    if prof.get("exempt_programs_note"):
        print("استثناءات: " + prof["exempt_programs_note"])
    print()
    for status in ("FAIL", "REVIEW", "NOT CHECKED", "PASS"):
        rows = [r for r in res.rows if r[0] == status]
        if rows:
            print(f"== {status} ({len(rows)})")
            for _, key, msg in rows:
                print(f"  [{key}] {msg}")
    c = Counter(r[0] for r in res.rows)
    print(f"\nSummary: {c['PASS']} PASS · {c['FAIL']} FAIL · {c['REVIEW']} REVIEW · {c['NOT CHECKED']} NOT CHECKED")
    print("لم يُفحص دائماً: الغلاف والكعب، أحجام صفحة العنوان، دقة فهرسي الجداول والأشكال، تنسيق الجداول والأشكال، "
          "نمط التوثيق، التواقيع، ما داخل الصور ومربعات النص. هذه قائمة فحص لا حكم؛ المرجع النهائي لائحة جامعتك وعمادة الدراسات العليا.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
