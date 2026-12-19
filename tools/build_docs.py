#!/usr/bin/env python3
"""Builds the operating guide and the llms files from docs/guide/*.md.

    python tools/build_docs.py            # guide/index.html (print source) + build/llms.txt + build/llms-full.txt
    python tools/build_docs.py --lang en  # guide/index-en.html from docs/guide/en/ and guide/template-en.html

guide/index.html is generated: edit docs/guide/*.md (text), docs/guide/meta.yml (cover figures) or
guide/template.html (cover, contents page, back page). The version comes from .claude-plugin/plugin.json and the
date from that version's CHANGELOG.md heading. guide/build_web.py and guide/render.py then work on the output.
"""
import argparse
import html
import re
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from docs_lib import (ROOT, SITE_URL, REPO, GLOSSARY_MARK, LANGS, changelog_entry, glossary_html,  # noqa: E402
                      guide_date, guide_files, guide_meta, read_doc, render, version)
from htmlnorm import text as plain  # noqa: E402


def load_guide(lang="ar"):
    docs = []
    for f in guide_files(lang):
        meta, body = read_doc(f)
        if meta.get("type") not in ("part", "chapter"):
            raise SystemExit(f"{f.name}: front matter needs type: part or type: chapter")
        docs.append((f, meta, body))
    marks = [f.name for f, _, body in docs for _ in range(body.count(GLOSSARY_MARK))]
    if len(marks) != 1:
        raise SystemExit(f"{GLOSSARY_MARK} must appear once in docs/guide (the glossary chapter); found in: {marks or 'none'}")
    return [(f, meta, body.replace(GLOSSARY_MARK, glossary_html(lang))) for f, meta, body in docs]


def chapter_html(meta, body):
    head = (f'  <div class="chapter-head"><div class="ring"></div><div class="num">{meta["num"]}</div>\n'
            f'    <div class="kicker">{meta["kicker"]}</div><h1 class="chapter-title">{meta["title"]}</h1>\n'
            f'    <p>{meta["intro"]}</p></div>\n')
    return f'<section class="chapter" id="{meta["id"]}">\n{head}{render(body)}\n</section>'


def part_html(meta, body, chapters):
    items = "".join(f"<li>{c['title']}</li>" for c in chapters)
    return (f'<section class="part" id="{meta["id"]}">\n  <div class="part-inner"><div class="plabel">{meta["label"]}</div>'
            f'<h1 class="part-title">{meta["title"]}</h1>\n  <p>{body.strip()}</p><ol class="pitems">{items}</ol></div>\n</section>')


def toc_html(docs):
    rows = []
    for _, m, _ in docs:
        if m["type"] == "part":
            rows.append(f'    <li class="part"><a href="#{m["id"]}"><span class="ttl">{m["toc_title"]}</span></a></li>')
        else:
            rows.append(f'    <li class="ch"><a href="#{m["id"]}"><span class="n">{int(m["num"])}</span>'
                        f'<span class="ttl">{m["title"]}</span></a></li>')
            for s in m.get("toc") or []:
                rows.append(f'    <li class="sub"><a href="#{s["id"]}"><span class="ttl">{s["title"]}</span></a></li>')
    return "\n".join(rows)


TEMPLATES = {"ar": "template.html", "en": "template-en.html"}
OUTPUTS = {"ar": "index.html", "en": "index-en.html"}


def build_guide(docs, lang="ar"):
    ver = version()
    iso, _ = changelog_entry(ver)
    iso = iso or date.today().isoformat()  # an unreleased version has no CHANGELOG heading yet
    sections = []
    for i, (_, m, body) in enumerate(docs):
        if m["type"] == "part":
            following = []
            for _, m2, _ in docs[i + 1:]:
                if m2["type"] == "part":
                    break
                following.append(m2)
            sections.append(part_html(m, body, following))
        else:
            sections.append(chapter_html(m, body))
    stats = "\n".join(f'    <div><b>{s["value"]}</b><span>{s["label"]}</span></div>' for s in guide_meta(lang)["stats"])
    tpl = (ROOT / "guide" / TEMPLATES[lang]).read_text(encoding="utf-8")
    out = (tpl.replace("{{CONTENT}}", "\n".join(sections)).replace("{{TOC}}", toc_html(docs))
              .replace("{{STATS}}", stats).replace("{{VERSION}}", ver)
              .replace("{{DATE}}", guide_date(iso, lang)).replace("{{MONTH_YEAR}}", guide_date(iso, lang, with_day=False)))
    left = re.findall(r"\{\{\w+\}\}", out)
    if left:
        raise SystemExit(f"unfilled placeholders in guide/{TEMPLATES[lang]}: {left}")
    return out


# ---------------------------------------------------------------- llms.txt / llms-full.txt
def html_to_md(fragment):
    """Readable Markdown-like text of rendered guide HTML, for language models (not for people)."""
    s = re.sub(r"<svg\b.*?</svg>", "", fragment, flags=re.S)
    s = re.sub(r"<pre[^>]*>(.*?)</pre>", lambda m: "\n```\n" + html.unescape(re.sub(r"<[^>]+>", "", m.group(1))).strip() + "\n```\n", s, flags=re.S)
    s = re.sub(r"<h([1-4])[^>]*>(.*?)</h\1>", lambda m: "\n" + "#" * (int(m.group(1)) + 1) + " " + plain(m.group(2)) + "\n", s, flags=re.S)

    def table(m):
        rows = []
        for r in re.findall(r"<tr[^>]*>(.*?)</tr>", m.group(0), re.S):
            cells = [plain(c).replace("|", "/") for c in re.findall(r"<t[hd][^>]*>(.*?)</t[hd]>", r, re.S)]
            rows.append("| " + " | ".join(cells) + " |")
        if rows:
            n = rows[0].count("|") - 1
            rows.insert(1, "|" + " --- |" * n)
        return "\n" + "\n".join(rows) + "\n"
    s = re.sub(r"<table\b.*?</table>", table, s, flags=re.S)
    s = re.sub(r"<li[^>]*>", "\n- ", s)
    s = re.sub(r"</(p|div|li|ol|ul|h\d)>|<br\s*/?>", "\n", s)
    s = re.sub(r"<(b|strong)>(.*?)</\1>", r"**\2**", s, flags=re.S)
    s = re.sub(r"<code>(.*?)</code>", r"`\1`", s, flags=re.S)
    s = re.sub(r"<[^>]+>", "", s)
    s = html.unescape(s)
    s = "\n".join(line.strip() for line in s.splitlines())
    return re.sub(r"\n{3,}", "\n\n", s).strip()


def skills():
    out = []
    for f in sorted((ROOT / "skills").glob("*/SKILL.md")):
        meta, _ = read_doc(f)
        out.append((meta.get("name", f.parent.name), re.sub(r"\s+", " ", str(meta.get("description", ""))).strip()))
    return out


def build_llms(docs):
    ver = version()
    guide = f"{SITE_URL}/guide/"
    lines = [
        "# حزمة الباحث (PhD Research Kit)", "",
        f"> Free, MIT-licensed Claude plugin for master's and PhD students: 9 bilingual (Arabic/English) skills across the "
        f"eight thesis stages, with a shared research-integrity core. Current version: {ver}.", "",
        "Rules the kit never relaxes: the thesis is written from the student's own material; no invented reference, number "
        "or page; participant data is analysed only after ethics approval covers it and identifiers are removed.", "",
        "## Install and update",
        f"- [Claude Code / Cowork marketplace]({SITE_URL}/guide/#ch2): `claude plugin marketplace add {REPO}` then "
        f"`claude plugin install phd-research-kit@bahith`",
        f"- [Plugin file, latest](https://github.com/{REPO}/releases/latest/download/phd-research-kit-latest.plugin): "
        "upload it in Claude under Plugins",
        f"- [Version file]({SITE_URL}/version.json): version, date and download links of the latest release",
        f"- [Changelog]({SITE_URL}/changelog/)", "",
        "## Operating guide (Arabic)",
    ]
    for _, m, _ in docs:
        if m["type"] == "chapter":
            lines.append(f"- [{int(m['num'])}. {m['title']}]({guide}#{m['id']}): {plain(m['intro'])}")
    lines.append(f"- [The same guide in English]({SITE_URL}/guide/en/): every chapter, with the same anchors")
    lines += ["", "## Skills"]
    for name, desc in skills():
        lines.append(f"- {name}: {desc}")
    lines += ["", "## Optional",
              f"- [Full guide as one text file]({SITE_URL}/llms-full.txt)",
              f"- [Source code](https://github.com/{REPO})", ""]
    llms = "\n".join(lines)

    full = [f"# حزمة الباحث — دليل التشغيل الكامل (الإصدار {ver})", "",
            f"Source: {guide} · Generated from docs/guide/*.md in https://github.com/{REPO}", ""]
    for _, m, body in docs:
        if m["type"] == "part":
            full += [f"## {m['label']}: {m['title']}", "", plain(body), ""]
        else:
            full += [f"## {int(m['num'])}. {m['title']}", "", plain(m["intro"]), "", html_to_md(render(body)), ""]
    full += ["## Skills", ""] + [f"- **{n}**: {d}" for n, d in skills()] + [""]
    return llms, "\n".join(full)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default=str(ROOT / "build"), help="folder for llms.txt and llms-full.txt (default: build/)")
    ap.add_argument("--lang", choices=LANGS, default="ar", help="ar (default): the source guide and the llms files; "
                    "en: the English guide only (guide/index-en.html)")
    a = ap.parse_args()
    docs = load_guide(a.lang)
    (ROOT / "guide" / OUTPUTS[a.lang]).write_text(build_guide(docs, a.lang), encoding="utf-8")
    n = sum(m["type"] == "chapter" for _, m, _ in docs)
    if a.lang != "ar":
        print(f"guide/{OUTPUTS[a.lang]}: {n} chapters, version {version()}")
        return
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    llms, full = build_llms(docs)
    (out / "llms.txt").write_text(llms, encoding="utf-8")
    (out / "llms-full.txt").write_text(full, encoding="utf-8")
    print(f"guide/index.html: {n} chapters, version {version()}; {out}/llms.txt ({len(llms)//1024} KB), "
          f"llms-full.txt ({len(full)//1024} KB)")


if __name__ == "__main__":
    main()
