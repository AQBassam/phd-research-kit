#!/usr/bin/env python3
"""text_lint.py — terminology consistency and academic style checks (Arabic/English).

Usage:
  python3 text_lint.py terms chapter.docx [--glossary thesis-profile.md] [--variants variants.csv]
  python3 text_lint.py style chapter.docx [--lang ar|en|auto]

terms: reports competing variants of the same concept, with counts and the
       paragraphs where each appears. Variant sets come from:
         - built-in common Arabic/English drift sets
         - --variants CSV: preferred,variant1|variant2|...
         - --glossary thesis-profile.md: rows of the "Glossary overrides" table are
           treated as preferred terms (reported if found alongside built-in variants)
style: long sentences, «يتم» passives, overused connectors, Eastern numerals,
       informal English, doubled words. A checklist for human editing.
"""
import argparse
import csv
import re
import sys
import zipfile
from collections import Counter
from pathlib import Path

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
    ["participants", "respondents", "subjects"],
    ["questionnaire", "survey instrument"],
    ["pre-test", "pretest", "pre test"],
    ["post-test", "posttest", "post test"],
]


def read_text(path):
    p = Path(path)
    if p.suffix.lower() == ".docx":
        with zipfile.ZipFile(p) as z:
            xml = z.read("word/document.xml").decode("utf-8")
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


def term_regex(term):
    t = re.escape(norm(term)).replace(r"\ ", r"\s+")
    if re.match(f"[{AR}]", term):
        alt = t
        if norm(term).startswith("ال"):
            alt = f"(?:{t}|لل{re.escape(norm(term)[2:])})"
        return re.compile(rf"(?<![{AR}])[وف]?[بكل]?{alt}(?![{AR}])")
    return re.compile(rf"\b{t}\b", re.I)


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
                preferred.add(cells[1])
    return sets, preferred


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
            pref = next((t for t in s if t in preferred), None) or max(counts, key=lambda t: counts[t][0])
            print(f"● Competing variants — preferred: «{pref}»" + (" (glossary)" if pref in preferred else " (most frequent)"))
            for t, (n, locs) in sorted(counts.items(), key=lambda kv: -kv[1][0]):
                where = ", ".join(map(str, locs[:6])) + (" …" if len(locs) > 6 else "")
                print(f"    {t}: {n} × (paragraphs {where})")
    if not found_any:
        print("No competing variants found in the checked sets.")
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
        yatim = len(re.findall(r"(?<![" + AR + r"])(يتم|تم|ويتم|وتم)(?![" + AR + r"])", text))
        print(f"\n«تم/يتم» constructions: {yatim} ({yatim / nw * 1000:.1f} per 1000 words) — prefer the passive/active verb (أُجريت، تُحسب)")
        print("\nConnector frequency (per 1000 words):")
        for c in CONNECTORS_AR:
            n = len(re.findall(rf"(?<![{AR}]){c}(?![{AR}])", text))
            if n:
                flag = "  ← overused" if n / nw * 1000 > 4 else ""
                print(f"    {c}: {n} ({n / nw * 1000:.1f}){flag}")
        qaama = len(re.findall(r"(?<![" + AR + r"])(قام|قامت|يقوم|تقوم)\s+\S*\s*ب", text))
        if qaama:
            print(f"\n«قام بـ» constructions: {qaama} — use the main verb directly")
        east = len(re.findall(r"[٠-٩]", text))
        if east:
            print(f"\nEastern Arabic numerals found: {east} digits — convert to Western (0–9)")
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

    doubled = re.findall(rf"(?<![{AR}\w])([{AR}\w]+)\s+\1(?![{AR}\w])", text)
    doubled = [d for d in doubled if not d.isdigit()]
    if doubled:
        print(f"\nDoubled words: {', '.join(sorted(set(doubled))[:10])}")

    stop = set("في من على إلى أن عن مع هذا هذه التي الذي ما لا و the of and to in a is that for on with as by be are was this".split())
    content = [norm(w) for w in words if len(w) > 3 and norm(w) not in stop]
    common = Counter(content).most_common(8)
    print("\nMost repeated content words: " + ", ".join(f"{w} ({n})" for w, n in common))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["terms", "style"])
    ap.add_argument("file")
    ap.add_argument("--glossary")
    ap.add_argument("--variants")
    ap.add_argument("--lang", choices=["ar", "en", "auto"], default="auto")
    a = ap.parse_args()
    if not Path(a.file).exists():
        sys.exit(f"File not found: {a.file}")
    cmd_terms(a) if a.command == "terms" else cmd_style(a)


if __name__ == "__main__":
    main()
