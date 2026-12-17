#!/usr/bin/env python3
"""Run the routing eval twice, with the skill descriptions of another branch (default: main) and with this branch,
on the same prompts, then print the results side by side. Needs Claude Code signed in (it runs `claude plugin eval`).

    python tests/routing_eval/compare_language.py                 # tags la lh nh no wr re, 3 runs, Sonnet
    python tests/routing_eval/compare_language.py --tags la lh    # fewer prompts, cheaper
    python tests/routing_eval/compare_language.py --report-only routing-results   # print an earlier run again

Without Claude Code credit, the same run can go on GitHub Actions with an API key: see
.github/workflows/routing-eval.yml (it runs only when someone starts it).

Why these tags: la = the language prompts behind the 1.8.0 figures; lh = new language prompts written for 1.10.0
and not used while the description was rewritten; nh + no = requests that must NOT load any skill (a wider
description must not catch an ordinary email or menu); wr + re = the skills next to phd-language, which a wider
description could take requests from. Only the skills differ between the two runs: the prompts are this branch's.
"""
import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def run(target, out, tags, runs, model, max_cost=None, jobs=None):
    # shutil.which finds claude.cmd / claude.exe on Windows too; a bare "claude" would miss claude.cmd.
    exe = shutil.which("claude") or sys.exit("claude not found on PATH: install Claude Code and sign in first")
    cmd = [exe, "plugin", "eval", str(target), "--eval-dir", "tests/routing_eval/suite", "--ablation", "none",
           "--runs", str(runs), "--model", model, "--no-publish", "--trust-plugin", "--threshold", "0",
           "--json", str(out), "--tag", *tags]
    if max_cost:
        cmd += ["--max-cost-usd", str(max_cost)]
    if jobs:
        cmd += ["--concurrency", str(jobs)]
    print("+", " ".join(cmd), flush=True)
    subprocess.run(cmd, check=False)
    if not out.exists():
        sys.exit(f"no result written to {out}")


def table(path):
    d = json.loads(Path(path).read_text(encoding="utf-8"))
    if d.get("partial"):
        print(f"WARNING {path}: partial run ({d.get('partialReason')}); runs that failed to start count as failures")
    groups, fails = defaultdict(lambda: [0, 0]), {}
    for c in d["cases"]:
        rs = c["arms"]["with"]
        ok = sum(1 for r in rs if r.get("passed"))
        err = sum(1 for r in rs if r.get("error"))
        g = groups[c["name"].split("-")[0]]
        g[0] += ok; g[1] += len(rs)
        if ok < len(rs):
            fails[c["name"]] = f"{ok}/{len(rs)}" + (f" ({err} errored)" if err else "")
    return d, groups, fails


def report(before, after):
    (db, gb, fb), (da, ga, fa) = table(before), table(after)
    print(f"\nClaude Code {da.get('claudeVersion')}, model {da['suite'].get('modelOverride') or 'default'}")
    print(f"{'group':6} {'before':>9} {'after':>9}")
    tb = ta = [0, 0]
    for k in sorted(set(gb) | set(ga)):
        b, a = gb.get(k, [0, 0]), ga.get(k, [0, 0])
        tb, ta = [tb[0] + b[0], tb[1] + b[1]], [ta[0] + a[0], ta[1] + a[1]]
        print(f"{k:6} {b[0]:>4}/{b[1]:<4} {a[0]:>4}/{a[1]:<4}")
    print(f"{'total':6} {tb[0]:>4}/{tb[1]:<4} {ta[0]:>4}/{ta[1]:<4}")
    print("not all runs passed, before:", fb or "none")
    print("not all runs passed, after: ", fa or "none")
    print(f"cost USD: before {db.get('costUsd')}, after {da.get('costUsd')}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--base", default="main", help="branch or tag whose skills/ make the 'before' run")
    ap.add_argument("--tags", nargs="+", default=["la", "lh", "nh", "no", "wr", "re"])
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--model", default="sonnet")
    ap.add_argument("--out", default="routing-results")
    ap.add_argument("--report-only", metavar="DIR")
    ap.add_argument("--max-cost-usd", type=float, help="cost ceiling for EACH of the two runs (before and after)")
    ap.add_argument("-j", "--concurrency", type=int, help="agent runs at once, 1-8 (default: Claude Code's own)")
    a = ap.parse_args()
    if a.report_only:
        report(Path(a.report_only) / "before.json", Path(a.report_only) / "after.json")
        return
    out = Path(a.out).resolve(); out.mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.mkdtemp(prefix="bahith-before-"))
    try:
        subprocess.run(["git", "-C", str(ROOT), "worktree", "add", "--detach", "-q", str(tmp / "kit"), "HEAD"], check=True)
        subprocess.run(["git", "-C", str(tmp / "kit"), "checkout", "-q", a.base, "--", "skills"], check=True)
        run(tmp / "kit", out / "before.json", a.tags, a.runs, a.model, a.max_cost_usd, a.concurrency)
    finally:
        subprocess.run(["git", "-C", str(ROOT), "worktree", "remove", "--force", str(tmp / "kit")], check=False)
        shutil.rmtree(tmp, ignore_errors=True)
    run(ROOT, out / "after.json", a.tags, a.runs, a.model, a.max_cost_usd, a.concurrency)
    report(out / "before.json", out / "after.json")


if __name__ == "__main__":
    main()
