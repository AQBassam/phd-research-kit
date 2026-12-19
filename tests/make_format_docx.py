"""make_format_docx.py — builds small synthetic thesis .docx files for the thesis_format.py tests (1.11.0).

Standard library only (zipfile + hand-written WordprocessingML). Nothing here is a real thesis or a real person (R9).
The options reproduce what Word itself writes, which the first version of these tests did not: paragraphs with no
w:pStyle (the default Normal style), fonts set only in styles or by theme, a table of contents typed by hand or built
as a field, text boxes (Choice + Fallback copies), a logo, no section properties, margins in cm.
"""
import zipfile
from xml.sax.saxutils import escape

NS = ('xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" '
      'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
      'xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006" '
      'xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing" '
      'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"')

AR_BODY = ("هذه فقرة اصطناعية لاختبار الأداة وليست من رسالة حقيقية، وهي طويلة بما يكفي لتُحسب فقرة متن عند قياس الخط "
           "والتباعد، وتتكرر في الفصول ليبلغ عدد الكلمات حداً يمكن اختباره بملف ملف جامعة صغير.")
EN_BODY = ("This synthetic paragraph exists only to test the tool and is not taken from any real thesis; it is long enough "
           "to count as a body paragraph when the font and the line spacing are measured in the test file.")

FRONT_AR = ["لجنة الإشراف على الرسالة", "لجنة مناقشة الرسالة", "الإقرار", "التفويض", "الإهداء", "الشكر والتقدير"]
CHAPTERS_AR = ["الفصل الأول: مقدمة الدراسة وخلفيتها", "الفصل الثاني: الدراسات السابقة", "الفصل الثالث: منهجية الدراسة وإجراءاتها",
               "الفصل الرابع: عرض نتائج الدراسة", "الفصل الخامس: مناقشة نتائج الدراسة", "الفصل السادس: الخاتمة والتوصيات والمقترحات"]


def _fmt(font, sz, line, rule="auto"):
    ppr = f'<w:spacing w:line="{line}" w:lineRule="{rule}"/>' if line else ""
    rpr = (f'<w:rFonts w:ascii="{font}" w:hAnsi="{font}" w:cs="{font}"/>' if font else "") + \
          (f'<w:sz w:val="{sz}"/><w:szCs w:val="{sz}"/>' if sz else "")
    return ppr, rpr


def _p(text, style=None, font="Simplified Arabic", sz=28, bold=False, color=None, line=360, rule="auto", sect=None,
       toc=False, theme_run=False, raw_after="", pbb=False):
    """A paragraph. font=None → no direct formatting at all (the style decides), as in a file saved by Word."""
    ppr = f'<w:pStyle w:val="{style}"/>' if style else ""
    p2, rpr = _fmt(font, sz, line, rule) if font else ("", "")
    ppr += ("<w:pageBreakBefore/>" if pbb else "") + p2 + (sect or "")
    if theme_run:
        rpr += '<w:rFonts w:cstheme="minorBidi"/>' if not rpr else ""
    if bold:
        rpr += "<w:b/>"
    if color:
        rpr += f'<w:color w:val="{color}"/>'
    tab = "<w:r><w:tab/></w:r><w:r><w:t>5</w:t></w:r>" if toc else ""
    rp = f"<w:rPr>{rpr}</w:rPr>" if rpr else ""
    inner = escape(text).replace(chr(9), '</w:t><w:tab/><w:t xml:space="preserve">')
    return f'<w:p><w:pPr>{ppr}</w:pPr><w:r>{rp}<w:t xml:space="preserve">{inner}</w:t></w:r>{tab}{raw_after}</w:p>'


def _sect(top=1417, bottom=2126, left=1417, right=2268, fmt=None, w=11906, h=16838, footer=True, gutter=0, pgsz=True):
    s = "<w:sectPr>"
    if footer:
        s += '<w:footerReference w:type="default" r:id="rId9"/>'
    if pgsz:
        s += f'<w:pgSz w:w="{w}" w:h="{h}"/>'
    s += f'<w:pgMar w:top="{top}" w:right="{right}" w:bottom="{bottom}" w:left="{left}" w:header="708" w:footer="708" w:gutter="{gutter}"/>'
    if fmt:
        s += f'<w:pgNumType w:fmt="{fmt}"/>'
    return s + "</w:sectPr>"


def _textbox(words):
    t = " ".join(["كلمة"] * words)
    box = f'<w:txbxContent><w:p><w:r><w:t>{t}</w:t></w:r></w:p></w:txbxContent>'
    return ('<w:r><mc:AlternateContent><mc:Choice Requires="wps"><w:drawing><wp:inline><a:graphic><a:graphicData>' + box +
            '</a:graphicData></a:graphic></wp:inline></w:drawing></mc:Choice><mc:Fallback><w:pict>' + box + '</w:pict></mc:Fallback>'
            '</mc:AlternateContent></w:r>')


LOGO = '<w:r><w:drawing><wp:inline><a:graphic><a:graphicData><pic/></a:graphicData></a:graphic></wp:inline></w:drawing></w:r>'


def build(path, *, lang="ar", front=None, chapters=None, abstract_ar=None, abstract_en=None, font=None, size=None,
          line=None, margins=None, colored=False, reps=3, with_table=True, toc_entries=True, numbering=True,
          references=True, direct=True, normal=None, defaults=None, run_theme=False, toc="style", drop=(), extra_last=(),
          mid_body=(), textbox=0, logo=False, strict=False, subheads=False, nosect=False, nopgsz=False, gutter=0,
          gutter_top=False, units_top=None, numpages_only=False, captions=True, abstract_both_front=True,
          fmts=("front", "main"), after_refs=(), refs_title=None, split_heading=False, toc_end_in_heading=False,
          tables_after_heading=False, last_body=(), refs_each=False, breaks=None):
    ar = lang == "ar"
    font = font or ("Simplified Arabic" if ar else "Times New Roman")
    size = size or (28 if ar else 24)
    line = line if line is not None else (360 if ar else 480)
    m = dict(top=1417, bottom=2126, left=1417, right=2268) if ar else dict(top=1417, bottom=2126, left=2268, right=1417)
    m.update(margins or {})
    front = FRONT_AR if front is None else front
    chapters = CHAPTERS_AR if chapters is None else chapters
    abstract_ar = abstract_ar if abstract_ar is not None else (
        "هدفت هذه الدراسة الاصطناعية إلى اختبار الأداة وشملت 120 مشاركاً، وأظهرت النتائج فرقاً دالاً بحجم أثر 0.45. "
        "واستخدمت الدراسة منهجاً وصفياً واستبانة، وأوصت بإجراء مزيد من الدراسات في السياقات المشابهة لهذه الدراسة.")
    abstract_en = abstract_en if abstract_en is not None else (
        "This synthetic study aimed to test the tool and included 120 participants, and the results showed a significant "
        "difference with an effect size of 0.45. It used a descriptive method and a questionnaire, and recommended further studies.")
    # direct=True: formatting on every run (the first tests). direct=False: none; Normal (+ docDefaults) decide.
    kw = dict(font=font, sz=size, line=line) if direct else dict(font=None, sz=None, line=None, theme_run=run_theme)
    hk = dict(font=font, sz=size + 4, bold=True, line=line) if direct else dict(font=None, sz=None, line=None)
    front_sect = _sect(fmt="arabicAbjad" if ar else "upperRoman", **m, footer=numbering, gutter=gutter, pgsz=not nopgsz)
    if units_top:
        front_sect = front_sect.replace(f'w:top="{m["top"]}"', f'w:top="{units_top}"')
    body = []

    def H(text, style="Heading1", **o):
        if text not in drop:
            body.append(_p(text, style, **{**hk, **o}))

    for h in front:
        H(h)
        if h not in drop:
            body.append(_p("(نص قصير)" if ar else "(short text)", **kw))
    if abstract_ar:
        H("المستخلص")
        body.append(_p(abstract_ar, **kw))
    if abstract_en:
        body.append(_p("Abstract", "Heading1", **({**hk, "font": "Times New Roman", "sz": 28} if direct else hk)))
        body.append(_p(abstract_en, **({**kw, "font": "Times New Roman", "sz": 24} if direct else kw)))
    H("فهرس المحتويات" if ar else "Table of contents")
    if toc_entries:
        entries = list(front[2:4]) + list(chapters) if toc != "style" else list(chapters)
        if toc == "style":
            body += [_p(c + " .... 5", "TOC1", toc=True, **kw) for c in entries]
        elif toc == "dots":  # typed by hand: dot leaders and a page number, Normal style, no tab
            body += [_p(f"{c} ........................ 7", **kw) for c in entries]
        elif toc in ("field", "field_open"):  # a real TOC field whose lines are in Normal style
            body.append('<w:p><w:r><w:fldChar w:fldCharType="begin"/></w:r><w:r><w:instrText> TOC \\o "1-3" \\h </w:instrText></w:r>'
                        '<w:r><w:fldChar w:fldCharType="separate"/></w:r><w:r><w:t>' + escape(entries[0]) + ' 7</w:t></w:r></w:p>')
            body += [_p(f"{c} 7", **kw) for c in entries[1:]]
            if not toc_end_in_heading and toc != "field_open":
                body.append('<w:p><w:r><w:fldChar w:fldCharType="end"/></w:r></w:p>')
        elif toc == "tab":  # a chapter-style line with a tab and a page number, no TOC style
            body += [_p(c + " 9", toc=True, **kw) for c in entries]
    if with_table:
        H("فهرس الجداول" if ar else "List of tables")
    body.append(_p("(نهاية التمهيد)" if ar else "(end of front matter)", sect=None if nosect else front_sect, **kw))
    if logo:
        body.insert(0, f"<w:p>{LOGO}</w:p>")
    first = True
    for c in chapters:
        if breaks == "br":
            body.append('<w:p><w:r><w:br w:type="page"/></w:r></w:p>')
        if split_heading and c.startswith("الفصل") and ":" in c:
            head, title = c.split(":", 1)
            H(head.strip())
            body.append(_p(title.strip(), **kw))
        elif toc_end_in_heading and first:
            body.append(_p(c, "Heading1", raw_after='<w:r><w:fldChar w:fldCharType="end"/></w:r>', **hk))
        else:
            H(c, **({"pbb": True} if breaks == "pbb" else {}))
        if first and subheads:
            body.append(_p("منهجية الدراسة", "Heading2", **hk))
            body.append(_p("نتائج الدراسات الاستطلاعية", "Heading2", **hk))
        if tables_after_heading:
            for _ in range(12):
                body.append("<w:tbl><w:tr><w:tc><w:p><w:r><w:t>خلية</w:t></w:r></w:p></w:tc></w:tr></w:tbl>")
        for i in range(reps):
            extra = _textbox(textbox) if (first and i == 0 and textbox) else ""
            body.append(_p((AR_BODY if ar else EN_BODY), raw_after=extra, **({**kw, "color": "FF0000"} if colored else kw)))
        if refs_each:
            H("References")
            body.append(_p("مرجع اصطناعي. (2020).", **kw))
        first = False
    for t in mid_body:
        body.insert(len(body) - 2, _p(t, **kw))
    for t in extra_last:
        body.append(_p(t, **kw))
    if with_table:
        cap = "جدول 1: بيانات اصطناعية" if captions else ""
        body.append("<w:tbl><w:tr><w:tc><w:p><w:r><w:t>خلية</w:t></w:r></w:p></w:tc></w:tr></w:tbl>")
        if cap:
            body.append(_p(cap, **kw))
    if references:
        H(refs_title or ("قائمة المصادر" if ar else "References"))
        body.append(_p("مرجع اصطناعي. (2020). عنوان اصطناعي.", **kw))
    for tt in after_refs:
        H(tt)
        body.append(_p("نص ملحق اصطناعي قصير.", **kw))
    final = "" if nosect else _sect(fmt="decimal", **m, footer=numbering, gutter=gutter, pgsz=not nopgsz)
    if gutter and not nosect:
        final = final
    d = normal or {}
    nf, ns, nl = d.get("font"), d.get("size"), d.get("line")
    nrpr = (f'<w:rFonts w:ascii="{nf}" w:hAnsi="{nf}" w:cs="{nf}"/>' if nf else "") + (f'<w:sz w:val="{ns}"/><w:szCs w:val="{ns}"/>' if ns else "")
    nppr = f'<w:spacing w:line="{nl}" w:lineRule="auto"/>' if nl else ""
    dd = defaults or {}
    df, ds, dl = dd.get("font", "Calibri"), dd.get("size", 22), dd.get("line", 276)
    doc = f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:document {NS}><w:body>{"".join(body)}{final}</w:body></w:document>'
    if strict:
        doc = doc.replace("http://schemas.openxmlformats.org/wordprocessingml/2006/main", "http://purl.oclc.org/ooxml/wordprocessingml/main")
    styles = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:styles {NS}><w:docDefaults><w:rPrDefault><w:rPr>'
              f'<w:rFonts w:ascii="{df}" w:hAnsi="{df}" w:cs="{df}"/><w:sz w:val="{ds}"/><w:szCs w:val="{ds}"/></w:rPr></w:rPrDefault>'
              f'<w:pPrDefault><w:pPr><w:spacing w:line="{dl}" w:lineRule="auto"/></w:pPr></w:pPrDefault></w:docDefaults>'
              f'<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/><w:pPr>{nppr}</w:pPr><w:rPr>{nrpr}</w:rPr></w:style>'
              '<w:style w:type="paragraph" w:styleId="Heading1"><w:name w:val="heading 1"/><w:basedOn w:val="Normal"/></w:style>'
              '<w:style w:type="paragraph" w:styleId="Heading2"><w:name w:val="heading 2"/><w:basedOn w:val="Normal"/></w:style>'
              '<w:style w:type="paragraph" w:styleId="TOC1"><w:name w:val="toc 1"/><w:basedOn w:val="Normal"/></w:style></w:styles>')
    instr = "NUMPAGES" if numpages_only else "PAGE"
    footer = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:ftr {NS}><w:p><w:r><w:fldChar w:fldCharType="begin"/></w:r>'
              f'<w:r><w:instrText> {instr} </w:instrText></w:r><w:r><w:fldChar w:fldCharType="end"/></w:r></w:p></w:ftr>')
    settings = f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:settings {NS}>{"<w:gutterAtTop/>" if gutter_top else ""}</w:settings>'
    ct = ('<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
          '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
          '<Default Extension="xml" ContentType="application/xml"/>'
          '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
          '<Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>'
          '<Override PartName="/word/footer1.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.footer+xml"/></Types>')
    rels = ('<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>')
    drels = ('<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
             '<Relationship Id="rId9" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/footer" Target="footer1.xml"/></Relationships>')
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", ct)
        z.writestr("_rels/.rels", rels)
        z.writestr("word/document.xml", doc)
        z.writestr("word/styles.xml", styles)
        z.writestr("word/settings.xml", settings)
        z.writestr("word/_rels/document.xml.rels", drels)
        if numbering:
            z.writestr("word/footer1.xml", footer)
    return path


def empty(path):
    """A Word file with no paragraphs at all."""
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", '<?xml version="1.0"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"/>')
        z.writestr("word/document.xml", f'<?xml version="1.0" encoding="UTF-8"?><w:document {NS}><w:body/></w:document>')
    return path
