#!/usr/bin/env python3
"""run_all.py — reproducible test suite for the PhD Research Kit scripts.

Usage (from anywhere):
    python3 tests/run_all.py            # all tests
    python3 tests/run_all.py -k stats   # only tests whose name contains "stats"
    python3 tests/run_all.py -v         # show output of failing tests

All fixtures in tests/fixtures/ are synthetic (no real participants).
Expected statistical values were computed independently of the kit with
pingouin 0.5 / statsmodels 0.14 / scipy (see tests/EXPECTED.md), and the
sample-size values are G*Power 3.1 reference results.
Exit code 0 = all passed.
"""
import argparse
import platform
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FX = ROOT / "tests" / "fixtures"
S = {
    "stats": ROOT / "skills/phd-analysis/scripts/apa_stats.py",
    "size": ROOT / "skills/phd-design/scripts/sample_size.py",
    "bib": ROOT / "skills/phd-literature/scripts/bib_tools.py",
    "refs": ROOT / "skills/phd-review/scripts/reference_audit.py",
    "lint": ROOT / "skills/phd-language/scripts/text_lint.py",
    "plan": ROOT / "skills/phd-planning/scripts/thesis_plan.py",
}
TMP = Path(tempfile.mkdtemp(prefix="phdkit_tests_"))
D, B, R, L = FX / "data", FX / "bib", FX / "refs", FX / "lint"

# (name, script, args, expected exit: 0 | "fail", [regexes that must appear], [regexes that must NOT appear])
CASES = [
    # ---------------- apa_stats: data integrity (Critical X-01, N-07, N-08, X-23)
    ("stats: Arabic-Indic digits converted, text cell STOPS the run", "stats",
     [D / "dirty.csv", "ttest", "--dv", "بعدي", "--group", "الجنس"], "fail",
     [r"20 value\(s\) in Arabic-Indic digits converted", r"STOP: \[بعدي\] 1 non-numeric value\(s\) \(values hidden; add --show-values to print them\) in file rows \[27\]"],
     [r"APA:", r"غائب"]),
    ("stats: offending values printed only with --show-values", "stats",
     [D / "dirty.csv", "ttest", "--dv", "بعدي", "--group", "الجنس", "--show-values"], "fail", [r"\['غائب'\] in file rows \[27\]"], []),
    ("stats: --allow-coerce warning also hides values", "stats",
     [D / "dirty.csv", "describe", "--cols", "بعدي", "--allow-coerce"], 0, [r"values hidden"], [r"غائب"]),
    ("stats: --allow-coerce reports what was treated as missing", "stats",
     [D / "dirty.csv", "ttest", "--dv", "بعدي", "--group", "الجنس", "--allow-coerce"], 0,
     [r"WARNING \(treated as missing\)", r"Rows used: 59 of 60"], []),
    ("stats: Arabic thousands separator ٬ read as a number", "stats",
     [D / "thou.csv", "describe", "--cols", "الراتب"], 0, [r"الراتب\s+45\s+1516\.31"], [r"STOP"]),
    ("stats: decimal commas in a comma-separated file STOP", "stats",
     [D / "decimal_comma.csv", "describe", "--cols", "x"], "fail", [r"decimal commas"], []),
    ("stats: identifier columns flagged, school type not", "stats",
     [D / "ids.csv", "inspect"], 0,
     [r"student_id .*IDENTIFIER\?", r"رقم الطالب .*IDENTIFIER\?", r"Email .*IDENTIFIER\?", r"Possible identifying columns"],
     [r"نوع المدرسة .*IDENTIFIER"]),
    ("stats: UTF-16, Windows-1256 and semicolon files load", "stats",
     [D / "u16.csv", "ttest", "--dv", "بعدي", "--group", "الجنس"], 0, [r"t\(57\.91\) = -3\.19"], []),
    ("stats: Windows-1256 file loads with a note", "stats",
     [D / "main_cp1256.csv", "ttest", "--dv", "بعدي", "--group", "الجنس"], 0, [r"Windows-1256", r"t\(57\.91\) = -3\.19"], []),
    ("stats: semicolon-separated file loads", "stats",
     [D / "semi.csv", "ttest", "--dv", "بعدي", "--group", "الجنس"], 0, [r"t\(57\.91\) = -3\.19"], []),
    ("stats: .xlsx with a wrong sheet name lists sheets", "stats",
     [D / "main.xlsx", "describe", "--cols", "q1", "--sheet", "nope"], "fail", [r"Sheets in the file: \['Sheet1'\]"], [r"Traceback"]),
    # ---------------- apa_stats: values vs independent computation (A-01, A-19, X-24)
    ("stats: Welch t matches pingouin; CIs labelled (A-01)", "stats",
     [D / "main.csv", "ttest", "--dv", "بعدي", "--group", "الجنس"], 0,
     [r"t\(57\.91\) = -3\.19, p = \.002, Mdiff = -6\.21, 95% CI \[-10\.10, -2\.32\], d = -0\.81, 95% CI \[-1\.34, -0\.29\]"], []),
    ("stats: one-way ANOVA matches pingouin (F = 0.995)", "stats",
     [D / "main.csv", "anova", "--dv", "بعدي", "--group", "الخبرة"], 0, [r"F\(2, 57\) = 1\.00, p = \.376"], []),
    ("stats: unequal variances → Welch ANOVA is the APA line", "stats",
     [D / "welch.csv", "anova", "--dv", "y", "--group", "g"], 0,
     [r"APA: Welch F\(2, 20\.11\) = 1\.70, p = \.207"], [r"Tukey"]),
    ("stats: Games–Howell matches pingouin", "stats",
     [D / "gameshowell.csv", "anova", "--dv", "y", "--group", "g"], 0,
     [r"Games–Howell", r"a − b: diff = -2\.76, p = \.014", r"a − c: .*p = \.250", r"b − c: .*p = \.794"], []),
    ("stats: ANCOVA matches pingouin (F = 1.874, np2 = .063)", "stats",
     [D / "main.csv", "ancova", "--dv", "بعدي", "--group", "الخبرة", "--covariate", "قبلي"], 0,
     [r"F\(2, 56\) = 1\.87, p = \.163, partial η² = \.06"], [r"Effect \(η²\)"]),
    ("stats: Cronbach's α matches pingouin (.644)", "stats",
     [D / "main.csv", "reliability", "--cols", "q1", "q2", "q3", "q4", "q5"], 0, [r"Cronbach's α = \.64"], []),
    ("stats: reverse-keyed item and listwise loss reported", "stats",
     [D / "rev.csv", "reliability", "--cols", "q1", "q2", "q3", "q4", "q5"], 0,
     [r"Rows used \(complete cases on all items\): 30 of 60", r"α = \.19", r"NEGATIVE item-total r: q5"], []),
    ("stats: regression matches statsmodels (R² = .469, F = 25.21)", "stats",
     [D / "main.csv", "regression", "--dv", "بعدي", "--ivs", "قبلي", "x1"], 0, [r"F\(2, 57\) = 25\.21", r"R² = \.47"], []),
    ("stats: categorical predictor stops with dummy-coding hint", "stats",
     [D / "main.csv", "regression", "--dv", "بعدي", "--ivs", "الجنس"], "fail", [r"dummy-code"], [r"Traceback"]),
    ("stats: Pearson r matches scipy (.68)", "stats",
     [D / "main.csv", "corr", "--cols", "قبلي", "بعدي"], 0, [r"r\(58\) = \.68, p < \.001"], []),
    ("stats: chi-square matches scipy (1.88, df 2)", "stats",
     [D / "main.csv", "chisq", "--row", "الجنس", "--col", "الخبرة"], 0, [r"χ²\(2, N = 60\) = 1\.88"], []),
    ("stats: Mann–Whitney p matches pingouin; z consistent", "stats",
     [D / "ties.csv", "mannwhitney", "--dv", "y", "--group", "g"], 0, [r"U = 282\.0, z = 2\.26, p = \.024"], []),
    ("stats: constant variable → undefined, never 'large'", "stats",
     [D / "const.csv", "corr", "--cols", "q1", "const"], 0, [r"undefined"], [r"\[large\]"]),
    ("stats: Likert bands refuse values outside 1–5", "stats",
     [D / "main.csv", "describe", "--cols", "بعدي", "--bands", "5"], "fail", [r"outside 1–5"], []),
    ("stats: environment versions printed for reproducibility", "stats",
     [D / "main.csv", "describe", "--cols", "q1"], 0, [r"Environment: Python \d+\.\d+.*scipy \d"], []),
    # ---------------- sample_size: G*Power 3.1 reference values (X-17)
    ("size: t test d=.5 → 128 (G*Power)", "size", ["ttest", "--d", "0.5"], 0, [r"total N = 128\b"], []),
    ("size: paired dz=.5 → 34", "size", ["paired", "--d", "0.5"], 0, [r"N = 34 pairs"], []),
    ("size: paired dz=.4 → 52", "size", ["paired", "--d", "0.4"], 0, [r"N = 52 pairs"], []),
    ("size: ANOVA f=.25, k=3 → 159", "size", ["anova", "--f", "0.25", "--groups", "3"], 0, [r"total N = 159\b"], []),
    ("size: correlation r=.3 → 84 (exact)", "size", ["correlation", "--r", "0.3"], 0, [r"N = 84\b"], []),
    ("size: correlation r=.3 one-tailed → 67", "size", ["correlation", "--r", "0.3", "--tails", "1"], 0, [r"N = 67\b"], []),
    ("size: regression f²=.15, 5 predictors → 92", "size", ["regression", "--f2", "0.15", "--predictors", "5"], 0, [r"N = 92\b"], []),
    ("size: chi-square w=.3, df=2 → 108", "size", ["chisq", "--w", "0.3", "--df", "2"], 0, [r"N = 108\b"], []),
    ("size: Krejcie & Morgan N=1000 → 278", "size", ["survey", "--population", "1000"], 0, [r"Krejcie.*→ 278"], []),
    ("size: response rate inflates invitations", "size", ["survey", "--population", "4200", "--response-rate", "0.7"], 0, [r"invite 353 / 0\.7 = 505"], []),
    ("size: percentage typed as 5 is refused with a hint", "size", ["survey", "--population", "4200", "--margin", "5"], "fail", [r"did you mean 0\.05"], []),
    ("size: ICC without cluster size is refused", "size", ["inflate", "--n", "128", "--icc", "0.05"], "fail", [r"--icc needs --cluster"], []),
    ("size: design effect and attrition", "size", ["inflate", "--n", "128", "--attrition", "0.2", "--icc", "0.05", "--cluster", "25"], 0, [r"Recruit: 352"], []),
    # ---------------- bib_tools (Critical X-02, X-09, X-10)
    ("bib: same title, different authors are NOT merged", "bib", ["dedupe", B / "b.bib", "--apply", "--out", TMP / "b.bib"], 0,
     [r"Same title, DIFFERENT works", r"No duplicates found"], [r"removed as duplicate"]),
    ("bib: same DOI detected; conflicts shown before merging", "bib", ["dedupe", B / "lib.bib"], 0,
     [r"\[same DOI\] vdb = vdb_dup", r"differs on 'author'", r"Report only"], []),
    ("bib: --apply never changes authors; merge log written", "bib", ["dedupe", B / "lib.bib", "--apply", "--out", TMP / "lib.bib"], 0,
     [r"CONFLICT on 'author' — kept «van der Berg, Jan and García-López, María and Lee, K\.»", r"Merge log"], []),
    ("bib: @string macro, $[0,1)$ title, malformed key handled", "bib", ["audit", B / "lib.bib"], 0,
     [r"malformed key", r"Entries: 9"], [r"interval .*missing required"]),
    ("bib: RIS record without ER kept with a note; T2 → booktitle", "bib", ["audit", B / "a.ris"], 0,
     [r"no closing 'ER' tag", r"2 record\(s\) found, 2 parsed"], [r"booktitle"]),
    # ---------------- reference_audit (X-04, X-05, N-02, N-03)
    ("refs: correct Arabic/English chapter → no false alarms", "refs", [R / "ch.txt"], 0,
     [r"\[1\] Cited in text but NOT in reference list \(0\)", r"\[3\] In reference list but NEVER cited \(0\)"], []),
    ("refs: «انظر:», Hijri years, UNESCO, cf. handled", "refs", [R / "ch2.txt"], 0,
     [r"NOT in reference list \(0\)", r"NEVER cited \(0\)"], []),
    ("refs: seeded errors all detected", "refs", [R / "errors.txt"], 0,
     [r"Jones, 2019", r"Kim, 2020 \| list has: 2018", r"Zed, Q\. \(2015\)", r"Garcia \(2022\)"], []),
    ("refs: IEEE [2]–[4] ranges and mixed forms", "refs", [R / "num.txt"], 0,
     [r"style: numeric", r"never cited \(1\)", r"\[7\] G\. Author", r"Mixed numeric forms"], []),
    ("refs: Vancouver (1), (2,3), (4-6)", "refs", [R / "van.txt"], 0, [r"style: numeric", r"never cited \(0\)", r"not in list \(0\)"], []),
    ("refs: Word auto-numbered reference list", "refs", [R / "autonum.docx"], 0, [r"style: numeric", r"numbered references: 3"], []),
    # ---------------- text_lint (X-11, N-10)
    ("lint: glossary variants and inflections; no duplicate sets", "lint", ["terms", L / "t.txt", "--glossary", L / "glossary.md"], 0,
     [r"preferred: «الاستبيان» \(glossary\)", r"الاستبانة: 2 ×"], [r"(?s)preferred: «الاستبيان».*preferred: «الاستبيان»"]),
    ("lint: Eastern and Persian numerals counted", "lint", ["style", L / "t.txt"], 0, [r"Eastern Arabic/Persian numerals found: 4"], []),
    # ---------------- thesis_plan (X-12, N-04..N-06)
    ("plan: buffer typed as 15 refused with a hint", "plan", ["--deadline", "2027-09-30", "--start", "2026-12-14", "--buffer", "15", "--out", TMP / "a.xlsx"], "fail", [r"did you mean 0\.15"], []),
    ("plan: phase names with commas can be marked done", "plan",
     ["--deadline", "2027-12-31", "--start", "2026-12-13", "--done", "Formatting, references, plagiarism check", "--lang", "en", "--out", TMP / "b.xlsx"], 0,
     [r"Gantt written"], [r"Formatting, references"]),
    ("plan: supervisor reviews inserted after chapters", "plan",
     ["--deadline", "2027-12-31", "--start", "2026-12-13", "--lang", "en", "--out", TMP / "c.xlsx"], 0, [r"Supervisor review: Results chapter \(Ch\.4\)"], []),
    ("plan: past deadline gives a clear message", "plan", ["--deadline", "2026-01-01", "--start", "2026-12-13", "--out", TMP / "d.xlsx"], "fail", [r"is not after the start date"], [r"Traceback"]),
]


def env_line():
    vers = []
    for mod in ("numpy", "scipy", "pandas", "openpyxl"):
        try:
            vers.append(f"{mod} {__import__(mod).__version__}")
        except ImportError:
            vers.append(f"{mod} MISSING")
    return f"Python {platform.python_version()} · " + " · ".join(vers)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("-k", default="")
    ap.add_argument("-v", action="store_true")
    a = ap.parse_args()
    print(f"PhD Research Kit test suite — {env_line()}\n")
    passed = failed = 0
    for name, script, args, exp_exit, must, must_not in CASES:
        if a.k and a.k not in name:
            continue
        cmd = [sys.executable, "-I", str(S[script])] + [str(x) for x in args]
        p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=TMP)
        out = p.stdout + p.stderr
        problems = []
        if exp_exit == 0 and p.returncode != 0:
            problems.append(f"exit {p.returncode}, expected 0")
        if exp_exit == "fail" and p.returncode == 0:
            problems.append("exit 0, expected a stop")
        if "Traceback" in out:
            problems.append("raw traceback")
        problems += [f"missing /{m}/" for m in must if not re.search(m, out)]
        problems += [f"unexpected /{m}/" for m in must_not if re.search(m, out)]
        if problems:
            failed += 1
            print(f"FAIL  {name}\n      " + "; ".join(problems))
            if a.v:
                print("      " + out.replace("\n", "\n      ")[:3000])
        else:
            passed += 1
            print(f"PASS  {name}")
    print(f"\n{passed} passed, {failed} failed")
    shutil.rmtree(TMP, ignore_errors=True)
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
