"""apa_docx.py — writes the tables and results of one apa_stats.py run to a Word file in APA 7 style (1.8.0).

Called by apa_stats.py --docx FILE. Needs python-docx (MIT): pip install python-docx.

APA 7 table layout: the table number in bold on its own line, the title in italics below it, horizontal rules only
(above and below the header row, and at the bottom), no vertical lines, statistical symbols in italics, and a note
below the table that starts with «ملاحظة.» / "Note.".
With --lang ar the paragraphs and tables run right to left (w:bidi, w:bidiVisual). Numerals stay Western (0–9).
"""
import os
import re

SYMBOLS = re.compile(r"(?<![A-Za-z])(M|SD|SE|Mdn|t|p|F|N|n|r|rs|d|g|B|U|W|H|z|df|V|R²|R)(?![A-Za-z])")
ARABIC = re.compile("[\u0621-\u064a\u0671-\u06d3]")  # Arabic letters (not the Arabic comma)
# Inside a right-to-left paragraph, Latin/numeric stretches («t(57.91) = -3.19، p = .002»، «(M)»، «-0.80»، «.68**»)
# go into their own left-to-right runs, the rest into right-to-left runs: this is how Word itself stores mixed text,
# and it keeps the order of statistics and the sign of numbers.
# AK-07: a chunk never starts inside an Arabic word («س1» stays whole, so «س1: r(58) = .07» is not torn apart)
LATIN_CHUNK = re.compile(r"(?<![\u0621-\u064a\u0671-\u06d3\d])(?:\d+\.(?= )|[A-Za-z0-9\-−+(\[][A-Za-z0-9 \-−+=<>.,،؛:%()\[\]²/*ηωαβχ–']*[A-Za-z0-9)\]%²*]"
                         r"|[A-Za-z0-9])")


LRM = "\u200e"
NB_MINUS = re.compile(r"(?<![A-Za-z0-9])-(?=\d)")


def available():
    if os.environ.get("PHDKIT_DISABLE_DOCX"):  # tests: behave as if python-docx were not installed
        return False
    try:
        import docx  # noqa: F401
        return True
    except ImportError:
        return False


def _el(tag, **attrs):
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    e = OxmlElement(tag)
    for k, v in attrs.items():
        e.set(qn(k), v)
    return e


def _rtl_paragraph(p):
    pPr = p._p.get_or_add_pPr()
    pPr.insert(0, _el("w:bidi"))


def _run(p, text, font, size, bold=False, italic=False, rtl=False):
    from docx.oxml.ns import qn
    from docx.shared import Pt
    r = p.add_run(text)
    r.bold, r.italic = bold, italic
    r.font.name = font
    r.font.size = Pt(size)
    rPr = r._r.get_or_add_rPr()
    fonts = rPr.find(qn("w:rFonts"))
    if fonts is None:
        fonts = _el("w:rFonts")
        rPr.insert(0, fonts)
    for k in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        fonts.set(qn(k), font)
    rPr.append(_el("w:szCs", **{"w:val": str(int(size * 2))}))
    if bold:
        rPr.append(_el("w:bCs"))
    if italic:
        rPr.append(_el("w:iCs"))
    if rtl:
        rPr.append(_el("w:rtl"))
    return r


def _symbols(p, text, font, size, bold, italic_all, rtl):
    pos = 0
    for m in SYMBOLS.finditer(text):
        if m.start() > pos:
            _run(p, text[pos:m.start()], font, size, bold, italic_all, rtl)
        _run(p, m.group(0), font, size, bold, True, rtl)
        pos = m.end()
    if pos < len(text):
        _run(p, text[pos:], font, size, bold, italic_all, rtl)


def _rich(p, text, font, size, bold=False, italic_all=False, rtl=False):
    """Text with statistical symbols in italics (APA). In a right-to-left paragraph the Latin/numeric stretches are
    left-to-right runs and the Arabic text right-to-left runs."""
    if not rtl:
        _symbols(p, text, font, size, bold, italic_all, False)
        return
    if not ARABIC.search(text):  # no Arabic letters: one left-to-right chunk («3. x1», «(constant)», «< .001»)
        _symbols(p, LRM + text + LRM, font, size, bold, italic_all, False)
        return
    pos = 0
    for m in LATIN_CHUNK.finditer(text):
        if m.start() > pos:
            _symbols(p, text[pos:m.start()], font, size, bold, italic_all, True)
        # LEFT-TO-RIGHT MARKs (invisible) on both sides keep neutral characters such as «.» and «-» with the chunk
        _symbols(p, LRM + m.group(0).replace("، ", ", ").replace("؛ ", "; ") + LRM, font, size, bold, italic_all, False)
        pos = m.end()
    if pos < len(text):
        _symbols(p, text[pos:], font, size, bold, italic_all, True)


def _borders(table, n_rows):
    """Horizontal rules only: top of table, below the header row, bottom of table."""
    from docx.oxml.ns import qn
    tblPr = table._tbl.tblPr
    tb = _el("w:tblBorders")
    for side in ("top", "left", "bottom", "right", "insideH", "insideV"):
        val = "single" if side in ("top", "bottom") else "nil"
        tb.append(_el(f"w:{side}", **{"w:val": val, "w:sz": "8", "w:space": "0", "w:color": "000000"}))
    old = tblPr.find(qn("w:tblBorders"))
    if old is not None:
        tblPr.remove(old)
    tblPr.append(tb)
    for cell in table.rows[0].cells:
        tcPr = cell._tc.get_or_add_tcPr()
        tcb = _el("w:tcBorders")
        tcb.append(_el("w:bottom", **{"w:val": "single", "w:sz": "8", "w:space": "0", "w:color": "000000"}))
        tcPr.append(tcb)


def write(path, blocks, lang="en", font="Times New Roman", size=12):
    """blocks: ("head", title) · ("table", (columns, rows)) · ("tnote", text) · ("note", text) · ("text", text)."""
    from docx import Document
    from docx.enum.table import WD_TABLE_ALIGNMENT
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    rtl = lang == "ar"
    doc = Document()
    if rtl:
        doc.sections[0]._sectPr.append(_el("w:bidi"))

    def para(text="", bold=False, italic_all=False, rich=True, sz=size, align=None, force_rtl=False):
        p = doc.add_paragraph()
        text = NB_MINUS.sub("\u2011", re.sub(r"\s*(?:\r\n|\n|\r|\\n)\s*", " ", text))  # AK-08: one line per label  # a line never breaks between a minus sign and its number
        # in an Arabic document, a line with no Arabic letters (a statistics line) is written left to right
        p_rtl = rtl and (force_rtl or bool(ARABIC.search(text)))
        if rtl and not p_rtl:
            text = text.replace("، ", ", ").replace("؛ ", "; ")
        if p_rtl:
            _rtl_paragraph(p)
        if align is not None:
            p.alignment = align
        if text and rich:
            _rich(p, text, font, sz, bold, italic_all, p_rtl)
        elif text:
            _run(p, text, font, sz, bold, italic_all, p_rtl)
        return p

    n, title, last = 0, "", None
    for kind, x in blocks:
        if kind == "head":
            title = x
            last = "head"
            continue
        if kind == "table":
            cols, rows = x
            n += 1
            para(("جدول " if rtl else "Table ") + str(n), bold=True, rich=False, force_rtl=rtl)
            para(title, italic_all=True)
            t = doc.add_table(rows=1 + len(rows), cols=len(cols))
            t.alignment = WD_TABLE_ALIGNMENT.CENTER
            if rtl:
                t._tbl.tblPr.append(_el("w:bidiVisual"))
            sz = size if len(cols) <= 6 else max(8, size - 2)
            for i, row in enumerate([cols] + rows):
                for j, val in enumerate(row):
                    c = t.cell(i, j)
                    p = c.paragraphs[0]
                    if rtl:
                        _rtl_paragraph(p)
                    first = j == 0
                    p.alignment = (WD_ALIGN_PARAGRAPH.RIGHT if rtl else WD_ALIGN_PARAGRAPH.LEFT) if first else \
                        WD_ALIGN_PARAGRAPH.CENTER
                    _rich(p, re.sub(r"\s*(?:\r\n|\n|\r|\\n)\s*", " ", str(val)), font, sz, rtl=rtl)
            _borders(t, len(rows) + 1)
            last = "table"
            continue
        if kind in ("tnote", "note") and last == "table":  # one «ملاحظة.» paragraph per table
            p = para(force_rtl=rtl)
            _run(p, "ملاحظة. " if rtl else "Note. ", font, size, italic=True, rtl=rtl)
            _rich(p, x, font, size, rtl=rtl)
            last = "tnote"
            continue
        para(x)
        last = kind
    doc.save(path)  # apa_stats checks the target before the analysis; errors here are caught there
    return n
