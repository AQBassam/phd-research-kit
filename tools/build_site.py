#!/usr/bin/env python3
"""Build the whole site for bahith.bassamailab.xyz into one folder, ready for site/deploy/install.sh.

    python tools/build_site.py              # dist/site/ and dist/bahith-site-v<ver>.tar.gz

What goes in (the version comes from .claude-plugin/plugin.json, the text from docs/ and CHANGELOG.md):
    index.html, css/, assets/        the landing page, as kept in site/
    en/                              the landing page in English (en/index.html, same sheet and assets)
    version.json                     the version and its links, for the upgrade hub and the changelog page only
    guide/                           the guide as a web page (docs/guide → guide/index.html → build_web.py --hosted)
    guide/en/                        the guide in English (docs/guide/en → guide/index-en.html → build_web.py --lang en)
    changelog/                       CHANGELOG.md as a page
    llms.txt, llms-full.txt          the docs for AI readers (tools/build_docs.py)
    deploy/                          install.sh, verify.sh, rollback.sh and the nginx files
On the server: tar xzf bahith-site-v<ver>.tar.gz && cd bahith-site-v<ver> && sudo bash deploy/install.sh
"""
import argparse
import html
import json
import re
import shutil
import subprocess
import sys
import tarfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from docs_lib import REPO, ROOT, SITE_URL, arabic_date, changelog_entry, render, version  # noqa: E402

RELEASES = f"https://github.com/{REPO}/releases"
MARKET = "bahith"


def run(cmd, cwd=ROOT):
    subprocess.run(cmd, cwd=cwd, check=True)


def first_paragraph_text(md):
    """The first non-credit paragraph of a CHANGELOG section, as plain text."""
    for block in re.split(r"\n\s*\n", md.strip()):
        if block.startswith("Prepared by") or not block.strip():
            continue
        text = re.sub(r"<[^>]+>", "", render(block))
        return html.unescape(re.sub(r"\s+", " ", text)).strip()
    return ""


def version_json(ver, date):
    _, body = changelog_entry(ver)
    tag = f"v{ver}"
    return {
        "version": ver,
        "date": date,
        "date_ar": arabic_date(date) if date else None,
        "summary": first_paragraph_text(body) if body else "",
        "release": f"{RELEASES}/tag/{tag}",
        "plugin": f"{RELEASES}/download/{tag}/phd-research-kit-{tag}.plugin",
        "plugin_latest": f"{RELEASES}/latest/download/phd-research-kit-latest.plugin",
        "guide": f"{SITE_URL}/guide/",
        "guide_offline": f"{RELEASES}/latest/download/researcher-kit-guide-latest.html",
        "changelog": f"{SITE_URL}/changelog/",
        "marketplace": {
            "name": MARKET,
            "add": f"/plugin marketplace add {REPO}",
            "install": f"/plugin install phd-research-kit@{MARKET}",
            # "marketplace update" alone refreshes the listing and leaves the installed plugin as it is
            # (Claude Code docs, "Keep plugins updated"); the plugin update is a second command.
            "update": f"claude plugin marketplace update {MARKET}",
            "update_plugin": f"claude plugin update phd-research-kit@{MARKET}",
        },
    }


def changelog_page(ver, date):
    log = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    log = re.sub(r"\A# Changelog\s*\n", "", log)
    body = render(log)
    if re.search(r"<(script|style)\b|\sstyle=|\son\w+=", body, re.I):
        raise SystemExit("build_site: CHANGELOG.md renders to inline style or script, which the site's CSP blocks")
    # links to other sites open in a new tab, as on the landing page and in the guide
    body = re.sub(r'<a href="(https?://[^"]+)"', r'<a href="\1" target="_blank" rel="noopener"', body)
    now = f'آخر إصدار: <b dir="ltr">{ver}</b>' + (f"، {arabic_date(date)}" if date else "")
    return f"""<!doctype html>
<html lang="ar" dir="rtl">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="theme-color" content="#0B3C49">
  <meta name="description" content="سجل إصدارات حزمة الباحث: ما تغيّر في كل إصدار.">
  <link rel="canonical" href="{SITE_URL}/changelog/">
  <link rel="icon" href="../assets/favicon.svg" type="image/svg+xml">
  <title>سجل الإصدارات — حزمة الباحث</title>
  <link href="../css/style.css" rel="stylesheet">
  <link href="../css/changelog.css" rel="stylesheet">
</head>
<body>
  <a class="skip" href="#main">تخطَّ إلى المحتوى</a>
  <header class="cl-top">
    <div class="wrap">
      <a class="brand" href="../" translate="no"><img src="../assets/lab.svg" alt="" width="30" height="30">BassamAI Lab</a>
      <nav aria-label="روابط"><a href="../">حزمة الباحث</a><a href="../guide/">الدليل</a><a href="{RELEASES}/latest" target="_blank" rel="noopener">آخر إصدار على <bdi translate="no">GitHub</bdi></a></nav>
    </div>
  </header>
  <main id="main">
    <div class="wrap cl-head">
      <h1>سجل الإصدارات</h1>
      <p>ما تغيّر في كل إصدار من الحزمة، الأحدث أولاً. السجل مكتوب كما هو في المستودع، وأغلبه بالإنجليزية.</p>
      <p class="cl-now">{now}</p>
    </div>
    <article class="wrap cl-log" lang="en" dir="ltr">
{body}
    </article>
  </main>
</body>
</html>
"""


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default=str(ROOT / "dist"))
    a = ap.parse_args()
    ver = version()
    date, _ = changelog_entry(ver)
    out = Path(a.out).resolve()
    site = out / "site"
    if site.exists():
        shutil.rmtree(site)
    site.mkdir(parents=True)

    # 1. Landing page and deploy files as kept in the repository.
    for name in ("index.html", "en", "css", "assets", "deploy"):
        src = ROOT / "site" / name
        (shutil.copytree if src.is_dir() else shutil.copyfile)(src, site / name)

    # 2. Guide source → guide/index.html, llms.txt, llms-full.txt.
    build = out / "docs"
    run([sys.executable, "tools/build_docs.py", "--out", str(build)])
    for f in ("llms.txt", "llms-full.txt"):
        shutil.copyfile(build / f, site / f)

    # 3. The guide as a web page, in Arabic (/guide/) and in English (/guide/en/, under /guide/'s nginx block and fonts).
    run([sys.executable, "build_web.py", "--hosted", str(site / "guide")], cwd=ROOT / "guide")
    run([sys.executable, "tools/build_docs.py", "--lang", "en"])
    run([sys.executable, "build_web.py", "--lang", "en", "--hosted", str(site / "guide" / "en")], cwd=ROOT / "guide")

    # 4. version.json and the changelog page.
    (site / "version.json").write_text(json.dumps(version_json(ver, date), ensure_ascii=False, indent=2) + "\n",
                                       encoding="utf-8")
    (site / "changelog").mkdir()
    (site / "changelog" / "index.html").write_text(changelog_page(ver, date), encoding="utf-8")

    # 5. Everything install.sh copies must be there.
    for f in (site / "deploy" / "FILES").read_text().split():
        if not (site / f).exists():
            raise SystemExit(f"build_site: {f} is listed in deploy/FILES but was not built")

    # 6. One archive for the server.
    name = f"bahith-site-v{ver}"
    archive = out / f"{name}.tar.gz"
    with tarfile.open(archive, "w:gz") as t:
        t.add(site, arcname=name, filter=lambda i: (setattr(i, "uid", 0), setattr(i, "gid", 0),
                                                    setattr(i, "uname", ""), setattr(i, "gname", ""), i)[-1])
    n = sum(1 for p in site.rglob("*") if p.is_file())
    print(f"site {ver}: {n} files in {site}; {archive.name} ({archive.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
