#!/usr/bin/env python3
"""qual_exchange.py — move a qualitative codebook and coded data between the kit and QDA software.

The kit interoperates with QualCoder (LGPL-3.0) through file formats only: no QualCoder code is
used or copied. The codebook format is the REFI-QDA Codebook standard (.qdc, urn:QDA-XML:codebook:1.0),
which QualCoder, NVivo, ATLAS.ti and MAXQDA import.

  export-codebook  codebook CSV (code, definition, theme, include_when, exclude_when, example[, color])
                   -> REFI-QDA codebook .qdc. Themes become non-codable parent codes (QualCoder shows
                   them as categories); codes become codable child codes. GUIDs are derived from the
                   names (the same codebook always gets the same GUIDs). Arabic stays UTF-8.
                   --xsd Codebook.xsd validates the file against the official schema (needs lxml);
                   a structural check always runs.
  import-coded     QualCoder "Report codes" CSV export (columns File|Case, [Filename], Coder, Coded,
                   Id, Codename, Coded_Memo, Category..., [FileVar_/CaseVar_...], [Links])
                   -> code_frequencies.csv, theme_participant_matrix.csv and quotes.csv.
                   Quotes keep the participant pseudonym only: coder names, memos, file/case
                   variables and links are not copied (R9).
                   --approach reflexive: the matrix shows presence (✓), not counts, because
                   frequencies are not evidence of importance in reflexive thematic analysis.

  python3 qual_exchange.py export-codebook --in codebook.csv --out codebook.qdc [--xsd Codebook.xsd]
  python3 qual_exchange.py import-coded --in Report_codes.csv --out-dir qual_out [--approach codebook]
"""
import argparse
import csv
import io
import platform
import re
import sys
import uuid
from collections import Counter, OrderedDict, defaultdict
from pathlib import Path
from xml.etree import ElementTree as ET
for _stream in (sys.stdout, sys.stderr):  # UTF-8 output on Windows consoles and pipes (P-01)
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass

VERSION = "1.11.1"
NS = "urn:QDA-XML:codebook:1.0"
GUID_RX = re.compile(r"^([0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12})$|"
                     r"^(\{[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}\})$")
RGB_RX = re.compile(r"^#([A-Fa-f0-9]{6}|[A-Fa-f0-9]{3})$")
KIT_NS = uuid.UUID("6f1c3d2a-5b0e-4c1a-9f7e-2a3b4c5d6e7f")  # fixed namespace for name-derived GUIDs

HEADERS = {
    "code": ["code", "code_name", "codename", "الرمز", "الكود", "الترميز"],
    "definition": ["definition", "description", "التعريف", "الوصف"],
    "theme": ["theme", "parent_theme", "parent theme", "category", "الموضوع", "الثيمة", "الفئة", "الموضوع الرئيس"],
    "include_when": ["include_when", "include when", "inclusion", "يُدرج عندما", "يدرج عندما", "الإدراج"],
    "exclude_when": ["exclude_when", "exclude when", "exclusion", "يُستبعد عندما", "يستبعد عندما", "الاستبعاد"],
    "example": ["example", "example extract", "example_extract", "مثال", "مقتطف"],
    "color": ["color", "colour", "اللون"],
}
IDENT_RX = [("an e-mail address", re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")),
            ("a phone or ID number", re.compile(r"(?<!\d)(?:\+?\d[\d\s-]{6,}\d)(?!\d)"))]


def die(msg, code=2):
    print("STOP: " + msg, file=sys.stderr)
    sys.exit(code)


def read_csv_rows(path):
    p = Path(path)
    if not p.exists():
        die(f"file not found: {path}")
    raw = p.read_bytes()
    for enc in ("utf-8-sig", "cp1256"):
        try:
            text = raw.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    else:
        die(f"{p.name} is neither UTF-8 nor Windows-1256: save it as CSV UTF-8.")
    if enc == "cp1256" and broken_utf8(text):
        die(f"{p.name} looks like a UTF-8 file with a damaged byte (Arabic would be garbled): save it again as CSV UTF-8.")
    # Word's manual line break (\x0b), form feed and NEL become line breaks; other control characters are not
    # allowed in XML and are dropped (AB-08)
    text = re.sub(r"[\x0b\x0c\x85]", "\n", text)
    text = re.sub(r"[\x00-\x08\x0e-\x1f\x7f\ufffe\uffff\ud800-\udfff]", "", text)  # U+FFFE/U+FFFF: not XML (AE-07)
    head = text.split("\n", 1)[0]  # the header line decides the delimiter, not separators inside cells (AB-10)
    delim = ";" if head.count(";") > head.count(",") else ","
    # csv keeps line breaks inside quoted cells; str.splitlines() would also split on , , U+2028 (AA-13)
    return list(csv.reader(io.StringIO(text, newline=""), delimiter=delim))


def broken_utf8(text):
    """UTF-8 Arabic decoded as Windows-1256 shows as pairs starting with «ط» or «ظ» (AC-03)."""
    pairs = len(re.findall(r"[طظ][\u0600-\u06ff\u0080-\u00ff]", text))
    letters = len(re.findall(r"[\u0600-\u06ff]", text))
    return letters >= 6 and pairs * 2 >= letters * 0.6


def identifiers(text, in_label=False):
    """Labels of identifier-like strings in text (year ranges such as 2019-2020 are not counted)."""
    found = []
    for what, rx in IDENT_RX:
        hits = [m.group(0) for m in rx.finditer(text or "")]
        hits = [h for h in hits if not re.fullmatch(r"(?:19|20)\d\d\s?-\s?(?:19|20)\d\d", h.strip())
                and not (in_label and re.fullmatch(r"(?:19|20)\d\d-?(?:0[1-9]|1[0-2])-?(?:0[1-9]|[12]\d|3[01])", h.strip()))]
        # interview dates in file names are not identifiers (AB-09); in a quotation a date may be a birth date
        if hits:
            found.append(what)
    return found

# ---------------------------------------------------------------- export-codebook


def map_headers(head):
    norm = [h.strip().lower() for h in head]
    out = {}
    for key, names in HEADERS.items():
        for i, h in enumerate(norm):
            if h in [n.lower() for n in names]:
                out[key] = i
                break
    return out


def guid(*parts):
    return str(uuid.uuid5(KIT_NS, "".join(parts)))  # "/" could join two different paths alike (AA-15)


def build_codebook(rows):
    head, body = rows[0], rows[1:]
    col = map_headers(head)
    if "code" not in col:
        die("the codebook needs a 'code' column (also accepted: الرمز). Columns found: " + ", ".join(head))
    themes = OrderedDict()
    notes, seen, rows_of = [], Counter(), {}
    for n, r in enumerate(body, 2):
        get = (lambda k: (r[col[k]].strip() if k in col and col[k] < len(r) else ""))
        code = get("code")
        if not code:
            if any(x.strip() for x in r):
                notes.append(f"row {n}: no code name, skipped")
            continue
        theme = get("theme")
        desc = []
        for key, label in (("definition", ""), ("include_when", "Include when: "), ("exclude_when", "Exclude when: "),
                           ("example", "Example: ")):
            if get(key):
                desc.append(label + get(key))
        color = get("color")
        if color and not RGB_RX.match(color):
            notes.append(f"row {n}: colour '{color}' is not #RRGGBB, left out")
            color = ""
        for what in identifiers(" ".join(desc)):
            notes.append(f"row {n} ({code}): the definition/example contains what looks like {what}: remove it (R9)")
        seen[code] += 1
        rows_of.setdefault((theme, code), []).append(n)
        themes.setdefault(theme, []).append({"name": code, "desc": "\n".join(desc), "color": color})
    twice = [f"«{c}»" + (f" under «{t}»" if t else "") + f" (rows {', '.join(map(str, ns))})"
             for (t, c), ns in rows_of.items() if len(ns) > 1]
    if twice:
        die("the same code appears twice under one theme: " + "; ".join(twice[:10])
            + ". Merge the rows or rename one of them. Nothing was written.")
    dup = [c for c, k in seen.items() if k > 1]
    if dup:
        notes.append("code names used under more than one theme (kept apart; QualCoder may show them with a "
                     "suffix): " + ", ".join(dup))
    clash = [t for t in themes if t and t in seen]
    if clash:
        notes.append("names used both as a theme and as a code: " + ", ".join(clash))
    if not seen:
        die("no codes found in the codebook.")
    return themes, notes


def to_xml(themes):
    ET.register_namespace("", NS)
    root = ET.Element(f"{{{NS}}}CodeBook", {"origin": f"phd-research-kit {VERSION}"})
    codes = ET.SubElement(root, f"{{{NS}}}Codes")

    def add(parent, name, codable, desc="", color="", key=()):
        attrs = {"guid": guid(*key), "name": name, "isCodable": "true" if codable else "false"}
        if color:
            attrs["color"] = color
        el = ET.SubElement(parent, f"{{{NS}}}Code", attrs)
        if desc:
            ET.SubElement(el, f"{{{NS}}}Description").text = desc
        return el

    for theme, items in themes.items():
        parent = add(codes, theme, False, key=("theme", theme)) if theme else codes
        for c in items:
            add(parent, c["name"], True, c["desc"], c["color"], key=("code", theme, c["name"]))
    return root


def structure_check(path):
    """Checks the rules of Codebook.xsd that matter for import, without lxml."""
    probs = []
    try:
        root = ET.parse(path).getroot()
    except ET.ParseError as e:
        return [f"not well-formed XML: {e}"]
    if root.tag != f"{{{NS}}}CodeBook":
        probs.append(f"root element is {root.tag}, expected CodeBook in {NS}")
    kids = list(root)
    if not kids or kids[0].tag != f"{{{NS}}}Codes":
        probs.append("first child must be <Codes>")
    guids = Counter()
    for el in root.iter(f"{{{NS}}}Code"):
        g = el.get("guid", "")
        guids[g] += 1
        if not GUID_RX.match(g):
            probs.append(f"invalid guid '{g}'")
        if not el.get("name"):
            probs.append("a Code without a name")
        if el.get("isCodable") not in ("true", "false"):
            probs.append(f"isCodable missing or invalid on '{el.get('name')}'")
        if el.get("color") and not RGB_RX.match(el.get("color")):
            probs.append(f"invalid color on '{el.get('name')}'")
        order = [c.tag for c in el]
        if f"{{{NS}}}Description" in order and order.index(f"{{{NS}}}Description") != 0:
            probs.append(f"Description must come first in '{el.get('name')}'")
    if not guids:
        probs.append("no Code elements")
    probs += [f"duplicate guid {g}" for g, k in guids.items() if k > 1]
    return probs


def cmd_export(a):
    themes, notes = build_codebook(read_csv_rows(a.infile))
    root = to_xml(themes)
    ET.ElementTree(root).write(a.out, encoding="utf-8", xml_declaration=True)
    n_codes = sum(len(v) for v in themes.values())
    n_themes = sum(1 for t in themes if t)
    print(f"REFI-QDA codebook: {a.out} — {n_themes} theme(s) as non-codable parent codes, {n_codes} code(s); UTF-8.")
    for n in notes:
        print("  Note: " + n)
    probs = structure_check(a.out)
    print("  Structure check (Codebook.xsd rules): " + ("OK" if not probs else "FAILED — " + "; ".join(probs[:8])))
    if a.xsd and probs:
        print("  XSD validation: not run, because the structure check failed (AE-07).")
    elif a.xsd:
        try:
            from lxml import etree
        except ImportError:
            print("  XSD validation: skipped (lxml is not installed: pip install lxml)")
        else:
            if not Path(a.xsd).exists():
                die(f"schema not found: {a.xsd}")
            schema = etree.XMLSchema(etree.parse(a.xsd))
            doc = etree.parse(a.out)
            if schema.validate(doc):
                print(f"  XSD validation against {Path(a.xsd).name}: VALID")
            else:
                errs = "; ".join(str(e.message) for e in schema.error_log[:5])
                print(f"  XSD validation against {Path(a.xsd).name}: INVALID — {errs}")
                sys.exit(1)
    else:
        print("  XSD validation: not run (pass --xsd Codebook.xsd from the REFI-QDA standard to validate).")
    if probs:
        Path(a.out).unlink(missing_ok=True)
        print(f"  {a.out} was removed: a file that fails the structure check would not import cleanly.")
        sys.exit(1)
    print("  Import it in QualCoder: Project → Import codebook (also NVivo, ATLAS.ti, MAXQDA: REFI-QDA codebook).")

# ---------------------------------------------------------------- import-coded


def cmd_import(a):
    rows = read_csv_rows(a.infile)
    if len(rows) < 2:
        die(f"{a.infile} has no coded segments.")
    head = [h.strip() for h in rows[0]]
    need = ["Coded", "Codename"]
    miss = [c for c in need if c not in head]
    if miss or head[0] not in ("File", "Case"):
        die("this is not a QualCoder 'Report codes' CSV export (expected first column File or Case, and columns "
            "Coder, Coded, Id, Codename, Coded_Memo, Category...). Columns found: " + ", ".join(head[:12]))
    by_case = head[0] == "Case"
    i_code, i_text = head.index("Codename"), head.index("Coded")
    i_cat = [i for i, h in enumerate(head) if h == "Category"]
    dropped = [h for h in head if h in ("Coder", "Coded_Memo", "Links", "Filename") or h.startswith(("FileVar_", "CaseVar_"))]
    seg = []
    for r in rows[1:]:
        if not any(x.strip() for x in r):
            continue
        r = r + [""] * (len(head) - len(r))
        who = r[0].strip()
        if not by_case:
            who = re.sub(r"\.(txt|docx?|odt|pdf|rtf|md)$", "", who, flags=re.I)
        cats = [r[i].strip() for i in i_cat if r[i].strip()]
        theme = (cats[-1] if a.theme_level == "root" else cats[0]) if cats else "(no theme)"
        seg.append({"participant": who, "code": r[i_code].strip(), "theme": theme, "text": r[i_text]})
    labels = sorted({s["participant"] for s in seg})
    ident = [f"{x} ({' and '.join(identifiers(x, in_label=True))})" for x in labels if identifiers(x, in_label=True)]
    if ident:
        die(f"{len(ident)} participant label(s) contain an e-mail address or a phone/ID number: "
            + "; ".join(ident[:5]) + ". Rename the cases/files in QualCoder to pseudonyms (P01, م1) and export again. "
            "Nothing was written (R9).")
    parts = sorted({s["participant"] for s in seg}, key=lambda x: (re.sub(r"\d+", "", x), int(re.search(r"\d+", x).group()) if re.search(r"\d+", x) else 0, x))
    out = Path(a.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    reflexive = a.approach == "reflexive"

    freq = defaultdict(Counter)  # keyed by (theme, code): one name under two themes stays two codes (AA-16)
    for s in seg:
        freq[(s["theme"], s["code"])][s["participant"]] += 1
    with open(out / "code_frequencies.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["code", "theme", "participants_n", "segments_n"] + parts)
        for key in sorted(freq):
            w.writerow([key[1], key[0], len(freq[key]), sum(freq[key].values())] + [freq[key][p] or "" for p in parts])

    tm = defaultdict(Counter)
    for s in seg:
        tm[s["theme"]][s["participant"]] += 1
    with open(out / "theme_participant_matrix.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["theme"] + parts + ["participants_n"])
        for t in sorted(tm):
            cells = [("✓" if tm[t][p] else "") if reflexive else (tm[t][p] or "") for p in parts]
            w.writerow([t] + cells + [len(tm[t])])

    flagged = 0
    with open(out / "quotes.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["participant", "theme", "code", "quote", "identifier_check"])
        for s in seg:
            if s["text"] in ("image", "a/v"):
                continue
            idf = identifiers(s["text"])
            flagged += bool(idf)
            w.writerow([s["participant"], s["theme"], s["code"], s["text"],
                        ("CHECK: looks like " + " and ".join(idf)) if idf else ""])

    print(f"QualCoder coded-text export: {len(seg)} segment(s), {len(parts)} participant(s) "
          f"({'cases' if by_case else 'files'}), {len(freq)} code(s), {len(tm)} theme(s).")
    print(f"Written to {out}: code_frequencies.csv, theme_participant_matrix.csv, quotes.csv")
    print("\nTheme × participant (" + ("presence" if reflexive else "coded segments") + "):")
    width = max([len(t) for t in tm] + [5])
    print("  " + " " * width + "  " + "  ".join(p[:8] for p in parts))
    for t in sorted(tm):
        cells = [(("✓" if tm[t][p] else "·") if reflexive else str(tm[t][p] or "·")).rjust(min(8, len(p))) for p in parts]
        print(f"  {t.ljust(width)}  " + "  ".join(cells))
    if dropped:
        print(f"\nNot copied (R9): {', '.join(dict.fromkeys(dropped))}.")
    named = [p for p in parts if not re.search(r"\d", p)]
    if named:
        print(f"WARNING: {len(named)} participant label(s) are names, not codes: {', '.join(named[:6])}"
              f"{' …' if len(named) > 6 else ''}. If any is a real name, rename the cases/files in QualCoder "
              "(e.g. P01, م1) and export again before these files go anywhere (R9).")
    if flagged:
        print(f"WARNING: {flagged} quotation(s) contain what looks like an e-mail address or a phone/ID number "
              "(marked CHECK in quotes.csv): remove it before any quotation is used (R9).")
    if reflexive:
        print("Reflexive TA: counts are not evidence of a theme's importance; the matrix shows presence only.")
    else:
        print("Counts describe coding density, not importance; report them only where the approach uses them "
              "(codebook/framework analysis, content analysis).")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("export-codebook")
    s.add_argument("--in", dest="infile", required=True)
    s.add_argument("--out", default="codebook.qdc")
    s.add_argument("--xsd", help="path to the REFI-QDA Codebook.xsd, to validate the output (needs lxml)")
    s = sub.add_parser("import-coded")
    s.add_argument("--in", dest="infile", required=True, help="QualCoder Reports → Coding → export CSV")
    s.add_argument("--out-dir", default="qual_out")
    s.add_argument("--approach", choices=["codebook", "reflexive"], default="codebook")
    s.add_argument("--theme-level", choices=["root", "nearest"], default="root",
                   help="which QualCoder category counts as the theme when categories are nested")
    a = ap.parse_args()
    print(f"Environment: qual_exchange {VERSION}, Python {platform.python_version()}")
    if a.cmd == "export-codebook":
        if Path(a.out).resolve() == Path(a.infile).resolve():
            die("--out would overwrite the codebook CSV.")
        cmd_export(a)
    else:
        cmd_import(a)


if __name__ == "__main__":
    main()
