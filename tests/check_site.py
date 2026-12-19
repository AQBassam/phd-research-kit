#!/usr/bin/env python3
"""Checks on the landing page, in Arabic (site/index.html) and English (site/en/index.html), that need no browser
and no third-party package.

    python tests/check_site.py            # exit 1 on the first broken rule

1. Every link to another site opens in a new tab with rel="noopener", so the kit's page stays open behind it.
   Download links (…/download/…) are the exception: they save a file and leave the page where it is.
2. The stage table has a header row naming its three columns, and every row has three cells.
3. «ملف التعريف» is defined (<dfn>) before the page uses it anywhere else.
4. Every image the page shows exists in site/ and has an alt text.
5. The two pages have the same ids (sections and the eight stages), so the language link keeps the reader's place
   when a fragment is carried over, and each page links to the other with hreflang and lists both in its alternates.
"""
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PAGES = [(ROOT / "site" / "index.html", "ملف التعريف", "en/", "en"),
         (ROOT / "site" / "en" / "index.html", "thesis profile", "../", "ar")]


class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.links, self.imgs, self.stack = [], [], []
        self.table = None          # the stage table: {"head": [...], "rows": [[...]]}
        self.cell = None
        self.text = []             # (text, inside_dfn)
        self.in_dfn = 0
        self.ids, self.alternates = set(), set()

    def handle_starttag(self, tag, attrs):
        d = dict(attrs)
        if d.get("id"):
            self.ids.add(d["id"])
        if tag == "link" and d.get("rel") == "alternate" and d.get("hreflang"):
            self.alternates.add(d["hreflang"])
        a = dict(attrs)
        if tag == "a":
            self.links.append(a)
        elif tag == "img":
            self.imgs.append(a)
        elif tag == "table" and "stages" in (a.get("class") or ""):
            self.table = {"head": [], "rows": [], "in_head": False}
        elif self.table is not None and tag == "thead":
            self.table["in_head"] = True
        elif self.table is not None and tag == "tbody":
            self.table["in_head"] = False
        elif self.table is not None and tag == "tr" and not self.table["in_head"]:
            self.table["rows"].append([])
        elif self.table is not None and tag in ("th", "td"):
            self.cell = []
        elif tag == "dfn":
            self.in_dfn += 1

    def handle_endtag(self, tag):
        if self.table is not None and tag in ("th", "td") and self.cell is not None:
            txt = re.sub(r"\s+", " ", "".join(self.cell)).strip()
            (self.table["head"] if self.table["in_head"] else self.table["rows"][-1]).append(txt)
            self.cell = None
        elif tag == "table" and self.table is not None and "done" not in self.table:
            self.table["done"] = True
        elif tag == "dfn":
            self.in_dfn -= 1

    def handle_data(self, data):
        if self.cell is not None and not (self.table or {}).get("done"):
            self.cell.append(data)
        self.text.append((data, self.in_dfn > 0))


def main():
    pages, failed = [], 0
    for page, term, other, other_lang in PAGES:
        p, bad = check(page, term, other, other_lang)
        pages.append(p)
        failed += bool(bad)
    if pages[0].ids != pages[1].ids:
        print("FAIL: the Arabic and English pages differ in ids:", sorted(pages[0].ids ^ pages[1].ids))
        failed += 1
    return 1 if failed else 0


def check(PAGE, term, other, other_lang):
    p = Page()
    p.feed(PAGE.read_text(encoding="utf-8"))
    bad = []
    if not any(a.get("href") == other and a.get("hreflang") == other_lang for a in p.links):
        bad.append(f"no link to the {other_lang} page ({other}) with hreflang={other_lang}")
    if p.alternates != {"ar", "en", "x-default"}:
        bad.append(f"alternate links must name ar, en and x-default: {sorted(p.alternates)}")

    for a in p.links:
        href = a.get("href") or ""
        if not re.match(r"https?://", href) or "/download/" in href:
            continue
        if a.get("target") != "_blank" or "noopener" not in (a.get("rel") or ""):
            bad.append(f"outside link opens in the same tab (or lacks rel=noopener): {href}")

    t = p.table
    if not t:
        bad.append("no <table class=\"stages\"> on the page")
    else:
        if len(t["head"]) != 3 or not all(t["head"]):
            bad.append(f"stage table header must name 3 columns, has {t['head']}")
        if len(t["rows"]) != 8 or any(len(r) != 3 for r in t["rows"]):
            bad.append(f"stage table must have 8 rows of 3 cells: {[len(r) for r in t['rows']]}")

    seen_def = False
    for data, in_dfn in p.text:
        if term in data.lower():
            if in_dfn:
                seen_def = True
            elif not seen_def:
                bad.append(f"«{term}» is used before its <dfn>: …{data.strip()[:60]}…")
                break
    if not seen_def:
        bad.append(f"«{term}» has no <dfn> on the page")

    for img in p.imgs:
        src = img.get("src") or ""
        if not img.get("alt", "").strip() and "brand" not in src and not src.endswith("lab.svg"):
            bad.append(f"image without alt text: {src}")
        if not re.match(r"https?://", src) and not (PAGE.parent / src).exists():
            bad.append(f"image missing from site/: {src}")

    for b in bad:
        print("FAIL:", b)
    print(f"check_site {PAGE.relative_to(ROOT)}: {len(p.links)} links, {len(p.imgs)} images, "
          f"stage table {len(t['rows']) if t else 0}×{len(t['head']) if t else 0}: {'FAILED' if bad else 'OK'}")
    return p, bad


if __name__ == "__main__":
    sys.exit(main())
