#!/usr/bin/env python3
"""check_update.py — «تحقق من وجود تحديث»: is there a newer version of the kit?

Runs ONLY when the student asks. It reads one small public file, version.json on the kit's site, and keeps two
values from it: the version number (digits and dots) and the date (YYYY-MM-DD). Every other field is ignored, and
nothing from the file is printed except those two checked values; the update steps it prints are written here.

It sends nothing about the student: a plain GET of a public file, no cookies, no identifiers.

  python3 check_update.py                    # Arabic (default)
  python3 check_update.py --lang en
  python3 check_update.py --file version.json   # a saved copy instead of the site (offline, and for the tests)

Exit codes: 0 up to date (or newer than published), 1 an update is available, 2 could not check.
"""
import argparse
import json
import re
import sys
import urllib.request
from pathlib import Path

for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass

VERSION = "1.14.0"
SITE = "https://bahith.bassamailab.xyz"
URL = f"{SITE}/version.json"
MAX_BYTES = 64 * 1024
VER_RX = re.compile(r"^\d{1,4}\.\d{1,4}\.\d{1,4}$")
DATE_RX = re.compile(r"^\d{4}-\d{2}-\d{2}$")

TEXT = {
    "ar": {
        "yours": "حزمتك: الإصدار {v}.",
        "latest": "آخر إصدار منشور: {v} ({d}).",
        "latest_nodate": "آخر إصدار منشور: {v}.",
        "same": "لديك آخر إصدار. لا تحتاج إلى شيء.",
        "ahead": "إصدارك أحدث من المنشور على الموقع، فلا تحديث لك.",
        "newer": "يوجد تحديث. ما الجديد فيه: {site}/changelog/",
        "how": ("كيف تحدّث:\n"
                "- في تطبيق Claude (المتصفح أو الحاسوب): نزّل آخر إصدار من\n"
                "  https://github.com/AQBassam/phd-research-kit/releases/latest/download/phd-research-kit-latest.plugin\n"
                "  ثم أضفه كما أضفت الحزمة أول مرة.\n"
                "- في Claude Code: claude plugin marketplace update bahith\n"
                "  ثم: claude plugin update phd-research-kit@bahith\n"
                "  ثم ابدأ جلسة جديدة.\n"
                "- الخطوات بالصور: {site}/guide/#update"),
        "why": {"offline": "لم أصل إلى موقع الحزمة", "unreadable": "لم أستطع قراءة الملف",
                "unexpected": "الملف على غير الشكل المتوقع"},
        "fail": ("تعذّر التحقق الآن: {why}. افتح {site}/guide/#update لترى آخر إصدار، "
                 "وقارنه بإصدارك {v}."),
    },
    "en": {
        "yours": "Your kit: version {v}.",
        "latest": "Latest published: {v} ({d}).",
        "latest_nodate": "Latest published: {v}.",
        "same": "You have the latest version. Nothing to do.",
        "ahead": "Your version is newer than the one on the site, so there is nothing to update.",
        "newer": "An update is available. What's new: {site}/changelog/",
        "how": ("How to update:\n"
                "- Claude app (browser or desktop): download the latest file from\n"
                "  https://github.com/AQBassam/phd-research-kit/releases/latest/download/phd-research-kit-latest.plugin\n"
                "  and add it the way you added the kit the first time.\n"
                "- Claude Code: claude plugin marketplace update bahith\n"
                "  then: claude plugin update phd-research-kit@bahith\n"
                "  then start a new session.\n"
                "- Step by step: {site}/guide/#update"),
        "why": {"offline": "the kit's site could not be reached", "unreadable": "the file could not be read",
                "unexpected": "the file is not in the expected form"},
        "fail": "Could not check now: {why}. Open {site}/guide/#update to see the latest version and compare it with yours ({v}).",
    },
}


def as_tuple(v):
    return tuple(int(x) for x in v.split("."))


def read_published(path=None):
    """(version, date or None). Raises ValueError with a short reason when the file cannot be used."""
    try:
        if path:
            raw = Path(path).read_bytes()[:MAX_BYTES + 1]
        else:
            req = urllib.request.Request(URL, headers={"User-Agent": "phd-research-kit-update-check"})
            with urllib.request.urlopen(req, timeout=10) as r:  # noqa: S310 (fixed https URL)
                raw = r.read(MAX_BYTES + 1)
    except (OSError, ValueError) as e:  # URLError, timeouts, missing file
        raise ValueError("offline" if not path else "unreadable") from e
    if len(raw) > MAX_BYTES:
        raise ValueError("unexpected")
    try:
        data = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as e:
        raise ValueError("unexpected") from e
    if not isinstance(data, dict):
        raise ValueError("unexpected")
    ver, date = data.get("version"), data.get("date")
    if not isinstance(ver, str) or not VER_RX.match(ver):
        raise ValueError("unexpected")
    if not (isinstance(date, str) and DATE_RX.match(date)):
        date = None
    return ver, date


def main(argv=None):
    ap = argparse.ArgumentParser(description="Check, on request, whether a newer version of the kit is published.")
    ap.add_argument("--lang", choices=("ar", "en"), default="ar")
    ap.add_argument("--file", help="read a saved version.json instead of the site")
    ap.add_argument("--installed", help=argparse.SUPPRESS)  # tests only: compare with this version instead of VERSION
    a = ap.parse_args(argv)
    installed = a.installed if a.installed and VER_RX.match(a.installed) else VERSION
    t = TEXT[a.lang]
    print(t["yours"].format(v=installed))
    try:
        ver, date = read_published(a.file)
    except ValueError as e:
        print(t["fail"].format(why=t["why"][str(e)], site=SITE, v=installed))
        return 2
    print(t["latest"].format(v=ver, d=date) if date else t["latest_nodate"].format(v=ver))
    mine, theirs = as_tuple(installed), as_tuple(ver)
    if theirs == mine:
        print(t["same"])
        return 0
    if theirs < mine:
        print(t["ahead"])
        return 0
    print(t["newer"].format(site=SITE))
    print(t["how"].format(site=SITE))
    return 1


if __name__ == "__main__":
    sys.exit(main())
