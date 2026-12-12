# Where the expected values come from — مصدر القيم المتوقعة

Run: `python3 tests/run_all.py` (needs only `requirements.txt`). Exit code 0 means every case passed.

## Fixtures
All files in `tests/fixtures/` are **synthetic**, generated for testing. They contain no real participants.

| Folder | Purpose |
|---|---|
| `data/` | Survey-like CSV/XLSX files: clean (`main`), Arabic-Indic digits and a text cell (`dirty`), unequal variances (`welch`, `gameshowell`), ties (`ties`), reverse-keyed item (`rev`), constant column (`const`), UTF-16 / Windows-1256 / semicolon encodings, Arabic thousands separator (`thou`), identifier columns (`ids`), decimal commas (`decimal_comma`) |
| `lit/` | Synthetic OpenAlex `/works` and Crossref `/works/{doi}` responses (`index.json` maps each request to a file; DOI prefix 10.9999 is fictitious), an Arabic RIS export, screening and known-studies files, effect-size inputs. Rebuild with `make_fixtures.py` |
| `dossier_ready/`, `dossier_notready/`, `gate_cases/` | A complete literature dossier built by `lit/make_dossier.py` through the real scripts, a copy with eight typical gaps, and fifteen copies with one defect each, from the three validation passes (V-xx, N-xx, R-xx) |
| `natural/` | Arabic and English texts with planted natural-style patterns, clean academic texts that must give no alarm, a monotone-rhythm text, before/after pairs for `compare` (faithful and unfaithful), and a realistic student paragraph with its natural edit |
| `bib/` | BibTeX with `@string`, nested braces, `$[0,1)$`, malformed key, same-title different works, same-DOI duplicates; RIS with a missing `ER` |
| `refs/` | A correct Arabic/English chapter (`ch.txt`), one with «انظر:», Hijri years and corporate authors (`ch2.txt`), one with seeded errors (`errors.txt`), IEEE ranges (`num.txt`), Vancouver (`van.txt`), Word auto-numbering (`autonum.docx`) |
| `lint/` | Arabic text with competing terms and Eastern/Persian digits, plus a glossary with rejected variants |

## Independent sources of expected numbers

| Quantity | Expected | Computed with (independently of the kit) |
|---|---|---|
| Welch t, main.csv (أنثى − ذكر) | t(57.91) = −3.19, p = .002 | `pingouin.ttest(correction=True)` |
| One-way ANOVA, بعدي by الخبرة | F(2, 57) = 0.995, p = .376 | `pingouin.anova` |
| Welch ANOVA, welch.csv | F(2, 20.11) = 1.70, p = .207 | `pingouin.welch_anova` |
| Games–Howell, gameshowell.csv | p = .014 / .250 / .794 | `pingouin.pairwise_gameshowell` |
| ANCOVA | F(2, 56) = 1.874, p = .163, partial η² = .063 | `pingouin.ancova` |
| Cronbach's α, q1–q5 | .644; rev.csv .189 | `pingouin.cronbach_alpha` |
| Regression بعدي ~ قبلي + x1 | R² = .469, F = 25.21 | `statsmodels.formula.api.ols` |
| Pearson r, قبلي–بعدي | .679, p < .001 | `scipy.stats.pearsonr` |
| χ² الجنس × الخبرة | 1.88, df = 2 | `scipy.stats.chi2_contingency` |
| Mann–Whitney, ties.csv | p = .024 | `pingouin.mwu` |
| Sample sizes | 128, 34, 52, 159, 84, 67, 92, 108 | G*Power 3.1 reference results for the same inputs |
| Krejcie & Morgan, N = 1000 | 278 | Krejcie & Morgan (1970) table |

| Effect size from means (103/5.5/50 vs 100/4.5/50) | d = 0.597, var 0.0418; g = 0.592, var 0.0411 | Borenstein et al. (2009), worked example ch. 4 |
| d from t = 2.84, n = 30/30 | 0.733 | `pingouin.compute_effsize_from_t` |
| r = .50, n = 100 → d; r CI | 1.155; [0.337, 0.634] | `pingouin.convert_effsize`; `pingouin.compute_esci` |
| OR = 2 → d | 0.382 | `pingouin.convert_effsize` (odds ratio) |
| Literature dossier (synthetic) | READY 13/13; PRISMA identified 59 (hits reported: 6 + 41 + 12), not exported 50, duplicates 1, screened 8, included 4 | counted by hand from `tests/fixtures/dossier_ready/*.csv` |
| Meta-analysis, BCG (13 trials, log RR), REML | −0.7145 [−1.0669, −0.3622], τ² = 0.3132 [0.1197, 1.1115], I² = 92.22%, Q(12) = 152.23 | R metafor 5.3-6 documentation (`rma`, `confint`); all sources in `tests/fixtures/meta/README.md` |
| Egger test, dat.egger2001 | t(13) = −3.1783, p = .0073 | metafor `regtest` documentation |
| DL τ², HKSJ SE, BCG | 0.308760; 0.180697 | `statsmodels.stats.meta_analysis.combine_effects` 0.15.0 |
| Hijri ↔ Gregorian years | 1440 AH ≈ 2018–2019; 1445 AH ≈ 2023–2024 | Umm al-Qura table (hijridate 2.6.0 data), cross-checked with ICU `islamic-umalqura` |

Versions used to compute them: Python 3.13, scipy 1.18.1, pandas 3.0.5, statsmodels 0.14, pingouin 0.5.

The *d* confidence interval (Hedges–Olkin standard error) has no pingouin equivalent in this form; it was checked by hand: d = −0.81, SE = √((n1+n2)/(n1·n2) + d²/(2(n1+n2))).

## Does the suite catch defects?

The same suite was run against the 1.0.0 scripts (same fixtures). Result: **13 passed, 41 failed**.

- The 13 passes are cases where 1.0.0 was already correct (core formulas and most sample sizes), as both independent reviews had found.
- The 41 failures are the defects found by the reviews: silent dropping of Arabic-digit values, merging of different works, false citation alarms, missing guards, mislabelled CIs, and so on.

So a passing run is meaningful: these tests fail when the known defects are present.

## Word tables (1.8.0)

`tests/check_docx.py` takes no expected numbers of its own: it reads the `.docx` back with `zipfile` and the standard
XML parser and requires every number in a table cell to appear in the text output of the same run, which is itself
checked by the cases above. It also checks the APA 7 layout (bold table number, italic title, horizontal rules only,
a rule under the header row) and the direction (`w:bidi`, `w:bidiVisual` exactly when `--lang ar`).
