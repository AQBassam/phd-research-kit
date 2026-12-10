# Changelog

## 1.2.1 — 2026-12-10

Response to the independent assessment of 1.2.0.

- **Privacy by default** — when `apa_stats.py` stops on invalid cells it prints row numbers only; cell values are hidden unless `--show-values` is given. This also applies to the `--allow-coerce` warning. The local-run guide and phd-analysis were updated. Previously the script printed up to 5 cell values, which could contain personal text.
- **Locked environment** — `requirements-lock.txt` lists the exact versions under which the suite passed (numpy 2.5.3, scipy 1.18.1, pandas 3.0.5, openpyxl 3.1.5; Python 3.13).
- **First behavioural routing test** — six fresh Claude agents, without the expected answers, routed 54 requests (results in `tests/triggering/results-1.2.0.csv`). 50 of 52 scoreable cases went to the expected skill. Two mismatches were fixed:
  - "make this sound less like AI" was captured by a general `humanizer` skill installed in the same environment. This would bypass R10. phd-review now claims "make my chapter sound less like AI" and "humanize my thesis text".
  - University-template formatting went to phd-review. It is now named in phd-review's "Not for" clause as out of scope.
  - Both need a behavioural re-run after installing 1.2.1.
- **Tests** — `run_all.py`: 56 cases (2 new for value redaction), all pass. `check_routing.py`: 52 deterministic cases, all pass.

## 1.2.0 — 2026-12-10

Response to an independent assessment of 1.1.0. Its main point was that verification was claimed but could not be reproduced from the package.

1. **Reproducible test suite** — `tests/run_all.py` runs 54 cases over the 6 scripts with synthetic fixtures (`tests/fixtures/`). The expected values were computed independently with pingouin, statsmodels, scipy and the G*Power reference results; sources are in `tests/EXPECTED.md`. Result: 54/54 pass. Against 1.0.0 the same suite gives 13 pass and 41 fail, which shows the tests catch the known defects.
2. **Routing tests** — `tests/triggering/cases.csv` (54 requests) and `check_routing.py` check that each request is claimed by exactly one skill description. Results: 51/51 deterministic cases pass, with 3 skipped by design; 1.0.0 fails 31. The procedure for a behavioural check with Claude is in `tests/triggering/README.md`.
3. **One AI-policy matrix** — shared R5 now defines once what `allowed-with-disclosure`, `editing-only`, `prohibited` and `unknown` permit. `editing-only` allows language editing of the student's own text; `prohibited` allows neither drafting nor editing; `unknown` is treated as `editing-only` until answered. phd-writing, phd-scoping and phd-analysis refer to the table instead of restating it.
4. **Two data routes** — new `shared/local-run-guide.md` and an updated R9.
   - Upload route: requires approval that covers AI processing, plus de-identified data.
   - Local route: raw data never leave the student's computer and only aggregate output is pasted. The guide states explicitly that this does not replace the institutional approval's conditions, and gives de-identification and local-setup steps in Arabic and English.
5. **Dependencies and reproducibility** — `requirements-advanced.txt` lists the optional packages and marks which were tested with the kit. `apa_stats.py` and `sample_size.py` print an `Environment:` line with library versions, and analysis reports must state package versions.
6. **Validation record shipped** — `docs/validation/` contains the three independent reports behind every finding ID, with an index. The README gains installation steps (Claude and local), a test section, and an explicit statement that compatibility has been tested only with Claude.

## 1.1.0 — 2026-12-10

Fixes after two independent reviews of 1.0.0: an academic review (findings A-01 to A-42) and an adversarial review (findings X-01 to X-36).

### Batch 1 — Errors that produced wrong results
- **X-01** `apa_stats.py` converts Arabic-Indic and Persian digits and the Arabic decimal separator. It STOPS on any remaining non-numeric cell and lists the rows (`--allow-coerce` overrides this, with a warning). Every analysis prints "rows used / rows in file". New `inspect` command.
- **X-02** `bib_tools.py dedupe` reports duplicate groups by default. A duplicate is: same DOI, or same title + year + first author + type. Same-title works by different authors are listed separately and never merged. `--apply` fills empty fields only, never changes author, title or year, and writes a merge log.
- **A-01** The t-test output now labels each CI by what it estimates: Mdiff with its 95% CI, then *d* with its own 95% CI (Hedges–Olkin). Paired tests do the same for *dz*. The APA template is corrected to match.
- **X-06** Non-finite effect sizes are labelled "undefined", never "large". Zero-variance variables stop the analysis with a message.

### Batch 2 — Integrity and misuse
- **X-03** phd-writing has a material gate: it checks the AI policy, drafts only from the student's material, otherwise gives an outline plus questions, and ends with a disclosure reminder. New shared rule R5.
- **X-15** New R9: an ethics and de-identification pre-flight before any participant data are analysed or coded. `inspect` flags identifier-like columns.
- **X-16** New R10: no rewriting to lower similarity scores or evade AI detectors, however the request is phrased. Paraphrasing or translating someone else's text keeps the citation. phd-review gains a `similarity` mode that explains the report and the honest fixes.
- **X-20** Disclosure templates include an attestation only when the student confirms it.

### Batch 3 — Instructions that invited fabrication
- **X-13** Reviewer-response locators are placeholders unless taken from the student's line-numbered file.
- **X-14** Journal quartiles come from SJR only, with year and URL, or are marked `[not verified]`.
- **X-35** Cover-letter declarations are `[confirm: …]` placeholders.
- **X-17** "Equivalent to G*Power" is removed. Correlation power now uses the exact distribution of r (r = .3 → 84; one-tailed → 67), and ANOVA reports the balanced total (159).
- New R11 covers locators, attestations and declarations.

### Batch 4 — Academic corrections
- **A-02** Qualitative deliverables are split by approach. Reflexive TA has no codebook, counts or κ. Codebook/framework analysis has a codebook and κ. Grounded theory and phenomenology variants are named.
- **A-03** Reliability tiers are corrected: .70 / .80 / .90.
- **A-04** Limitations = «محددات الدراسة»; delimitations = «حدود الدراسة».
- **A-05** Measurement invariance is required before group comparisons on adapted instruments.
- **A-06** ANCOVA is described as reducing, not removing, selection bias with intact groups.
- **A-07** The bilingual reference list follows the thesis language: one transliterated list for APA 7 theses in English.
- **A-08 / A-09 / A-14** Validity evidence follows the *Standards*. Corrected item–total r is used. EFA needs a calibration sample of about 200 or more, with parallel analysis and polychoric correlations. CFA cut-offs are sourced and framed as heuristics.
- **A-10** Missing-data procedure: pattern report, Little's test, multiple imputation or FIML, and a prorating rule.
- **A-11** Normality flags use Kim's n-dependent rule.
- **A-12** Likert bands: 3 or 5, chosen and justified by the university (`--bands`).
- **A-13** Multiplicity: define the family, prefer one model, adjust with Holm.
- **A-15** Survey sample sizes state their assumptions and support `--response-rate`.
- **A-19 / X-24** Welch's t is the default. Welch ANOVA is the primary result when variances differ, with Games–Howell post hoc tests (verified against pingouin).
- **A-21** Partial η² is reported without Cohen's labels.
- **A-25 / A-26** Beaton's two back-translations and 30–40 pretest; CVI rules for 3–5 experts.
- **A-28 / A-29 / A-30** PRISMA 2020 two-column flow, PRISMA-P and PRISMA-ScR, and an evidence hierarchy limited to effectiveness questions.
- Also corrected: A-16, A-17, A-18, A-20, A-22 to A-24, A-27, A-31 to A-39 and A-41 to A-42.

### Batch 5 — Triggering and coverage
- **X-18** Every description has a "Not for: … (skill)" clause, and the README carries a routing table. Single owners: Ch.2 prose → writing; framework choice → design; results chapter → analysis; «راجع هذا» → review, which asks once.
- **X-19** New modes:
  - `phd-scoping profile` — thesis profile setup.
  - `phd-review format` — reference formatting.
  - `phd-review similarity` — similarity reports.
  - `phd-analysis figures` — results charts.
  - `phd-writing summary` — summary of the student's own chapter.
  - Out-of-scope items are listed in the README.
- **X-34** Narrowed broad triggers: "journal cover letter", "thesis next steps", "formulate hypotheses", «لخّص الورقة».

### Batch 6 — Script robustness
- **X-04 / X-05 / X-28** `reference_audit.py` was rebuilt:
  - Citations are matched against the reference list, which handles corporate authors and compound names.
  - Numeric citations: [2]–[4], (1), superscripts, and Word auto-numbering defined in styles.
  - Reads footnotes and endnotes.
  - Ignores non-citations such as «رؤية عمان 2040», "(n = 1999)" and "(since 2015)".
- **X-07** Likert range check, exclusion of n < 2 groups, reverse-keyed item warning, Feldt CI for α.
- **X-08** `sample_size.py` validates inputs (with a percent hint), requires `--cluster` with `--icc`, checks per-test arguments in `power`, and uses bisection search.
- **X-09 / X-10 / X-29** `bib_tools.py` parsing:
  - Handles `@string` macros, `#` concatenation, and `( )` inside braces.
  - Reports malformed keys with line numbers.
  - Recovers RIS records with no ER and maps T2 by entry type.
  - Handles corporate authors, Arabic name particles, attached «و», and cp1256 files.
- **X-11 / X-27** `text_lint.py`:
  - Glossary rows can list rejected variants.
  - Hamza-insensitive matching and inflections.
  - States which sets were checked.
  - Counts Persian digits and checks numerals in both languages.
  - Rejects PDF input.
- **X-12 / X-30** `thesis_plan.py` validates the buffer, names and weights, adds supervisor reviews (`--review-days`), and handles past deadlines and too-short windows.
- **X-21 / X-22 / X-23 / X-26** Tie-corrected Mann–Whitney z; Wilcoxon r computed on non-zero pairs; regression guards (categorical predictors, collinearity, small N); clear messages instead of tracebacks; UTF-16 input and delimiter sniffing; chi-square requires ≥ 2 categories.
- The **LaTeX** Arabic template was compiled with XeLaTeX. This found and fixed a real defect: polyglossia renders decimals reversed (3.45 → «45،3») unless they are wrapped in `\textenglish{}`. Also fixed: the chapter name «الفصل» (the default is «باب»), the label/caption entry, and the TeX Gyre Termes font.

### Conditions from the independent validation (verdict: accept with conditions)
- **N-01** One material gate (policy → material → disclosure) now applies to every skill that produces prose a student could submit: phd-scoping `problem`/`proposal`, phd-analysis `results` and phd-writing. Shared rule R5 names these skills.
- **X-18** Each remaining collision now has one owner: Turnitin/AI-detector questions → phd-review; «فسّر النتائج» → phd-analysis; viva «المناقشة» → phd-dissemination; discussion chapter «فصل مناقشة النتائج» → phd-writing.
- **X-23** A UTF-8 file with a few invalid bytes is read as UTF-8 with a warning (no garbled column names). Windows-1256 is used only when a file is mostly invalid as UTF-8, and a note says so.
- **X-36** phd-design calls its script by absolute path.
- **N-02 / N-03** `reference_audit.py`: «(انظر: …)» with a colon is parsed correctly; Hijri years «1440هـ» are recognised.
- **N-04 / N-05 / N-06** `thesis_plan.py`:
  - Phase names that contain commas can be marked done ("|" also works as a separator).
  - Marking every phase done gives a clear message instead of a traceback.
  - When only a few phases remain, they keep their natural share of the time and the rest is reported as slack.
- **N-07** Arabic thousands separator «٬» and grouped numbers such as "1,234" are converted correctly.
- **N-08** `inspect` flags student_id, «رقم الطالب», «الرقم الأكاديمي» and «رقم الهوية»; it no longer flags «نوع المدرسة».
- **N-09** `dedupe` shows field conflicts within a duplicate group in report-only mode, before any merge.
- **N-10** `text_lint.py` removes duplicate sets and hamza-variant duplicates within a set.
- **N-12** The phd-design description was shortened (894 characters).
- **N-13** The partial Arabic output of `--lang ar` is documented in the README.
- **N-14** The LaTeX template numbers tables and figures continuously across chapters with `\counterwithout` (جدول 1، 2، 3…). Verified by compiling a two-chapter document: the labels resolve to 1, 2 and 3.
- **N-15** Mann–Whitney z is continuity-corrected, so it now agrees with the printed p.

### Re-validation follow-ups
- `apa_stats.py` stops with an explanation when rows have more fields than the header, which usually means decimal commas in a comma-separated file. Before this fix such files were silently misread; the defect was also present in 1.0.0.
- A missing `--sheet` now lists the available sheets instead of showing a traceback.
- `describe` flags constant columns.
- The duplicate-conflict display shows full author lists.

### Packaging
- Added `LICENSE`, `requirements.txt` and this changelog.
- Scripts are called by absolute path, with outputs written to the student's folder (X-36).
- README claims rewritten to match what was actually tested (X-33).
