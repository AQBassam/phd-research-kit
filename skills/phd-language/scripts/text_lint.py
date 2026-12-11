#!/usr/bin/env python3
"""text_lint.py — terminology consistency and academic style checks (Arabic/English).

Usage:
  python3 text_lint.py terms chapter.docx [--glossary thesis-profile.md] [--variants variants.csv] [--morph camel]
  python3 text_lint.py style chapter.docx [--lang ar|en|auto]
  python3 text_lint.py compare before.docx after.docx [--glossary thesis-profile.md]
  python3 text_lint.py claims chapter.docx --design correlational
  python3 text_lint.py xref thesis.docx

terms: reports competing variants of the same concept, with counts and the
       paragraphs where each appears. Variant sets come from:
         - built-in common Arabic/English drift sets
         - --variants CSV: preferred,variant1|variant2|...
         - --glossary thesis-profile.md: rows of the "Glossary overrides" table are
           treated as preferred terms (reported if found alongside built-in variants)
       --morph camel: when CAMeL Tools (MIT, NYU Abu Dhabi) and its light data are installed,
           Arabic tokens are also matched by lemma, so inflected forms beyond the built-in
           suffix rules are found (duals, attached pronouns). Without it, one line says the
           built-in rules were used and the check continues.
style: long sentences, «يتم» passives, overused connectors, Eastern numerals,
       informal English, doubled words, plus the natural-style patterns of
       shared/natural-style.md (read from shared/natural-style-patterns.csv) and
       sentence/paragraph rhythm. A checklist for human editing. It gives no
       "human-likeness" or AI-detection score, by design (R10).
compare: meaning-preservation check after an edit. Every citation, number and
       glossary term in BEFORE must still be in AFTER; new numbers or citations
       in AFTER are flagged (nothing may be added that the student did not supply).
       Exit code 1 if anything was lost or added, or if causal/over-claiming wording was added;
       removed hedges are listed for checking.
claims: claim strength vs design (shared/claim-strength.md): causal verbs under a non-causal
       design, over-claiming words, "significant" without a nearby test.
xref:  tables and figures: numbering gaps/duplicates/order, captions never cited in the text,
       citations of tables/figures that have no caption. Exit code 1 on problems.
"""
import argparse
import csv
import os
import re
import statistics
import sys
for _stream in (sys.stdout, sys.stderr):  # UTF-8 output on Windows consoles and pipes (P-01)
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass
import zipfile
from collections import Counter
from pathlib import Path

PATTERNS_CSV = Path(__file__).resolve().parents[3] / "shared" / "natural-style-patterns.csv"

AR = "؀-؋؍-ؚ؜-؞ؠ-ٟٮ-ۓە-ۿ"  # Arabic letters and marks, not «، ؛ ؟ ٪ ۔» or Arabic-Indic digits (AA-17)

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


NOMINAL = {"noun", "noun_prop", "noun_quant", "noun_num", "adj", "adj_comp", "adj_num"}


def camel_matcher():
    """(lemmas(token) -> set, normaliser) from CAMeL Tools, or (None, reason) if it cannot be used."""
    if os.environ.get("PHDKIT_DISABLE_CAMEL"):
        return None, "disabled for this run"
    try:
        from camel_tools.morphology.analyzer import Analyzer
        from camel_tools.morphology.database import MorphologyDB
        from camel_tools.utils.dediac import dediac_ar
        from camel_tools.utils.normalize import normalize_alef_ar, normalize_alef_maksura_ar, normalize_teh_marbuta_ar
    except ImportError:
        return None, "camel_tools is not installed (pip install camel-tools)"
    try:
        analyzer = Analyzer(MorphologyDB.builtin_db())
    except Exception as e:  # data not downloaded, or a broken install
        return None, f"its data is not installed ({type(e).__name__}; run: camel_data -i light)"

    def nz(x):
        return normalize_teh_marbuta_ar(normalize_alef_maksura_ar(normalize_alef_ar(dediac_ar(x))))
    cache = {}

    def lemmas(tok):
        if tok not in cache:
            cache[tok] = {nz(an["lex"]) for an in analyzer.analyze(tok) if an.get("lex") and an.get("pos") in NOMINAL}
        return cache[tok]
    return lemmas, nz


def lemma_hits(term, para_tokens, lemmas):
    """Number of places where the term's words appear in sequence, matched by lemma; and the surface forms."""
    words = re.findall(f"[{AR}]+", term)
    want = [lemmas(w) for w in words]
    if not words or not all(want):
        return 0, []
    n, forms, k = 0, [], len(words)
    for i in range(len(para_tokens) - k + 1):
        win = para_tokens[i:i + k]
        if all(lemmas(t) & w for t, w in zip(win, want)):
            n += 1
            forms.append(" ".join(win))
    return n, forms


def cmd_terms(a):
    text = read_text(a.file)
    paras = [norm(p) for p in text.split("\n")]
    sets, preferred = load_sets(a)
    found_any = False
    lemmas = None
    if a.morph == "camel":
        lemmas, why = camel_matcher()
        if lemmas is None:
            print(f"Morphology: CAMeL Tools not used — {why}. The built-in suffix rules were used.")
        else:
            print("Morphology: CAMeL Tools lemma matching is on (in addition to the built-in suffix rules).")
            raw_tokens = [re.findall(f"[{AR}]+", p) for p in text.split("\n")]
    print(f"File: {a.file} — {len(paras)} paragraphs\n")
    for s in sets:
        counts = {}
        for term in s:
            rx = term_regex(term)
            per = [len(rx.findall(p)) for p in paras]
            extra = []
            if lemmas and re.search(f"[{AR}]", term):
                for i, toks in enumerate(raw_tokens):
                    k, forms = lemma_hits(term, toks, lemmas)
                    if k > per[i]:
                        extra += [f for f in forms if not rx.search(norm(f))]
                        per[i] = k
            locs = [i + 1 for i, k in enumerate(per) if k]
            n = sum(per)
            if n:
                counts[term] = (n, locs, sorted(set(extra)))
        if len(counts) > 1:
            found_any = True
            pref = next((t for t in s if norm(t) in preferred), None)
            label = " (glossary)" if pref else " (most frequent — not set in glossary)"
            pref = pref or max(counts, key=lambda t: counts[t][0])
            print(f"● Competing variants — preferred: «{pref}»{label}")
            for t, (n, locs, extra) in sorted(counts.items(), key=lambda kv: -kv[1][0]):
                where = ", ".join(map(str, locs[:6])) + (" …" if len(locs) > 6 else "")
                print(f"    {t}: {n} × (paragraphs {where})")
                if extra:
                    print(f"      + forms found by lemma (CAMeL): {'، '.join(extra[:8])}")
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
    # a number is one word in either digit system: 3.5 and ٣٫٥ alike (AB-11, AC-04)
    words = re.findall(rf"(?:[{AR}A-Za-z0-9٠-٩۰-۹\-']|(?<=[0-9٠-٩۰-۹])[.٫](?=[0-9٠-٩۰-۹]))+", text)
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
    HEDGES = [("قد + فعل", r"(?<![\u0600-\u06FF])قد\s+[يتنأ]"), ("ربما", r"(?<![\u0600-\u06FF])ربما"), ("يرجح", r"[يت]رجح"),
              ("يحتمل", r"[يت]حتمل"), ("يبدو", r"(?<![\u0600-\u06FF])[يت]بدو"), ("تشير/يشير إلى", r"[يت]شير\s+(?:النتائج\s+)?إلى"),
              ("لعل", r"(?<![\u0600-\u06FF])لعل"), ("may/might/could", r"\b(?:may(?!\s+\d)|might|could)\b"),
              ("suggest(s)", r"\bsuggests?\b"), ("appear(s)", r"\bappears?\b"), ("likely/possibly/perhaps", r"\b(?:likely|possibly|perhaps)\b")]
    nb, na = unify(before), unify(after)
    lost_h = []
    for label, rx in HEDGES:
        cb, ca = len(re.findall(unify(rx), nb, re.I)), len(re.findall(unify(rx), na, re.I))
        if ca < cb:
            lost_h.append(f"{label} {cb} → {ca}")
    if lost_h:
        print("hedges: CHECK — fewer hedges after the edit (" + "; ".join(lost_h) + "). Removing a stacked hedge is fine "
              "(natural-style B11); removing the only hedge on an interpretation raises the claim (claim-strength.md §1, rule 4).")
    def strong_phrases(t):
        c = Counter()
        for rx in (CAUSAL_AR, CAUSAL_EN, OVER_AR, OVER_EN, r"\bowing to\b|\bas a result of\b"):
            for m in re.finditer(unify(rx), t, re.I):
                k = re.sub(r"\s+", " ", m.group(0).lower().strip())
                k = re.sub(r"^(?:[وف])(?=[يتأ])", "", k)
                if k in ("due to", "because of", "owing to", "as a result of"):
                    k = "because-of"
                k = re.sub(r"^(?:يؤدي|تؤدي|أدى|أدت|يؤديان|ادى|ادت)\b.*", "يؤدي…إلى", k)
                k = re.sub(r"^(?:the )?(?:effect|impact|influence) of .*", "effect of … on", k)
                k = re.sub(r"^ha(?:s|d|ve) an? .*", "effect of … on", k)
                for stem, forms in (("lead to", r"leads? to|led to"), ("cause", r"causes?|caused"), ("result in", r"results? in|resulted in"),
                                    ("improve", r"improves?|improved"), ("increase", r"increases?|increased"),
                                    ("reduce", r"reduces?|reduced"), ("boost", r"boosts?"), ("prove", r"proves?|proved|proven")):
                    if re.fullmatch(forms, k):
                        k = stem
                k = re.sub(r"^[وفل]?س?(?:يؤدي|تؤدي|ادى|ادت|يؤديان)\b.*", "يؤدي…إلى", k)
                k = re.sub(r"^(?:[وفب]?ال)?(?:اثر|تاثير) .*", "أثر … في", k)
                c[k] += 1
        return c
    added = strong_phrases(na) - strong_phrases(nb)
    if added:
        problems += 1
        print("    STRONGER WORDING ADDED: " + "; ".join(f"«{k}» +{v}" for k, v in added.items())
              + " (claim-strength.md). An edit must not raise a claim's strength.")
    print("\nNot checked by this tool: added interpretations or claims without numbers, citations or causal wording. "
          "Reread the edit sentence by sentence against the original for those.")
    if problems:
        print("\nMEANING-PRESERVATION CHECK: FAILED — restore what was lost, and remove anything added that the student did not supply.")
        sys.exit(1)
    print("\nMEANING-PRESERVATION CHECK: PASSED — every citation, number" + (" and glossary term" if a.glossary else "")
          + " of the original is present, and nothing was added.")



# ---------------------------------------------------------------- claims (claim strength vs design)

NONCAUSAL_DESIGNS = {"descriptive", "correlational", "comparative", "causal-comparative", "cross-sectional",
                     "qualitative", "survey", "mixed"}
CAUSAL_DESIGNS = {"experimental", "quasi-experimental"}
DESIGN_ALIASES = {
    "وصفي": "descriptive", "وصفي مسحي": "survey", "مسحي": "survey", "ارتباطي": "correlational",
    "وصفي ارتباطي": "correlational", "مقارن": "comparative", "سببي مقارن": "causal-comparative",
    "علي مقارن": "causal-comparative", "مستعرض": "cross-sectional", "نوعي": "qualitative", "كيفي": "qualitative",
    "مختلط": "mixed", "تجريبي": "experimental", "شبه تجريبي": "quasi-experimental",
    "correlation": "correlational", "descriptive-correlational": "correlational", "ex post facto": "causal-comparative",
    "quasi experimental": "quasi-experimental", "quasi": "quasi-experimental", "experiment": "experimental",
    "mixed methods": "mixed", "mixed-methods": "mixed", "cross sectional": "cross-sectional",
}
AR_START = r"(?<![؀-ۿ])"
CAUSAL_AR = (AR_START + r"(?:[وفل])?س?(?:يؤدي|تؤدي|أدى|أدت|يؤديان)(?:\s+[^\s.،؟]+){0,4}?\s+إلى(?!\s+(?:المدرسة|المدارس|الطريق|المنزل|مكان|موقع))|"
             + AR_START + r"(?:[وفل])?س?(?:يسبب|تسبب|سببت)(?![؀-ۿ])|"
             + AR_START + r"(?:[وفبل]|لل|[وفبل]?ال)?(?:أثر|تأثير)\s+[^\s.،؟]+\s+(?:في|على)|"
             + AR_START + r"(?:[وفل])?س?(?:يحسن|تحسن|يرفع|ترفع|يزيد|تزيد|يخفض|تخفض)\s+(?:من\s+)?(?:مستوى|درجة|قدرة|أداء|التحصيل)|"
             + AR_START + r"(?:[وف])?نتيجة\s+ل(?!ذلك|هذا)[؀-ۿ]|" + AR_START + r"(?:[وف])?بفضل")
CAUSAL_EN = (r"\b(?:causes?|caused|leads? to|led to|(?<!the )(?<!our )(?<!study )results? in(?! (?:table|figure|chapter|section|turn|the (?:table|figure|appendix)|schools?))|"
             r"resulted in|(?:the )?(?:effect|impact|influence) of [\w\s-]{1,40}? on|ha(?:s|d|ve) an? (?:\w+ )?(?:effect|impact|influence) on|"
             r"improves?|improved|boosts?|(?:due to|because of)(?! (?:missing|attrition|incomplete|rounding|space|time constraints|time limits|the (?:small|limited)))|"
             r"(?:increases?|increased|reduces?|reduced)(?! (?:from|between|over) (?:19|20)\d\d)(?! from \d))\b")
OVER_AR = (r"(?:أثبتت|أثبت|يثبت|تثبت|برهنت|برهن)(?![؀-ۿ])|بشكل\s+قاطع|بما\s+لا\s+يدع\s+مجالا\s+للشك|حتما(?![؀-ۿ])|"
           r"(?:جميع|كل)\s+(?:المعلمين|الطلبة|الطلاب|المشاركين|أفراد\s+العينة)\s+(?:يرون|يؤكدون|يمتلكون|يفتقرون)")
OVER_EN = r"\b(?:proves?|proved|proven|conclusively|undoubtedly|unequivocally|clearly demonstrates?|beyond (?:any )?doubt)\b"
SIG_AR = r"(?:دال(?:ة)?\s+إحصائيا|ذات\s+دلالة\s+إحصائية|فروق?\s+جوهرية)"
SIG_EN = r"\bsignificant(?:ly)?\b"
TEST_NEAR = (r"(?:\bp\s*[<=>≤≥]|\bt\s*\(|\bF\s*\(|\bχ²|\bchi-?square|\bz\s*=|\br\s*\(|\bU\s*=|\bH\s*\(|\bβ\s*=|\bb\s*=|"
             r"\bα\s*=|مستوى\s+(?:الدلالة|دلالة)|عند\s+مستوى|قيمة\s+(?:ت|ف|كاي)|(?<![؀-ۿ])(?:ت|ف|ر|كا2?|د)\s*(?:\(\s*[\d٠-٩]+\s*\)\s*)?=\s*-?[\d٠-٩.٫]|\(\s*\d+\s*\)\s*=\s*-?\d)")


def normalise_design(d):
    d = re.sub(r"\s+", " ", unify((d or "").strip().lower())).replace("_", "-")
    d = re.sub(r"^(?:ال)?منهج\s+(?:ال)?", "", d)
    words = " ".join(re.sub(r"^ال", "", w) for w in d.split())
    for cand in (d, words):
        if cand in NONCAUSAL_DESIGNS or cand in CAUSAL_DESIGNS:
            return cand
        for k, v in DESIGN_ALIASES.items():
            if cand == unify(k):
                return v
    return None


def cmd_claims(a):
    text = read_text(a.file)
    raw = [p for p in text.split("\n") if p.strip()]
    rules = []
    design = ""
    if a.design:
        design = normalise_design(a.design)
        if not design:
            sys.exit(f"STOP: unknown --design '{a.design}'. Use one of: " + ", ".join(sorted(NONCAUSAL_DESIGNS | CAUSAL_DESIGNS))
                     + " (Arabic names such as «وصفي ارتباطي»، «سببي مقارن»، «شبه تجريبي» are also accepted).")
    if design in NONCAUSAL_DESIGNS:
        rules += [("causal-under-noncausal-design", CAUSAL_AR, CAUSAL_EN,
                   f"causal verb but the design is '{design}': use association («يرتبط بـ», \"is associated with\") "
                   "unless this sentence reports another study's experimental finding (claim-strength.md §1)")]
    elif not design:
        print("Note: no --design given; causal-language check skipped. Use --design descriptive|correlational|comparative|"
              "qualitative|mixed|quasi-experimental|experimental.")
    rules += [("over-claiming", OVER_AR, OVER_EN, "empirical research does not prove: «أظهرت/تشير إلى» + the result (claim-strength.md §2)")]
    found = Counter()
    print(f"File: {a.file} — design: {design or 'not given'}\n")
    for i, para in enumerate(raw, 1):
        for s_orig in re.split(r"(?<=[.!?؟])\s+", para):
            s_norm, idx = unify_map(s_orig)
            snip = lambda m: s_orig[idx[max(0, m.start() - 30)]: idx[min(len(s_norm), m.end() + 40)]]
            for name, rx_ar, rx_en, fix in rules:
                hit = None
                for rx in (rx_ar, rx_en):
                    for m in re.finditer(unify(rx), s_norm, re.I):
                        o = s_orig[idx[m.start()]: idx[min(len(s_norm), m.end())]]
                        if re.match(r"\W*(?:[وفب]?ال)?[وف]?إثر", o):   # «على إثر» = following, not «أثر» = effect
                            continue
                        hit = m
                        break
                    if hit:
                        break
                if hit:
                    found[name] += 1
                    print(f"  [{name}] ¶{i}: …{snip(hit)}…\n      → {fix}")
            for rx in (SIG_AR, SIG_EN):
                m = re.search(unify(rx), s_norm, re.I)
                if m and not re.search(unify(TEST_NEAR), s_norm, re.I):
                    found["significance-without-test"] += 1
                    print(f"  [significance-without-test] ¶{i}: …{snip(m)}…\n"
                          "      → report the test (statistic, df, p) in the sentence, or drop «دال/significant»")
    total = sum(found.values())
    print(f"\nClaim-strength summary: {total} finding(s)" + (": " + ", ".join(f"{k} {v}" for k, v in found.items()) if total else "")
          + ". A checklist judged in context (a causal verb can be right when it reports another study's experiment).")
    if total:
        sys.exit(1)


# ---------------------------------------------------------------- xref (tables and figures)

NUM = r"S?\d+(?:[.\-–]\d+)?"
LABEL_SG = r"جدول|شكل|Table|Figure|Fig\."
LABEL_PL = r"جداول|جدولان|جدولين|أشكال|شكلان|شكلين|Tables|Figures|Figs\."
CAP_RX = re.compile(rf"^\s*(?:ال)?({LABEL_SG})\s*\(?\s*({NUM})\s*\)?", re.I)
CITE_AFTER = re.compile(r"^\s*(?:presents?|shows?|displays?|summari[sz]es|illustrates?|reports?|lists?|gives?|contains?|indicates?|"
                        r"compares?|provides?|depicts?|demonstrates?|reveals?|describes?|includes?|below|above|and\b|,|"
                        r"(?:[وف]?(?:الآتي|التالي|أدناه|السابق|يبين|يوضح|يعرض|يلخص|يشير|تبين|توضح|تعرض|يظهر|تظهر|يتضح|يتبين|يكشف|يتضمن|يحتوي|نلاحظ|أن|و)(?![؀-ۿ])))", re.I)
REF_RX = re.compile(rf"(?:ال)?(?:({LABEL_PL})|({LABEL_SG}))\s*\(?\s*({NUM})\s*\)?((?:\s*(?:,|،|and|&|to|و|إلى|–|-)\s*(?:ال)?\(?\s*{NUM}\s*\)?)*)", re.I)
KIND = {"جدول": "table", "table": "table", "شكل": "figure", "figure": "figure", "fig.": "figure",
        "جداول": "table", "جدولان": "table", "جدولين": "table", "tables": "table",
        "أشكال": "figure", "شكلان": "figure", "شكلين": "figure", "figures": "figure", "figs.": "figure"}


def _ref_numbers(first, rest, plural):
    """'1' + ' and 2' → ['1','2'] for plural labels or bracketed numbers; ranges (1–3, 1 to 3, «(1) إلى (3)»)
    expand only after a plural label or between bracketed numbers, so «الجدول (1) إلى 12 حالة» stays table 1."""
    nums = [first]
    for sep, br, n in re.findall(rf"\s*(,|،|and|&|to|و|إلى|–|-)\s*(?:ال)?(\(?)\s*({NUM})\s*\)?", rest or "", re.I):
        if not (plural or br):
            break
        if sep.lower() in ("to", "إلى", "–", "-"):
            lo, hi = nums[-1], n
            if re.fullmatch(r"\d+", lo) and re.fullmatch(r"\d+", hi) and int(lo) < int(hi) <= int(lo) + 50:
                nums += [str(k) for k in range(int(lo) + 1, int(hi) + 1)]
                continue
        nums.append(n)
    return nums


def _num_key(n):
    sup = n.upper().startswith("S")
    parts = [int(x) for x in re.split(r"[.\-–]", n.lstrip("Ss"))]
    return ((1,) if sup else (0,)) + tuple(parts)


def cmd_xref(a):
    text = read_text(a.file).translate(str.maketrans("٠١٢٣٤٥٦٧٨٩٫", "0123456789."))
    paras = [p for p in text.split("\n") if p.strip()]
    caps, refs = {}, {}
    problems = 0
    for i, p in enumerate(paras, 1):
        m = CAP_RX.match(p)
        cap_span = None
        rest = p[m.end():] if m else ""
        latin = bool(m) and m.group(1)[0].isascii()
        is_cap = bool(m) and len(p.split()) <= 40 and not CITE_AFTER.match(rest) and \
            (not latin or not rest.strip() or re.match(r"\s*[:.\-–—]", rest) or re.match(r"\s*[A-Z]", rest))
        if is_cap:
            kind, num = KIND[m.group(1).lower()], re.sub(r"[\-–]", ".", m.group(2)).upper()
            if (kind, num) in caps:
                problems += 1
                print(f"  DUPLICATE caption: {kind} {num} (¶{caps[(kind, num)]} and ¶{i})")
            caps.setdefault((kind, num), i)
            cap_span = m.span()
        for r in REF_RX.finditer(p):
            if cap_span and r.start() < cap_span[1]:
                continue
            plural = bool(r.group(1))
            kind = KIND[(r.group(1) or r.group(2)).lower()]
            first = r.group(3)
            rng = re.fullmatch(r"(\d+)[\-–](\d+)", first)
            if plural and rng and int(rng.group(1)) < int(rng.group(2)) <= int(rng.group(1)) + 50:
                for k in range(int(rng.group(1)), int(rng.group(2)) + 1):
                    refs.setdefault((kind, str(k)), []).append(i)
                first = None
            if first is None:
                continue
            if not plural:
                first = re.sub(r"[\-–]", ".", first)
            for num in _ref_numbers(first, r.group(4), plural):
                refs.setdefault((kind, re.sub(r"[\-–]", ".", num).upper()), []).append(i)
    for kind in ("table", "figure"):
        nums = sorted([n for k, n in caps if k == kind], key=_num_key)
        groups = {}
        for n in nums:
            k = _num_key(n)
            groups.setdefault(k[:-1], []).append(k[-1])
        for prefix, seq in groups.items():
            expected = list(range(1, len(seq) + 1))
            if sorted(seq) != expected:
                problems += 1
                pre = ("S" if prefix[0] else "") + (".".join(map(str, prefix[1:])) + "." if len(prefix) > 1 else "")
                print(f"  GAP or out-of-range numbering in {kind}s {pre}*: found {sorted(seq)}, expected {expected}")
        order = [n for (k, n), _ in sorted(caps.items(), key=lambda kv: kv[1]) if k == kind]
        if order != sorted(order, key=_num_key):
            problems += 1
            print(f"  ORDER: {kind} captions appear as {order} in the document")
        print(f"{kind.capitalize()}s: {len(nums)} caption(s)")
    for key, where in sorted(caps.items(), key=lambda kv: kv[1]):
        kind, num = key
        r = refs.get(key, [])
        if not r:
            problems += 1
            print(f"  NOT CITED in text: {kind} {num} (caption ¶{where})")
        elif min(r) > where and not a.allow_after:
            print(f"  note: {kind} {num} is first mentioned after it appears (¶{min(r)} > caption ¶{where}); APA asks to mention it first")
    for key, where in refs.items():
        if key not in caps and key[1].startswith("S"):
            print(f"  note: supplementary {key[0]} {key[1]} is cited; its caption is expected in the supplement, not checked here")
        elif key not in caps:
            problems += 1
            print(f"  CITED BUT NO CAPTION: {key[0]} {key[1]} (¶{', ¶'.join(map(str, where[:5]))})")
    print(f"\nCross-reference check: {problems} problem(s)." + ("" if problems else " Numbering is sequential and every table/figure is cited."))
    if problems:
        sys.exit(1)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["terms", "style", "compare", "claims", "xref"])
    ap.add_argument("file")
    ap.add_argument("other", nargs="?", help="compare: the edited file")
    ap.add_argument("--glossary")
    ap.add_argument("--variants")
    ap.add_argument("--lang", choices=["ar", "en", "auto"], default="auto")
    ap.add_argument("--design", help="claims: descriptive|correlational|comparative|causal-comparative|cross-sectional|survey|qualitative|mixed|quasi-experimental|experimental, or the Arabic name")
    ap.add_argument("--allow-after", action="store_true", help="xref: do not note tables/figures first mentioned after they appear")
    ap.add_argument("--morph", choices=["builtin", "camel"], default="builtin",
                    help="terms: also match Arabic words by lemma with CAMeL Tools (optional install)")
    a = ap.parse_args()
    files = [a.file] + ([a.other] if a.command == "compare" else [])
    if a.command == "compare" and not a.other:
        sys.exit("STOP: compare needs two files: the original and the edited version.")
    for f in files:
        if not Path(f).exists():
            sys.exit(f"File not found: {f}")
        if Path(f).suffix.lower() not in (".docx", ".txt", ".md"):
            sys.exit("Unsupported file type: use .docx, .txt or .md (convert PDFs to Word first).")
    {"terms": cmd_terms, "style": cmd_style, "compare": cmd_compare, "claims": cmd_claims, "xref": cmd_xref}[a.command](a)


if __name__ == "__main__":
    main()
