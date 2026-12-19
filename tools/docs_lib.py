"""Shared pieces of the docs build: the version source, front matter and Markdown rendering.

The version has one source, .claude-plugin/plugin.json. The guide's text has one source, docs/guide/*.md.
"""
import json
import re
from pathlib import Path

import markdown
import yaml

ROOT = Path(__file__).resolve().parent.parent
PLUGIN_JSON = ROOT / ".claude-plugin" / "plugin.json"
GUIDE_DIR = ROOT / "docs" / "guide"
SITE_URL = "https://bahith.bassamailab.xyz"
REPO = "AQBassam/phd-research-kit"
AR_MONTHS = ["يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو", "يوليو", "أغسطس", "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر"]


def version():
    return json.loads(PLUGIN_JSON.read_text(encoding="utf-8"))["version"]


def changelog_entry(ver=None):
    """(date 'YYYY-MM-DD' or None, body) of the CHANGELOG.md section for this version."""
    ver = ver or version()
    text = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    m = re.search(rf"^## {re.escape(ver)} — (\d{{4}}-\d{{2}}-\d{{2}})\s*$(.*?)(?=^## |\Z)", text, re.M | re.S)
    if not m:
        return None, ""
    return m.group(1), m.group(2).strip()


def arabic_date(iso, with_day=True):
    y, mo, d = (int(x) for x in iso.split("-"))
    return f"{d} {AR_MONTHS[mo - 1]} {y}" if with_day else f"{AR_MONTHS[mo - 1]} {y}"


def read_doc(path):
    """Front matter (dict) and Markdown body of a docs file."""
    raw = Path(path).read_text(encoding="utf-8").replace("{{VERSION}}", version())  # the current version, never typed
    m = re.match(r"---\n(.*?)\n---\n?(.*)\Z", raw, re.S)
    if not m:
        return {}, raw
    return yaml.safe_load(m.group(1)) or {}, m.group(2)


def render(md_text):
    """Markdown to HTML. Raw HTML blocks pass through unchanged; {#id} sets an id on a heading."""
    return markdown.markdown(md_text, extensions=["attr_list", "tables"], output_format="html")


def guide_files():
    files = sorted(p for p in GUIDE_DIR.glob("*.md") if p.name[0].isdigit())
    if not files:
        raise SystemExit(f"no guide chapters in {GUIDE_DIR}")
    return files


def guide_meta():
    return yaml.safe_load((GUIDE_DIR / "meta.yml").read_text(encoding="utf-8"))


GLOSSARY_MARK = "{{GLOSSARY}}"


def glossary_id(en):
    """Row id of a glossary term: g- and the English term, lower case, ASCII letters and digits joined by '-'."""
    slug = re.sub(r"[^a-z0-9]+", "-", en.lower().replace("'", "")).strip("-")
    if not slug:
        raise SystemExit(f"docs/guide/glossary.yml: no id can be made from en: {en!r}")
    return "g-" + slug


def glossary():
    """The terms of docs/guide/glossary.yml, checked: en, ar and meaning set, ids unique."""
    data = yaml.safe_load((GUIDE_DIR / "glossary.yml").read_text(encoding="utf-8")) or {}
    terms = data.get("terms") or []
    seen = {}
    for i, t in enumerate(terms, 1):
        for k in ("en", "ar", "meaning"):
            if not isinstance(t.get(k), str) or not t[k].strip():
                raise SystemExit(f"docs/guide/glossary.yml: term {i} needs a non-empty {k}")
        gid = glossary_id(t["en"])
        if gid in seen:
            raise SystemExit(f"docs/guide/glossary.yml: {t['en']!r} and {seen[gid]!r} give the same id {gid}")
        seen[gid] = t["en"]
    if not terms:
        raise SystemExit("docs/guide/glossary.yml: no terms")
    return terms


def glossary_html():
    """The glossary table, as chapter 15 shows it (English | Arabic | meaning); each row has its id for links and search."""
    rows = "".join(f'<tr id="{glossary_id(t["en"])}"><td dir="ltr" style="text-align:right">{t["en"]}</td>'
                   f'<td class="k">{t["ar"]}</td><td>{t["meaning"]}</td></tr>' for t in glossary())
    return ('<table class="tight glossary">\n'
            '    <thead><tr><th style="width:27%">English</th><th style="width:25%">العربية</th><th>المعنى باختصار</th></tr></thead>\n'
            f'    <tbody>{rows}</tbody>\n'
            '  </table>')
