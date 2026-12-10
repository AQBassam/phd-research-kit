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
import importlib.util
import os
import platform
import re
import shutil
import subprocess
import sys
for _stream in (sys.stdout, sys.stderr):  # UTF-8 output on Windows consoles and pipes (P-01)
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FX = ROOT / "tests" / "fixtures"
CL, AG, BL, V5 = FX / "claims", FX / "agreement", FX / "blind", FX / "v150"
S = {
    "stats": ROOT / "skills/phd-analysis/scripts/apa_stats.py",
    "size": ROOT / "skills/phd-design/scripts/sample_size.py",
    "bib": ROOT / "skills/phd-literature/scripts/bib_tools.py",
    "refs": ROOT / "skills/phd-review/scripts/reference_audit.py",
    "lint": ROOT / "skills/phd-language/scripts/text_lint.py",
    "plan": ROOT / "skills/phd-planning/scripts/thesis_plan.py",
    "es": ROOT / "skills/phd-literature/scripts/effect_sizes.py",
    "lsr": ROOT / "skills/phd-literature/scripts/lit_search.py",
    "dos": ROOT / "skills/phd-literature/scripts/lit_dossier.py",
    "cat": ROOT / "tests/check_catalog.py",
    "blind": ROOT / "skills/phd-dissemination/scripts/blind_check.py",
    "rex": ROOT / "skills/phd-review/scripts/ref_exists.py",
    "fetcher": ROOT / "tests/unit_fetcher.py",
    "qual": ROOT / "skills/phd-analysis/scripts/qual_exchange.py",
    "lint-nocamel": ROOT / "skills/phd-language/scripts/text_lint.py",  # run with PHDKIT_DISABLE_CAMEL=1
}
TMP = Path(tempfile.mkdtemp(prefix="phdkit_tests_"))
D, B, R, L = FX / "data", FX / "bib", FX / "refs", FX / "lint"
LF, OK, NO, GC = FX / "lit", FX / "dossier_ready", FX / "dossier_notready", FX / "gate_cases"
NS = FX / "natural"
OFF = ["--fixtures", LF]  # offline replay of synthetic OpenAlex/Crossref responses
LR, LL = TMP / "lit_records.csv", TMP / "lit_log.csv"
V6, RX = FX / "v160", FX / "refx"
# stateful dossier fixtures (asreview-import / paperqa-import write into the folder): work on copies
for _src, _dst in ((V6 / "asr_base", "asr1"), (V6 / "asr_rule", "asr2"), (V6 / "asr_base", "asr3"),
                   (FX / "dossier_ready", "pqa")):
    shutil.copytree(_src, TMP / _dst)
A1, A2, A3, PQ = TMP / "asr1", TMP / "asr2", TMP / "asr3", TMP / "pqa"
# tests that need an optional module run only where it is importable (reported as SKIP otherwise)
REQUIRES = {"camel: lemma matching finds inflections the suffix rules miss": "camel_tools"}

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
    # ---------------- natural style (1.4.0): patterns, rhythm, meaning preservation, catalogue
    ("natural: Arabic mechanical text — every planted pattern found", "lint", ["style", NS / "ar_mechanical.txt"], 0,
     [r"A1 تضخيم الأهمية", r"A2 نسبة مبهمة", r"A2 تعميم بلا مصدر", r"A4 لغة ترويجية", r"A5 ", r"A6 خاتمة عامة", r"B1 افتتاحية جاهزة: 2",
      r"B2 مفردات مضخمة", r"B3 تركيب مترجم «يلعب دوراً»", r"B4 حشو «تمّ \+ مصدر»", r"B5 ", r"B6 توازٍ سلبي", r"C3 ", r"D1 ", r"E1 بقايا محادثة",
      r"E3 عنصر نائب غير مكتمل", r"¶1: …[^\n]*ويرى الخبراء", r"not an authorship or AI-detection score"], [r"Traceback"]),
    ("natural: clean Arabic academic text — no false alarms", "lint", ["style", NS / "ar_clean.txt"], 0,
     [r"none found", r"0 occurrence\(s\)"], [r"\b[A-E]\d+ "]),
    ("natural: English mechanical text — planted patterns found", "lint", ["style", NS / "en_mechanical.txt"], 0,
     [r"A2 vague attribution", r"A3 superficial -ing tail", r"B1 stock opening", r"B2 inflated vocabulary", r"B3 empty frame",
      r"B6 negative parallelism", r"B10 signposting", r"B11 stacked hedges", r"E1 chat residue"], []),
    ("natural: clean English academic text — no false alarms", "lint", ["style", NS / "en_clean.txt"], 0,
     [r"none found"], [r"\b[A-E]\d+ "]),
    ("natural: monotonous sentence lengths flagged (C1)", "lint", ["style", NS / "monotone.txt"], 0, [r"C1 monotonous"], []),
    ("natural: no score, percentage or 'human-likeness' is ever printed", "lint", ["style", NS / "en_mechanical.txt"], 0, [],
     [r"\d+(\.\d+)?% (human|AI|likely)", r"(?i)human-?likeness:", r"(?i)probability"]),
    ("compare: faithful edit keeps every citation, number and term", "lint",
     ["compare", NS / "before.txt", NS / "after_good.txt", "--glossary", NS / "glossary.md"], 0, [r"MEANING-PRESERVATION CHECK: PASSED"], []),
    ("compare: lost citation/number, added source, replaced term all caught", "lint",
     ["compare", NS / "before.txt", NS / "after_bad.txt", "--glossary", NS / "glossary.md"], "fail",
     [r"(?i)LOST[^\n]*Smith, 2020", r"(?i)ADDED[^\n]*Brown, 2018", r"LOST[^\n]*312", r"ADDED[^\n]*320", r"«الاستبانة»: 1 → 0", r"CHECK: FAILED"], []),
    ("natural: realistic student paragraph — patterns found before the edit", "lint", ["style", NS / "sample" / "original.txt"], 0,
     [r"B1 ", r"B3 تركيب مترجم «يلعب دوراً»: 1", r"B4 حشو «تمّ \+ مصدر»: 2", r"B6 ", r"C3 "], []),
    ("natural: the same paragraph after a natural edit — clean", "lint", ["style", NS / "sample" / "natural.txt"], 0, [r"none found"], []),
    ("compare: the natural edit preserved every citation and number", "lint",
     ["compare", NS / "sample" / "original.txt", NS / "sample" / "natural.txt", "--glossary", NS / "glossary.md"], 0,
     [r"citations: before 2, after 2", r"numbers: before 7, after 7", r"CHECK: PASSED"], []),
    ("compare: swapped authors of narrative citations are caught (W-01)", "lint",
     ["compare", NS / "sample" / "original.txt", NS / "swap_author.txt"], "fail",
     [r"LOST[^\n]*الهنائي \(2021\)", r"ADDED[^\n]*البلوشي \(2021\)", r"CHECK: FAILED"], []),
    ("compare: swapped statistic values and a dropped 'in press' citation are caught (W-02)", "lint",
     ["compare", NS / "stats_before.txt", NS / "stats_after.txt"], "fail",
     [r"(?i)LOST[^\n]*smith, in press", r"LOST[^\n]*M = 2\.84", r"ADDED[^\n]*M = 0\.51", r"CHECK: FAILED"], []),
    ("compare: swapped values behind Arabic statistic labels are caught (re-validation)", "lint",
     ["compare", NS / "arstat_before.txt", NS / "arstat_after.txt"], "fail", [r"LOST[^\n]*المتوسط الحسابي = 2\.84", r"CHECK: FAILED"], []),
    ("natural: A2 citation suppression stops at the clause (re-validation)", "lint", ["style", NS / "a2_clause.txt"], 0,
     [r"A2 vague attribution: 1"], []),
    ("compare: Eastern digits in a citation equal Western digits (W-04)", "lint",
     ["compare", NS / "east_before.txt", NS / "east_after.txt"], 0, [r"citations: before 1, after 1", r"CHECK: PASSED"], []),
    ("compare: states what it does not check", "lint", ["compare", NS / "east_before.txt", NS / "east_after.txt"], 0,
     [r"Not checked by this tool: added interpretations"], []),
    ("natural: legitimate English academic sentences raise no alarm (W-07)", "lint", ["style", NS / "fp_clean.txt"], 0,
     [r"none found"], [r"\b[A-E]\d+ "]),
    ("natural: cited «يرى الباحثون» and role-play «تلعب… دور» are not flagged (W-07)", "lint", ["style", NS / "fp_clean_ar.txt"], 0,
     [r"B4 "], [r"A2 ", r"B3 "]),
    ("natural: «تمّ/تمّت/سيتم/تتم» counted consistently (W-05, W-06)", "lint", ["style", NS / "yatim.txt"], 0,
     [r"«تم/يتم/سيتم/تمت» constructions: 5", r"B4 حشو «تمّ \+ مصدر»: 5"], []),
    ("natural: mixed Arabic/English text checks each paragraph in its language (W-08)", "lint", ["style", NS / "mixed.txt"], 0,
     [r"mixed text: 2 Arabic and 1 English", r"A2 vague attribution", r"A2 نسبة مبهمة", r"B3 empty frame"], []),
    ("natural: damaged .docx gives a clear STOP (W-09)", "lint", ["style", NS / "corrupt.docx"], "fail",
     [r"STOP: corrupt\.docx is not a readable Word file"], []),
    ("compare: needs two files", "lint", ["compare", NS / "before.txt"], "fail", [r"STOP: compare needs two files"], []),
    ("catalogue: every pattern compiles and is documented; no evasion wording", "cat", [], 0, [r"OK"], [r"FAIL"]),
    # ---------------- 1.5.0: claim strength, cross-references, hedges, new style ids, agreement, blind review
    ("claims: causal wording under a correlational design flagged", "lint", ["claims", CL / "corr_overclaim.txt", "--design", "correlational"], "fail",
     [r"causal-under-noncausal-design", r"over-claiming", r"significance-without-test"], [r"score"]),
    ("claims: clean correlational text has no findings", "lint", ["claims", CL / "corr_clean.txt", "--design", "correlational"], 0,
     [r"\b0 finding|no finding|none found"], [r"causal-under-noncausal-design"]),
    ("claims: experimental design allows causal verbs", "lint", ["claims", CL / "corr_overclaim.txt", "--design", "experimental"], "fail",
     [r"over-claiming"], [r"causal-under-noncausal-design"]),
    ("claims: without --design the causal check is skipped with a note", "lint", ["claims", CL / "corr_overclaim.txt"], "fail",
     [r"no --design given"], [r"causal-under-noncausal-design"]),
    ("compare: removed hedges warned; added stronger wording fails", "lint", ["compare", CL / "hedge_before.txt", CL / "hedge_after.txt"], "fail",
     [r"hedges: CHECK", r"STRONGER WORDING ADDED"], []),
    ("xref: gap, uncited caption and caption-less citation reported", "lint", ["xref", CL / "xref_bad.txt"], "fail",
     [r"(?i)gap", r"(?i)not cited", r"(?i)no caption"], []),
    ("xref: consistent numbering passes", "lint", ["xref", CL / "xref_good.txt"], 0, [r"no problems|0 problem"], [r"gap"]),
    ("style: new Arabic ids A8, B13, B14, B15, C6 detected", "lint", ["style", FX / "style" / "new_patterns_ar.txt"], 0,
     [r"A8 ", r"B13 ", r"B14 ", r"B15 ", r"C6 "], [r"detect(?:ion)? score:"]),
    ("style: new English ids A8, B13, B14, B15, C6 detected", "lint", ["style", FX / "style" / "new_patterns_en.txt"], 0,
     [r"A8 novelty", r"B13 empty", r"B14 boilerplate", r"B15 vague", r"C6 citation"], []),
    ("agreement: kappa .625 and PABAK .700 match the 2x2 table", "dos", ["agreement", "--a", AG / "screen_A.csv", "--b", AG / "screen_B.csv", "--stage", "title_abstract"], 0,
     [r"Observed agreement = 0\.850", r"kappa = 0\.625", r"PABAK = 0\.700", r"Disagreements to resolve \(15\)"], []),
    ("agreement: disagreements written to CSV", "dos", ["agreement", "--a", AG / "screen_A.csv", "--b", AG / "screen_B.csv", "--stage", "title_abstract", "--out", TMP / "dis.csv"], 0,
     [r"dis\.csv"], []),
    ("agreement: wrong stage stops with a clear message", "dos", ["agreement", "--a", AG / "screen_A.csv", "--b", AG / "screen_B.csv", "--stage", "full_text"], "fail",
     [r"no record screened by both"], []),
    ("blind: metadata, tracked changes, footer, names, funding reported", "blind", [BL / "manuscript.docx", "--names", "جامعة السلطان قابوس|Abu Qasida"], "fail",
     [r"creator = «Bassam Abu Qasida»", r"Company = «Ministry of Education»", r"tracked changes\] by Bassam", r"footer1", r"named term", r"acknowledgement/funding"], []),
    ("blind: self-reference phrase «دراستنا السابقة» flagged", "blind", [BL / "manuscript.docx"], "fail", [r"self-reference"], []),
    ("blind: --clean writes a copy with metadata blanked", "blind", [BL / "manuscript.docx", "--clean", TMP / "blind.docx"], "fail",
     [r"Written: .*blind\.docx"], []),
    ("blind: --clean refuses to overwrite the original", "blind", [BL / "manuscript.docx", "--clean", BL / "manuscript.docx"], "fail",
     [r"must write a new file"], []),
    ("blind: clean text passes", "blind", [BL / "clean.txt"], 0, [r"Nothing identifying found"], []),
    # ---------------- 1.5.0 independent validation (Y-xx) regressions
    ("Y-01 claims: Arabic design name «وصفي ارتباطي» maps to correlational", "lint", ["claims", V5 / "c_ar.txt", "--design", "وصفي ارتباطي"], "fail",
     [r"design: correlational", r"causal-under-noncausal-design"], []),
    ("Y-01 claims: causal-comparative is a non-causal design", "lint", ["claims", V5 / "c_ar.txt", "--design", "causal-comparative"], "fail",
     [r"causal-under-noncausal-design"], []),
    ("Y-01 claims: misspelt design stops with the accepted list", "lint", ["claims", V5 / "c_ar.txt", "--design", "corelational"], "fail",
     [r"STOP: unknown --design", r"causal-comparative"], [r"Traceback"]),
    ("Y-02 claims: non-causal English sentences not flagged", "lint", ["claims", V5 / "c_en.txt", "--design", "correlational"], "fail",
     [r"proved that feedback"], [r"Table 2 show", r"Due to missing", r"increased from 2019", r"p ≥ \.05", r"causal-under"]),
    ("Y-02 claims: «تؤدي إلى المدرسة», «نتيجة لذلك», «على إثر» not flagged", "lint", ["claims", V5 / "c_ar.txt", "--design", "correlational"], "fail",
     [r"يؤدي التعلم النشط", r"أثبتت"], [r"المدرسة", r"نتيجة لذلك", r"إثر", r"عند مستوى", r"ت = "]),
    ("Y-03 xref: plural and range citations count («الجدولان», Tables 1 and 2, Figures 1–2)", "lint", ["xref", V5 / "x1.txt"], 0,
     [r"0 problem"], [r"NOT CITED"]),
    ("Y-03/Y-04 xref: «الجدول (3) يبين…» is a citation, not a duplicate caption", "lint", ["xref", V5 / "x3.txt"], 0,
     [r"Tables: 3 caption"], [r"DUPLICATE", r"NOT CITED"]),
    ("Y-04 xref: 'Table 1 presents…' is a citation; Table S1 only noted", "lint", ["xref", V5 / "x2.txt"], 0,
     [r"supplementary table S1"], [r"DUPLICATE", r"NOT CITED"]),
    ("Y-09 xref: Arabic decimal separator «٣٫١» read as 3.1", "lint", ["xref", V5 / "x4.txt"], 0, [r"0 problem"], [r"GAP"]),
    ("Y-05 compare: a new causal claim is caught even when another is removed", "lint", ["compare", V5 / "b2.txt", V5 / "a2.txt"], "fail",
     [r"STRONGER WORDING ADDED: «cause» \+1"], []),
    ("Y-13 compare: 'Owing to' → 'Due to' is not stronger wording", "lint", ["compare", V5 / "b3.txt", V5 / "a3.txt"], 0,
     [r"CHECK: PASSED"], [r"STRONGER"]),
    ("Y-06 blind: title, description, custom property, footnote, moveTo author found", "blind",
     [V5 / "dirty.docx", "--names", "Abu Qasida|Sultan Qaboos University|بسّام"], "fail",
     [r"title = «Study by Bassam»", r"description = «draft by Bassam", r"Reviewer = «Bassam", r"footnote:", r"Mover Name",
      r"\[lastModifiedBy\] «بسّام»", r"The authors' earlier work", r"We previously reported", r"كما اوضحنا"], []),
    ("Y-06 blind: --clean blanks title, description and custom properties", "blind", [V5 / "dirty.docx", "--clean", TMP / "y06.docx"], "fail",
     [r"Written: .*y06\.docx"], []),
    ("Y-06 blind: cleaned copy has no property findings", "blind", [TMP / "y06.docx"], "fail",
     [r"self-reference"], [r"\[document properties\]", r"\[custom properties\]"]),
    ("Y-10 blind: ordinary sentences about funding and «الدراسات السابقة» not flagged", "blind", [V5 / "clean.docx"], "fail",
     [r"creator = «python-docx»"], [r"Funding for public", r"الدعم المالي", r"رقم المشروع", r"self-reference"]),
    ("Y-07 agreement: two decisions for one record by one reviewer stop", "dos", ["agreement", "--a", V5 / "d1.csv", "--b", V5 / "d2.csv", "--stage", "title_abstract"], "fail",
     [r"two different decisions"], []),
    ("Y-07 agreement: not_retrieved left out of the table", "dos", ["agreement", "--a", V5 / "n1.csv", "--b", V5 / "n2.csv", "--stage", "full_text"], 0,
     [r"Not retrieved \(left out"], []),
    ("Y-11 agreement: one category only → kappa undefined, no deflation note", "dos", ["agreement", "--a", V5 / "e1.csv", "--b", V5 / "e2.csv", "--stage", "title_abstract"], 0,
     [r"kappa = undefined"], [r"nan", r"deflated"]),
    ("Y-11 agreement: missing file says file not found", "dos", ["agreement", "--a", V5 / "nope.csv", "--b", V5 / "e2.csv", "--stage", "title_abstract"], "fail",
     [r"file not found"], []),
    ("Y-12 style: dated first, Likert anchor, value-given hedge, «متعددة الأبعاد» not flagged", "lint", ["style", V5 / "s_ar.txt"], 0,
     [r"B14"], [r"A8 ", r"B15 ", r"B13 "]),
    ("Z-01 claims: «سيؤدي», «وتأثير», «لأثر» caught under a correlational design", "lint", ["claims", V5 / "z_ar.txt", "--design", "correlational"], "fail",
     [r"سيؤدي التدريب", r"وتأثير البرنامج", r"لأثر الحوافز", r"أدى ذلك"], []),
    ("Z-07 claims: 'Due to time on task' and 'These results in' caught", "lint", ["claims", V5 / "z_en.txt", "--design", "correlational"], "fail",
     [r"Due to time on task", r"These results in higher"], [r"results in turn"]),
    ("Z-03 xref: one-line caption 'Table 1 Descriptive Statistics' recognised", "lint", ["xref", V5 / "y1.txt"], 0, [r"0 problem"], [r"NO CAPTION"]),
    ("Z-02 xref: 'In Table 1, 120 teachers' is not table 120", "lint", ["xref", V5 / "y2.txt"], 0, [r"0 problem"], [r"table 120"]),
    ("Z-02 xref: «الجدول (1) إلى 12 حالة» is not a range of tables", "lint", ["xref", V5 / "y3.txt"], 0, [r"0 problem"], [r"table 12", r"table 2"]),
    ("Z-06 compare: tense change leads→led is not stronger wording", "lint", ["compare", V5 / "cb1.txt", V5 / "ca1.txt"], 0, [r"CHECK: PASSED"], [r"STRONGER"]),
    ("Z-06 compare: added 'has an effect on' is stronger wording", "lint", ["compare", V5 / "cb3.txt", V5 / "ca3.txt"], "fail", [r"STRONGER WORDING ADDED"], []),
    ("Z-04 blind: 'supported by Smith (2020)', 'funded by the ministry in 2015', «يشكر المعلمون» not flagged", "blind", [V5 / "fp.docx"], "fail",
     [r"«Funding»"], [r"supported by Smith", r"funded by the ministry", r"يشكر المعلمون", r"Our own findings"]),
    ("Z-05 agreement: a 'Final' reviewer row is not a within-reviewer conflict", "dos", ["agreement", "--a", V5 / "fa.csv", "--b", V5 / "fb.csv", "--stage", "title_abstract"], 0,
     [r"kappa = "], [r"two different decisions"]),
    ("Y-12 style: English dated first, quoted anchor and value-given hedge not flagged", "lint", ["style", V5 / "s_en.txt"], 0,
     [r"B13 empty"], [r"A8 novelty", r"B15 vague"]),
    # ---------------- thesis_plan (X-12, N-04..N-06)
    ("plan: buffer typed as 15 refused with a hint", "plan", ["--deadline", "2027-09-30", "--start", "2026-12-14", "--buffer", "15", "--out", TMP / "a.xlsx"], "fail", [r"did you mean 0\.15"], []),
    ("plan: phase names with commas can be marked done", "plan",
     ["--deadline", "2027-12-31", "--start", "2026-12-13", "--done", "Formatting, references, plagiarism check", "--lang", "en", "--out", TMP / "b.xlsx"], 0,
     [r"Gantt written"], [r"Formatting, references"]),
    ("plan: supervisor reviews inserted after chapters", "plan",
     ["--deadline", "2027-12-31", "--start", "2026-12-13", "--lang", "en", "--out", TMP / "c.xlsx"], 0, [r"Supervisor review: Results chapter \(Ch\.4\)"], []),
    ("plan: past deadline gives a clear message", "plan", ["--deadline", "2026-01-01", "--start", "2026-12-13", "--out", TMP / "d.xlsx"], "fail", [r"is not after the start date"], [r"Traceback"]),
    # ---------------- effect_sizes (1.3.0): values vs Borenstein et al. (2009) and pingouin
    ("es: means → d and g match Borenstein worked example", "es",
     ["means", "--m1", "103", "--sd1", "5.5", "--n1", "50", "--m2", "100", "--sd2", "4.5", "--n2", "50"], 0,
     [r"d = 0\.597, 95% CI \[0\.196, 0\.998\], var = 0\.0418", r"g = 0\.592, .*var = 0\.0411"], []),
    ("es: t → d matches pingouin (0.733)", "es", ["t", "--t", "2.84", "--n1", "30", "--n2", "30"], 0, [r"d = 0\.733"], []),
    ("es: r → d and Fisher-z CI match pingouin", "es", ["r", "--r", ".5", "--n", "100"], 0,
     [r"d = 1\.155", r"r = 0\.500, 95% CI \[0\.337, 0\.634\]"], []),
    ("es: odds ratio with CI → d (logit method)", "es", ["or", "--or", "2", "--lo", "1.2", "--hi", "3.33"], 0,
     [r"d = 0\.382, 95% CI \[0\.101, 0\.664\], var = 0\.0206"], []),
    ("es: η² → Cohen's f for ANOVA power", "es", ["eta2", "--eta2", ".06"], 0, [r"Cohen's f = 0\.253"], []),
    ("es: paired t gives dz with a warning", "es", ["paired", "--t", "3", "--n", "25"], 0, [r"d = 0\.600", r"not interchangeable"], []),
    ("es: negative SD and n < 2 refused (V-08)", "es",
     ["means", "--m1", "1", "--sd1", "-2", "--n1", "10", "--m2", "0", "--sd2", "-2", "--n2", "10"], "fail", [r"STOP: standard deviations must be > 0"], []),
    ("es: groups of n = 1 refused (V-08)", "es", ["t", "--t", "2", "--n1", "1", "--n2", "1"], "fail", [r"STOP: each group needs n ≥ 2"], []),
    ("es: OR without its value, or with reversed CI, refused (V-09)", "es", ["or", "--or", "2", "--lo", "3", "--hi", "1"], "fail",
     [r"STOP: need 0 < lower CI < OR < upper CI"], []),
    ("es: OR from incomplete 2×2 table refused (V-09)", "es", ["or", "--a", "1", "--b", "2"], "fail", [r"STOP: missing value\(s\): c, d"], []),
    ("es: r outside [-1, 1] refused", "es", ["r", "--r", "1.2", "--n", "50"], "fail", [r"STOP: r must be between -1 and 1"], []),
    ("es: batch converts rows and counts the failed row", "es",
     ["batch", "--in", LF / "effects_in.csv", "--out", TMP / "eff.csv"], 0,
     [r"6 converted, 1 not converted"], []),
    ("es: summary per outcome excludes dz and gives a planning value", "es",
     ["summary", "--in", TMP / "eff.csv", "--outcome", "literacy"], 0,
     [r"Outcome: literacy", r"k = 5", r"Planning value suggested: 0\.471", r"sample_size\.py ttest --d 0\.47"], [r"outcomes pooled"]),
    ("es: summary --metric r also excludes paired dz (V-07)", "es", ["summary", "--in", TMP / "eff.csv", "--metric", "r", "--outcome", "practice"], 0,
     [r"Excluded 1 paired dz"], []),
    # ---------------- lit_search (1.3.0), replayed offline from synthetic API responses (run in order)
    ("lit: search logs hits, retrieved and new records", "lsr",
     OFF + ["search", "--query", "assessment literacy", "--from", "2015", "--to", "2025", "--query-id", "Q1", "--records", LR, "--log", LL], 0,
     [r"\[Q1\] OpenAlex reported 4 hit\(s\); retrieved 4; new records 4"], []),
    ("lit: a second search removes duplicates across searches", "lsr",
     OFF + ["search", "--query", "teacher assessment", "--lang", "en", "--query-id", "Q2", "--records", LR, "--log", LL], 0,
     [r"retrieved 2; new records 1 \(duplicates of earlier searches: 1\)"], []),
    ("lit: Arabic search in OpenAlex warns about coverage", "lsr",
     OFF + ["search", "--query", "الثقافة التقييمية", "--lang", "ar", "--query-id", "Q3", "--records", LR, "--log", LL], 0,
     [r"few Arabic-language works"], []),
    ("lit: truncated retrieval is reported, not hidden", "lsr",
     OFF + ["search", "--query", "assessment literacy", "--max", "2", "--query-id", "Q9", "--records", TMP / "x.csv", "--log", TMP / "xl.csv"], 0,
     [r"retrieved first 2 of 4"], []),
    ("lit: import from an Arabic database (RIS) with hit count", "lsr",
     OFF + ["import", "--file", LF / "arabic.ris", "--source", "Dar Almandumah", "--query", "الثقافة التقييمية", "--hits", "41",
            "--query-id", "Q4", "--records", LR, "--log", LL], 0, [r"imported 2 record\(s\); new 2"], []),
    ("lit: snowball round 1 finds backward and forward candidates", "lsr",
     OFF + ["snowball", "--screening", LF / "screening_r1.csv", "--round", "1", "--records", LR, "--log", LL], 0,
     [r"New candidate records: 3 \(backward 2, forward 1\)", r"Not found in OpenAlex .*R0006",
      r"WARNING: citing works truncated for R0001 \(300 of 500\)"], []),
    ("lit: snowball round 1 without included studies STOPS, logs nothing (V-01)", "lsr",
     OFF + ["snowball", "--screening", LF / "screening_empty.csv", "--round", "1", "--records", LR, "--log", TMP / "nolog.csv"], "fail",
     [r"round 1 needs seeds"], [r"Saturation reached"]),
    ("lit: import of a missing file STOPS (V-10)", "lsr",
     ["import", "--file", TMP / "nope.csv", "--source", "X", "--query", "q", "--query-id", "Q8", "--records", TMP / "n.csv", "--log", TMP / "nl.csv"],
     "fail", [r"file not found"], []),
    ("lit: two works with same title/year/surname but different initials are kept (V-13)", "lsr",
     ["import", "--file", LF / "editorials.csv", "--source", "X", "--query", "q", "--hits", "2", "--query-id", "Q8",
      "--records", TMP / "ed.csv", "--log", TMP / "edl.csv"], 0, [r"imported 2 record\(s\); new 2; duplicates 0"], []),
    ("lit: DOI written as a www.doi.org URL with a trailing period still matches (V-12)", "lsr",
     ["recall", "--records", LR, "--known", LF / "known_doi_url.csv"], 0, [r"1 of 1 known studies found"], []),
    ("lit: wildcard in an OpenAlex query is flagged (V-11)", "lsr",
     OFF + ["search", "--query", "teacher*", "--query-id", "Q7", "--records", TMP / "w.csv", "--log", TMP / "wl.csv"], "fail",
     [r"OpenAlex has no wildcard"], []),
    ("lit: recall check against known studies (Arabic diacritics ignored)", "lsr",
     ["recall", "--records", LR, "--known", LF / "known_studies.csv"], 0,
     [r"4 of 5 known studies found = 80%", r"MISSING: Assessment for learning in Omani primary schools"], [r"MISSING: الثقافة"]),
    ("lit: verify flags a retraction and a missing DOI", "lsr",
     OFF + ["verify", "--records", LR, "--screening", LF / "screening_r1.csv", "--out", TMP / "verify.csv"], 0,
     [r"Verified 3 record\(s\): NO_DOI 1, RETRACTED 1, VERIFIED 1", r"R0002  RETRACTED"], []),
    ("lit: offline replay refuses an unrecorded request", "lsr",
     OFF + ["search", "--query", "zzz", "--query-id", "Q0", "--records", TMP / "z.csv", "--log", TMP / "zl.csv"], "fail",
     [r"offline replay has no response"], []),
    ("lit: export included studies to RIS", "lsr",
     ["export", "--records", LR, "--screening", LF / "screening_r1.csv", "--out", TMP / "inc.ris"], 0, [r"Exported 3 record\(s\)"], []),
    # ---------------- lit_dossier (1.3.0)
    ("dossier: init creates templates and never overwrites", "dos", ["init", "--dir", TMP / "dz", "--lang", "ar"], 0,
     [r"created: protocol\.csv, concepts\.csv", r"handoff\.csv"], []),
    ("dossier: complete synthetic dossier is READY (13/13)", "dos", ["readiness", "--dir", OK], 0,
     [r"VERDICT: READY  \(13 pass, 0 warn, 0 fail of 13\)", r"planning d ≈ 0\.60"], [r"FAIL\]"]),
    ("dossier: gaps are caught and verdict is NOT READY", "dos", ["readiness", "--dir", NO], "fail",
     [r"\[FAIL\] C4 .*4 known studies", r"\[FAIL\] C6 .*without a reason: R0011", r"\[FAIL\] C7 .*R0002 not verified",
      r"\[FAIL\] C9 ", r"\[FAIL\] C11 ", r"\[FAIL\] C12 .*unknown search\(es\) Q9", r"\[FAIL\] C13 .*analysis",
      r"VERDICT: NOT READY"], [r"\[FAIL\] C1 ", r"\[FAIL\] C5 "]),
    ("dossier: PRISMA 2020 counts use the hits each database reported (V-06)", "dos", ["prisma", "--dir", OK], 0,
     [r"Dar Almandumah: n = 41  \(only 2 exported", r"Records identified: n = 59", r"not exported for screening .*n = 50",
      r"Duplicates removed before screening: n = 1", r"Records identified: n = 4 \(unique new: 3\)",
      r"Studies included in the review: n = 4"], []),
    ("gate: a snowball 'round' with no seeds is not saturation (V-01)", "dos", ["readiness", "--dir", GC / "v01_snowball_without_seeds"], "fail",
     [r"\[FAIL\] C5 .*without seeds", r"NOT READY"], []),
    ("gate: invalid screening vocabulary fails C6 (V-02)", "dos", ["readiness", "--dir", GC / "v02_screening_vocabulary"], "fail",
     [r"\[FAIL\] C6 .*decision 'excluded'.*stage 'Full text'"], []),
    ("gate: unresolved reviewer disagreement fails C6 (V-02)", "dos", ["readiness", "--dir", GC / "v02_reviewer_conflict"], "fail",
     [r"\[FAIL\] C6 .*R0001 full_text: exclude vs include"], []),
    ("gate: one database spelled three ways counts once (V-03)", "dos", ["readiness", "--dir", GC / "v03_one_database_three_spellings"], "fail",
     [r"\[FAIL\] C2 .*1 database\(s\): OpenAlex"], []),
    ("gate: 'not appraised' and blank roles fail C9 and C10 (V-04)", "dos", ["readiness", "--dir", GC / "v04_no_appraisal_no_roles"], "fail",
     [r"\[FAIL\] C9 ", r"\[FAIL\] C10 "], []),
    ("gate: a truncated last snowball round is not saturation (N-01)", "dos", ["readiness", "--dir", GC / "n01_truncated_last_round"], "fail",
     [r"\[FAIL\] C5 .*round\(s\) 2 truncated"], []),
    ("gate: a truncated earlier round also blocks saturation (R-01)", "dos", ["readiness", "--dir", GC / "r01_truncated_earlier_round"], "fail",
     [r"\[FAIL\] C5 .*round\(s\) 1 truncated"], []),
    ("gate: a re-run of a truncated round clears it (R-02)", "dos", ["readiness", "--dir", GC / "r02_truncated_round_rerun"], 0,
     [r"\[PASS\] C5 ", r"VERDICT: READY"], []),
    ("gate: 'Robust regression' is not an appraisal tool (R-03)", "dos", ["readiness", "--dir", GC / "r03_not_a_tool"], "fail",
     [r"\[FAIL\] C9 .*not listed in appraisal-tools\.md.*R0001"], []),
    ("gate: contradictory consensus rows fail C6 (N-02)", "dos", ["readiness", "--dir", GC / "n02_consensus_rows_disagree"], "fail",
     [r"\[FAIL\] C6 .*consensus rows disagree"], []),
    ("gate and lit_search agree: consensus beats a later reviewer row (N-03)", "dos", ["readiness", "--dir", GC / "n03_consensus_then_reviewer"], "fail",
     [r"\[PASS\] C6 .*3 included", r"\[FAIL\] C11 .*R0001"], []),
    ("lit_search exports the same 3 includes as the gate (N-03)", "lsr",
     ["export", "--records", GC / "n03_consensus_then_reviewer" / "records.csv", "--screening",
      GC / "n03_consensus_then_reviewer" / "screening.csv", "--out", TMP / "n03.ris"], 0, [r"Exported 3 record\(s\)"], []),
    ("gate: hits that are not a whole number ≥ retrieved fail C3 (N-04)", "dos", ["readiness", "--dir", GC / "n04_bad_hit_counts"], "fail",
     [r"\[FAIL\] C3 .*Q1 \(hits 'many'.*Q3 \(hits '-5'.*Q4 \(hits '0', retrieved 1\)"], []),
    ("gate: valid tool spellings pass, 'لم يُقيَّم' fails C9 (N-05)", "dos", ["readiness", "--dir", GC / "n05_appraisal_spellings"], "fail",
     [r"\[FAIL\] C9 .*1 without a tool and an overall judgement: R0009"], [r"not listed in appraisal-tools"]),
    ("gate: Saudi Digital Library recognised as an Arabic database by name (N-06)", "dos",
     ["readiness", "--dir", GC / "n06_saudi_digital_library"], "fail", [r"\[PASS\] C2 .*Arabic: المكتبة الرقمية السعودية"], []),
    ("gate: effect from a record that is not included fails C11 (V-14)", "dos", ["readiness", "--dir", GC / "v14_effect_from_unknown_record"], "fail",
     [r"\[FAIL\] C11 .*R9999"], []),
    ("dossier: Arabic RTL workbook with readiness first", "dos", ["build", "--dir", OK, "--out", TMP / "d.xlsx", "--lang", "ar"], 0,
     [r"15 sheets; readiness: READY"], []),
    # ================= 1.6.0 =================
    # ---------------- ref_exists.py: offline replay of real Crossref/OpenAlex/Semantic Scholar responses
    ("refs exist: DOI match → VERIFIED with the source named", "rex",
     ["--fixtures", RX / "live", RX / "refs_mixed.txt", "--out", TMP / "rx.csv"], 0,
     [r"\[1\] VERIFIED — Crossref \(DOI\)", r"title similarity ≥ 0\.90", r"≥ 60% author overlap"], [r"(?<!never ')fabricat", r"suspicious"]),
    ("refs exist: no DOI → found by title search", "rex",
     ["--fixtures", RX / "live", RX / "refs_mixed.txt", "--out", TMP / "rx.csv"], 0,
     [r"\[2\] VERIFIED — Crossref \(title search\)", r"\[9\] VERIFIED — Crossref \(title search\)"], []),
    ("refs exist: wrong year and author → METADATA_MISMATCH with fields and labelled fix", "rex",
     ["--fixtures", RX / "live", RX / "refs_mixed.txt", "--out", TMP / "rx.csv"], 0,
     [r"\[3\] METADATA_MISMATCH", r"cited 1968, index 1960", r"first author cited «Fleiss», index «Cohen»",
      r"Suggested: from Crossref \(check against the source"], []),
    ("refs exist: < 60% author overlap with 3+ authors flagged (RefChecker rule)", "rex",
     ["--fixtures", RX / "live", RX / "refs_mixed.txt", "--out", TMP / "rx.csv"], 0,
     [r"\[4\] METADATA_MISMATCH", r"only 25% of the 4 cited authors"], []),
    ("refs exist: unresolvable DOI → title match, DOI listed once", "rex",
     ["--fixtures", RX / "live", RX / "refs_mixed.txt", "--out", TMP / "rx.csv"], 0,
     [r"\[5\] METADATA_MISMATCH", r"cited DOI 10\.1191/1478088706qp063ob does not resolve; index DOI 10\.1191/1478088706qp063oa"],
     [r"cited 10\.1191/1478088706qp063ob, index"]),
    ("refs exist: invented work → NOT_FOUND with sources and queries, never 'fabricated'", "rex",
     ["--fixtures", RX / "live", RX / "refs_mixed.txt", "--out", TMP / "rx.csv"], 0,
     [r"\[6\] NOT_FOUND", r"not found in Crossref, OpenAlex, Semantic Scholar", r"Searched: Crossref: query\.bibliographic=Neural",
      r"never 'fabricated'"], [r"\[6\] .*(fake|suspicious)"]),
    ("refs exist: Arabic entry not found → Arabic databases named, not suspicious", "rex",
     ["--fixtures", RX / "live", RX / "refs_mixed.txt", "--out", TMP / "rx.csv"], 0,
     [r"\[7\] NOT_FOUND", r"not found in international indexes; check دار المنظومة / المنهل / معرفة / the journal site"], [r"suspicious"]),
    ("refs exist: retracted work flagged (same rule as lit_search verify)", "rex",
     ["--fixtures", RX / "live", RX / "refs_mixed.txt", "--out", TMP / "rx.csv"], 0,
     [r"\[8\] VERIFIED", r"RETRACTED or withdrawn", r"RETRACTED: reference\(s\) 8"], []),
    ("refs exist: network failure is UNREACHABLE, never a verdict", "rex",
     ["--fixtures", RX / "down", RX / "refs_down.txt", "--out", TMP / "rxd.csv"], 0,
     [r"\[1\] UNREACHABLE", r"this says nothing about the reference", r"\[2\] NOT_FOUND .*", r"not checked in Semantic Scholar: UNREACHABLE"],
     [r"\[1\] NOT_FOUND"]),
    ("refs exist: .bib library read; venue mismatch with HTML entities decoded", "rex",
     ["--fixtures", RX / "live", RX / "refs.bib", "--out", TMP / "rxb.csv"], 0,
     [r"\[1\] VERIFIED", r"\[2\] METADATA_MISMATCH", r"index «Assessment in Education: Principles, Policy & Practice»"], [r"&amp;"]),
    ("refs exist: --out equal to the input is refused (the list is never edited)", "rex",
     ["--fixtures", RX / "live", RX / "refs_mixed.txt", "--out", RX / "refs_mixed.txt"], "fail",
     [r"never edits it"], []),
    ("refs exist: unsupported file type stops cleanly", "rex",
     ["--fixtures", RX / "live", V6 / "answers.jsonl"], "fail", [r"unsupported file type"], []),
    # ---------------- ASReview LAB bridge
    ("asreview: C6 fails before screening the new records", "dos", ["readiness", "--dir", A1], "fail",
     [r"\[FAIL\] C6 .*4 record\(s\) never screened"], []),
    ("asreview: export writes unscreened records with the id column", "dos",
     ["asreview-export", "--dir", A1, "--out", TMP / "asr_in.csv"], 0,
     [r"Exported 4 unscreened record\(s\)", r"kit_record_id, title, abstract, authors, doi, year", r"1 record\(s\) have no abstract",
      r"only ORDERS the records"], []),
    ("asreview: unknown ids stop the import, nothing written", "dos",
     ["asreview-import", "--dir", A1, "--file", V6 / "asreview_unknown_id.csv", "--reviewer", "A"], "fail",
     [r"not in this dossier's records\.csv: R0999.*Nothing was written"], []),
    ("asreview: label values other than 1/0/blank stop", "dos",
     ["asreview-import", "--dir", A1, "--file", V6 / "asreview_badlabel.csv", "--reviewer", "A"], "fail",
     [r"label values other than 1/0/blank.*R0012: 'maybe'"], []),
    ("asreview: --stop-rule-met without a pre-registered rule stops", "dos",
     ["asreview-import", "--dir", A1, "--file", V6 / "asreview_export.csv", "--reviewer", "A", "--stop-rule-met"], "fail",
     [r"needs the pre-registered rule.*Nothing was written"], []),
    ("asreview: labelled records imported, unlabelled stay unscreened, personal columns dropped", "dos",
     ["asreview-import", "--dir", A1, "--file", V6 / "asreview_export.csv", "--reviewer", "A"], 0,
     [r"label column 'asreview_label'\): 2 labelled", r"2 new row\(s\)", r"2 unlabelled record\(s\) stay unscreened",
      r"Not copied: asreview_user_email, asreview_user_name", r"WARNING: no stopping rule"], [r"reviewer\.a@example\.org"]),
    ("asreview: re-import adds nothing", "dos",
     ["asreview-import", "--dir", A1, "--file", V6 / "asreview_export.csv", "--reviewer", "A"], 0, [r"0 new row\(s\)"], []),
    ("asreview: a decision contradicting the same reviewer's stops", "dos",
     ["asreview-import", "--dir", A1, "--file", V6 / "asreview_conflict.csv", "--reviewer", "A"], "fail",
     [r"R0012 \(screening\.csv has exclude, ASReview has include\)"], []),
    ("asreview: unlabelled records still fail C6 without a stopping rule", "dos", ["readiness", "--dir", A1], "fail",
     [r"\[FAIL\] C6 .*2 record\(s\) never screened"], []),
    ("asreview: stopping rule met → recorded as prioritisation stop", "dos",
     ["asreview-import", "--dir", A2, "--file", V6 / "asreview_export.csv", "--reviewer", "A", "--stop-rule-met"], 0,
     [r"Stopping rule met: 2 record\(s\) recorded in prioritisation_stop\.csv"], []),
    ("asreview: PRISMA has its own 'prioritisation stop' box", "dos", ["prisma", "--dir", A2], 0,
     [r"Records not screened — prioritisation stop \(pre-registered stopping rule\): n = 2"], [r"not yet screened"]),
    ("asreview: C6 passes with the stop under a logged rule", "dos", ["readiness", "--dir", A2], 0,
     [r"\[PASS\] C6 .*2 not screened under the stopping rule", r"VERDICT: READY"], []),
    ("asreview: C6 WARNS when ASReview was used and no stopping rule is logged", "dos",
     ["asreview-import", "--dir", A3, "--file", V6 / "asreview_all_labelled.csv", "--reviewer", "A"], 0, [r"4 labelled"], []),
    ("asreview: ... and readiness shows the warning", "dos", ["readiness", "--dir", A3], 0,
     [r"\[WARN\] C6 .*ASReview LAB was used but no stopping rule"], []),
    # ---------------- PaperQA2 bridge
    ("paperqa: manifest lists included studies with PDFs; warns about other PDFs", "dos",
     ["paperqa-manifest", "--dir", PQ, "--pdfs", V6 / "pdfs", "--out", TMP / "manifest.csv"], 0,
     [r"3 of 4 included studies have a PDF", r"No PDF found for: R0008", r"1 PDF\(s\) .* are not included studies"], []),
    ("paperqa: --copy-to makes a folder of included PDFs only", "dos",
     ["paperqa-manifest", "--dir", PQ, "--pdfs", V6 / "pdfs", "--out", TMP / "manifest2.csv", "--copy-to", TMP / "pqa_pdfs"], 0,
     [r"3 of 4 included"], [r"are not included studies"]),
    ("paperqa: import tags every row [غير متحقق] and flags non-included and unmatched sources", "dos",
     ["paperqa-import", "--dir", PQ, "--answers", V6 / "answers.jsonl"], 0,
     [r"4 new evidence row\(s\)", r"tagged \[غير متحقق\]", r"1 context\(s\) could not be matched", r"not included studies: R0002",
      r"Nothing here enters the matrix"], []),
    ("paperqa: re-import adds no duplicates", "dos", ["paperqa-import", "--dir", PQ, "--answers", V6 / "answers.jsonl"], 0,
     [r"0 new evidence row"], []),
    ("paperqa: invalid JSONL stops with the line number", "dos",
     ["paperqa-import", "--dir", PQ, "--answers", V6 / "answers_bad.jsonl"], "fail", [r"line 2 of answers_bad\.jsonl is not valid JSON"], []),
    ("paperqa: evidence file does not change the readiness verdict", "dos", ["readiness", "--dir", PQ], 0, [r"VERDICT: READY"], []),
    # ---------------- qual_exchange.py (QualCoder via REFI-QDA files)
    ("qual: codebook → REFI-QDA .qdc, themes as categories, structure OK", "qual",
     ["export-codebook", "--in", V6 / "codebook.csv", "--out", TMP / "cb.qdc"], 0,
     [r"2 theme\(s\) as non-codable parent codes, 4 code\(s\)", r"Structure check \(Codebook\.xsd rules\): OK"], []),
    ("qual: identifiers in a codebook example are flagged (R9)", "qual",
     ["export-codebook", "--in", V6 / "codebook_pii.csv", "--out", TMP / "cb2.qdc"], 0,
     [r"looks like an e-mail address", r"looks like a phone or ID number"], []),
    ("qual: a codebook without a code column stops", "qual",
     ["export-codebook", "--in", V6 / "codebook_nocode.csv", "--out", TMP / "cb3.qdc"], "fail", [r"needs a 'code' column"], []),
    ("qual: QualCoder export by case → matrix, pseudonyms only, R9 warnings", "qual",
     ["import-coded", "--in", V6 / "qualcoder_by_case.csv", "--out-dir", TMP / "qo"], 0,
     [r"7 segment\(s\), 4 participant\(s\) \(cases\), 4 code\(s\), 3 theme\(s\)",
      r"Not copied \(R9\): Filename, Coder, Coded_Memo, CaseVar_school, Links",
      r"1 participant label\(s\) look like personal names", r"1 quotation\(s\) contain what looks like"], [r"المدرسة أ"]),
    ("qual: nested categories use the root as the theme", "qual",
     ["import-coded", "--in", V6 / "qualcoder_by_case.csv", "--out-dir", TMP / "qo1"], 0,
     [r"الإصلاح المفروض\s+1\s+·\s+2\s+1"], [r"Sub-theme"]),
    ("qual: reflexive approach shows presence, not counts", "qual",
     ["import-coded", "--in", V6 / "qualcoder_by_file.csv", "--out-dir", TMP / "qo2", "--approach", "reflexive"], 0,
     [r"Theme × participant \(presence\)", r"Reform\s+✓\s+✓", r"counts are not evidence"], []),
    ("qual: a CSV that is not a QualCoder export stops", "qual",
     ["import-coded", "--in", V6 / "not_qualcoder.csv"], "fail", [r"not a QualCoder 'Report codes' CSV export"], []),
    # ---------------- CAMeL Tools (optional)
    ("camel: without the module, one line says the built-in rules were used", "lint-nocamel",
     ["terms", V6 / "morph.txt", "--morph", "camel"], 0,
     [r"Morphology: CAMeL Tools not used — .*The built-in suffix rules were used\.", r"الاستبانة: 2 ×"], [r"Traceback"]),
    ("camel: lemma matching finds inflections the suffix rules miss", "lint",
     ["terms", V6 / "morph.txt", "--morph", "camel"], 0,
     [r"CAMeL Tools lemma matching is on", r"forms found by lemma \(CAMeL\)"], []),
    ("F-01 lit_search: saving twice into one folder keeps every earlier response replayable", "fetcher",
     [], 0, [r"F-01 OK", r"replay: the saved outage is replayed as UNREACHABLE"], [r"FAIL"]),
    # ---------------- P-01 Windows: scripts print Arabic through a pipe without -X utf8
    ("P-01 output: Arabic and ≥ printed through a pipe on any console encoding", "rex",
     ["--fixtures", RX / "live", RX / "refs_mixed.txt", "--out", TMP / "rxw.csv"], 0, [r"≥ 0\.90", r"دار المنظومة"], [r"UnicodeEncodeError"]),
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
    passed = failed = skipped = 0
    for name, script, args, exp_exit, must, must_not in CASES:
        if a.k and a.k not in name:
            continue
        if name in REQUIRES and importlib.util.find_spec(REQUIRES[name]) is None:
            skipped += 1
            print(f"SKIP  {name} ({REQUIRES[name]} not installed)")
            continue
        env = dict(os.environ)
        if script.endswith("-nocamel"):
            env["PHDKIT_DISABLE_CAMEL"] = "1"
        cmd = [sys.executable, "-I", str(S[script])] + [str(x) for x in args]
        p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=TMP, env=env)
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
    print(f"\n{passed} passed, {failed} failed" + (f", {skipped} skipped (optional module not installed)" if skipped else ""))
    shutil.rmtree(TMP, ignore_errors=True)
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
