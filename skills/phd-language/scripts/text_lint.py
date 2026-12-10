#!/usr/bin/env python3
"""text_lint.py — terminology consistency and academic style checks (Arabic/English).

Usage:
  python3 text_lint.py terms chapter.docx [--glossary thesis-profile.md] [--variants variants.csv]
  python3 text_lint.py style chapter.docx [--lang ar|en|auto]
  python3 text_lint.py compare before.docx after.docx [--glossary thesis-profile.md]

terms: reports competing variants of the same concept, with counts and the
       paragraphs where each appears. Variant sets come from:
         - built-in common Arabic/English drift sets
         - --variants CSV: preferred,variant1|variant2|...
         - --glossary thesis-profile.md: rows of the "Glossary overrides" table are
           treated as preferred terms (reported if found alongside built-in variants)
style: long sentences, «يتم» passives, overused connectors, Eastern numerals,
       informal English, doubled words, plus the natural-style patterns of
       shared/natural-style.md (read from shared/natural-style-patterns.csv) and
       sentence/paragraph rhythm. A checklist for human editing. It gives no
       "human-likeness" or AI-detection score, by design (R10).
compare: meaning-preservation check after an edit. Every citation, number and
       glossary term in BEFORE must still be in AFTER; new numbers or citations
       in AFTER are flagged (nothing may be added that the student did not supply).
       Exit code 1 if anything was lost or added.
"""
import argparse
import csv
import re
import statistics
import sys
import zipfile
from collections import Counter
from pathlib import Path

PATTERNS_CSV = Path(__file__).resolve().parents[3] / "shared" / "natural-style-patterns.csv"

AR = "؀-ۿ"

BUILTIN_SETS = [
    ["الاستبانة", "الاستبيان"],
    ["أفراد العينة", "المشاركين", "المستجيبين", "المفحوصين"],
    ["الدراسات السابقة", "البحوث السابقة", "الأدبيات السابقة"],
    ["الذكاء الاصطناعي", "الذكاء الصناعي"],
    ["التغذية الراجعة", "التغذية المرتدة", "التغذية الارتدادية"],
    ["المتوسط الحسابي", "الوسط الحسابي"],
    ["المستخلص", "الملخص"],
    ["المعلمين", "المدرسين"],
    ["دالة إحصائياً", "ذات دلالة إحصائية", "دالة إحصائيا"],
    ["الإطار النظري", "الخلفية النظرية"],
    ["المنهج الوصفي", "الأسلوب الوصفي"],
    ["participants", "respondents", "research subjects"],
    ["questionnaire", "survey instrument"],
    ["pre-test", "pretest", "pre test"],
    ["post-test", "posttest", "post test"],
]


def read_text(path):
    p = Path(path)
    if p.suffix.lower() == ".docx":
        try:
            with zipfile.ZipFile(p) as z:
                xml = z.read("word/document.xml").decode("utf-8")
        except (zipfile.BadZipFile, KeyError):
            sys.exit(f"STOP: {p.name} is not a readable Word file (damaged, or not really .docx). Re-save it from Word, or save as .txt.")
        paras = ["".join(re.findall(r"<w:t(?:\s[^>]*)?>(.*?)</w:t>", para, re.S))
                 for para in re.findall(r"<w:p[ >].*?</w:p>", xml, re.S)]
        text = "\n".join(paras)
        for a, b in (("&amp;", "&"), ("&lt;", "<"), ("&gt;", ">"), ("&quot;", '"'), ("&apos;", "'")):
            text = text.replace(a, b)
        return text
    return p.read_text(encoding="utf-8-sig", errors="replace")


def norm(s):
    s = re.sub(r"[ً-ٰٟـ]", "", s)
    s = re.sub("[إأآٱ]", "ا", s).replace("ى", "ي")
    return s.lower()


def inflections(term):
    """Common number/case forms of the last word: ين/ون, ة→ات, +ات."""
    t = norm(term)
    forms = {t}
    if t.endswith("ين"):
        forms.add(t[:-2] + "ون")
    if t.endswith("ة"):
        forms.add(t[:-1] + "ات")
    elif re.search(f"[{AR}]$", t) and not t.endswith(("ون", "ين", "ات")):
        forms.add(t + "ات")
    if " " not in t and t.startswith("ال"):
        forms |= {f[2:] for f in list(forms)}
    return forms


def term_regex(term):
    if re.match(f"[{AR}]", term):
        alts = []
        for f in sorted(inflections(term), key=len, reverse=True):
            e = re.escape(f).replace(r"\ ", r"\s+")
            alts.append(e)
            if f.startswith("ال"):
                alts.append("لل" + re.escape(f[2:]).replace(r"\ ", r"\s+"))
        return re.compile(rf"(?<![{AR}])[وف]?[بكل]?(?:{'|'.join(alts)})(?![{AR}])")
    t = re.escape(norm(term)).replace(r"\ ", r"\s+")
    return re.compile(rf"\b{t}s?\b", re.I)


def load_sets(a):
    sets = [list(s) for s in BUILTIN_SETS]
    if a.variants:
        with open(a.variants, encoding="utf-8-sig") as fh:
            for row in csv.reader(fh):
                if len(row) >= 2 and row[0].strip():
                    sets.append([row[0].strip()] + [v.strip() for v in row[1].split("|") if v.strip()])
    preferred = set()
    if a.glossary:
        txt = Path(a.glossary).read_text(encoding="utf-8")
        sec = re.split(r"^##.*(glossary|مصطلحات).*$", txt, flags=re.I | re.M)
        body = sec[-1] if len(sec) > 1 else ""
        for line in body.splitlines():
            if line.startswith("##"):
                break
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if len(cells) >= 2 and cells[1] and not set(cells[1]) <= set("-: ") and cells[0].lower() != "english":
                preferred.add(norm(cells[1]))
                if len(cells) >= 3 and cells[2] and not set(cells[2]) <= set("-: "):
                    variants = [v.strip() for v in re.split(r"[،,;؛/|]", cells[2]) if v.strip()]
                    sets.append([cells[1]] + variants)
                elif not any(norm(cells[1]) in {norm(x) for x in st} for st in sets):
                    print(f"NOTE: glossary term «{cells[1]}» has no variants listed (add them in a third column to check them).")
    uniq, seen = [], set()
    for st in sets:
        members, mseen = [], set()
        for t in st:
            if norm(t) not in mseen:
                mseen.add(norm(t))
                members.append(t)
        key = frozenset(mseen)
        if len(members) > 1 and key not in seen:
            seen.add(key)
            uniq.append(members)
    return uniq, preferred


def cmd_terms(a):
    text = read_text(a.file)
    paras = [norm(p) for p in text.split("\n")]
    sets, preferred = load_sets(a)
    found_any = False
    print(f"File: {a.file} — {len(paras)} paragraphs\n")
    for s in sets:
        counts = {}
        for term in s:
            rx = term_regex(term)
            locs = [i + 1 for i, p in enumerate(paras) if rx.search(p)]
            n = sum(len(rx.findall(p)) for p in paras)
            if n:
                counts[term] = (n, locs)
        if len(counts) > 1:
            found_any = True
            pref = next((t for t in s if norm(t) in preferred), None)
            label = " (glossary)" if pref else " (most frequent — not set in glossary)"
            pref = pref or max(counts, key=lambda t: counts[t][0])
            print(f"● Competing variants — preferred: «{pref}»{label}")
            for t, (n, locs) in sorted(counts.items(), key=lambda kv: -kv[1][0]):
                where = ", ".join(map(str, locs[:6])) + (" …" if len(locs) > 6 else "")
                print(f"    {t}: {n} × (paragraphs {where})")
    if not found_any:
        print(f"No competing variants found among the {len(sets)} checked sets "
              f"({'; '.join(' / '.join(x) for x in sets[:6])} …). Terms outside these sets were not checked.")
    print("\nNote: some pairs are not always synonyms (e.g. «المستخلص/الملخص», «المعلمين/المدرسين» may be"
          " intended differently). Decide per context, then record the choice in the thesis-profile glossary.")


CONNECTORS_AR = ["حيث", "كما أن", "وبالتالي", "ومن ثم", "إضافة إلى ذلك", "علاوة على ذلك", "بالإضافة إلى", "وذلك"]
INFORMAL_EN = [("contractions (n't)", r"\b\w+n't\b"), ("contractions ('s)", r"\b(it|that|there|what)'s\b"),
               ("a lot of", r"\ba lot of\b"), ("really", r"\breally\b"), ("very", r"\bvery\b"),
               ("thing(s)", r"\bthings?\b"), ("big", r"\bbig\b"), ("get", r"\bget(s|ting)?\b"),
               ("kind of", r"\bkind of\b"), ("pretty", r"\bpretty\b"), ("nowadays", r"\bnowadays\b")]


def cmd_style(a):
    text = read_text(a.file)
    ar_chars = len(re.findall(f"[{AR}]", text))
    lat = len(re.findall(r"[A-Za-z]", text))
    lang = a.lang if a.lang != "auto" else ("ar" if ar_chars >= lat else "en")
    words = re.findall(rf"[{AR}A-Za-z0-9\-']+", text)
    nw = max(len(words), 1)
    print(f"File: {a.file} — language: {lang}, words: {len(words)}\n")

    sentences = [s.strip() for s in re.split(r"(?<=[.!?؟])\s+|\n+", text) if s.strip()]
    limit = 40 if lang == "ar" else 35
    long_s = [s for s in sentences if len(s.split()) > limit]
    lens = [len(s.split()) for s in sentences if len(s.split()) > 2]
    if lens:
        print(f"Sentences: {len(lens)}, mean length {sum(lens) / len(lens):.1f} words; "
              f"{len(long_s)} over {limit} words")
        for s in long_s[:5]:
            print(f"    - ({len(s.split())} words) {s[:110]}…")

    if lang == "ar":
        bare = re.sub(r"[\u064B-\u065F\u0670\u0640]", "", text)
        yatim = len(re.findall(r"(?<![" + AR + r"])[وف]?(?:س?[يت]تم|تمت|تم)(?![" + AR + r"])", bare))
        print(f"\n«تم/يتم/سيتم/تمت» constructions: {yatim} ({yatim / nw * 1000:.1f} per 1000 words) — prefer the passive/active verb (أُجريت، تُحسب)")
        print("\nConnector frequency (per 1000 words):")
        for c in CONNECTORS_AR:
            n = len(re.findall(rf"(?<![{AR}]){c}(?![{AR}])", text))
            if n:
                flag = "  ← overused" if n / nw * 1000 > 4 else ""
                print(f"    {c}: {n} ({n / nw * 1000:.1f}){flag}")
        qaama = len(re.findall(r"(?<![" + AR + r"])(قام|قامت|يقوم|تقوم)\s+\S*\s*ب", text))
        if qaama:
            print(f"\n«قام بـ» constructions: {qaama} — use the main verb directly")
        latin_comma = len(re.findall(rf"[{AR}]\s*,\s*[{AR}]", text))
        if latin_comma:
            print(f"Latin commas between Arabic words: {latin_comma} — use «،»")
    else:
        print("\nInformal / imprecise wording:")
        for label, pat in INFORMAL_EN:
            hits = re.findall(pat, text, re.I)
            if hits:
                print(f"    {label}: {len(hits)}")
        fp = len(re.findall(r"\b(I|we)\s+(think|believe|feel)\b", text, re.I))
        if fp:
            print(f"    'I/we think/believe/feel': {fp} — replace with evidence-based hedging")

    east = len(re.findall(r"[٠-٩۰-۹]", text))
    if east:
        print(f"\nEastern Arabic/Persian numerals found: {east} digits — convert to Western (0–9)")

    doubled = re.findall(rf"(?<![{AR}\w])([{AR}\w]+)\s+\1(?![{AR}\w])", text)
    doubled = [d for d in doubled if not d.isdigit()]
    if doubled:
        print(f"\nDoubled words: {', '.join(sorted(set(doubled))[:10])}")

    stop = set("في من على إلى أن عن مع هذا هذه التي الذي ما لا و the of and to in a is that for on with as by be are was this".split())
    content = [norm(w) for w in words if len(w) > 3 and norm(w) not in stop]
    common = Counter(content).most_common(8)
    print("\nMost repeated content words: " + ", ".join(f"{w} ({n})" for w, n in common))
    natural_style(text, lang, nw, sentences)


def unify(s):
    """Remove Arabic diacritics/tatweel and unify alef/ya forms (same length-insensitive normalisation for text and patterns)."""
    s = re.sub(r"[\u064B-\u065F\u0670\u0640]", "", s)
    return re.sub("[إأآٱ]", "ا", s).replace("ى", "ي")


def load_patterns():
    if not PATTERNS_CSV.exists():
        print(f"\n(Natural-style patterns not found at {PATTERNS_CSV}; skipped.)")
        return []
    out = []
    with open(PATTERNS_CSV, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            pat = unify(r["pattern"])
            if r["lang"] == "ar":
                pat = rf"(?<![{AR}])(?:[وف])?(?:{pat})"
            labels = {"ar": (r["label"], r["fix"]), "en": (r.get("label_en") or r["label"], r.get("fix_en") or r["fix"])}
            out.append((r["id"], r["lang"], re.compile(pat, re.I | re.M), labels))
    return out


def cv(xs):
    return statistics.pstdev(xs) / statistics.mean(xs) if len(xs) > 1 and statistics.mean(xs) else 0.0


def unify_map(s):
    """unify() plus a map from each normalised index back to the original index (for readable snippets)."""
    out, idx = [], []
    for i, ch in enumerate(s):
        if re.match(r"[\u064B-\u065F\u0670\u0640]", ch):
            continue
        out.append(unify(ch) or ch)
        idx.append(i)
    idx.append(len(s))
    return "".join(out), idx


def natural_style(text, lang, nw, sentences):
    raw = [p for p in text.split("\n") if p.strip()]
    paras = [unify(p) for p in raw]
    found = {}

    def para_lang(t):
        a_, l_ = len(re.findall(f"[{AR}]", t)), len(re.findall(r"[A-Za-z]", t))
        return "ar" if a_ >= l_ else "en"
    plangs = [para_lang(t) for t in raw]
    mixed = len(set(plangs)) > 1
    for pid, plang, rx, labels in load_patterns():
        for i, orig in enumerate(raw, 1):
            pl = plangs[i - 1]
            if plang not in (pl, "any"):
                continue
            label, fix = labels[pl if plang == "any" else plang]
            normed, idx = unify_map(orig)
            for m in rx.finditer(normed):
                rec = found.setdefault(pid + "|" + label, {"id": pid, "label": label, "fix": fix, "hits": []})
                a, b = idx[max(0, m.start() - 25)], idx[min(len(normed), m.end() + 25)]
                rec["hits"].append((i, orig[a:b].replace("\n", " ")))
    print("\n— Natural-style patterns (shared/natural-style.md) —")
    if mixed:
        print(f"    (mixed text: {plangs.count('ar')} Arabic and {plangs.count('en')} English paragraph(s), each checked with its own patterns)")
    if not found:
        print("    none found")
    total = 0
    for key in sorted(found, key=lambda k: (k[0], int(re.sub(r"\D", "", k.split("|")[0]) or 0), k)):
        rec = found[key]
        n = len(rec["hits"])
        total += n
        print(f"    {rec['id']} {rec['label']}: {n} ({n / nw * 1000:.1f} per 1000 words) → {rec['fix']}")
        for i, snip in rec["hits"][:3]:
            print(f"        ¶{i}: …{snip}…")
    lens = [len(s.split()) for s in sentences if len(s.split()) > 2]
    plens = [len(p.split()) for p in paras if len(p.split()) > 15]
    print("\n— Rhythm —")
    if len(lens) >= 8:
        c = cv(lens)
        flag = "  ← C1 monotonous: vary sentence length by purpose" if c < 0.25 else ""
        print(f"    sentence-length variation (CV): {c:.2f}{flag}")
    else:
        print("    sentence-length variation: too few sentences to judge")
    if len(plens) >= 6:
        c = cv(plens)
        flag = "  ← C5 uniform paragraphs: let length follow content" if c < 0.2 else ""
        print(f"    paragraph-length variation (CV): {c:.2f}{flag}")
    types = len({r["id"] for r in found.values()})
    print(f"\nNatural-style summary: {total} occurrence(s) of {types} pattern type(s). This is a style checklist "
          "for revision, judged in context; it is not an authorship or AI-detection score.")


# ---------------------------------------------------------------- compare (meaning preservation)

EAST = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹٫", "01234567890123456789.")
YEARISH = r"(?:\d{4}[a-z]?|n\.d\.|in press|forthcoming|د\.\s?ت|قيد النشر|تحت الطبع)"
PAREN_RX = re.compile(r"\(([^()]*?" + YEARISH + r"[^()]*?)\)", re.I)                 # (Author, 2020) / (الهنائي، قيد النشر)
NUMERIC_RX = re.compile(r"\[(\d+(?:\s*[-–,]\s*\d+)*)\]")                             # [3], [2–4], [1, 5]
NARR_RX = re.compile(r"([^\s()،,.;؛]+(?:\s+(?:and|&|و)\s*[^\s()،,.;؛]+)?(?:\s+(?:et al\.|وآخرون|وزملاؤه))?)\s*\((" + YEARISH
                     + r"(?:\s*[,،]\s*(?:p|pp|ص)\.?\s*[\d–-]+)?)\)", re.I)          # الهنائي (2021) / Smith et al. (2020)
STAT_RX = re.compile(r"(?<![A-Za-z\u0600-\u06FF])(M|SD|SE|t|F|r|R²|R2|p|d|g|n|N|α|β|η²|χ²|Mdn|IQR|م|ع|ن|ر|ت|ف)"
                     r"\s*(?:\([^)]*\))?\s*[=<>≤≥]\s*(-?\d*\.?\d+)")


def _prep(text):
    t = unify(text).translate(EAST)
    return re.sub(r"\s+", " ", t)


def citations(text):
    t = _prep(text)
    out = Counter()
    narrative_spans = []
    for m in NARR_RX.finditer(t):
        out[f"{m.group(1)} ({m.group(2)})".lower()] += 1
        narrative_spans.append((m.start(2) - 1, m.end()))
    for m in PAREN_RX.finditer(t):
        if any(a <= m.start() and m.end() <= b for a, b in narrative_spans):
            continue
        for part in re.split(r"[;؛]", m.group(1)):
            key = re.sub(r"\s+", " ", part).strip(" ،,").replace("،", ",").lower()
            if re.search(YEARISH, key, re.I):
                out[key] += 1
    for m in NUMERIC_RX.finditer(t):
        out["[" + re.sub(r"\s+", "", m.group(1)) + "]"] += 1
    return out


def numbers(text):
    t = _prep(text).replace("−", "-").replace("٪", "%")
    t = re.sub(r"(?<=\d),(?=\d{3}\b)", "", t)
    return Counter(m.group(0).replace(",", ".") for m in re.finditer(r"(?<![\w.])-?\d+(?:[.,]\d+)?%?", t))


AR_STAT_RX = re.compile(r"(المتوسط الحسابي|المتوسط|الوسط الحسابي|الانحراف المعياري|الانحراف|معامل الارتباط|معامل الثبات|"
                        r"قيمة ت|قيمة ف|مستوى الدلالة|حجم الاثر)\s*(?:[^\s\d]+\s+){0,2}?(?:=|:|بلغ|بلغت|قدره|قدرها|يساوي)?\s*"
                        r"[(\[]?\s*(-?\d*\.?\d+)")


def stat_pairs(text):
    t = _prep(text).replace("−", "-")
    out = Counter(f"{m.group(1)} = {m.group(2)}" for m in STAT_RX.finditer(t))
    out.update(f"{m.group(1)} = {m.group(2)}" for m in AR_STAT_RX.finditer(t))
    return out


def cmd_compare(a):
    before, after = read_text(a.file), read_text(a.other)
    problems = 0
    for name, fn in (("citations", citations), ("numbers", numbers), ("statistic–value pairs", stat_pairs)):
        b, f = fn(before), fn(after)
        lost, added = b - f, f - b
        print(f"{name}: before {sum(b.values())}, after {sum(f.values())}")
        if lost:
            problems += 1
            print(f"    LOST in the edited text: " + "; ".join(f"{k} ×{v}" for k, v in lost.most_common(15)))
        if added:
            problems += 1
            print(f"    ADDED in the edited text (not in the original — must come from the student): "
                  + "; ".join(f"{k} ×{v}" for k, v in added.most_common(15)))
    if a.glossary:
        terms = []
        for row in re.findall(r"^\|(.+)\|\s*$", Path(a.glossary).read_text(encoding="utf-8"), re.M):
            cells = [c.strip() for c in row.split("|")]
            if len(cells) >= 2 and cells[1] and not set(cells[1]) <= set("-: ") and re.search(f"[{AR}]", cells[1]):
                terms.append(cells[1])
        nb, na = unify(before), unify(after)
        for t in terms:
            cb, ca = len(re.findall(re.escape(unify(t)), nb)), len(re.findall(re.escape(unify(t)), na))
            if cb and ca < cb:
                problems += 1
                print(f"    glossary term «{t}»: {cb} → {ca} (replaced by a variant?)")
    print("\nNot checked by this tool: added interpretations or claims without numbers or citations, and changed hedges "
          "(e.g. «قد يُسهم» → «يُسهم»). Reread the edit sentence by sentence against the original for those.")
    if problems:
        print("\nMEANING-PRESERVATION CHECK: FAILED — restore what was lost, and remove anything added that the student did not supply.")
        sys.exit(1)
    print("\nMEANING-PRESERVATION CHECK: PASSED — every citation, number" + (" and glossary term" if a.glossary else "")
          + " of the original is present, and nothing was added.")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["terms", "style", "compare"])
    ap.add_argument("file")
    ap.add_argument("other", nargs="?", help="compare: the edited file")
    ap.add_argument("--glossary")
    ap.add_argument("--variants")
    ap.add_argument("--lang", choices=["ar", "en", "auto"], default="auto")
    a = ap.parse_args()
    files = [a.file] + ([a.other] if a.command == "compare" else [])
    if a.command == "compare" and not a.other:
        sys.exit("STOP: compare needs two files: the original and the edited version.")
    for f in files:
        if not Path(f).exists():
            sys.exit(f"File not found: {f}")
        if Path(f).suffix.lower() not in (".docx", ".txt", ".md"):
            sys.exit("Unsupported file type: use .docx, .txt or .md (convert PDFs to Word first).")
    {"terms": cmd_terms, "style": cmd_style, "compare": cmd_compare}[a.command](a)


if __name__ == "__main__":
    main()
