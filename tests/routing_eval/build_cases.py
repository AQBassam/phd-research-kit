"""Build the `claude plugin eval` routing suite from cases.json (one case directory per request).

Run from the plugin root:  python tests/routing_eval/build_cases.py
Then:  claude plugin eval . --eval-dir tests/routing_eval/suite --ablation none --runs 3 --no-publish
"""
import json, pathlib, shutil

HERE = pathlib.Path(__file__).parent
SUITE = HERE / "suite"
SKILLS = ["phd-scoping", "phd-literature", "phd-design", "phd-analysis", "phd-writing", "phd-language",
          "phd-review", "phd-planning", "phd-dissemination"]
ANY = '"skill"\\s*:\\s*"(?:[\\w-]+:)?(?:' + "|".join(SKILLS) + ')"'

shutil.rmtree(SUITE, ignore_errors=True)
for c in json.load(open(HERE / "cases.json", encoding="utf-8")):
    d = SUITE / c["id"]
    (d / "graders").mkdir(parents=True, exist_ok=True)  # OneDrive may keep an emptied folder
    tags = ", ".join(c["tags"] + (["negative"] if c["expect"] == "none" else ["positive"]))
    (d / "prompt.md").write_text(
        f"---\ntags: [{tags}]\nmax_turns: 2\ntimeout_seconds: 240\n---\n\n{c['prompt']}\n", encoding="utf-8")
    if c["expect"] == "none":
        g = f"---\ntype: tool_used\ntool: Skill\ninput_match: '{ANY}'\nmin: 0\nmax: 0\narm: both\n---\n\nNo skill of this kit fires.\n"
    else:
        rx = '"skill"\\s*:\\s*"(?:[\\w-]+:)?' + c["expect"] + '"'
        g = f"---\ntype: tool_used\ntool: Skill\ninput_match: '{rx}'\nmin: 1\n---\n\n{c['expect']} fires.\n"
    (d / "graders" / "routed.md").write_text(g, encoding="utf-8")
print("cases:", len(list(SUITE.iterdir())))
