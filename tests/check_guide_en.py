#!/usr/bin/env python3
"""The English guide (docs/guide/en/) keeps step with the Arabic source (docs/guide/), file for file.

    python tests/check_guide_en.py          # exit 1 if a translated file has drifted from its Arabic file

For every English file that exists (the guide is translated in batches, so some may be missing):
1. Its Arabic file exists, and the front matter has the same keys, the same type, id and num, and the same toc ids.
2. The body has the same {#ids} and HTML ids in the same order, the same classes, the same number of each structural
   tag (div, table, tr, td, th, ol, ul, li, pre), the same {: .class } lines and the same {{VERSION}} / {{GLOSSARY}}.
3. It is translated: Arabic letters are at most 15% of its letters (Arabic that must stay, such as a sentence being
   corrected, is allowed in that share).
meta.yml must have the same values as the Arabic one, and prompts.yml the same skills, in the same order, with the same
number of prompts each. The missing files are listed, and are not an error.
"""
import re
import sys
from collections import Counter
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
AR = ROOT / "docs" / "guide"
EN = AR / "en"
TAGS = ("div", "table", "tr", "td", "th", "ol", "ul", "li", "pre")
ARABIC = re.compile("[\u0600-\u06FF]")
LETTER = re.compile(r"[^\W\d_]")


def split(path):
    raw = path.read_text(encoding="utf-8")
    m = re.match(r"---\n(.*?)\n---\n?(.*)\Z", raw, re.S)
    return (yaml.safe_load(m.group(1)) or {}, m.group(2)) if m else ({}, raw)


def shape(body):
    return {
        "{#ids}": re.findall(r"\{#([\w-]+)\}", body),
        "html ids": re.findall(r'\bid="([^"]+)"', body),
        "classes": sorted(c for v in re.findall(r'\bclass="([^"]+)"', body) for c in v.split()),
        "tags": {t: len(re.findall(rf"<{t}\b", body)) for t in TAGS},
        "{: } lines": sorted(re.findall(r"^\{:[^}]*\}\s*$", body, re.M)),
        "placeholders": sorted(re.findall(r"\{\{\w+\}\}", body)),
    }


def check_doc(en_file):
    bad = []
    ar_file = AR / en_file.name
    if not ar_file.exists():
        return [f"{en_file.name}: no Arabic file of that name"]
    (am, ab), (em, eb) = split(ar_file), split(en_file)
    if set(am) != set(em):
        bad.append(f"front matter keys differ: {sorted(set(am) ^ set(em))}")
    for k in ("type", "id", "num"):
        if am.get(k) != em.get(k):
            bad.append(f"front matter {k}: {em.get(k)!r}, Arabic has {am.get(k)!r}")
    if [t["id"] for t in am.get("toc") or []] != [t["id"] for t in em.get("toc") or []]:
        bad.append("front matter toc ids differ")
    for k in ("label", "title", "kicker", "intro", "toc_title"):
        if k in em and ARABIC.search(str(em[k])):
            bad.append(f"front matter {k} is not translated: {em[k]!r}")
    sa, se = shape(ab), shape(eb)
    for k in sa:
        if sa[k] != se[k]:
            if isinstance(sa[k], dict):
                diff = {t: (sa[k][t], se[k][t]) for t in sa[k] if sa[k][t] != se[k][t]}
                bad.append(f"{k} differ (Arabic, English): {diff}")
            elif isinstance(sa[k], list) and k != "classes":
                bad.append(f"{k} differ: Arabic {sa[k]} / English {se[k]}")
            else:
                d = (Counter(sa[k]) - Counter(se[k])) + (Counter(se[k]) - Counter(sa[k]))
                bad.append(f"{k} differ: {dict(d)}")
    letters = LETTER.findall(re.sub(r"<[^>]+>", " ", eb))
    share = sum(bool(ARABIC.match(c)) for c in letters) / max(1, len(letters))
    if share > 0.15:
        bad.append(f"{share:.0%} of its letters are Arabic: not translated?")
    return [f"{en_file.name}: {b}" for b in bad]


def main():
    if not EN.is_dir():
        print("check_guide_en: no docs/guide/en yet")
        return 0
    bad = []
    en_files = sorted(f for f in EN.glob("*.md") if f.name[0].isdigit())
    for f in en_files:
        bad += check_doc(f)
    missing = sorted({f.name for f in AR.glob("*.md") if f.name[0].isdigit()} - {f.name for f in en_files})
    if (EN / "meta.yml").exists():
        a = yaml.safe_load((AR / "meta.yml").read_text(encoding="utf-8"))["stats"]
        e = yaml.safe_load((EN / "meta.yml").read_text(encoding="utf-8"))["stats"]
        if [s["value"] for s in a] != [s["value"] for s in e]:
            bad.append("meta.yml: the figures differ from the Arabic meta.yml")
    else:
        missing.append("meta.yml")
    if (EN / "prompts.yml").exists():
        a = yaml.safe_load((AR / "prompts.yml").read_text(encoding="utf-8"))["cards"]
        e = yaml.safe_load((EN / "prompts.yml").read_text(encoding="utf-8"))["cards"]
        if [(c["skill"], len(c["prompts"]), bool(c.get("tip"))) for c in a] != \
           [(c["skill"], len(c["prompts"]), bool(c.get("tip"))) for c in e]:
            bad.append("prompts.yml: skills, their order, their number of prompts or their tips differ from the Arabic")
    else:
        missing.append("prompts.yml")
    for b in bad:
        print("FAIL:", b)
    print(f"check_guide_en: {len(en_files)} files translated, {len(missing)} still to translate"
          + (f" ({', '.join(missing)})" if missing else "") + f": {'FAILED' if bad else 'OK'}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
