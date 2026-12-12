#!/usr/bin/env python3
"""check_routing.py — static checks on skill descriptions and request routing.

What it checks (deterministic, no model needed):
  1. every description exists and is ≤ 1024 characters;
  2. every "(phd-x" referral in the «ليست لـ:» clause names an existing skill;
  3. for each routing case in cases.csv: the cue phrase appears in the expected
     skill's claim part (before «ليست لـ:») and in NO other skill's claim part;
  4. "none" cases: the cue (if any) appears only in a «ليست لـ:» clause, never in a claim.

What it does NOT do: run Claude. Real triggering also depends on the model. For a
behavioural check, give each request in cases.csv to Claude with the plugin installed
and record which skill loads (see README in this folder).
"""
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

ROOT = Path(__file__).resolve().parent.parent.parent
skills = {}
for f in sorted((ROOT / "skills").glob("*/SKILL.md")):
    t = f.read_text(encoding="utf-8")
    m = re.match(r"---\nname: (.+)\ndescription: (.+)\n---", t)
    if not m:
        sys.exit(f"bad frontmatter: {f}")
    desc = m.group(2)
    if not desc.startswith('"') and (": " in desc or " #" in desc):
        sys.exit(f"F-02 {f.parent.name}: the description has ': ' or ' #' outside quotes, so its YAML front matter "
                 "does not parse and the skill would load with no description; write it as a double-quoted string")
    if desc.startswith('"'):  # double-quoted YAML scalar, so that ': ' inside the text parses (1.6.0)
        desc = json.loads(desc)
    claim, _, notfor = desc.partition("ليست لـ:")  # 1.8.0: Arabic-first descriptions; the exclusions follow «ليست لـ:»
    skills[m.group(1)] = {"desc": desc, "claim": claim, "notfor": notfor}

fails = 0


def bad(msg):
    global fails
    fails += 1
    print("FAIL  " + msg)


for name, s in skills.items():
    if len(s["desc"]) > 1024:
        bad(f"{name}: description {len(s['desc'])} > 1024 chars")
    for ref in re.findall(r"\((phd-[a-z]+)", s["notfor"]):
        if ref not in skills:
            bad(f"{name}: 'ليست لـ' refers to unknown skill {ref}")
print(f"Descriptions: {len(skills)} skills, longest {max(len(s['desc']) for s in skills.values())} chars")

rows = list(csv.DictReader(open(Path(__file__).parent / "cases.csv", encoding="utf-8")))
ok = 0
for r in rows:
    exp, cue = r["expected_skill"], r["cue"]
    label = f"[{r['id']}] {r['request']} → {exp}"
    if exp == "ambiguous" or (exp == "none" and not cue):
        print(f"SKIP  {label} (no deterministic owner by design)")
        continue
    claimers = [n for n, s in skills.items() if cue in s["claim"]]
    if exp == "none":
        if claimers:
            bad(f"{label}: cue «{cue}» is claimed by {claimers}")
        elif not any(cue in s["notfor"] for s in skills.values()):
            bad(f"{label}: out-of-scope cue «{cue}» not declared in any 'ليست لـ' clause")
        else:
            ok += 1
            print(f"PASS  {label}")
        continue
    if exp not in skills:
        bad(f"{label}: unknown expected skill")
    elif claimers != [exp]:
        bad(f"{label}: cue «{cue}» claimed by {claimers or 'no skill'}")
    else:
        ok += 1
        print(f"PASS  {label}")
print(f"\nRouting cases: {ok} passed, {fails} failed")
sys.exit(1 if fails else 0)
