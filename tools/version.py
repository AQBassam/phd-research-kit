#!/usr/bin/env python3
"""One version number for the whole kit: .claude-plugin/plugin.json is the only place it is written by hand.

    python tools/version.py                 # show the version and every copy of it
    python tools/version.py check           # exit 1 if any copy differs from plugin.json
    python tools/version.py check --release v1.9.0
                                            # also: the tag matches, and CHANGELOG.md has a finished section for it
    python tools/version.py set 1.9.0       # write 1.9.0 into plugin.json, sync, and date the CHANGELOG section
                                            # ("## Unreleased" becomes "## 1.9.0 — <today>")
    python tools/version.py sync            # copy plugin.json's version into every place listed in TARGETS

The guide, the site's version.json (tools/build_site.py writes it), llms.txt and the release files take the version
from plugin.json when they are built, so they are not listed here. TARGETS are the files that must carry it literally: scripts that a student runs
on their own computer print it, and the README, the landing page and the print stylesheet are read as they are.
Historical mentions ("new in 1.6.0", "tested with 1.8.1") are not touched: each target matches one exact pattern.
"""
import argparse
import datetime
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PLUGIN = ROOT / ".claude-plugin" / "plugin.json"
V = r"\d+\.\d+\.\d+"
CHANGELOG_STUB = "اكتب ملاحظات الإصدار هنا"

# (glob, regex with one group around the version, how many matches each file must have)
TARGETS = [
    ("skills/*/scripts/*.py", rf'^VERSION = "({V})"$', None),   # None: files that have it, exactly once
    ("README.md", rf"\*\*الإصدار ({V})\*\* ·", 1),
    ("site/index.html", rf"<dd>منشور، الإصدار ({V})،", 1),
    ("site/en/index.html", rf"<dd>Published, version ({V}),", 1),
    ("guide/style.css", rf'content: "دليل تشغيل حزمة الباحث · ({V})"', 1),
]


def source_version():
    return json.loads(PLUGIN.read_text(encoding="utf-8"))["version"]


def copies():
    """[(path, version found, match span)] for every target occurrence."""
    found = []
    for pattern, rx, need in TARGETS:
        files = sorted(ROOT.glob(pattern))
        if not files:
            raise SystemExit(f"version.py: no file matches {pattern}")
        for f in files:
            text = f.read_text(encoding="utf-8")
            ms = list(re.finditer(rx, text, re.M))
            if need is None and not ms:
                continue
            if need is None and len(ms) != 1 or need is not None and len(ms) != need:
                raise SystemExit(f"version.py: {f.relative_to(ROOT)} should have the version once at /{rx}/, found {len(ms)}")
            found += [(f, m.group(1), m.span(1)) for m in ms]
    return found


def check(release_tag=None):
    want, bad = source_version(), []
    for f, v, _ in copies():
        if v != want:
            bad.append(f"{f.relative_to(ROOT)}: {v}")
    if release_tag is not None:
        if release_tag != f"v{want}":
            bad.append(f"release tag {release_tag} does not match plugin.json v{want}")
        log = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
        m = re.search(rf"^## {re.escape(want)} — \d{{4}}-\d{{2}}-\d{{2}}\s*$(.*?)(?=^## |\Z)", log, re.M | re.S)
        if not m:
            bad.append(f"CHANGELOG.md has no '## {want} — YYYY-MM-DD' section")
        elif CHANGELOG_STUB in m.group(1) or not m.group(1).strip():
            bad.append(f"CHANGELOG.md section {want} is still the placeholder")
    if bad:
        print(f"plugin.json says {want}; these differ:\n  " + "\n  ".join(bad) +
              "\nFix: python tools/version.py sync" + (" (and the CHANGELOG section)" if release_tag else ""))
        return 1
    print(f"version {want}: plugin.json and {len(copies())} copies agree" + (f"; tag {release_tag} ok" if release_tag else ""))
    return 0


def sync():
    want, changed = source_version(), set()
    by_file = {}
    for f, v, span in copies():
        if v != want:
            by_file.setdefault(f, []).append(span)
    for f, spans in by_file.items():
        text = f.read_text(encoding="utf-8")
        for a, b in sorted(spans, reverse=True):
            text = text[:a] + want + text[b:]
        f.write_text(text, encoding="utf-8")
        changed.add(str(f.relative_to(ROOT)))
    print(f"version {want}: " + (f"updated {', '.join(sorted(changed))}" if changed else "nothing to change"))


def set_version(new):
    if not re.fullmatch(V, new):
        raise SystemExit(f"version.py: '{new}' is not X.Y.Z")
    raw = PLUGIN.read_text(encoding="utf-8")
    raw2, n = re.subn(rf'("version": *")({V})(")', rf"\g<1>{new}\g<3>", raw, count=1)
    if n != 1:
        raise SystemExit("version.py: no version field in plugin.json")
    PLUGIN.write_text(raw2, encoding="utf-8")
    sync()
    log_path = ROOT / "CHANGELOG.md"
    log = log_path.read_text(encoding="utf-8")
    if re.search(rf"^## {re.escape(new)} — ", log, re.M):
        return
    heading = f"## {new} — {datetime.date.today().isoformat()}"
    if re.search(r"^## Unreleased[ \t]*$", log, re.M):
        log = re.sub(r"^## Unreleased[ \t]*$", heading, log, count=1, flags=re.M)
        print(f"CHANGELOG.md: 'Unreleased' is now '{heading[3:]}'")
    else:
        log = re.sub(r"^(# Changelog\s*\n)", rf"\1\n{heading}\n\n{CHANGELOG_STUB}\n", log, count=1)
        print(f"CHANGELOG.md: added '{heading[3:]}' with a placeholder; write the notes before the release")
    log_path.write_text(log, encoding="utf-8")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd")
    c = sub.add_parser("check")
    c.add_argument("--release", metavar="TAG", help="also check a release tag (vX.Y.Z) and its CHANGELOG section")
    sub.add_parser("sync")
    s = sub.add_parser("set")
    s.add_argument("version")
    a = ap.parse_args()
    if a.cmd == "check":
        sys.exit(check(a.release))
    if a.cmd == "sync":
        sync()
    elif a.cmd == "set":
        set_version(a.version)
    else:
        print(f"plugin.json: {source_version()}")
        for f, v, _ in copies():
            print(f"  {v}  {f.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
