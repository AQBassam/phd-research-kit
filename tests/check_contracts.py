#!/usr/bin/env python3
"""check_contracts.py — the structural contracts between the manifest, the skills and the shared core.

    python tests/check_contracts.py              # exit 1 on a broken contract
    python tests/check_contracts.py --root DIR   # check a copy (used by run_all.py)

  catalogue   9 skills, the number both manifests announce; the marketplace carries no version of its own
  referrals   every «phd-…» named in a skill or shared file exists
  paths       every reference, script, asset or shared file a skill names exists
  core        every skill reads shared/integrity-rules.md
  ledger      one claim_ledger.py; the template has its columns; its verdicts are the protocol's
"""
import argparse
import csv
import json
import re
import sys
for _stream in (sys.stdout, sys.stderr):  # UTF-8 output on Windows consoles and pipes (P-01)
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass
from pathlib import Path

SKILLS = 9
NAME = re.compile(r"(?<![\w-])phd-[a-z]+(?![\w-])")
NOT_SKILLS = {"phd-research"}  # the start of «phd-research-kit»
PATH = re.compile(r"(?<![\w.<-])((?:\.\./)*(?:(?:shared|references|scripts|assets|university-profiles|skills|phd-[a-z]+)/)+"
                  r"[\w.-]+\.(?:md|py|csv|json|lbx))(?![\w-])")


def check(root):
    bad = []
    read = lambda p: p.read_text(encoding="utf-8")
    skills = {f.parent.name: f for f in sorted((root / "skills").glob("*/SKILL.md"))}

    if len(skills) != SKILLS:
        bad.append(f"catalogue: {len(skills)} skills, expected {SKILLS}")
    plugin = json.loads(read(root / ".claude-plugin/plugin.json"))
    market = json.loads(read(root / ".claude-plugin/marketplace.json"))
    for phrase in (f"{len(skills)} مهارات", f"{len(skills)} skills"):
        if phrase not in plugin["description"]:
            bad.append(f"catalogue: plugin.json's description does not say «{phrase}»")
    if len(market["plugins"]) != 1 or market["plugins"][0]["name"] != plugin["name"]:
        bad.append("catalogue: the marketplace should list exactly the plugin of plugin.json")
    if any("version" in p for p in market["plugins"]) or "version" in market.get("metadata", {}):
        bad.append("catalogue: marketplace.json has a version; plugin.json is the only source")

    docs = sorted((root / "skills").rglob("*.md")) + sorted((root / "shared").rglob("*.md"))
    for f in docs:
        rel = f.relative_to(root).as_posix()
        text = read(f)
        for name in sorted(set(NAME.findall(text)) - NOT_SKILLS - set(skills)):
            bad.append(f"referrals: {rel} names unknown skill {name}")
        base = root / "skills" / f.relative_to(root).parts[1] if rel.startswith("skills/") else None
        for n, line in enumerate(text.splitlines(), 1):
            for ref in PATH.findall(line):
                places = [f.parent, root, root / "skills", root / "shared"] + ([base] if base else [])
                if base is None or "phd-" in line:  # a shared file, or a line that names the other skill
                    places += [s.parent for s in skills.values()]
                if not any((p / ref).is_file() for p in places):
                    bad.append(f"paths: {rel}:{n} names {ref}, which does not exist")

    for name, f in skills.items():
        if "shared/integrity-rules.md" not in read(f):
            bad.append(f"core: {name} does not read shared/integrity-rules.md")

    scripts = sorted((root / "skills").rglob("claim_ledger.py"))
    if [s.relative_to(root).as_posix() for s in scripts] != ["skills/phd-review/scripts/claim_ledger.py"]:
        bad.append("ledger: claim_ledger.py belongs to phd-review, once")
        return bad
    source = read(scripts[0])
    columns = re.search(r"^COLUMNS = (\[.*?\])", source, re.M | re.S)
    template = next(csv.reader(read(root / "shared/claim-ledger-template.csv").splitlines()))
    if not columns or json.loads(columns.group(1)) != template:
        bad.append("ledger: shared/claim-ledger-template.csv does not have the script's columns")
    protocol = read(root / "skills/phd-review/references/fact-check-protocol.md")
    block = re.search(r"^VERDICTS = \{(.*?)^\}", source, re.M | re.S)
    for label in re.findall(r':\s*"([^"]+)"', block.group(1) if block else ""):
        if f"— {label}**" not in protocol:
            bad.append(f"ledger: the verdict «{label}» is not in fact-check-protocol.md §5")
    return bad


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", default=str(Path(__file__).resolve().parent.parent))
    bad = check(Path(ap.parse_args().root))
    for b in bad:
        print("FAIL  " + b)
    print(f"Contracts: {len(bad)} broken" if bad else "Contracts: OK")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
