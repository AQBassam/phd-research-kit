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
import ast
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
    for phrase in (f"{len(skills)} مهارات", f"{len(skills)} skills"):
        if phrase not in plugin["description"]:
            bad.append(f"catalogue: plugin.json's description does not say «{phrase}»")
    market_file = root / ".claude-plugin/marketplace.json"
    if market_file.is_file():
        market = json.loads(read(market_file))
    else:  # the built .plugin leaves the marketplace file and tools/ out; the repository has both
        market = {"plugins": [{"name": plugin["name"]}]}
        if (root / "tools").is_dir():
            bad.append("catalogue: .claude-plugin/marketplace.json is missing")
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
                places = [f.parent]
                if not ref.startswith("../"):  # «../…» means one thing: relative to the file that says it
                    places += [root, root / "skills", root / "shared"] + ([base] if base else [])
                if not ref.startswith("../") and (base is None or "phd-" in line):  # a shared file, or a line that names the other skill
                    places += [s.parent for s in skills.values()]
                if not any((p / ref).is_file() for p in places):
                    bad.append(f"paths: {rel}:{n} names {ref}, which does not exist")

    for name, f in skills.items():
        if "\n1. Read `../../shared/integrity-rules.md` (" not in read(f):
            bad.append(f"core: {name} does not read shared/integrity-rules.md")

    scripts = sorted((root / "skills").rglob("claim_ledger.py"))
    if [s.relative_to(root).as_posix() for s in scripts] != ["skills/phd-review/scripts/claim_ledger.py"]:
        bad.append("ledger: claim_ledger.py belongs to phd-review, once")
        return bad
    values = {}
    for node in ast.parse(read(scripts[0])).body:
        if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") in ("COLUMNS", "VERDICTS", "TYPES", "STATUSES"):
            values[node.targets[0].id] = ast.literal_eval(node.value)
    template = root / "shared/claim-ledger-template.csv"
    if not template.is_file():
        bad.append("ledger: shared/claim-ledger-template.csv is missing")
    elif list(csv.reader(read(template).splitlines())) != [values.get("COLUMNS")]:
        bad.append("ledger: shared/claim-ledger-template.csv is not the script's columns and nothing else")
    protocol = read(root / "skills/phd-review/references/fact-check-protocol.md")
    section = protocol.partition("## 5. Verdicts")[2].partition("\n## ")[0]
    labels = {en.lower().replace(" ", "_"): ar for en, ar in re.findall(r"^\| \*\*(.+?) — (.+?)\*\* \|", section, re.M)}
    skill = read(skills["phd-review"])
    listed = re.search(r"a `claim` and a `type`: ([a-z, ]+)\.", skill)
    if not listed or set(re.split(r", | or ", listed.group(1))) != set(values.get("TYPES", ())):
        bad.append("ledger: the claim types in phd-review's SKILL.md and the script differ")
    listed = re.search(r"^- `source_status`: (.*)", skill, re.M)
    if not listed or not set(values.get("STATUSES", ())) == set(re.findall(r"`(\w+)`", listed.group(1))):
        bad.append("ledger: the source_status values in phd-review's SKILL.md and the script differ")
    for ar in values.get("VERDICTS", {}).values():
        if f"— {ar}**" not in skill:
            bad.append(f"ledger: phd-review's SKILL.md does not list the verdict «{ar}»")
    if set(re.findall(r'claim_ledger\.py" +(\w+)', skill)) != {"init", "check"}:
        bad.append("ledger: phd-review's SKILL.md should show the commands init and check")
    if not labels or labels != values.get("VERDICTS"):
        bad.append("ledger: the script's verdicts and fact-check-protocol.md §5 differ")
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
