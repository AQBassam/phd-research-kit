#!/usr/bin/env python3
"""claim_ledger.py — the claim ledger: one row per checkable claim, shared by literature, writing and review.

  python3 claim_ledger.py init  --out claim_ledger.csv     # header only; never overwrites
  python3 claim_ledger.py check claim_ledger.csv           # the rules below

Exit code: 0 no errors (warnings and missing fields are still printed) · 1 a row breaks a rule · 2 STOP, not readable.
The script reads the file and reports. It never edits a row and never fills an empty cell. It cannot recognise
participants' names or quotations: someone has to read the cells for those (R9).

Columns
  claim_id              unique (C1, C2 …)
  location              chapter / section / paragraph
  claim                 the claim in the student's words (never raw participant text, R9)
  type                  number | attribution | fact | definition | result | interpretation
  source                the reference, or the analysis output a result comes from
  source_status         does the source exist: verified | unverified | output (the student's own analysis) | empty
  locator               page, paragraph, table
  verdict               does the source support the claim (fact-check-protocol.md §5), or empty = not checked
  evidence_note         short paraphrase of what the source says
  student_confirmation  starts with yes / نعم / ✓ (initials and a date may follow); by the student only (R11)
"""
import argparse
import csv
import io
import re
import sys
import unicodedata
for _stream in (sys.stdout, sys.stderr):  # UTF-8 output on Windows consoles and pipes (P-01)
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass
from collections import Counter
from pathlib import Path

VERSION = "1.14.0"
COLUMNS = ["claim_id", "location", "claim", "type", "source", "source_status", "locator", "verdict",
           "evidence_note", "student_confirmation"]
TYPES = ("number", "attribution", "fact", "definition", "result", "interpretation")
STATUSES = ("verified", "unverified", "output")
VERDICTS = {
    "supported": "مدعوم",
    "minor_distortion": "تحريف طفيف",
    "major_distortion": "تحريف جوهري",
    "not_in_source": "غير موجود في المصدر",
    "source_not_accessible": "تعذّر الوصول إلى المصدر",
    "source_not_found": "لم يُعثر على المصدر",
}
SHORT_LABELS = {"تعذر الوصول": "source_not_accessible"}
READ_THE_SOURCE = ("supported", "minor_distortion", "major_distortion", "not_in_source")  # need a source that exists
NEED_LOCATOR = ("supported", "minor_distortion", "major_distortion")
NOT_FROM_OUTPUT = ("attribution", "fact", "definition")  # the student's own analysis cannot support what others said

INVISIBLE = re.compile("[\u200b-\u200f\u202a-\u202e\u2060-\u2069\ufeff]")
MARKS = re.compile("[\u064b-\u0652\u0640]")  # Arabic diacritics and tatweel
# A cell made only of these words says nothing: «p. TBD», «ص غير معروفة», «not found», «citation needed — مرجع مطلوب».
PAGE_WORDS = "p pp pg page pages line lines para paragraph paragraphs ص صص صفحة الصفحة صفحات الصفحات سطر السطر الأسطر أسطر فقرة الفقرة"
PARTS = ("table tables figure figures fig chapter ch section sec جدول الجدول شكل الشكل فصل الفصل قسم القسم مبحث المبحث").split()
FILLER = {re.sub("[أإآ]", "ا", w) for w in (PAGE_WORDS + " " + " ".join(PARTS) + " " + """
    a d n/a n na no none not nil null tbd tba todo unknown missing pending later available found verified unverified citation needed
    source reference locator doi year url to be added check see number will add yet http https
    ناقص ناقصة غير معروف معروفة محدد محددة متوفر متوفرة متحقق منه لا يوجد توجد لم أجد يحدد تحدد بدون دون لاحقا يضاف تضاف سيضاف
    مرجع مصدر المصدر المرجع مطلوب موضع كذا بعد سأضيف سأضيفه سأضيفها أضيف""").split()}
UNRESOLVED = re.compile(r"^(?:missing|ناقصة?|tbd|unverified|not verified|citation needed|غير متحقق)(?!\w)")
URL = re.compile(r"https?://\S+", re.I)
NO_YEAR = re.compile(r"\(\s*[?؟]{2,}\s*\)")  # «Ali (????)»

# A closed form: guessing at initials or bare dates let «خطأ» and shifted text count as the student's yes.
YES = {"yes", "y", "ok", "okay", "confirmed", "approved", "agreed", "checked", "نعم", "تم", "تمت", "مؤكد", "اؤكد", "اكدت", "اوافق",
       "موافق", "موافقة", "صحيح", "راجعته", "راجعت", "قراته", "معتمد"}
BUT = re.compile(r"(?<!\w)[وب]?(?:but|except|not(?!\s+a\s+problem)|unsure|partly|partially|rejected|wrong|incorrect|لكن|الا|ليس(?!\s+(?:لدي|عندي|هناك))|ليست|جزئيا|الرفض|مرفوض|رفض الادعاء|رفضته|"
                 r"خطا|خاطئ|claude|perplexity|llm|chatgpt|gpt|gemini|copilot|deepseek|ai|كلود|جيميني|ت?شات|كوبايلوت|بيربلكسيتي|ديب\s?سيك|"
                 r"الذكاء الاصطناعي)(?!\w)")

EMAIL = re.compile(r"[\w.+-]+@(?:[\w-]+\.)+[^\W\d_]{2,}|\w\s*[\[(]\s*at\s*[\])]\s*[\w-]+\s*(?:\.|[\[(]\s*dot\s*[\])])\s*[a-z]{2,}", re.I)
IDENTIFIER = re.compile(r"https?://\S+|\b(?:doi:\s*)?10\.\d{4,}/\S+|\b(?:ISBN|ISSN|PMID|PMCID|PMC|OCLC)[\s:-]*[\d-]+[Xx]?", re.I)
COMPACT_DATE = re.compile(r"(?<!\d)20\d{2}(?:0[1-9]|1[0-2])(?:0[1-9]|[12]\d|3[01])(?!\d)")
LONG_NUMBER = re.compile(r"(?<!\d)(?<!\d[.,])(?<![\s=<>]\.)\d{8,}(?!\d|[.,]\d)")
WHATSAPP = re.compile(r"wa\.me/\+?\d", re.I)
PHONE = re.compile(r"(?<![\d.])(?:(?:\+|00)\d(?:[\s.()-]*\d){8,13}|968[\s-]*\d{4}[\s-]?\d{4}|05\d[\s-]?\d{3}[\s-]?\d{4})(?!\d)")
LOCAL_PHONE = re.compile(r"(?<!\d)(?<!\d[.,/-])(?<!\d{4}\s)([79]\d{3}|2[2-6]\d{2})(\s*[-–]\s*|\s)(\d{4})(?![\d-])(?!\s\d{4}(?!\d))")


def stop(msg):
    print(f"STOP: {msg}", file=sys.stderr)
    sys.exit(2)


def clean(value):
    return re.sub(r"\s+", " ", INVISIBLE.sub("", value or "")).strip()


def ascii_digits(value):
    return "".join(str(unicodedata.digit(c)) if c.isdigit() and not c.isascii() else c for c in value)


def plain(value):
    return re.sub("[أإآ]", "ا", MARKS.sub("", clean(value))).casefold()


def bracketed_gap(value):
    """«[missing: p 3]», «[ناقص]»"""
    inner = re.fullmatch(r"\[([^\[\]]*)\]", plain(value))
    return bool(inner and UNRESOLVED.match(inner.group(1).strip()))


def empty(value):
    """Nothing usable in the cell: blank, a placeholder, or only words that say it is still to be filled."""
    v = clean(value)
    if URL.search(v):  # a link is content, unless all that is said beside it is that the source is still to come
        rest = URL.sub(" ", v)
        return UNRESOLVED.match(plain(rest)) is not None and empty(rest)
    if bracketed_gap(v) or NO_YEAR.search(v):
        return True
    words = re.findall(r"n/a|[^\W_]+", re.sub("[أإآ]", "ا", MARKS.sub("", v)), re.I)
    lettered = any(w.casefold() in PARTS for w in words)  # «Section A», «Table N»
    filler = [not (lettered and w.casefold() in ("a", "d", "n")) and w.casefold() in FILLER or re.fullmatch("XX+|x{4,}|0+", w) is not None
              or w == "X" and (len(words) == 1 or v.startswith("["))
              for w in words]  # «p. xx» is page 20 and «p. X» page 10; «p. XX» is a gap
    if all(filler):
        return True
    numbers_left = all(f or w.isdigit() or lettered and len(w) == 1 for f, w in zip(filler, words))  # «p. 3?», «TBD (2020)»
    return numbers_left and (re.search(r"[?؟]", v) is not None or UNRESOLVED.match(plain(v)) is not None)


def key(value):
    return re.sub(r"[\s_-]+", "_", MARKS.sub("", clean(value)).casefold())


LABELS = {key(k): k for k in VERDICTS} | {key(ar): k for k, ar in VERDICTS.items()} | {
    key(ar): k for ar, k in SHORT_LABELS.items()}


def verdict_key(value):
    """The English key, from the key, the Arabic label or «English — Arabic»; "" = not checked; None = unknown."""
    found = {LABELS.get(key(part)) for part in re.split(r"\s*[—–/|]\s*", clean(value))}
    if len(found) == 1 and None not in found:  # before empty(): «not found» is also a filler phrase
        return found.pop()
    v = plain(value)  # only what plainly means «not checked»; «not found» or «verified» here is a mistake to report
    return "" if not re.search(r"\w", v) or v in ("n/a", "na", "pending", "missing", "not checked") or bracketed_gap(v) else None


def confirmation(value):
    """"" none · "yes" · "?" anything else: it is reported and never counted as the student's yes."""
    v = plain(value)
    words = re.findall(r"[^\W_]+", v)
    if re.match(r"[✓✔☑✅]", v) or words and (words[0] in YES or words[0] == "i" and words[1:2] in (["confirm"], ["agree"])):
        return "?" if BUT.search(v) else "yes"
    return "" if not words or bracketed_gap(value) else "?"


def looks_like_a_row(line, row_id, delimiter):
    """Is a line inside a quoted cell really a ledger row that an unclosed quote swallowed?"""
    cells = [clean(c) for c in line.split(delimiter)]
    if len(cells) > 5 and key(cells[3]) in TYPES and key(cells[5]) in STATUSES:
        return True
    if len(cells) < 3 or re.match(r"\s", line.split(delimiter)[1]):
        return False
    row_id = clean(row_id)
    if not re.search(r"\d", row_id):
        return False
    # the shape of this row's id: CH2-C01 → CH\d+-C\d+, C1a → C\d+[a-z], 2.1 → \d+\.\d+
    shape = "".join(r"\d+" if t.isdigit() else r"[^\W\d_]" if i and len(t) == 1 and t.isalpha() else re.escape(t)
                    for i, t in enumerate(re.findall(r"\d+|[^\W\d_]+|[\W_]", row_id)))
    an_id = re.compile(shape, re.I)
    if not an_id.fullmatch(cells[0]) or all(an_id.fullmatch(c) for c in cells):  # «C2,C3,C4» is a list of ids
        return False
    if re.match(r"[^\W\d_]", row_id):
        return not an_id.fullmatch(cells[1])
    if len(re.findall(r"[^\W\d_]{3,}", cells[2])) < 2:  # 12,45,0.03 and 3.2,0.5,ns are statistics; a claim is words
        return False
    if row_id.isdigit():  # 2,500,000 is a number
        return int(row_id) < int(cells[0]) <= int(row_id) + 50 and not re.match(r"\d{3}(?!\d)", cells[1])
    return True


def read(path):
    p = Path(path)
    if p.is_dir():
        stop(f"{p} is a folder, not a CSV file")
    if not p.is_file():
        stop(f"file not found: {p}")
    try:
        text = p.read_bytes().decode("utf-8-sig")
    except UnicodeDecodeError:
        stop(f"{p.name} is not UTF-8. In Excel: Save As → «CSV UTF-8 (Comma delimited)».")
    except OSError as e:
        stop(f"could not read {p}: {e.strerror or e}")
    text = re.sub(r"\A(?:[ \t]*(?:\r\n|\r|\n))+", "", text)
    text = re.sub(r"\Asep=.[ \t]*(?:\r\n|\r|\n)", "", text)  # a line Excel adds
    if not text.strip():
        stop(f"{p.name} is empty")
    head = re.split(r"[\r\n]", text, maxsplit=1)[0]
    delimiter = max(",;\t", key=head.count)  # Excel in some locales writes ';'
    csv.field_size_limit(10 ** 8)
    rows = []
    try:
        reader = csv.reader(io.StringIO(text, newline=""), delimiter=delimiter, strict=True)
        names = [clean(n).casefold() for n in next(reader)]
        lacking = [c for c in COLUMNS if c not in names]
        if len(lacking) == len(COLUMNS):
            stop(f"{p.name}: the first row must hold the column names in English: {', '.join(COLUMNS)}")
        if lacking:
            stop(f"{p.name} lacks the column(s): {', '.join(lacking)}")
        twice = sorted(n for n, c in Counter(names).items() if n and c > 1)
        if twice:
            stop(f"{p.name} has a column twice: {', '.join(twice)}")
        names = [n or f"unnamed column {i}" for i, n in enumerate(names, 1)]
        for cells in reader:
            if any(c.strip() for c in cells[len(names):]):
                stop(f"line {reader.line_num}: more cells than columns; a cell that contains «{delimiter}» needs quotes")
            last = cells[names.index("student_confirmation")] if len(cells) >= len(names) else ""
            if re.match(r"\s+\S", last) and confirmation(last) != "yes" and not re.match(r"\s", cells[names.index("claim")]):
                stop(f"line {reader.line_num}: student_confirmation starts with a space («{last.strip()}»): an unquoted "
                     "comma in an earlier cell has probably moved text into it; put that cell in quotes")
            row = dict(zip(names, [c.strip() for c in cells] + [""] * len(names)))
            if any(row.values()):
                rows.append(row)
            for c in cells:  # an unclosed quote can pair with a later one and swallow the rows between them
                if any(looks_like_a_row(line, cells[0], delimiter) for line in re.split(r"[\r\n]+", c)[1:]):
                    stop(f"line {reader.line_num}: a cell holds what looks like another row; check for an unclosed quote")
    except csv.Error as e:
        stop(f"{p.name} is not a readable CSV near line {reader.line_num} ({e}); check for an unclosed quote")
    return rows


def personal_data(value):
    """("error" | "warning", what) for contact details in a cell, else None."""
    v = ascii_digits(clean(value))
    if EMAIL.search(v):
        return "error", "an e-mail address"
    whatsapp = WHATSAPP.search(v)
    v = COMPACT_DATE.sub(" ", IDENTIFIER.sub(" ", v))
    # «+1.25 (0.30) 4.17» are coefficients: a phone has no lone digit before a decimal point after its country code
    phone = any(not re.search(r"(?<![\d+])\d\.\d", m.group()) for m in PHONE.finditer(v))
    if whatsapp or phone or any(re.search(r"[-–]", sep) is None or not 0 < int(b) - int(a) < 1000  # 7123-7130 is a page range
           for a, sep, b in LOCAL_PHONE.findall(v)):
        return "warning", "what looks like a phone number"
    if LONG_NUMBER.search(v):
        return "warning", "a number of 8 digits or more, which may be a phone or ID"
    return None


def check(rows):
    errors, warnings, gaps = [], [], []
    same = lambda v: re.sub(r"\s", "", ascii_digits(clean(v))).casefold()  # C1, c1, «C 1» and C١ are one id
    ids = Counter(same(r["claim_id"]) for r in rows if not empty(r["claim_id"]))
    reported = set()
    for n, r in enumerate(rows, 1):
        who = clean(r["claim_id"]) or f"row {n}"
        if empty(r["claim_id"]):
            errors.append(f"row {n}: claim_id is empty")
        elif ids[same(r["claim_id"])] > 1 and same(r["claim_id"]) not in reported:
            reported.add(same(r["claim_id"]))
            errors.append(f"{who}: duplicate claim_id")
        if empty(r["claim"]):
            errors.append(f"{who}: claim is empty")
        kind, verdict = key(r["type"]), verdict_key(r["verdict"])
        status = key(r["source_status"])
        if status not in STATUSES and empty(r["source_status"]):  # known values first: «unverified» is also a filler word
            status = ""
        if kind not in TYPES:
            errors.append(f"{who}: unknown type «{r['type']}» (one of: {', '.join(TYPES)})")
        if status and status not in STATUSES:
            errors.append(f"{who}: unknown source_status «{r['source_status']}» (one of: {', '.join(STATUSES)})")
        if status == "output" and kind in NOT_FROM_OUTPUT:
            errors.append(f"{who}: source_status output is the student's own analysis; it cannot be the source of a "
                          f"claim of type {kind}")
        if verdict is None:
            errors.append(f"{who}: unknown verdict «{r['verdict']}» (one of: {', '.join(VERDICTS)}, or empty)")
        elif verdict and kind == "interpretation":
            errors.append(f"{who}: an interpretation is the student's own view and takes no verdict")
        if verdict and empty(r["source"]):
            errors.append(f"{who}: verdict «{verdict}» with no source")
        if verdict in READ_THE_SOURCE and status not in ("verified", "output"):
            errors.append(f"{who}: verdict «{verdict}» needs source_status verified or output")
        if verdict == "source_not_found" and status in ("verified", "output"):
            errors.append(f"{who}: verdict «source_not_found» contradicts source_status {status}")
        if verdict in NEED_LOCATOR and empty(r["locator"]):
            errors.append(f"{who}: verdict «{verdict}» with no locator")
        for col, value in r.items():
            found = personal_data(value)
            if found:
                (errors if found[0] == "error" else warnings).append(
                    f"{who}: {found[1]} in «{col}»; no participant or personal data in the ledger (R9)")
        if confirmation(r["student_confirmation"]) == "?":
            warnings.append(f"{who}: student_confirmation «{r['student_confirmation']}» is not counted: the student starts it "
                            "with yes / نعم / ✓ (R11). A comma in a cell with no quotes can also push text into this column")
        if kind != "interpretation":
            lacking = [c for c in ("source", "source_status", "locator")
                       if (not status if c == "source_status" else empty(r[c]))]
            if lacking:
                gaps.append(f"{who}: {', '.join(lacking)}")
    return errors, warnings, gaps


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    i = sub.add_parser("init")
    i.add_argument("--out", default="claim_ledger.csv")
    c = sub.add_parser("check")
    c.add_argument("file")
    a = ap.parse_args()
    print(f"Environment: claim_ledger {VERSION}")
    if a.cmd == "init":
        out = Path(a.out)
        try:
            with open(out, "x", encoding="utf-8-sig", newline="") as fh:  # BOM: Excel reads Arabic correctly
                csv.writer(fh).writerow(COLUMNS)
        except FileExistsError:
            stop(f"{out} already exists; it is not overwritten")
        except OSError as e:
            stop(f"could not write {out}: {e.strerror or e}")
        print(f"Created {out} (header only)")
        return 0
    rows = read(a.file)
    errors, warnings, gaps = check(rows)
    verdicts = Counter(verdict_key(r["verdict"]) for r in rows if verdict_key(r["verdict"]))
    checkable = [r for r in rows if key(r["type"]) != "interpretation"]
    unchecked = sum(1 for r in checkable if verdict_key(r["verdict"]) == "")
    print(f"Claims: {len(rows)} · checkable: {len(checkable)} · not checked: {unchecked}"
          f" · not confirmed by the student: {sum(1 for r in rows if confirmation(r['student_confirmation']) != 'yes')}")
    for k, n in sorted(verdicts.items()):
        print(f"  {k} ({VERDICTS[k]}): {n}")
    for label, items in (("ERROR", errors), ("WARNING", warnings), ("MISSING", gaps)):
        for item in items:
            print(f"{label} {item}")
    print("Not checked by this script: participants' names and quotations. Read the cells for them (R9).")
    print(f"Result: {len(errors)} error(s), {len(warnings)} warning(s), {len(gaps)} row(s) with missing fields")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
