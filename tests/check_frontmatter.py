#!/usr/bin/env python3
"""check_frontmatter.py — parse every SKILL.md front matter with a real YAML parser (lesson F-02).

check_routing.py guards the known pitfalls without a YAML library; this check needs PyYAML and is run in CI.
Exit 0 = every skill has a mapping with a name and a description of at most 1024 characters.
"""
import sys
from pathlib import Path
for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass
try:
    import yaml
except ImportError:
    sys.exit("check_frontmatter.py needs PyYAML: pip install pyyaml")

ROOT = Path(__file__).resolve().parent.parent
bad = 0
skills = sorted(ROOT.glob("skills/*/SKILL.md"))
for p in skills:
    text = p.read_text(encoding="utf-8")
    parts = text.split("---", 2)
    if not text.startswith("---") or len(parts) < 3:
        print(f"FAIL  {p.parent.name}: no front matter"); bad += 1; continue
    try:
        fm = yaml.safe_load(parts[1])
    except yaml.YAMLError as e:
        print(f"FAIL  {p.parent.name}: YAML does not parse: {str(e).splitlines()[0]}"); bad += 1; continue
    if not isinstance(fm, dict) or fm.get("name") != p.parent.name or not isinstance(fm.get("description"), str):
        print(f"FAIL  {p.parent.name}: front matter needs name == folder name and a string description"); bad += 1; continue
    if len(fm["description"]) > 1024:
        print(f"FAIL  {p.parent.name}: description is {len(fm['description'])} characters (max 1024)"); bad += 1; continue
    print(f"PASS  {p.parent.name} ({len(fm['description'])} chars)")
print(f"\n{len(skills) - bad} of {len(skills)} skills have valid front matter")
sys.exit(1 if bad or not skills else 0)
