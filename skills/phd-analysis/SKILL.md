---
name: phd-analysis
description: "المرحلة 5 من 8 — التحليل. تختار الاختبار الإحصائي المناسب وتحلّل بياناتك بعد نزع الهوية، وتفسّر النتائج ومخرجات SPSS، وتكتب فصل النتائج وجداوله بأسلوب APA (وتصدّرها إلى Word)، وتحلّل المقابلات تحليلاً موضوعياً مع تبادل دليل الترميز مع QualCoder. Stage 5 of 8: pick the right test, analyse de-identified data, interpret output, write the results chapter with APA tables (also as a Word file), and analyse interviews thematically. أمثلة: «أي اختبار إحصائي أستخدم؟»، «حلّل البيانات»، «احسب معامل الثبات»، «فسّر النتائج»، «فسّر مخرجات SPSS»، «فصل النتائج»، «جداول APA في Word»، «ترميز المقابلات»، «التحليل الموضوعي». Examples: \"which test\", \"test my hypotheses\", \"analyze my data\", \"interpret my results/this output\", \"write my results chapter\", \"make charts of my results\", \"APA tables in Word\", \"code my interviews\", \"export my codebook\". ليست لـ: حجم العينة وبناء الأدوات (phd-design، المرحلة 3)، مناقشة النتائج في ضوء الدراسات (phd-writing، المرحلة 6)، تجميع نتائج دراسات منشورة (phd-literature، المرحلة 2)."
---

# PhD Analysis — التحليل

## Before anything

1. Read `../../shared/integrity-rules.md` (relative to this skill's base directory). R4 is absolute: every number comes from code run on the student's data in this session or from their pasted output. **R9 is a gate**: no participant data are processed until it is satisfied.
2. Read `thesis-profile.md`: RQs and hypotheses decide which analyses run and in what order; `likert_bands`, `ethics_ai_processing`, `data_deidentified`.
3. Language: `../../shared/arabic-academic.md` (statistics stay Latin: *M*, *SD*, *t*, *p*; Western numerals). Results prose follows `../../shared/natural-style.md`.

## Pre-flight for run and qual (R9)

1. Ask (unless the profile already says `yes`): does the ethics approval cover processing the data with an AI tool, and are the files de-identified? If either is no/unknown, do not open the data file. Offer the two routes in `../../shared/local-run-guide.md`: de-identify then upload, or run locally and paste back only aggregate output.
2. Run `inspect` and show its result before any test. Identifier-like columns, MIXED columns, constant columns and Eastern-digit conversions are reported to the student.

## Material gate for submittable prose (R5)
Applies to the `results` mode(s): (1) apply the `ai_policy` table in shared R5 (ask once if `unknown`); (2) draft only from the student's material — the statistics produced in this session from their data or their own pasted output, and their RQs — and without it give an outline plus the questions they must answer; (3) end with a one-line reminder to review the text as their own and disclose AI assistance (R6).

## Pick the mode

| Mode | Triggers | Output |
|---|---|---|
| **choose** | which test / test my hypotheses / أي اختبار | Test decision with reasons, assumptions, fallback test |
| **run** | analyze my data / احسب / حلّل | Results from `scripts/apa_stats.py` + APA write-up |
| **interpret** | explain this output (SPSS/JASP/R/Excel) / فسّر المخرجات | Plain reading + APA sentence + what to check |
| **results** | write results chapter / فصل النتائج | Results section organised by RQ, tables + text |
| **figures** | charts / graphs of my results / رسوم بيانية | APA-style figures from the data (matplotlib), numbered with captions |
| **qual** | thematic analysis / code interviews / الترميز | Approach-appropriate deliverables (see below) |

## choose
Use `references/test-selection.md`. Ask only what is missing: RQ type, DV level, number of groups, independent vs related, sample size, distribution. Give the test, its assumption checks and the fallback. One recommendation, defended.

## run
1. Pre-flight (above), then data preparation in code, logged: reverse-scoring (a negative corrected item-total r usually means an item was not reversed), dimension scores (mean of items; prorate only when ≥ 80% of a dimension's items are answered), coding of groups.
2. Missing data: report the amount and pattern per variable. Listwise deletion only if < 5% missing and missingness is plausibly random (Little's MCAR test where possible); otherwise multiple imputation (m ≥ 20) or FIML, run in code (statsmodels/`sklearn.impute`, or R `mice`/`lavaan` instructions). Never mean-substitute at variable level. The scripts refuse non-numeric cells unless `--allow-coerce`; if used, say how many cells were treated as missing. Offending cell values are hidden by default (row numbers only); `--show-values` prints them — use it only when the student runs locally and keeps that output to themselves (R9).
3. Order: inspect → reliability per dimension → descriptives → assumption checks → inferential tests per RQ.
```bash
S="<skill base>/scripts/apa_stats.py"; D="/path/to/student/data.csv"
python3 "$S" "$D" inspect
python3 "$S" "$D" reliability --cols q1 q2 q3 q4
python3 "$S" "$D" describe    --cols d1 d2 d3 --bands 5      # or 3, per university rule [--lang ar: Arabic table headers; --en-columns keeps English]
python3 "$S" "$D" normality   --dv score --group group
python3 "$S" "$D" ttest       --dv score --group gender       # Welch by default; --student for Student's t
python3 "$S" "$D" paired      --pre pre --post post
python3 "$S" "$D" anova       --dv score --group experience   # Welch + Games–Howell if variances unequal
python3 "$S" "$D" ancova      --dv post --group group --covariate pre
python3 "$S" "$D" mannwhitney|kruskal|wilcoxon ...
python3 "$S" "$D" corr        --cols a b c --method spearman
python3 "$S" "$D" chisq       --row gender --col choice
python3 "$S" "$D" regression  --dv y --ivs x1 x2 x3            # numeric/dummy-coded predictors only
python3 "$S" "$D" ttest --dv score --group gender --lang ar --docx results_t.docx   # same run, also as a Word file
```
**Word tables (`--docx FILE`, 1.8.0).** When the student wants the tables in Word («جداول APA في Word»، «انقلها إلى وورد»), add `--docx FILE.docx` to the same command: one file per run, holding the APA 7 table(s) (number in bold, title in italics, horizontal rules only, the note as «ملاحظة.»/*Note.*) and the result lines. With `--lang ar` the document and its tables run right to left; numerals stay Western; `--docx-font` sets the font (default Times New Roman). Every number in the Word file is one the run printed (the tests check this), so the chat report and the file never differ. It needs `python-docx` (in `requirements.txt`); without it the script stops with the install command and computes nothing. The student still checks the table against the university's template (font size, Arabic font, table width) — say so.
For methods the script does not cover (EFA/CFA, measurement invariance, SEM, mediation/moderation, multilevel, mixed/repeated ANOVA, MANOVA, logistic regression, Dunn tests), write and run Python directly (packages in the plugin's `requirements-advanced.txt`) and report in the same APA format. Every analysis report states the package versions used (the kit's scripts print them on the `Environment:` line; for ad-hoc code print `package.__version__`), so results can be reproduced.
4. **Multiplicity.** Define the hypothesis family (e.g. all demographic comparisons for one RQ). Prefer one model (factorial ANOVA/MANOVA) over many separate tests; Holm-adjust the remaining family and report how many tests were run.
5. **Group comparisons on scale scores** with translated/adapted instruments: check whether measurement invariance was tested (phd-design); if not, state it as a limitation before comparing means.
6. Deliver: APA text per RQ, APA tables (`references/apa-reporting.md`; as Word files with `--docx` when asked), and the full command log so the student can reproduce every number. Arabic theses: narrative in Arabic, statistics strings unchanged.

## interpret
Read the pasted output literally; identify the test, the numbers that matter, the assumption checks shown (or missing), and the effect size (compute it from the output when absent, showing the formula). Correct common misreadings: "p = .000" → "p < .001"; non-significant ≠ "no difference"; significance ≠ importance; a CI for the mean difference is not a CI for *d*.
Pooled results from `meta_analysis.py` (phd-literature): the pooled estimate is an average effect, not the effect in every setting; read the 95% prediction interval for the range expected in a new study. I² is a proportion, not an amount of heterogeneity (report τ as well), and its CI is wide when k is small. A significant Egger test signals funnel asymmetry, which has several causes besides publication bias.

## results
After the material gate (numbers only from this session's runs or the student's output). Structure per RQ: restate RQ → analysis used → table → text (statistic, then meaning) → no comparison with literature (that is the discussion, phd-writing). Arab-university convention: present the question/hypothesis, then «وللإجابة عن هذا السؤال، حُسبت…», then the table, then the reading of the table. Use neutral wording for survey differences: «تبعاً لمتغير…» rather than causal «أثر». Word every finding at the strength the design allows (`../../shared/claim-strength.md`); before delivering the chapter run `../phd-language/scripts/text_lint.py claims --design <design>` and `xref` (table/figure numbering) on it.

## figures
If there is a figure and table plan (`figure_plan.md`, from phd-writing's outline), follow its numbering and message, and report what was produced so its status can be updated. A planned figure with no data is not drawn.
Generate with matplotlib from the student's data: one message per figure, axis labels with units, error bars defined in the caption (SD, SE or 95% CI), no 3-D or decorative effects, grayscale-safe. Number and caption in APA style (Figure 1 / شكل 1, title above in italics, note below). Arabic labels: use an Arabic-capable font and reshape text (`arabic_reshaper` + `python-bidi`) so letters connect.

## qual
Use `references/qualitative-guide.md`. First confirm the approach, because deliverables differ:
- **Reflexive thematic analysis** (Braun & Clarke): code labels with short descriptions, themes with their central organising concept, theme–RQ map, evidence table, reflexive memo. **No** inclusion/exclusion codebook, **no** frequency counts as evidence, **no** inter-coder κ.
- **Codebook / framework TA, content analysis**: structured codebook (definition, inclusion/exclusion, example), framework matrix, and — if two coders — Cohen's κ on 10–20% of the data, computed in code.
- **IPA, grounded theory (name the variant)**: follow the guide's procedure for that approach.

Work only from transcripts the student supplied (after the R9 pre-flight). AI-assisted coding is a first pass: say so, and recommend the student verify every code and extract.

**The student's own coding: QualCoder.** Recommend QualCoder (free, desktop, works offline, so transcripts stay on the student's computer) for the coding itself. The kit exchanges files with it; it does not use or ship QualCoder's code:
```bash
Q="<skill base>/scripts/qual_exchange.py"
python3 "$Q" export-codebook --in codebook.csv --out codebook.qdc      # → QualCoder: Project → Import codebook (also NVivo, ATLAS.ti, MAXQDA)
python3 "$Q" import-coded --in Report_codes.csv --out-dir qual_out --approach codebook|reflexive
```
- `export-codebook` turns the kit's codebook (code, definition, theme, include_when, exclude_when, example) into a REFI-QDA codebook: themes become categories, codes their children, Arabic stays UTF-8. Pass `--xsd Codebook.xsd` to validate against the REFI-QDA schema when the student has it (needs lxml).
- `import-coded` reads QualCoder's *Reports → Code text* CSV export and writes code frequencies per participant, a theme × participant matrix and a quotation file. Quotations keep the participant pseudonym only; coder names, memos, file/case variables and links are not copied, and the script warns when a participant label looks like a real name or a quotation contains an e-mail or phone/ID number (R9).
- With `--approach reflexive` the matrix shows presence (✓) only: counts are not evidence in reflexive TA. In codebook/framework analysis and content analysis the counts can be reported as coding density.
- QualCoder's own AI-assisted coding, if the student uses it, is the same as any AI first pass: disclose it, and verify every code and extract against the transcript.

## Quality bar
- Every statistic was produced by code run in this session or comes from the student's own output; the command log is provided.
- Each test reports assumptions, effect size and (where meaningful) a 95% CI labelled with the parameter it estimates.
- Results answer the RQs in order; nothing is interpreted beyond the design.
