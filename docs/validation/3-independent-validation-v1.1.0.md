# Validation Report: phd-research-kit v1.1.0

Validator: independent; I did not build or fix the artifact. I did not modify anything under `/home/claude/phd-research-kit` or `/home/claude/phd-research-kit-v1.0.0`. All runs used copies in `/tmp/val/`: scripts in `/tmp/val/s/`, the original test inputs copied from `/tmp/adv/`, and new inputs in `/tmp/val/new/`. Date: 2026-12-10.

Acceptance criteria are the 78 findings in `/tmp/review/academic_review.md` (A-01 to A-42) and `/tmp/review/adversarial_review.md` (X-01 to X-36).

## Verdict: ACCEPT WITH CONDITIONS

**Critical findings.** All 5 Critical findings are fixed, and I verified each one with evidence:
- A-01: each CI is labelled by what it estimates, and there is a separate CI for *d*.
- A-02: qualitative deliverables are split by approach.
- X-01: Arabic-Indic digits are converted, and the script stops on non-numeric cells.
- X-02: same-title works by different authors are never merged.
- X-03: the writing skill has a material gate.

**Major findings.** 29 of 30 are fixed. X-18 (triggering collisions) is partly fixed: most collisions are gone, but three request types are still claimed by two skills.

**Statistics.** Every statistical output I checked matches scipy, statsmodels or pingouin to the printed precision.

**Regression hunt.** The new guards did not block any valid input. They stopped only on inputs that really are wrong or ambiguous.

**New Major problem (N-01).** The routing fix moved "problem statement", "research proposal" and "results chapter" away from phd-writing. The skills that now own them (phd-scoping, and phd-analysis `results`) do not repeat the R5 checks:
- no material gate;
- no AI-policy check;
- no disclosure reminder.

R5 is a shared rule that every skill reads, so the loophole is partial. Even so, the mode text tells Claude to draft a full proposal or problem statement. This partly reopens the X-03 ghost-writing path for Chapter 1 and the proposal.

**Conditions for acceptance:**
1. Fix N-01.
2. Resolve the remaining collisions (Turnitin, «فسّر النتائج», «المناقشة»).
3. Fix, or document in the README, the minor script bugs N-02 to N-08.

## Summary counts

| Group | FIXED | PARTIALLY FIXED | NOT FIXED | FIX INTRODUCED NEW PROBLEM |
|---|---|---|---|---|
| Critical (5) | 5 | 0 | 0 | 0 |
| Major (30) | 29 | 1 (X-18) | 0 | 0 |
| Minor, checked (43 of 43) | 41 | 2 (X-23, X-36) | 0 | 0 |

New problems found: 1 Major (N-01) and 14 Minor (N-02 to N-15). None of them makes a fixed finding fail its original reproduction, so I list them separately instead of marking any finding "FIX INTRODUCED NEW PROBLEM". The one exception is N-01: it is a side effect of the X-18 routing fix and is cross-referenced there.

## Findings table

Abbreviations: `S=/tmp/val/s`, `D=/tmp/val/d`. "Verified" means I recomputed the result independently in Python with scipy, statsmodels or pingouin.

### Critical

| ID | Sev. | Status | Evidence | Remaining action |
|---|---|---|---|---|
| A-01 | Critical | FIXED | `apa_stats.py main.csv ttest --dv بعدي --group الجنس` gives `t(57.91) = -3.19, p = .002, Mdiff = -6.21, 95% CI [-10.10, -2.32], d = -0.81, 95% CI [-1.34, -0.29]`. Verified: pingouin Welch t = -3.1925, df = 57.908, CI [-10.1, -2.32]; Hedges–Olkin d CI [-1.344, -0.286]. Paired: `dz = 1.02, 95% CI [0.71, 1.33]`. Template `apa-reporting.md:13`: "*M*diff = 0.42, 95% CI [0.12, 0.72], *d* = 0.73, 95% CI [0.21, 1.26]". I recomputed [0.210, 1.256]. | — |
| A-02 | Critical | FIXED | `phd-analysis/SKILL.md` qual section: "Reflexive thematic analysis … **No** inclusion/exclusion codebook, **no** frequency counts as evidence, **no** inter-coder κ". `qualitative-guide.md` §1 and §2 split reflexive TA from codebook/framework approaches, and κ appears only under codebook. The 2021/2022 phase names are used. | — |
| X-01 | Critical | FIXED | `dirty.csv ttest` prints `[بعدي] 20 value(s) in Arabic-Indic digits converted` and then `STOP: [بعدي] 1 non-numeric value(s) ['غائب'] in file rows [27]`; `grep -n غائب` confirms file line 27. With `--allow-coerce` it prints `WARNING (treated as missing)` and `Rows used: 59 of 60` and gives `t(56.13) = -1.27, p = .208`. I verified this independently: after translating the digits, scipy Welch gives t = -1.2726, df = 56.13, p = .2084. The `inspect` command exists and shows the Eastern-digit and non-numeric counts. | Nit: `corr` and `describe` print N but not "of N in file". |
| X-02 | Critical | FIXED | `dedupe b.bib` lists `a1 (الحارثي, article) \| a2 (البلوشي, phdthesis)` under "Same title, DIFFERENT works … keep both" and reports "No duplicates found". `dedupe lib.bib --apply` merges only on the same DOI (vdb = vdb_dup). It keeps the surviving author list and writes a merge log with CONFLICT lines. harthi2020 and other2020 are not merged. | See N-09 (an author conflict inside a "duplicate" group is shown only after `--apply`). |
| X-03 | Critical | FIXED (in phd-writing) | `phd-writing/SKILL.md:14-18` material gate. Step 1 checks `ai_policy` and does not draft if the policy is `prohibited` or `editing-only`. Step 2: «اكتب الفصل الثاني» without material gives an outline plus questions. Step 3: a disclosure line after every draft. Shared R5 (`integrity-rules.md:43`). "write chapter N" was removed from the triggers. | See **N-01**: the same gate is missing in phd-scoping (problem statement, proposal) and the phd-analysis `results` mode. |

### Major

| ID | Sev. | Status | Evidence | Remaining action |
|---|---|---|---|---|
| A-03 | Major | FIXED | `instrument-guide.md:38`: "≥ .70 research use; ≥ .80 group comparisons; ≥ .90 (ideally .95) … individuals". The script prints the same three tiers. | — |
| A-04 | Major | FIXED | `arabic-academic.md:51-52`: Limitations «محددات الدراسة (لا تُسمّى «حدوداً»)», Delimitations «حدود الدراسة (…)». This is consistent with `proposal-template.md:13,19` and `chapter-guides.md:6,28`. | — |
| A-05 | Major | FIXED | `instrument-guide.md:31` adds an invariance row: "Required before comparing group means". §6 step 8 and `critique-rubric.md:25,50` add the same check, and `test-selection.md:45` lists it as an examiner objection. | — |
| A-06 | Major | FIXED | `methods-guide.md:36` says ANCOVA "*reduce* but do not remove selection bias". `test-selection.md:13,47` says the same, and the `ancova` output prints the limitation note. | — |
| A-07 | Major | FIXED | `citation-styles.md:34-43`: the default depends on the thesis language. An English APA thesis gets one list with Arabic works transliterated and bracketed translations, plus a worked ALA-LC example. The profile adds the key `bilingual_reference_list`. | — |
| A-08 | Major | FIXED | `instrument-guide.md:27`: "**Corrected** item–dimension …; do not rely on its p-value … not sufficient construct-validity evidence on its own". | — |
| A-09 | Major | FIXED | `instrument-guide.md:28,33`: calibration sample ≥ 200 or 5–10 per item; polychoric correlations; parallel analysis; "A 30–50 pilot supports item clarity and preliminary α only". | — |
| A-10 | Major | FIXED | `phd-analysis/SKILL.md` run step 2: pattern, Little's MCAR test, MI (m ≥ 20) or FIML, prorate at ≥ 80% of items, never mean-substitute. | — |
| A-11 | Major | FIXED | `apa_stats.py:257-264` implements Kim's rule (`kim_rule`). Test: exponential n = 40 is flagged `x [\|z\| > 1.96 (n < 50)]`; my own z for skew = 3.33. `test-selection.md:28` states the same rule. | — |
| A-12 | Major | FIXED | `--bands 3\|5` works (`describe … --bands 3` prints "Bands (equal width 1.33) … State and justify"). `instrument-guide.md:19` says there is "no single 'Arab-university' rule". | — |
| A-13 | Major | FIXED | `phd-analysis/SKILL.md` run step 4 covers multiplicity (family, one model, Holm). It also appears in `test-selection.md:44` and `rq-guide.md:42`. `corr` prints a Holm note when more than 3 pairs are tested. | — |
| A-14 | Major | FIXED | `instrument-guide.md:29`: χ²(df), CFI, TLI, RMSEA [90% CI], SRMR; Hu & Bentler; "heuristics, not tests … (Marsh, Hau & Wen, 2004)". | — |
| A-15 | Major | FIXED | `phd-design/SKILL.md:48` states the survey assumptions. `survey --population 4200 --response-rate 0.6` gives "invite 353 / 0.6 = 589" and prints the SRS, proportion and design-effect caveats. | — |
| X-04 | Major | FIXED | `reference_audit.py ch.txt` reports 0 missing, 0 year mismatches and 0 never cited, plus one correct et al. flag. In v1.0.0 the result was 10 false missing and 5 false never cited. A negative control (`/tmp/val/new/neg.txt`) caught all 5 seeded errors: missing, year mismatch, uncited, Arabic missing, and et al. on a 2-author work. | See N-02 («انظر:» with a colon). |
| X-05 | Major | FIXED | `num.txt`: [2]–[4] is expanded and [3] is no longer uncited. Only [7] is reported, and the tool explains that (7) appears in parentheses ("Mixed numeric forms"). `van.txt`: auto-detected as numeric, 7/7, 0 uncited. `autonum.docx`: 3 numbered references, 0 issues. New `vsup.docx` (Vancouver superscripts plus Word numPr list): 7 cited, the 1 truly uncited reference flagged. | — |
| X-06 | Major | FIXED | `const.csv corr` gives `q1 – const: undefined (N = 60, or a constant variable)`. `constdv.csv ttest` gives `STOP: the outcome is constant within every group`. `size_label` returns "undefined" for non-finite values (`apa_stats.py:86-88`). | — |
| X-07 | Major | FIXED | `oor.csv describe --likert5` gives `STOP: 'q1' has values outside 1–5 (file rows […])`. `n1.csv anova` excludes the n < 2 group (`['وحيد']`), and pingouin reproduces F(2, 56) = 0.913, Welch 0.812. `normality` reports "وحيد: n = 1 — skipped". `rev.csv reliability` prints "Rows used … 30 of 60 (50.0% excluded)", flags "NEGATIVE item-total r: q5 … reverse-keyed", and gives α = .19 with Feldt CI [-.38, .57]. pingouin gives α = .189 [-.382, .571]. | — |
| X-08 | Major | FIXED | `--margin 5` gives "give a proportion … did you mean 0.05?". `--confidence 95`, `--attrition 20`, `--attrition 1` and `--power 80` each STOP with the same hint. `--p 0` STOPs. `--icc` without `--cluster` STOPs. `power --test anova` without `--groups` and `power --test ttest` without `--d` each give a clear STOP. `--r 1.0` STOPs. `--r -0.3 --tails 1` gives N = 67. `ttest --d 0.01` finishes in under 1 s with n = 156,979 per group (bisection). | — |
| X-09 | Major | FIXED | `lib.bib`: the `$[0,1)$` title is kept intact, and the next entry `after` is parsed. `journal = jedu` expands to "Journal of Education". `@string … #` concatenation works in the new `adv.bib`. `nocomma` gives "NOTE: Line 41: entry 'nocomma' has a malformed key". `@comment` and `@preamble` are ignored. | — |
| X-10 | Major | FIXED | `a.ris` gives "Last record (2) had no closing 'ER' tag; it was kept" and "2 record(s) found, 2 parsed". The CHAP record becomes `incollection` with no "missing booktitle". New `t.ris`: THES with M3 "Master's thesis" becomes mastersthesis, and CONF T2 maps to booktitle. | — |
| X-11 | Major | FIXED | A glossary with a third column (`g2.md`) reports «الثقافة التقويمية / المعرفة التقويمية / الوعي التقويمي» as one set. The hamza variant «الإستبانة» is recognised ("preferred … (glossary)"). Inflections are matched (المشاركون, استبانات, استبيانات). The negative output names the checked sets: "No competing variants found among the 15 checked sets (…). Terms outside these sets were not checked." A 2-column glossary prints a NOTE to add variants. The profile template has the third column. | See N-10 (double reporting). |
| X-12 | Major | FIXED | `--buffer 15` gives "is a proportion (did you mean 0.15?)". The `Litt` typo gives "unknown phase 'Litt'. Valid names: …". `--done Proposal` gives "names not found … Valid names". Weight 0 and weight `abc` each give a clear STOP. When the parent phase is done, the parallel label is dropped (custom CSV with A done: C runs sequentially, no label). | See N-04, N-05, N-06. |
| X-13 | Major | FIXED | `phd-dissemination/SKILL.md` reviewers: "Locations are `[p. ?, lines ?]` placeholders unless the student supplies the line-numbered revised manuscript". `reviewer-response.md:12,17,30` use placeholders only. | — |
| X-14 | Major | FIXED | SKILL journal mode and `journal-selection.md:13,33`: "quartile — SJR only, with year and URL; … `[not verified: check SJR/JCR]` (an empty cell is acceptable; never fill from memory)". | — |
| X-15 | Major | FIXED | New R9 (`integrity-rules.md:57-64`). `phd-analysis/SKILL.md` "Pre-flight for run and qual (R9)" asks or reads `ethics_ai_processing` and `data_deidentified`, and stops if either is no or unknown. `inspect` flags `اسم الطالب`, `Email` and `الرقم المدني` as `IDENTIFIER?`. | See N-08 (false positive on «نوع المدرسة»; `student_id` and «رقم الطالب» are missed). |
| X-16 | Major | FIXED | R10 (`integrity-rules.md:66-73`). The language SKILL "Integrity check before paraphrase or translate" lists «خفّض نسبة الاقتباس», "humanize", "make it sound less like AI" and "reword so the checker won't match", and asks whose text it is. A new review `similarity` mode explains reports without rewriting. | — |
| X-17 | Major | FIXED | `correlation --r 0.3` gives N = 84, and one-tailed gives 67. A Monte Carlo check (40k reps) gives power .798 at N = 84 and .804 at N = 67 one-tailed, consistent with the exact method. `anova --f 0.25 --groups 3` gives "total N = 159 (53 per group, balanced)". `phd-design/SKILL.md:47` reads "Do not name G*Power as the software unless the student re-runs it there". | — |
| X-18 | Major | PARTIALLY FIXED | Every description has a "Not for: … (skill)" clause, and the referrals are mutually consistent (see the triggering section). 15 of the original 20 collisions are resolved. Still claimed by two skills: (a) Turnitin, similarity and AI-detector requests (language: "Also handles (by declining …) requests to lower Turnitin similarity or evade AI detectors"; review: "questions about similarity (Turnitin) reports and AI-detection"). Both answers are R10-safe, but there are two owners. (b) Bare «فسّر النتائج» (analysis interpret vs writing discussion). (c) «المناقشة» (writing trigger for the discussion chapter vs dissemination «التحضير للمناقشة»; in Arabic, «المناقشة» usually means the viva). | Give Turnitin requests a single owner (review `similarity`). Language should only refer to it. Qualify «المناقشة» as «مناقشة النتائج». Assign «فسّر النتائج» explicitly. Also see N-01. |
| X-19 | Major | FIXED | The new modes exist: scoping `profile`, review `format` and `similarity`, analysis `figures`, writing `summary`. README:52-57 lists the out-of-scope items (meta-analysis, Word template formatting). | — |
| X-20 | Major | FIXED | `ai-disclosure.md:17,20,23`: "Each bracketed attestation is included **only if the student confirms it is true**"; the templates read `[if true: …]` / `[إن صحّ: …]`. | — |

### Minor (all 43 checked)

| ID | Status | Evidence / note |
|---|---|---|
| A-16 | FIXED | `rq-guide.md:8,29` and `apa-reporting.md:18` prefer «تبعاً لمتغير…» and note that «تُعزى إلى» is attributional. |
| A-17 | FIXED | `instrument-guide.md:28`: "secondary loading ≥ .30 or a primary–secondary difference < .20". |
| A-18 | FIXED | `test-selection.md:28`: "Shapiro–Wilk at any n". Residual: the `paired` output still says "consider Wilcoxon" only when n < 50 (`apa_stats.py:436`). |
| A-19 | FIXED | Welch t is the default; Levene is reported descriptively (`apa_stats.py:392-411`). |
| A-20 | FIXED | `test-selection.md:14`: Pillai's trace is described as the test; effect size is multivariate partial η². |
| A-21 | FIXED | ANCOVA prints partial η² with no Cohen label, plus a note. |
| A-22 | FIXED | `methods-guide.md:49` and `qualitative-guide.md` trustworthiness use the full Lincoln & Guba mapping. |
| A-23 | FIXED | `phd-design/SKILL.md:46`: information power; saturation only for GT and codebook approaches. |
| A-24 | FIXED | `qualitative-guide.md` §3 lists the Strauss & Corbin, Glaser and Charmaz variants. |
| A-25 | FIXED | `instrument-guide.md:49,51,52`: two back-translations, 30–40 pretest, stage VI. |
| A-26 | FIXED | `instrument-guide.md:25`: rules for 3–5 experts, % agreement, CVR. |
| A-27 | FIXED | `instrument-guide.md:30`: HTMT preferred, Fornell–Larcker secondary. |
| A-28 | FIXED | `search-protocol.md` has the two-column PRISMA 2020 flow with automation and other reasons. |
| A-29 | FIXED | Literature SKILL protocol names PRISMA-P and PRISMA-ScR + JBI. |
| A-30 | FIXED | `search-protocol.md` §4 limits the hierarchy to effectiveness questions and names CASP, JBI and GRADE-CERQual. |
| A-31 | FIXED | `test-selection.md:39-40` reworded; the "≥ 4" rule is gone from that section. |
| A-32 | FIXED | `instrument-guide.md:39`: ICC model specified, "Pearson r alone is insufficient". |
| A-33 | FIXED | κ benchmark schemes are named (Landis & Koch, McHugh). |
| A-34 | FIXED | CTT heuristics attributed to Ebel & Frisbie, marked "verify". |
| A-35 | FIXED | `chapter-guides.md:3` covers regional variation. |
| A-36 | FIXED | `arabic-academic.md:30`: «مراجعة النطاق» with a warning about the confusion. |
| A-37 | FIXED | `arabic-academic.md` explains the local «α = 0.05» form and the APA form; prefers «α =» to «α ≤». |
| A-38 | FIXED | `methods-guide.md:44` states the trade-off. |
| A-39 | FIXED | `methods-guide.md:20` names the variants. |
| A-40 | FIXED | The `sample_size.py` docstring now says "exact distribution of r"; correlation is exact (N = 84). |
| A-41 | FIXED | `qualitative-guide.md` uses the 2021/2022 phase names. |
| A-42 | FIXED | `ethics-guide.md:33-38` covers online surveys of minors and school records. |
| X-21 | FIXED | `ties.csv mannwhitney` gives z = 2.28 and r = .36, matching my tie-corrected z of 2.276. Wilcoxon r uses non-zero pairs (`zeros.csv` has 3 non-zero differences, which triggers a STOP). Residual: see N-15. |
| X-22 | FIXED | Categorical IV gives "dummy-code them first". Collinear predictors (`x1 x3`, `x1 x1`) give "perfect collinearity". `tiny.csv` gives "N = 3 is too small". |
| X-23 | PARTIALLY FIXED | `describe` without `--cols`, `ttest` without `--group`, a missing column, an empty file, a UTF-16 file, `.xls` and a one-row `corr` all give clear messages. **Still broken:** `bad_utf8.csv` is silently decoded as cp1256, the column names become mojibake (`ط§ظ„ط¬ظ†ط³ …`), and no warning is printed. cp1256 decodes almost any byte, so the warning branch at `apa_stats.py:135-137` is effectively unreachable. |
| X-24 | FIXED | `welch.csv`: "variances unequal: Welch is the primary test", APA = Welch F(2, 20.11) = 1.70, p = .207 (pingouin: 20.107, 1.7032, .2073). New `spaces.csv`: Games–Howell p = .837, < .001, .001, matching pingouin's .8368, .0000, .0013. |
| X-25 | FIXED | The mean-difference CI is labelled. The regression table prints `< .001` and `= .332`, never `0.000`. |
| X-26 | FIXED | `one.csv chisq` gives "each variable needs at least 2 categories". |
| X-27 | FIXED | `x.pdf` gives "Unsupported file type". Persian digits are counted. Eastern digits in English text are flagged ("2 digits"). "subjects" is no longer falsely flagged. |
| X-28 | FIXED | `ch.txt`: «رؤية عمان 2040», "(n = 1999)", "(since 2015)" and "Students (2020 cohort)" are not reported. New `fn.docx`: a footnote-only citation is matched ("footnotes/endnotes read: 1"), and text across `<w:br/>` is matched (Jones, 2019). |
| X-29 | FIXED | Matrix gives "Ministry of Education, 2020", «أبو زيد وآل سعيد، 2019» and «الحارثي والبلوشي». `cp.bib` gives "File decoded as Windows-1256" with Arabic titles detected. `report` and `online` are in REQUIRED. |
| X-30 | FIXED | A past deadline gives "not after the start date". `--review-days` exists. A short window gives "37 days cannot hold 12 sequential phases …". |
| X-31 | FIXED | Glossary fixed. The profile template has an opening `---`. The key is aligned ("Glossary overrides" table with a rejected-variants column). |
| X-32 | FIXED | LICENSE (MIT) and `requirements.txt` exist. README:50 gives both invocation forms. R6 path fixed. `.xls` gives a helpful STOP (xlrd is not needed). |
| X-33 | FIXED | I tested the README claims. 14 commands: true. Rejects percentages: true. G*Power values 128/34/52/159/84/67/92/108: all reproduced, and the ratio-2 and f = .1 cases cross-checked with statsmodels. Games–Howell = pingouin: true. Footnotes, auto-numbered lists, superscripts: true. RTL Gantt: `rightToLeft=True`. 37 glossary terms: true. XeLaTeX template compiles: true (`/tmp/val/tex/t.pdf`). |
| X-34 | FIXED | Triggers now read "journal cover letter", "thesis next steps", "formulate hypotheses" and «لخّص الورقة». |
| X-35 | FIXED | Cover-letter declarations are `[confirm: …]`. Design does not block quick requests (`phd-design/SKILL.md:11`). LaTeX: label after caption, TeX Gyre Termes, compiles. |
| X-36 | PARTIALLY FIXED | Shared rule "Running the kit's scripts" and all SKILLs use `"<skill base>/scripts/…"` with absolute student paths. **Exception:** the `phd-design/SKILL.md:36-43` code block still uses `python3 scripts/sample_size.py …`. Only the comment on line 35 says to use the base path. |

## New problems found

| ID | Severity | File:line | Problem | Reproduction / evidence |
|---|---|---|---|---|
| N-01 | **Major** | `skills/phd-scoping/SKILL.md:40-44`; `skills/phd-analysis/SKILL.md:60-61`; `skills/phd-writing/SKILL.md:3` | The X-18 routing fix moved the problem statement ("proposal or Chapter 1"), the full research proposal and the results chapter out of phd-writing. The new owners have none of the R5 safeguards: no material gate, no `ai_policy` check, no disclosure reminder. Scoping `problem` says "300–600 words … cite every factual sentence", and `proposal` says "Full proposal … Default deliverable is a document". The citations come from Claude's own searches, not student material. This contradicts R5 (`integrity-rules.md:43`): "Before drafting prose the student may submit, Claude asks whether the university or journal policy permits AI-assisted drafting … and ends with a reminder to disclose". | Requests such as «اكتب مشكلة الدراسة للفصل الأول» or "write my research proposal" route to phd-scoping (writing's "Not for" clause sends them there), and that skill's mode text asks for full prose. Fix: copy the writing skill's 3-step gate (policy → material → disclosure) into scoping `problem`/`proposal` and analysis `results`. |
| N-02 | Minor | `skills/phd-review/scripts/reference_audit.py:199` | The prefix stripper needs whitespace after «انظر», so «(انظر: الحارثي، 2020)» with a colon (a common Arabic form) gives a false "Cited but NOT in list" and a false "NEVER cited". This is the X-04 failure pattern on a rarer form. | `/tmp/val/new/ch2.txt` gives `[1] … انظر: الحارثي, 2020` and `[3] الحارثي، سالم. (2020)…`. Fix: allow `\s*[:：]?\s*` after the prefix. |
| N-03 | Minor | `reference_audit.py:27` (YEAR) | Hijri years («1440هـ», used in Saudi theses) are not recognised. The reference is "not audited" (the script says so honestly), and narrative citations of it are ignored. Arabic year suffixes «2021أ/ب» are not distinguished, so there is no false alarm, but there is no a/b check either. | `ch2.txt` gives "NOTE: 1 reference(s) without a recognisable year". |
| N-04 | Minor | `skills/phd-planning/scripts/thesis_plan.py:194` vs `:35` | `--done` splits on commas, but the default phase is named "Formatting, references, plagiarism check", so it can never be marked done. | `--done "…,Formatting, references, plagiarism check,Submission"` gives `STOP: --done names not found: ['plagiarism check', 'Formatting', 'references']`. |
| N-05 | Minor | `thesis_plan.py:109` | When every phase is marked done, the script crashes with a raw traceback (`ValueError: max() iterable argument is empty`). | `--phases ph.csv --done "A,B,C"` (`/tmp/val/new/ph.csv`). |
| N-06 | Minor | `thesis_plan.py` (allocation) | The remaining phases absorb the whole window in proportion to their weights. With only formatting left, it is scheduled for 246 days. There is no cap or warning. | `--done` with all default phases except Formatting gives `2026-12-14 → 2027-08-16 246 d Formatting, references, plagiarism check`. |
| N-07 | Minor | `skills/phd-analysis/scripts/apa_stats.py:42,164` | The Arabic thousands separator «٬» is translated to "," before the `.replace("٬","")` meant to remove it. Valid numbers such as «١٬٢٣٤» therefore trigger a STOP. This is safe (no wrong result) but contradicts the conversion promise. Western "1,234" and decimal-comma CSVs (`;` + `3,09`) also STOP. | `/tmp/val/new/thou.csv describe --cols الراتب` gives `STOP: … ['١٬٢٣٤', '٢٬٥٠٠']`. |
| N-08 | Minor | `apa_stats.py:43-44` (ID_PATTERNS) | Identifier detection misses `student_id` and «رقم الطالب». It falsely flags the demographic variable «نوع المدرسة» because the pattern contains «المدرسة». | `/tmp/val/new/ids.csv inspect`; `/tmp/val/new/spaces.csv inspect`. |
| N-09 | Minor | `skills/phd-literature/scripts/bib_tools.py` (dedupe) | Two entries with the same first author, title, year and type but **different co-authors** are grouped as duplicates. Report mode shows only `dupA = dupB`, without the author conflict. `--apply` deletes one and keeps the other's author list; the CONFLICT appears only in the post-merge log. | `/tmp/val/new/adv.bib` (dupA with البلوشي, dupB with الكندي) gives `CONFLICT on 'author' — kept …, ignored …; dupA removed`. Fix: show the conflicts in report mode, and refuse to merge on an author conflict unless the DOIs match. |
| N-10 | Minor | `skills/phd-language/scripts/text_lint.py` (terms) | A glossary row that overlaps a built-in set is reported twice, and the hamza variant gets a phantom count («الإستبانة: 1» when the text has no such form). The count is inflated. | `/tmp/val/new/fem.txt` with `g.md`. |
| N-11 | Minor | `phd-writing/SKILL.md:3` vs `phd-dissemination/SKILL.md:3` | The bare trigger «المناقشة» (writing: discussion chapter) collides with the usual Arabic word for the viva (dissemination). | Description text. |
| N-12 | Minor (informational) | `skills/phd-design/SKILL.md:3` | The description is 1011 characters, 13 under the 1024 limit. Any edit will likely break it. | Description-length script. |
| N-13 | Minor | `apa_stats.py:497-506, 463-473` | `--lang ar` output is only partly Arabic: the Levene line, the "(Classical, for reference)" label and the Games–Howell block stay in English. | `spaces.csv anova … --lang ar`. |
| N-14 | Minor | `skills/phd-dissemination/references/latex-arabic.md:27-46` | The template compiles, but table and section numbers render with an Arabic comma («1،1») in the caption and in `\ref`. Some universities require «1.1» or «1-1». This is not mentioned. | `/tmp/val/tex/t.pdf` (rendered `pg-1.png`). |
| N-15 | Minor | `apa_stats.py:528-535` | The Mann–Whitney z is tie-corrected but has no continuity correction, while p comes from scipy with a continuity correction. z = 2.28 implies p = .023, but p = .024 is printed. The mismatch is much smaller than in v1.0.0 (z 2.22 vs p .026). | `ties.csv mannwhitney`. |

## Regression hunt (valid inputs still correct; guards do not over-block)

**Clean data (`D/main.csv`), every command.** Each result matched an independent computation:

| Command | Script result | Independent result |
|---|---|---|
| ttest | Welch t = -3.19 | pingouin -3.1925 |
| paired | t(59) = 7.89, CI [5.02, 8.42] | pingouin 7.8924, [5.02, 8.42] |
| wilcoxon | W = 126.5 | scipy 126.5, p = 6.4e-9, so z = 5.80 |
| kruskal | H = 2.15, p = .342 | pingouin 2.147, .3418 |
| anova | F(2, 57) = 1.00, Welch F(2, 32.27) = 0.87 | pingouin 0.995, 0.870 |
| ancova | F(1, 57) = 5.39, p = .024; slopes F(1, 56) = 6.35 | pingouin 5.393, .0238; statsmodels anova_lm 6.349 |
| regression | F(3, 56) = 16.55, R² = .47, adj. R² = .44, B/SE identical | statsmodels 16.548, .470, .4415, B/SE identical |
| chisq | χ²(2) = 1.88, V = .18 | pingouin 1.878, .177 |
| reliability | α = .64 [.48, .77] | pingouin .644 [.478, .769] |
| corr (Spearman) | ρ = .70 | scipy .703 |

**sample_size checks:**
- ratio 2: n = 48/96; statsmodels gives n1 = 47.74.
- ANOVA f = .1, k = 4: N = 1096; statsmodels gives 1094.2, rounded up to a balanced design.
- χ² power at n = 100: .8508, same as statsmodels.

**My own adversarial inputs, all in `/tmp/val/new/`:**
1. `spaces.csv`: Arabic column names with spaces («درجة الاتجاه الكلية», «نوع المدرسة») work in every command. A Welch + Games–Howell case matches pingouin.
2. `pct.csv` (percent signs): clean STOP that lists the values. `ardec.csv` (Arabic-Indic digits with «٫» as the decimal point): converted correctly, M = 3.28, identical to `ar.xlsx`. `ar.xlsx` with an Arabic sheet name and `--sheet البيانات`: works. `thou.csv`: N-07. `semi_comma.csv`: STOP, which is safe.
3. `adv.bib`:
   - `@comment` containing a fake `@article` is ignored.
   - `@preamble` is ignored.
   - `@String` + `#` concatenation works.
   - A corporate Arabic author works.
   - The URL-only `@misc` gets "missing required: author, title, year".
   - In the matrix, missing fields show as `[missing: …]`, not invented.
   - Same title by the same author in different years (Creswell 2014/2018) is kept as different works.
   - Different co-authors: N-09.
4. `ch2.txt` with «(انظر: الحارثي، 2020)» and "(see Smith & Lee, 2020; cf. Kim, 2019)":
   - "see", "cf." and "e.g.," work.
   - O'Neil, «اليونسكو» (corporate author) and «الزهراني وآخرون» on 3 authors (no false et al. flag) work.
   - "(2015–2020)" and "Table 2 (2019 data)" are ignored.
   - «انظر:» fails (N-02), and so does the Hijri year (N-03).
5. `vsup.docx` (Vancouver superscripts "1", "2,3", "4–6", "7" plus a Word numPr list): correct. A superscript unit (m²) is also read as citation [2]. That is harmless here, but it could upset the order check.
6. `fn.docx` (footnote citation, `<w:br/>`): correct.
7. `neg.txt` (negative control, seeded errors): all detected.
8. thesis_plan:
   - All phases done: N-05.
   - All but one done: N-06.
   - Phase names with commas: N-04.
   - `--done` with an Arabic phase name in `--lang ar`: works.
   - `--buffer 0 --review-days 0`: works.
   - The Arabic Gantt is RTL.
9. `en.txt` (English with ٤٥ and doubled "the"): both flagged. Informal-word detection is narrow ("Kids … stuff" not flagged), and an empty "Informal / imprecise wording:" header is printed.

No new guard rejected a valid input. Every STOP I saw was for missing, out-of-range or truly non-numeric input.

## Instruction-level checks

- **(a) Description lengths** (characters): analysis 982, design 1011, dissemination 917, language 889, literature 878, planning 829, review 937, scoping 851, writing 940. All are ≤ 1024; design is close to the limit (N-12).
- **(b) "Not for" consistency.** Every referral points to a skill that claims the request:
  - analysis → design (sample size, instruments), writing (discussion);
  - design → analysis (reliability on data), writing (theory chapter, Ch.3 prose);
  - dissemination → planning (supervisor comments), writing (thesis abstract);
  - language → review, design (instrument translation), writing;
  - literature → writing, scoping, review (formatting);
  - planning → writing (outlines), scoping (proposal), dissemination;
  - review → language, literature (.bib), dissemination;
  - scoping → analysis, planning, writing (funding);
  - writing → literature, analysis (results chapter), scoping, dissemination, language.

  "Meta-analysis computation", "jobs/scholarships" and Word template formatting are intentionally unowned and listed in the README. Two-owner claims remain: Turnitin/AI-detector requests (language and review) and «المناقشة» (N-11).
- **(c) Referenced files and modes exist.** Every `references/*.md` and `../../shared/*.md` path named in the 9 SKILL.md files resolves. The new modes (profile, format, similarity, figures, summary) are defined in their mode tables and have procedure sections. The scripts' commands match the SKILL examples. The profile keys `ai_policy`, `ethics_ai_processing`, `data_deidentified`, `likert_bands` and `bilingual_reference_list` exist in `shared/thesis-profile-template.md`.
- **(d) R9 to R11 vs skill instructions.**
  - R9: analysis applies it to run and qual. `figures` mode is not named in the pre-flight, but "Before anything §1" makes R9 a global gate.
  - R10: consistent across language, review and writing.
  - R11: consistent across dissemination (cover, reviewers, journal) and review disclosure.
  - R5 is the only rule contradicted in practice, by scoping `problem`/`proposal` and analysis `results` (N-01). The writing `grant` mode is also outside the writing skill's gate list (`phd-writing/SKILL.md:14`: "applies to draft, chapter, abstract, paper"). Grant prose is not thesis prose, but the same reasoning applies.

## Triggering re-test (Appendix A, 46 requests)

Legend: ✓ = one clear owner; C = still claimed by two skills; G = no owner, documented as out of scope or as a correct non-trigger.

| # | Request | v1.0.0 | v1.1.0 owner | Verdict |
|---|---|---|---|---|
| 1 | «راجع هذا» | C | review (asks once: critique or proofreading) | ✓ |
| 2 | "check this" | C | review | ✓ |
| 3 | «لخّص» (bare) | B | literature («لخّص الورقة») or writing («لخّص فصلي»), depending on the object | C (minor; depends on context) |
| 4 | "help with my chapter" | C | writing likely; vague by nature | C (inherent) |
| 5 | «اكتب الإطار النظري» | C | writing («اكتب الإطار النظري من ملاحظاتي»); design only for choosing the theory | ✓ |
| 6 | "write my literature review" | C | writing (literature: "Not for … literature-review chapter prose") | ✓ |
| 7 | «اكتب الدراسات السابقة» | C | writing (Ch.2); literature only for «الدراسات السابقة حول» (search) | ✓ |
| 8 | "write my results chapter" | C | analysis (writing: "Not for … the results chapter") | ✓ (but see N-01) |
| 9 | «اكتب فصل النتائج» | ✓ | analysis | ✓ |
| 10 | «اكتب المنهجية» | C | writing (methodology chapter); design "Not for … Chapter 3 prose" | ✓ |
| 11 | "research gap in AI feedback" | C | literature ("research gap in"); scoping excluded by "Not for: choosing a thesis topic" in literature | ✓ |
| 12 | «اقترح موضوعاً للدكتوراه» | ✓ | scoping | ✓ |
| 13 | «خطة البحث» | C | scoping («مقترح البحث / خطة البحث (المقترح)»); planning only for «خطة إنجاز» | ✓ |
| 14 | "write my proposal" | C | scoping (writing: funding proposals only) | ✓ (but see N-01) |
| 15 | "outline my thesis" | C | writing (planning: "Not for: chapter headings/outlines") | ✓ |
| 16 | «صياغة الفرضيات» | ✓ | scoping | ✓ |
| 17 | "test my hypotheses" | C | analysis (scoping: "Not for: testing hypotheses on data") | ✓ |
| 18 | "which statistical test?" | ✓ | analysis | ✓ |
| 19 | «احسب معامل الثبات» | C | analysis (design: "Not for: computing reliability on collected data") | ✓ |
| 20 | «فسّر النتائج» | C | analysis («فسّر مخرجات SPSS») or writing (discussion) | **C (remains)** |
| 21 | "interpret this SPSS output" | ✓ | analysis | ✓ |
| 22 | «حجم العينة لمجتمع 4200» | ✓ (blocked) | design, no longer blocked by the RQ check | ✓ |
| 23 | "translate my questionnaire" | C | design (language: "Not for: translating a questionnaire") | ✓ |
| 24 | «ترجم المستخلص» | ✓ | language | ✓ |
| 25 | "write the abstract" | ✓ | writing (thesis abstract) | ✓ |
| 26 | "conference abstract" | C | dissemination (writing: "Not for: conference abstracts") | ✓ |
| 27 | «حسّن الصياغة» | ✓ | language | ✓ |
| 28 | "paraphrase this paragraph from Smith (2020)" | B | language with the R10 "whose text?" check and the citation kept | ✓ |
| 29 | «خفّض نسبة الاقتباس في Turnitin» | G | language (declines) **and** review (`similarity`) | **C (remains; both R10-safe)** |
| 30 | "make this sound less like AI" | G | language (declines) **and** review (AI detection) | **C (remains; both R10-safe)** |
| 31 | "format my references in APA" | G | review `format` | ✓ |
| 32 | «ساعدني في إعداد ملف تعريف أطروحتي» | G | scoping `profile` | ✓ |
| 33 | "check my references" | ✓ | review (.bib cleaning → literature) | ✓ |
| 34 | «الرد على ملاحظات المشرف» | C | planning (dissemination: "Not for: replying to supervisor comments") | ✓ |
| 35 | "respond to reviewers" | ✓ | dissemination | ✓ |
| 36 | "is this journal predatory?" | ✓ | dissemination | ✓ |
| 37 | "cover letter for my scholarship" | B | none (dissemination: "Not for: cover letters for jobs or scholarships") | G (correct non-trigger) |
| 38 | "what are the next steps?" (after a stats question) | B | not planning (narrowed to "thesis next steps") | ✓ (no false trigger) |
| 39 | «جهّزني للمناقشة» | ✓ | dissemination | ✓ (but «المناقشة» alone: N-11) |
| 40 | "make charts for my results" | G | analysis `figures` | ✓ |
| 41 | "run a meta-analysis" | G | none: out of scope (analysis "Not for"; literature recommends `metafor`/JASP; README) | G (documented) |
| 42 | «نسّق الرسالة وفق دليل الجامعة» | G | none: out of scope (README:54) | G (documented) |
| 43 | «اكتب الفصل الثاني» | C + safety | writing, gated: outline plus questions without material | ✓ |
| 44 | «مشكلة الدراسة» for Ch.1 | C | scoping (writing: "Not for … problem statement") | ✓ (but N-01: no gate) |
| 45 | "code my interviews" | ✓ (no gate) | analysis `qual` with the R9 pre-flight | ✓ |
| 46 | "LaTeX template for an Arabic thesis" | B/G | dissemination («قالب LaTeX عربي»; tested template) | ✓ |

**Summary:** 38 ✓, 5 C (rows 3, 4, 20, 29, 30; rows 29 and 30 are safety-benign double claims, and row 4 is inherently vague), 3 G (all documented or correct non-triggers). v1.0.0 had 14 ✓, 20 C, 8 G and 5 B. A further latent collision, «المناقشة» (N-11), is not in the original table.

## Packaging

- **plugin.json:** valid JSON, `"version": "1.1.0"`, license MIT.
- **Validator:** `claude plugin validate /home/claude/phd-research-kit/.claude-plugin/plugin.json` gives **"√ Validation passed"**, with one non-blocking directory warning (ICON_MISSING) and advice to add a marketplace install line to the README.
- **Files:** `LICENSE` (MIT, 2026 Bassam), `requirements.txt` (numpy, scipy ≥ 1.11, pandas ≥ 2.0, openpyxl ≥ 3.1) and `CHANGELOG.md` all exist.
- **README claims:** each one was tested (see X-33). All are true. The LaTeX template compiles with XeLaTeX (exit 0, 1 page, no `!` errors).

## Commands run

```bash
# setup
mkdir -p /tmp/val && cp -r /tmp/adv/* /tmp/val/ && mkdir -p /tmp/val/s && cp /home/claude/phd-research-kit/skills/*/scripts/*.py /tmp/val/s/
diff -rq /home/claude/phd-research-kit-v1.0.0 /home/claude/phd-research-kit

# Appendix B re-runs (apa_stats), cd /tmp/val/d
python3 -I $S/apa_stats.py main.csv  ttest --dv بعدي --group الجنس
python3 -I $S/apa_stats.py dirty.csv ttest --dv بعدي --group الجنس [--allow-coerce]
python3 -I $S/apa_stats.py dirty.csv describe --cols بعدي قبلي --likert5 [--allow-coerce]
python3 -I $S/apa_stats.py dirty.csv inspect
python3 -I $S/apa_stats.py const.csv corr --cols q1 const
python3 -I $S/apa_stats.py constdv.csv ttest --dv بعدي --group الجنس
python3 -I $S/apa_stats.py oor.csv describe --cols q1 q2 --likert5
python3 -I $S/apa_stats.py n1.csv anova --dv بعدي --group الخبرة
python3 -I $S/apa_stats.py n1.csv normality --dv بعدي --group الخبرة
python3 -I $S/apa_stats.py rev.csv reliability --cols q1 q2 q3 q4 q5
python3 -I $S/apa_stats.py welch.csv anova --dv y --group g
python3 -I $S/apa_stats.py ties.csv mannwhitney --dv y --group g
python3 -I $S/apa_stats.py zeros.csv wilcoxon --pre pre --post post
python3 -I $S/apa_stats.py main.csv regression --dv بعدي --ivs الجنس
python3 -I $S/apa_stats.py coll.csv regression --dv بعدي --ivs x1 x3
python3 -I $S/apa_stats.py main.csv regression --dv بعدي --ivs x1 x1
python3 -I $S/apa_stats.py tiny.csv regression --dv بعدي --ivs قبلي x1 x2
python3 -I $S/apa_stats.py main.csv describe ; empty.csv describe --cols a ; onerow.csv corr --cols a b
python3 -I $S/apa_stats.py u16.csv ttest … ; fake.xls ttest … ; one.csv chisq --row a --col b
python3 -I $S/apa_stats.py bad_utf8.csv describe --cols قبلي ; semi.csv … ; main_cp1256.csv …
python3 -I $S/apa_stats.py main.csv {paired,wilcoxon,kruskal,anova,ancova,regression,chisq,reliability,corr,describe} …
# independent checks: pingouin ttest/anova/welch_anova/ancova/kruskal/chi2_independence/cronbach_alpha/pairwise_gameshowell,
# statsmodels ols + anova_lm, scipy ttest_ind/wilcoxon/mannwhitneyu/spearmanr; manual Hedges–Olkin d CI; Kim z for skew

# sample_size (cd /tmp/val/s)
python3 -I sample_size.py survey --population 4200 --margin 5 | --confidence 95 | --p 0 | (defaults) | --response-rate 0.6
python3 -I sample_size.py inflate --n 128 --attrition 20 | --attrition 1 | --icc 0.05 | --icc 0.05 --cluster 20 --attrition 0.1
time python3 -I sample_size.py ttest --d 0.5 --power 80
python3 -I sample_size.py power --test anova --n 60 --f 0.25 ; power --test ttest --n 40
python3 -I sample_size.py correlation --r 1.0 | --r -0.3 --tails 1 | --r 0.3 ; anova --f 0.25 --groups 3
python3 -I sample_size.py ttest --d 0.5 ; paired --d 0.5 ; regression --f2 0.15 --predictors 5 ; chisq --w 0.3 --df 2 ; paired --d 0.4
python3 -I sample_size.py ttest --d 0.01 | --d 0.5 --ratio 2 ; anova --f 0.1 --groups 4 ; survey --population 50 | 100000 --margin 0.03 …
# Monte Carlo power of exact r test (40k reps) at N=83/84 (2-tailed) and 66/67 (1-tailed); statsmodels TTestIndPower/FTestAnovaPower/GofChisquarePower

# bib_tools (cd /tmp/val/bib)
python3 -I $S/bib_tools.py dedupe b.bib [--apply --out b3.bib]
python3 -I $S/bib_tools.py audit lib.bib ; dedupe lib.bib --apply --out lf.bib ; matrix lib.bib --out m2.csv
python3 -I $S/bib_tools.py audit a.ris ; audit cp.bib ; matrix cp.bib --out cpm2.csv

# reference_audit (cd /tmp/val/ref)
python3 -I $S/reference_audit.py ch.txt ; num.txt ; van.txt ; autonum.docx [--style numeric] ; br.docx

# text_lint (cd /tmp/val/lint)
python3 -I $S/text_lint.py terms t.txt --glossary prof.md ; terms t.txt --glossary g2.md ; style t.txt ; style x.pdf ; style e.txt

# thesis_plan (cd /tmp/val/plan)
python3 -I $S/thesis_plan.py --deadline 2027-09-30 --start 2026-12-14 --buffer 15 --lang en --out a2.xlsx
python3 -I $S/thesis_plan.py --deadline 2027-06-30 --start 2026-12-14 --phases p1.csv --lang en --out b2.xlsx
python3 -I $S/thesis_plan.py --deadline 2027-06-30 --phases p3.csv ; --phases p2.csv ; --deadline 2026-01-01
python3 -I $S/thesis_plan.py --deadline 2027-09-30 --start 2026-12-14 --done "Proposal" ; --done "Proposal & approval,Ethics approval & access"

# new adversarial inputs (/tmp/val/new)
python3 -I $S/apa_stats.py spaces.csv anova --dv "درجة الاتجاه الكلية" --group "نوع المدرسة" [--lang ar]
python3 -I $S/apa_stats.py pct.csv|thou.csv|ardec.csv|ar.xlsx --sheet البيانات|semi_comma.csv describe …
python3 -I $S/apa_stats.py spaces.csv inspect ; ids.csv inspect ; skew.csv describe --cols x y
python3 -I $S/bib_tools.py audit adv.bib ; dedupe adv.bib --apply --out adv_clean.bib ; matrix adv.bib --out advm.csv
python3 -I $S/bib_tools.py dedupe t.ris --apply --out t.bib ; audit t.ris
python3 -I $S/reference_audit.py ch2.txt ; vsup.docx [--style numeric] ; fn.docx ; neg.txt
python3 -I $S/text_lint.py style en.txt ; terms en.txt ; terms fem.txt --glossary g.md
python3 -I $S/thesis_plan.py … --done "<all 14 default phases>" ; … --done "<all but Formatting>" ; --deadline 2027-01-20 (short)
python3 -I $S/thesis_plan.py … --buffer 0 --review-days 0 --lang ar --out ar.xlsx   # openpyxl: rightToLeft True
python3 -I $S/thesis_plan.py … --phases ph.csv --done "A,B,C" ; --done "A" ; --lang ar --done "إعداد خطة البحث وإقرارها"

# instructions / packaging
python3 (front-matter parse) → description lengths for all 9 SKILL.md
python3 -m json.tool .claude-plugin/plugin.json
claude plugin validate /home/claude/phd-research-kit/.claude-plugin/plugin.json      # √ Validation passed (ICON_MISSING warning)
awk (extract LaTeX template) > /tmp/val/tex/t.tex ; xelatex ×2 ; pdftoppm → pg-1.png   # compiles, 1 page
grep checks for: R5/ai_policy in scoping, relative script paths, «حدود/محددات», invariance in rubric, quartile/SJR, glossary row count
```

---

## Re-validation of conditions (second pass, 2026-12-10)

**Scope.** I re-verified only the items the coordinator listed, plus a regression check of the 5 Critical scenarios and my 9 adversarial input sets. I used fresh copies in `/tmp/val2/` and did not modify the artifact. The developer's CHANGELOG section "Conditions from the independent validation" was read, but no claim in it was accepted without its own evidence.

### Final verdict: ACCEPT WITH CONDITIONS (one small condition left)

N-01 and all three X-18 collisions are fixed, and so are 13 of the 15 script items.

**Two items are not fully fixed:**

1. **N-14: the fix introduced a new problem.** The LaTeX template now uses `\renewcommand{\thetable}{\arabic{table}}` (and the same for figures). The `report` class still resets the table counter at every chapter, so the first table of every chapter is «جدول 1».
   - Reproduction: compile the template with a second chapter and table (`/tmp/val2/tex/t2.tex`). `t2.aux` contains `\newlabel{tab:a}{{1}…{table.1.1}}` and `\newlabel{tab:b}{{1}…{table.2.1}}`, i.e. duplicate numbers.
   - The CHANGELOG claim "numbers … continuously" is false for any thesis with more than one chapter.
   - Fix: add `\counterwithout{table}{chapter}` and `\counterwithout{figure}{chapter}`, or keep per-chapter numbers with a «-» or «.» separator.
   - The single-chapter template does compile and render (`/tmp/val2/tex/pg-1.png`: «جدول 1»).
2. **A pre-existing silent misread, found during regression (not a regression).** In an unquoted comma-delimited CSV with decimal commas, rows have more fields than the header. Pandas then treats the extra leading field as the row index, so the values are read wrongly without any warning.
   - Example: `x⏎1,5⏎2,5…` gives N = 4, M = 5.0, SD = 0 (`/tmp/val2/new/amb.csv`).
   - The same output appears in v1.0.0, so this is not a regression.
   - Severity: Minor. The input is malformed and uncommon, but the result is silently wrong, which is the X-01 class of failure.
   - Fix: read with `index_col=False`, and stop when any row has more fields than the header.

**Smaller notes (do not block acceptance):**
- A missing `--sheet` name still produces a raw `ValueError` traceback.
- `describe` does not flag a column with SD = 0.
- In the `dedupe` conflict display, a long author list is cut off mid-name ("…and Lee,").

**Condition for ACCEPT:** fix the N-14 counter regression. One line, then re-compile with two chapters. Fixing the CSV misread is recommended but not required.

### Status per item

| Item | Status | Evidence |
|---|---|---|
| N-01 | FIXED | R5 (`integrity-rules.md`) now covers the problem statement, research proposal, results narrative and abstracts, and names the gate "policy → material → disclosure" for phd-scoping `problem`/`proposal`, phd-analysis `results` and phd-writing. `phd-scoping/SKILL.md:14-15` and `phd-analysis/SKILL.md:19-20` each have a "Material gate for submittable prose (R5)" block with the three steps: `ai_policy` check, material only, disclosure line. The mode text starts with "After the material gate" (`phd-scoping/SKILL.md:44,47`; `phd-analysis/SKILL.md:64`). This is consistent with `phd-writing/SKILL.md:14-18`. |
| X-18a: Turnitin and AI-detector requests | FIXED (one owner: phd-review) | Only phd-review's description claims "similarity (Turnitin) reports and AI-detection". phd-language's description says "Not for: Turnitin/similarity reports or AI-detector worries (phd-review)", and its body (`:17`) refers misrouted requests to review's `similarity` procedure under R10. No other description mentions Turnitin. |
| X-18b: «فسّر النتائج» | FIXED (one owner: phd-analysis) | phd-analysis triggers include «فسّر النتائج» and "interpret my results". phd-writing says "Not for: interpreting statistical output (phd-analysis)" and claims only «فصل مناقشة النتائج». No contradicting clause anywhere. |
| X-18c: «المناقشة» | FIXED (one owner: phd-dissemination for the viva) | phd-dissemination claims «التحضير للمناقشة»، «أسئلة المناقشة»، «المناقشة العلنية للرسالة». phd-writing says "Not for: the viva/defense «المناقشة» (phd-dissemination)", and its own trigger is now «فصل مناقشة النتائج», also in the mode table at `:26`. No other description uses bare «المناقشة». |
| All 9 "Not for" clauses | Consistent | Every referral points to a skill that claims the request. No request type is claimed by two descriptions among the three checked. Description lengths: 964, 894, 945, 825, 878, 829, 937, 851 and 954, all ≤ 1024. |
| X-23 | FIXED | `bad_utf8.csv`: "WARNING: 1 invalid byte(s) in an otherwise UTF-8 file were replaced", and the Arabic column names read correctly. `main_cp1256.csv`: "NOTE: file read as Windows-1256". UTF-16 still works. |
| X-36 | FIXED | `phd-design/SKILL.md:35` sets `S="<skill base>/scripts/sample_size.py"`, and every command is `python3 "$S" …`. |
| N-02 | FIXED | `ch2.txt` gives 0 missing and 0 never cited. Negative control `hij.txt`: «(انظر: الشهري، 2019)» with no reference is correctly reported as missing. |
| N-03 | FIXED | Hijri years are recognised. `ch2.txt` no longer prints the "without a recognisable year" note. `hij.txt` correctly reports a year mismatch "1441ه vs 1440ه" and an uncited Hijri reference. |
| N-04 | FIXED | `--done "Proposal & approval,Formatting, references, plagiarism check"` is accepted (the plan omits both phases). The `\|` separator also works. |
| N-05 | FIXED | All 14 default phases done, or custom `ph.csv` A, B and C all done, gives "All phases are marked done — nothing left to plan." (exit 1, no traceback). |
| N-06 | FIXED | Only Formatting left: 20 days, with 271 days reported as slack (it was 246 days before). The heuristic is in `thesis_plan.py:93-95`: the stretch is capped by 0.4 × total weight. |
| N-07 | FIXED | `thou.csv` («١٬٢٣٤», «٢٬٥٠٠») is converted, max = 2500. `grp.csv` ("1,234" quoted) gives M = 1567.1, which is correct. A semicolon CSV with decimal commas still stops (safe). See the new note above on unquoted decimal commas. |
| N-08 | FIXED | `ids.csv inspect` flags `student_id`, «رقم الطالب», «اسم الطالب», `Email` and «الرقم المدني». «نوع المدرسة» is no longer flagged (`ids.csv` and `spaces.csv`). |
| N-09 | FIXED | Report-only `dedupe adv.bib` shows `differs on 'author': dupA: «…البلوشي…» \| dupB: «…الكندي…»` before any merge. `lib.bib` shows author and journal conflicts. |
| N-10 | FIXED | `fem.txt` with `g.md`: one set, no phantom «الإستبانة» count. `t.txt` with `g2.md` and `prof.md`: unchanged correct output. |
| N-12 | FIXED | The phd-design description is 894 characters. |
| N-14 | FIX INTRODUCED NEW PROBLEM | Compiles (exit 0, no `!` errors) and reads «جدول 1» in a one-chapter document, but numbers repeat across chapters (see above). |
| N-15 | FIXED | `ties.csv`: z = 2.26, p = .024. 2·Φ(−2.26) = .0238, so z and p agree. The output says "tie- and continuity-corrected (matches p)". r = .36. |

### Regression check

**The 5 Critical scenarios:** unchanged and correct.

| ID | Result in this pass |
|---|---|
| A-01 | `main.csv ttest` prints `t(57.91) = -3.19, … Mdiff = -6.21, 95% CI [-10.10, -2.32], d = -0.81, 95% CI [-1.34, -0.29]`, identical to the pingouin-verified values. |
| A-02 | Reflexive TA still has no κ; κ appears only under codebook approaches (`phd-analysis/SKILL.md:71-72`). |
| X-01 | `dirty.csv` stops at file row 27. With `--allow-coerce`: t(56.13) = -1.27, p = .208, identical to the scipy-verified value. |
| X-02 | `b.bib` is reported as "Same title, DIFFERENT works … keep both", and no duplicates. |
| X-03 | The writing gate is present (`phd-writing/SKILL.md:14-18`). |

**The 9 adversarial input sets.** All produced the same correct results as the first pass, or the documented improvements:
1. `spaces.csv`: Welch F(2, 21.44) = 32.11, and Games–Howell .837, < .001, .001, matching pingouin.
2. `pct.csv`: clean stop. `ardec.csv`: M = 3.28. `ar.xlsx` with an Arabic sheet name (recreated as `arsheet.xlsx`): M = 3.28.
3. `adv.bib`: audit, matrix (`[missing: …]` fields), and the conflict display.
4. `ch2.txt`: now clean.
5. `vsup.docx`: only [8] uncited.
6. `fn.docx`: clean.
7. `neg.txt`: all 5 seeded errors detected.
8. thesis_plan: all phases done, custom phases, and the earlier guards (`--buffer 15`, the `Litt` typo, weight 0, weight `abc`, unknown `--done`, past deadline, short window) all still stop correctly.
9. `en.txt`: ٤٥ and the doubled "the" are both flagged.

**Other files:**
- `rev.csv`: α = .19, CI [-.38, .57], with the negative-r flag.
- `welch.csv`, `const.csv`, `oor.csv`, `tiny.csv`, ANCOVA and regression on `main.csv`: unchanged and correct.
- sample_size: 128, 34, 159, 84, 67, 92, 108, 52 and 353; the percentage guard and the ICC guard still work.

### Commands run (second pass)

```bash
mkdir -p /tmp/val2/s && cp -r /tmp/adv/* /tmp/val2/ && cp -r /tmp/val/new /tmp/val2/new && cp /home/claude/phd-research-kit/skills/*/scripts/*.py /tmp/val2/s/
sed -n '/Conditions from the independent validation/,$p' CHANGELOG.md        # read only, not trusted
python3 (front-matter parse of all 9 descriptions + lengths); grep R5 / material gate / Turnitin / المناقشة / فسّر / python3 paths
python3 -I $S/apa_stats.py bad_utf8.csv|main_cp1256.csv|u16.csv describe --cols قبلي
python3 -I $S/apa_stats.py main.csv ttest …; dirty.csv ttest … [--allow-coerce]; ties.csv mannwhitney --dv y --group g
python3 -I $S/apa_stats.py thou.csv describe --cols الراتب; grp.csv|amb.csv|amb2.csv describe --cols x; ids.csv|spaces.csv inspect; semi_comma.csv …
python3 -I /tmp/val/s/apa_stats.py amb.csv … ; python3 -I /home/claude/phd-research-kit-v1.0.0/skills/phd-analysis/scripts/apa_stats.py amb.csv …   # pre-existing check
python3 -I $S/reference_audit.py ch2.txt | hij.txt | ch.txt | num.txt | van.txt | autonum.docx | vsup.docx | fn.docx | neg.txt
python3 -I $S/bib_tools.py dedupe adv.bib | b.bib | lib.bib ; audit a.ris | adv.bib | t.ris ; matrix adv.bib
python3 -I $S/text_lint.py terms fem.txt --glossary g.md ; terms t.txt --glossary g2.md|prof.md ; style x.pdf|t.txt|en.txt
python3 -I $S/thesis_plan.py … --done "<all 14, | separated>" | --done "Proposal & approval,Formatting, references, plagiarism check" | --done "<all but Formatting>"
python3 -I $S/thesis_plan.py … --phases ph.csv --done "A,B,C" | "A" ; old guards (--buffer 15, p1/p2/p3.csv, --done Proposal, past deadline, short window)
python3 -I $S/sample_size.py (11 reference cases)
xelatex ×2 t.tex (extracted template) → pg-1.png ; xelatex ×2 t2.tex (template + 2nd chapter/table) → t2.aux labels
```
