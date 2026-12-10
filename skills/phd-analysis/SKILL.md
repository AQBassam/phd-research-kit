---
name: phd-analysis
description: Data analysis for PhD/graduate research in Arabic or English — choosing the right statistical test and checking assumptions, actually running analyses on the student's data (descriptives, reliability, t tests, ANOVA, ANCOVA, non-parametric tests, correlation, regression, chi-square), reporting results in APA 7 with effect sizes, and qualitative analysis (thematic coding, codebooks, inter-coder agreement). Use for "which test should I use", "analyze my data", "interpret this SPSS output", "write my results chapter", "thematic analysis", "code my interviews", or Arabic «أي اختبار إحصائي»، «حلّل البيانات»، «فسّر مخرجات SPSS»، «اكتب فصل النتائج»، «التحليل الموضوعي»، «ترميز المقابلات».
---

# PhD Analysis — التحليل

## Before anything

1. Read `../../shared/integrity-rules.md` (relative to this skill's base directory). R4 is absolute here: every number in output comes from running code on the student's data or from their pasted output. Never estimate a statistic in prose.
2. Read `thesis-profile.md`: RQs and hypotheses decide which analyses run and in what order.
3. Language: `../../shared/arabic-academic.md` (statistics stay Latin: *M*, *SD*, *t*, *p*; Western numerals).

## Pick the mode

| Mode | Triggers | Output |
|---|---|---|
| **choose** | which test / أي اختبار | Test decision with reasons, assumptions to check, fallback test |
| **run** | analyze my data / حلّل | Results from `scripts/apa_stats.py` + APA write-up |
| **interpret** | explain this output (SPSS/JASP/R/Excel) / فسّر المخرجات | Plain reading + APA sentence + what to check |
| **results** | write results chapter / فصل النتائج | Results section organised by RQ, tables + text |
| **qual** | thematic analysis / coding / الترميز | Codebook, themes, evidence table, trustworthiness |

## choose
Use `references/test-selection.md`. Ask only what is missing: RQ type, DV measurement level, number of groups, independent vs related, sample size, distribution. Give the parametric test, the assumption checks, and the non-parametric fallback. One recommendation, defended.

## run
1. Inspect the file first (columns, types, missing values, coding of groups, reverse-keyed items). Report problems before analysing: e.g. text in numeric columns, impossible values (6 on a 5-point scale), duplicated IDs.
2. Data preparation is done in code and logged: reverse-scoring, computing dimension means, handling missing data (state method; listwise deletion is default only if < 5% missing and MCAR plausible).
3. Run in this order: reliability → descriptives → assumption checks → inferential tests per RQ.
```bash
python3 scripts/apa_stats.py data.csv describe    --cols d1 d2 d3 --likert5 [--lang ar]
python3 scripts/apa_stats.py data.csv reliability --cols q1 q2 q3 q4
python3 scripts/apa_stats.py data.csv normality   --dv score --group group
python3 scripts/apa_stats.py data.csv ttest       --dv score --group gender
python3 scripts/apa_stats.py data.csv paired      --pre pre --post post
python3 scripts/apa_stats.py data.csv anova       --dv score --group experience
python3 scripts/apa_stats.py data.csv ancova      --dv post --group group --covariate pre
python3 scripts/apa_stats.py data.csv mannwhitney|kruskal|wilcoxon ...
python3 scripts/apa_stats.py data.csv corr        --cols a b c --method spearman
python3 scripts/apa_stats.py data.csv chisq       --row gender --col choice
python3 scripts/apa_stats.py data.csv regression  --dv y --ivs x1 x2 x3
```
Paths are relative to this skill's base directory. The script uses scipy/numpy/pandas; for methods it does not cover (EFA/CFA, SEM, mediation, multilevel, mixed ANOVA, logistic regression), write and run Python code directly (install `statsmodels`, `factor_analyzer`, `pingouin`, `semopy` with pip as needed) and report in the same APA format.
4. Multiple comparisons: when testing several hypotheses on the same family, state the correction (Holm preferred over Bonferroni).
5. Deliver: an APA results text per RQ, APA tables (see `references/apa-reporting.md`), and the analysis script/log so the student can reproduce it. For an Arabic thesis, write the narrative in Arabic with the stat strings unchanged.

## interpret
Read the pasted output literally; identify the test, the numbers that matter, the assumption checks shown (or missing), and the effect size (compute it from the output when absent, showing the formula). Correct common misreadings: "p = .000" → "p < .001"; non-significant ≠ "no difference/no effect"; significance ≠ importance.

## results
Structure per RQ: restate RQ → analysis used → table → text (statistic, then meaning) → no interpretation against literature (that belongs in Discussion — hand off to phd-writing). Use `references/apa-reporting.md`. Arabic conventions in Arab universities: present the RQ/hypothesis, then «وللإجابة عن هذا السؤال، حُسبت…», then the table, then the reading of the table.

## qual
Use `references/qualitative-guide.md`. Default to Braun & Clarke's reflexive thematic analysis unless the design specifies IPA, grounded theory or framework analysis. Work from the transcripts the student supplies only. Deliver: codebook (code, definition, inclusion/exclusion, example), candidate themes with sub-themes, theme–RQ map, evidence table (short participant excerpts with IDs), and an audit trail note. AI-assisted coding is a first pass: say so, and recommend the student verify every code; if two coders are used, compute agreement (Cohen's κ) with code.

## Quality bar
- Every statistic in the output was produced by code run in this session or comes from the student's own output.
- Each test reports assumptions, effect size, and (where meaningful) a 95% CI.
- Results answer the RQs in order; nothing is interpreted beyond the design (no causal language from correlational data).
