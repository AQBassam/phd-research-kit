#!/usr/bin/env python3
"""Build the .plugin file (a zip of the plugin) from the files git tracks.

    python tools/build_plugin.py            # dist/phd-research-kit-v<ver>.plugin and dist/phd-research-kit-latest.plugin

The two files are identical; the "latest" name gives the site and the README a link that never changes:
https://github.com/AQBassam/phd-research-kit/releases/latest/download/phd-research-kit-latest.plugin
Left out: what only builds or serves the kit (site, guide sources, workflows, build tools, the marketplace file).
The zip is reproducible: same files, same order, same timestamps.
"""
import argparse
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from docs_lib import ROOT, changelog_entry, version  # noqa: E402

EXCLUDE_DIRS = ("site/", "guide/", ".github/", "tools/", "docs/guide/", "build/", "dist/")
EXCLUDE_FILES = {".claude-plugin/marketplace.json", "docs/README.md"}


def plugin_files():
    out = subprocess.check_output(["git", "ls-files", "--cached", "--others", "--exclude-standard", "-z"],
                                  cwd=ROOT, text=True)
    files = sorted({f for f in out.split("\0") if f})
    keep = [f for f in files if not f.startswith(EXCLUDE_DIRS) and f not in EXCLUDE_FILES and (ROOT / f).is_file()]
    for need in (".claude-plugin/plugin.json", "README.md", "LICENSE"):
        if need not in keep:
            raise SystemExit(f"build_plugin: {need} is missing")
    return keep


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default=str(ROOT / "dist"))
    a = ap.parse_args()
    ver = version()
    date, _ = changelog_entry(ver)
    y, m, d = map(int, (date or "2026-01-01").split("-"))
    stamp = (y, m, d, 0, 0, 0)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    target = out / f"phd-research-kit-v{ver}.plugin"
    files = plugin_files()
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for f in files:
            info = zipfile.ZipInfo(f, stamp)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = (0o755 if (ROOT / f).stat().st_mode & 0o111 else 0o644) << 16
            z.writestr(info, (ROOT / f).read_bytes())
    latest = out / "phd-research-kit-latest.plugin"
    shutil.copyfile(target, latest)
    print(f"{target.name} and {latest.name}: {len(files)} files, {target.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
