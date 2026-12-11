# Independent validation — 1.7.0 (AD-xx to AJ-xx findings)

**Reviewers:** separate AI agents that played no part in building 1.7.0, one per report. Each worked only on a clean
unzip of a release candidate (the `.plugin` contents, without `.git`, `.github` or `guide/`), wrote its own adversarial
inputs and reference computations, and never saw the builder's reasoning. They are not human peer reviews.

| Round | Scope | Version reviewed | Verdict |
|---|---|---|---|
| 1a (AD) | `meta_analysis.py` and the `var_d`/`var_g` columns: own REML/DL/HKSJ/Q-profile/Egger code, metafor values, statsmodels | rc1 | Ready with conditions: 3 Major, 11 Minor |
| 1b (AE) | Everything else new in 1.7.0: Hijri years (vs hijridate and ICU), Arabic headers, REFI-QDA XSD, real-tool fixtures, LaTeX, CI, docs | rc1 | Ready with conditions: 2 Major, 10 Minor |
| 2 (AF) | Re-validation of all 26 fixes, and regressions | rc2 | Ready with conditions: 24/26 fixed, 2 partly; 2 Major, 6 Minor new |
| 3 (AG) | Check of the AF fixes, and regressions | rc3 | Not ready: the AF-03 fix caused a Major REML regression (AG-01); 3 Minor |
| 4 (AH) | Check of the AG fixes: REML against an independent global maximisation on 4,800 datasets | rc4 | Ready with conditions: AG fixes confirmed; 4 Minor (grid at extreme scales, speed, a Hijri range form, a message) |
| 5 (AI) | Check of the AH fixes; scale invariance from 1e-8 to 1e6 | rc5 | Ready with conditions: AH fixes confirmed; 2 Minor at extreme scales only |
| 6 (AJ) | Check of the AI fixes: scale test (3 seeds × 420), independent Q-profile on 2400 cases | rc6 | Ready with conditions: AI fixes confirmed, no code findings; 1 Minor documentation finding (this record) |

No Critical finding in any round. Every finding has at least one regression case in `tests/run_all.py`, named after
it (`AD-01 …`), and the inputs are in `tests/fixtures/meta/ad/`, `tests/fixtures/meta/af/` and
`tests/fixtures/hijri/ae_*.txt`, `af_*.txt`, `ag_*.txt`, `ah_*.txt` (and `tests/fixtures/meta/ag/`, `ah/`, `ai/`). Working paths in the reports (`ma_work/`, `other_work/`, `work/`) were
the reviewers' scratch folders.

## Fix map

| Finding | Severity | Fix |
|---|---|---|
| AD-01 | Major | REML fixed point allowed 100000 steps; leave-one-out rows flag non-convergence; completed by AF-03 |
| AD-02 | Major | HKSJ uses q* = max(1, q) (Röver, Knapp & Friede 2015) and prints the unmodified interval when q < 1 |
| AD-03 | Major | Follows from AD-02: the HKSJ SE can no longer be 0 |
| AD-04 | Minor | Q-profile upper bound search widens up to 1e15 before reporting ∞ |
| AD-05 | Minor | STOP when `--exclude` leaves no records |
| AD-06 | Minor | A standard error ≤ 0 is not usable (STOP) |
| AD-07 | Minor | `--transform exp` only with `--effect`/`--var` (log ratios) |
| AD-08 | Minor | Egger not run on identical effects |
| AD-09 | Minor | Arabic-Indic and Persian digits, «٫», «−», and decimal commas in ';' files are read |
| AD-10 | Minor | STOP on blank identifiers and on a missing `--id` column; empty lines ignored |
| AD-11 | Minor | No prediction interval for k = 2, with either `--pi` |
| AD-12 | Minor | The report sentence gives τ and I² with its CI |
| AD-13, AE-01 | Major (AE-01) | README and CHANGELOG test counts filled from the real runs |
| AD-14 | Minor | CHANGELOG: `--dossier` checks and STOPs |
| AE-02 | Major | `hijri_canon()`: «1440ه», «١٤٤٠هـ», «1440هـــ», «1440  هـ»; completed by AF-01 |
| AE-03 | Minor | Hijri years 1300–1599 recognised, so 1500 AH works |
| AE-04 | Minor | A Gregorian citation fitting two Hijri editions is reported as AMBIGUOUS with both |
| AE-05 | Minor | «1440 AH», «1440H», «1440هـ/2019م»; completed by AF-04 |
| AE-06 | Minor | Code comment, README, ATTRIBUTIONS: also 1 day apart from ICU in 19 years after 1451 AH |
| AE-07 | Minor | U+FFFE/U+FFFF dropped on reading; no XSD step after a failed structure check |
| AE-08 | Minor | `check_latex.py` counts "In:"/"pp." (only the English entry) and requires «ص.» in the PDF |
| AE-09 | Minor | One full preamble in `latex-arabic.md`, identical to the compiled test (checked by `check_latex.py`) |
| AE-10 | Minor | CHANGELOG: pull requests and pushes to main; `.github` is not in the .plugin |
| AE-11 | Minor | QualCoder result re-run with full memos |
| AE-12 | Minor | PII fixtures use `t.ali@example.org` and `00000000` |
| AF-01 | Major | `hijri_canon()` lookahead excludes Arabic letters only, so «،» «؛» may follow |
| AF-02 | Major | Egger not run when the SEs are (almost) equal (spread or condition number) |
| AF-03 | Minor | REML: τ² = 0 when the score at 0 is ≤ 0; otherwise bracketed root of the score if the fixed point is slow |
| AF-04 | Minor | «2019م/1440هـ» and «1440 هـ - 2019 م» read |
| AF-05 | Minor | `original_form()` quotes the citation as written; years shown as 1440هـ |
| AF-06 | Minor | Separate STOP for a value that is present but not a readable number |
| AF-07 | Minor | Real file line numbers in the blank-identifier STOP |
| AF-08 | Minor | This file and the README row |
| AG-01 | Major | REML τ² is the global maximum of the restricted likelihood: log grid, root of the score (or bounded search) in the best cell, and the fixed point; the highest likelihood wins. Builder's own check: 0 of 3000 random datasets differ from an independent global maximisation |
| AG-02 | Minor | Variance and SE columns get the "cannot read as a number" stop too |
| AG-03 | Minor | «2019مـ» (tatweel after م) in dual dates |
| AG-04 | Minor | Hijri year ranges in the text are listed as not audited; README wording |
| AH-01 | Minor | Scale-free REML grid (600 points from min(v)·1e-8 to 10·(range² + max v)); relative tolerances in the fixed point and the Q-profile search. Builder's second check: 0 of 1500 random datasets (scales 1e-6 to 1e3, far outliers) differ from a global maximisation |
| AH-02 | Minor | The likelihood grid is evaluated with numpy: k = 500 in about 9 s (was 66–77 s) |
| AH-03 | Minor | «1438ه - 1440ه» is one range, listed once as not audited and quoted as written |
| AH-04 | Minor | «[missing]», «NA» and similar keep the "never estimated" guidance |
| AI-01 | Minor | REML refinement tolerances × min(v); the checker's scale test then gives 0 of 420 bad |
| AI-02 | Minor | The τ² interval's bracket starts from 100·(spread² + max v) instead of a fixed 100 |
| AJ-01 | Minor | This record, the README row and the CHANGELOG paragraph |

The reports follow, as delivered (two arrived as messages, because the reviewers could not write files; they were
saved without changes to their content).

---

## Report — Round 1a (AD): meta-analysis

## Independent validation — 1.7.0 meta-analysis (meta_analysis.py, effect_sizes.py var_d/var_g)

**Verdict: Ready with conditions.** Every number the script prints for valid input is correct. Three Major issues must be fixed first: REML can falsely stop and steer the student to DL (AD-01), the HKSJ option the script itself recommends for small k can turn a null result "significant" (AD-02), and `--hksj` crashes on equal effects (AD-03). Eleven Minor findings follow.

All inputs and my reference scripts are in `scratchpad/val17/ma_work/`. `M` = `kit/skills/phd-literature/scripts/meta_analysis.py`, run with `python -I`.

**Kit suites.** `run_all.py -k meta`: 30 passed, 0 failed, 1 skipped (matplotlib not importable under `-I`). `-k es`: 136 passed, 10 failed, 7 skipped — the 10 failures are lit/asreview/qual/refs cases that depend on earlier cases; the full `python -I tests/run_all.py` gives 310 passed, 0 failed, 7 skipped, so they come from the `-k` filter, not from meta. statsmodels and matplotlib import only without `-I` here (`packaging` missing under `-I`).

**Numerical cross-check (all agree).** My own reference in `ma_work/ref.py`, no kit code: REML by direct maximisation of the restricted likelihood; DL closed form; HKSJ with t(k−1); τ² CI by a Q-profile root search with no upper cap; Egger by statsmodels WLS.
- BCG: REML −0.7145, se 0.1798, CI [−1.0669, −0.3622]; τ² 0.3132 [0.1197, 1.1115]; I² 92.22% [81.92, 97.68]; Q 152.2330; z-based PI [−1.8667, 0.4376] and exp back-transform 0.49 [0.34, 0.70] match; all 13 leave-one-out rows agree to 4 dp.
- egger2001: REML −0.8745 / 0.2080 / τ² 0.1911 / I² 38.19%; Egger t(13) = −3.1783, p = .0073, b0 −0.1512 [−0.5130, 0.2106].
- DL and HKSJ match my code and statsmodels `combine_effects`.
- Synthetic sets all match: k2, k3, huge heterogeneity, tiny variances, τ² = 0, identical effects.
- Every metafor value quoted in `tests/fixtures/meta/README.md` reproduced.
- effect_sizes batch: var_d/var_g for means, r, OR from a CI and OR from 2×2 counts correct by hand from Borenstein (`ma_work/extraction.csv` → `ma_work/effects.csv`).

### Findings

**AD-01 (Major) — REML falsely reports non-convergence.** `M --in ma_work/dominate.csv --effect yi --var vi` (one large trial, vi 0.0001, and four small ones) → "STOP: the REML iteration did not converge; run again with --method dl". The REML τ² = 0.015736 exists: `ma_work/reml_grid.py` finds the likelihood maximum there (score ≈ 5.6e-06), and the kit's own `tau2_reml(maxit=100000)` reaches it and reports convergence. Cause: the fixed-point iteration converges linearly; after 1000 iterations it is within 1e-8 but the `|Δ| < 1e-10` test fails. Consequence: the advised DL gives 0.3985 [−0.043, 0.840], not significant; true REML gives 0.3318 [0.0997, 0.5640], significant. Hit in 7 of 2000 realistic simulations (`ma_work/sim_conv.py`). Related: leave-one-out ignores the convergence flag; in `ma_work/loo_noconv.csv` the row without F prints the non-converged value with no note.

**AD-02 (Major) — HKSJ can turn a null result significant.** `M --in ma_work/hksj_narrow.csv --effect yi --var vi` with and without `--hksj` (d = 0.10, 0.12, 0.11, v 0.04 each). Without: the k < 5 warning says to prefer HKSJ; p = .341, CI [−0.12, 0.34]. With `--hksj`: the APA sentence says CI [0.09, 0.13], t(2) = 19.05, p = .003, and the PI [0.04, 0.18] is narrower than the ordinary CI. `ma_work/tau0.csv` shows the same. The arithmetic is correct; the problem is statistical honesty: when q < 1 HKSJ shrinks the SE; Röver, Knapp & Friede (2015) recommend q* = max(1, q) or reporting both. Fix: truncate at max(1, q) or warn, and do not base the PI on the HKSJ SE.

**AD-03 (Major) — `--hksj` crashes on equal effects.** `M --in ma_work/ident3.csv --effect yi --var vi --hksj`, or `ma_work/twoeq_k3.csv` (0.5, 0.5, 0.9) where only the leave-one-out subset {0.5, 0.5} is degenerate → raw traceback, `ZeroDivisionError` at line 278 (`res["est"]/res["se"]`): Q = 0 makes the HKSJ SE 0. Expected: a STOP with an explanation, or a fallback with a note.

**AD-04 (Minor) — finite τ² upper bound printed as ∞.** `M --in ma_work/k2.csv --effect yi --var vi` (yi 0.2, 0.9) → τ² CI [0.0038, ∞], I² upper 100.00%, H² upper ∞. The analytic upper bound is (0.49/0.000982 − 0.09)/2 = 249.43, I² upper 99.98%. Cause: `tau2_ci` caps the search at `top = max(100, …)` and returns inf above it.

**AD-05 (Minor) — excluding every record crashes.** `M --in kit/tests/fixtures/meta/err.csv --exclude R1,R2,R3` → `IndexError` at `rows[0]` in `select()`.

**AD-06 (Minor) — negative SE accepted.** `M --in ma_work/negse.csv --effect yi --se sei` pools; `v = s*s` hides the sign. Should stop, as for a variance ≤ 0.

**AD-07 (Minor) — `--transform exp` accepted on d.** `M --in ma_work/effects.csv --transform exp` → "pooled ratio = 1.60 [1.35, 1.90]": exp of Cohen's d mislabelled as a ratio, in English and Arabic.

**AD-08 (Minor) — Egger result from rounding noise.** `M --in ma_work/ident10.csv --effect yi --var vi` (10 identical effects) prints t(8) = −1.1852, p = .2699. Slope and every residual are exactly 0, so t = 0/0 is undefined.

**AD-09 (Minor) — misleading "no value" stop for locale formats.** `ma_work/semi_comma.csv` (`;` with `0,5`) → "STOP: no value in 'yi' for: A, B, C" although the values are present. `ma_work/arabic.csv` with the Arabic-digit value ٠٫٣ → same stop. `effect_sizes.py` accepts Arabic-Indic digits; `meta_analysis.py` does not.

**AD-10 (Minor) — identifier checks.** `ma_work/blankid.csv`: a study with a blank id is pooled silently under an empty name. `ma_work/trailing.csv`: a trailing `,,` row stops the run as "for: ." and an unnamed row cannot be `--exclude`d. `--id nosuch` gives the wrong diagnosis "more than one effect from the same record: ?".

**AD-11 (Minor) — prediction interval from k = 2.** `M --in ma_work/k2.csv --effect yi --var vi --pi z` computes it and puts it in the APA sentence with no caveat, although the default `--pi t` refuses k < 3.

**AD-12 (Minor, docs vs behaviour) — incomplete report sentence.** `phd-literature/SKILL.md` says to report I² with its CI and `phd-analysis/SKILL.md` says to report τ; the generated sentence has neither, though both are computed.

**AD-13 (Minor, docs) — README placeholders.** Lines 97–98 still contain N_RUN, N_PASS, N_ROUTE.

**AD-14 (Minor, docs) — `--dossier` wording.** CHANGELOG says `--dossier` "restricts the pool"; the script STOPs on a record that is not included (`ma_work/eff_ok_plus.csv` with `--dossier kit/tests/fixtures/dossier_ready`). Stopping is safer; only the wording is wrong.

### Checked and found correct

Stops for k = 1, bad/missing variances, non-numeric effects, duplicate ids, mixed outcomes, an `--outcome` that matches nothing (with the list of outcomes), error rows, f2groups, paired mixed with independent, an old effects.csv without var_d, `--hksj` with `--method fe`, a non-UTF-8 (cp1256) file, a dossier without screening.csv. BOM; semicolon files with decimal points; Arabic headers and ids; η² rows noted, not dropped; the r/OR conversion note; `--metric g` stops on rows without g; Egger skipped when k < 10 and the k < 5 warning; `--out` CSV content; `--lang ar` sentence numbers match the English one; `--plots` writes PNG and SVG, and without arabic-reshaper or without matplotlib prints a note and no traceback.

---

## Report — Round 1b (AE): everything else new

## Independent validation — 1.7.0 (all except meta_analysis.py)

Environment: Windows 11, Git Bash, Python 3.12.10 (`-I`), Node 24.21 (ICU), a venv at `other_work/venv` with hijridate, lxml, PyYAML. No xelatex/biber on this machine, so LaTeX was reviewed statically plus the log of the real GitHub Actions run 48765446069 (`gh run view --log`, saved as `other_work/ci_log.txt`).

### Verdict: **Ready with conditions**

No Critical defects. Every numerical core I checked is correct: the Umm al-Qura table equals hijridate exactly for all 158 years and is within 2 days of ICU; `var_d`/`var_g` match Borenstein et al. (2009) for every input type; every adversarial `.qdc` I built validates against `Codebook.xsd`; `asreview-import` handles every variant of the real export I made. Conditions: fill in the README placeholders (AE-01), and fix or declare the Hijri forms that are silently dropped (AE-02/03).

Suites: `run_all.py` 310 passed, 0 failed, 7 skipped (camel_tools, matplotlib, 5 lxml); the 5 lxml cases re-run with the venv Python all pass. `check_routing.py` 75 passed, 0 failed (+2 skipped by design, 77 cases). `check_catalog.py` OK. `check_frontmatter.py` 9/9 (needs PyYAML; ran from the venv; under system Python `-I` it stops cleanly with "needs PyYAML"). Skill descriptions 829–1022 characters, all ≤ 1024.

### Findings

**AE-01 — Major — README ships unfilled placeholders `N_RUN`, `N_PASS`, `N_ROUTE`.**
Repro: `grep -n "N_RUN\|N_PASS\|N_ROUTE" kit/README.md` → line 97 «N_RUN حالة … | N_PASS ناجحة», line 98 «N_ROUTE ناجحة». Expected: real test counts (CLAUDE.md bookkeeping rule). The 1.7.0 CHANGELOG entry also states no script-test count, unlike 1.6.0. For reference, CI run 48765446069 (an earlier commit) printed "316 passed, 0 failed, 1 skipped" and "75 passed" for routing.

**AE-02 — Major — Common Hijri spellings are silently dropped by `reference_audit.py`.**
Repro: `PYTHONIOENCODING=utf-8 python -I kit/skills/phd-review/scripts/reference_audit.py other_work/hj/h1.txt` (and `hj/h3.txt`). In the text, «(الزهراني، 1440ه)», «الدوسري (1441ه)» (ه without tatweel), «القحطاني (١٤٤٠هـ)» (Arabic-Indic digits) and «الحربي (1440هـــ)» (long tatweel) appear in no section at all (not matched, not in [1], [2], [5] or [6]); their references show up only in [3] as "never cited". In the list, «(1440  هـ)» (two spaces) and «(1438-1440هـ)» (a range) are "without a recognisable year — not audited". Cause: line 32 `YEAR = …1[34]\d{2}\s?هـ…` requires exactly «هـ» with one tatweel and at most one space, and digits are never normalised — yet the `norm_year` comment treats «1440ه» as the same year. Expected: the usual written forms are matched, or at least the dropped citation is reported somewhere.

**AE-03 — Minor — 1500 AH is in the table but can never be recognised.**
Repro: `other_work/hj/h4.txt`, `hj/h1.txt`: «الغامدي (1500هـ)» in the text is dropped from every section; the list entry «(1500هـ)» is "not audited"; [2] prints "list has: " with nothing after it. Cause: `YEAR` and `hijri_year()` use `1[34]\d{2}` (1300–1499). README/CHANGELOG promise 1343–1500. (1343 and 1342 behave correctly: 1343 → "1924–1925"; 1342 reported as outside the table.)

**AE-04 — Minor — One Gregorian citation marks two Hijri editions as cited and hides an uncited one.**
Repro: `other_work/hj/h2.txt` — list has العمري 1440هـ and 1441هـ; text cites only «العمري (2019)». [6] names only 1440هـ, but 1441هـ also disappears from [3] (`cited.update(same)` over all calendar candidates; 2019 falls in both). Expected: report the match as ambiguous, or mark only the edition [6] names.

**AE-05 — Minor — Dual-dated and Latin-suffixed Hijri years are dropped.**
Repro: «المطيري (1440هـ/2019م)» (`hj/h1.txt`); «Smith (1440 AH)», «(Jones, 1441H)» (`hj/h2.txt`) → no output in any section; the references are reported as never cited. The narrative pattern only accepts «,»/«،» separators, not «/». Not declared in README limits (line 122).

**AE-06 — Minor — The ICU cross-check is documented incompletely.**
Repro: `node other_work/icu.js > other_work/icu.txt; other_work/venv/Scripts/python -I other_work/cmp_hijri.py kit/skills/phd-review/scripts`. Table = hijridate for all 158 years; vs ICU: up to 2 days apart for 1343–1419 AH, identical 1420–1451, and 1 day apart again in 19 years between 1452 and 1500 (e.g. 1500 AH: table 2076-11-27, ICU 2076-11-28). README line 122, ATTRIBUTIONS and the code comment say the sources differ only before 1420 AH. Spans are unaffected (the 2-day margin covers it).

**AE-07 — Minor — `qual_exchange.py export-codebook --xsd` crashes with a traceback and leaves an invalid `.qdc`.**
Repro: `other_work/venv/Scripts/python -I kit/skills/phd-analysis/scripts/qual_exchange.py export-codebook --in other_work/qdc/cb3.csv --out other_work/qdc/cb3.qdc --xsd kit/tests/fixtures/refi/Codebook.xsd` (code name contains U+FFFE) → "Structure check: FAILED", then an lxml `XMLSyntaxError` traceback, exit 1, `cb3.qdc` left on disk. Expected: as without `--xsd` (clean message, file removed); skip the XSD step once the structure check failed. `read_csv_rows` also does not strip U+FFFE/U+FFFF. Everything else validated against Codebook.xsd (`qdc/cb1.qdc`, `qdc/cb2.qdc`): Arabic, emoji, `& < > " ' ]]> --`, zero-width and RTL marks, a tatweel-only name, codes with no theme, the same code under two themes, and concatenated names that could collide in GUIDs («أب»+«ت» vs «أ»+«بت») — the GUID separator U+001F can never occur in input, so no collision.

**AE-08 — Minor — The LaTeX CI check never checks the Arabic strings that `arabic-kit.lbx` supplies.**
`tests/latex/check_latex.py`: `for s in ("and","In:","pp."): pass` is dead code. The only .lbx-related check is the absence of "Language 'arabic' not supported"; a wrong string in the .lbx would pass. A real check is feasible: pdftotext does extract «ﺹ» from the Arabic entry in the CI log. The compile itself is real and passed (TeX Live 2025/Debian, biber 2.21, every step exit 0). Static review of the .lbx: every key (and, andothers, in, page, pages, volume, number, edition, editor, nodate, references, bibliography) is a valid biblatex string key; `inherit` and `\InheritBibliographyExtras` are valid.

**AE-09 — Minor — The biblatex block in `latex-arabic.md` is not a complete preamble, though the text says "change the preamble to".**
The block (lines 62–77) lacks `\setmainfont`, `\newfontfamily\arabicfont{Amiri}`, the «الفصل» line, `graphicx`, `\counterwithout`, and the test file's `maxcitenames=2`. A student who replaces the preamble with it gets no Arabic font. The header of `tests/latex/arabic-biblatex.tex` says "Same preamble as latex-arabic.md" but drops `graphicx` and `\counterwithout`. The bibliography-relevant parts are identical in doc and test (package order, biblatex options, `DeclareLanguageMapping`, quote style, `revsdnamepunct`).

**AE-10 — Minor — CHANGELOG says CI runs on "every push"; the workflow runs only on pushes to main** (`on: push: branches: [main]`, plus PRs and manual dispatch). Also `.github/` is not in the .plugin package although README, CHANGELOG and `check_latex.py` refer to it.

**AE-11 — Minor — One claim in the real-tools README is not supported by the stored result.**
The README says each memo kept its "include/exclude rules"; the harness prints `substr(memo,1,60)`, so "Exclude when:" never appears in `qualcoder40_import_result.txt`. Every other claim checks out: 2 categories / 4 codes; Arabic category intact; "Student voice" uncategorised; colours replaced by QualCoder; the harness's table DDL is identical to QualCoder's `__main__.py` at a8d324f3 (checked through the GitHub API; that commit is on main, dated 2026-12-10, after the 4.0 tag of 2026-10-02); the ASReview export matches its README.

**AE-12 — Minor, present since 1.6.0 — A fixture uses a non-reserved e-mail domain and a phone-like number.**
`tests/fixtures/v160/codebook_pii.csv` contained an e-mail address at a real Omani domain and an 8-digit number of the Omani mobile form (deliberately, to trigger the R9 warning); neither is a reserved test value. (Values redacted in this record; now `t.ali@example.org` and `00000000`.) `you@uni.edu` placeholders exist since 1.3.0. No identifying personal paths (only `C:\Users\me\…` examples in the local-run guide and `/home/claude/…` in old validation reports).

### Checked with no defect found

- `effect_sizes.py batch` (`other_work/es_in.csv` → `es_out.csv`): `var_d`/`var_g` equal my own Borenstein calculations to 8 significant digits for means (reproduces the worked example d 0.5970, Vd 0.0418, g 0.5924, Vg 0.0411), t, F with 2 groups, paired dz (1/n + dz²/2n), r (4Vr/(1−r²)³), odds ratio from a CI and from a 2×2 table (V·3/π²).
- `apa_stats.py --lang ar` / `--en-columns`: all 14 subcommands exit 0 with both flags; inspect, describe (incl. `--bands 3`/`5`), reliability and regression tables have Arabic headers with the APA symbols kept; terms correct; `--en-columns` restores English. English cell values such as "(constant)" are declared in README line 121.
- `asreview-import` on variants of the real export (`other_work/asr/v1–v4.csv`), all imported correctly: reversed column order with extra user columns; CRLF + BOM; labels −1/0/1/blank; labels "1.0"/"0.0" with `;`; upper-case headers with a conflicting user column "Included" placed first.
- ATTRIBUTIONS licences: bundled `Codebook.xsd` keeps its MIT header; hijridate data only; metafor (GPL) expected values only; QualCoder imported at run time from a separate clone, nothing copied.

---

## Report — Round 2 (AF): re-validation

## Re-validation of 1.7.0 RC2 (independent)

### Verdict: Ready with conditions

24 of the 26 round-1 findings are fixed; AE-02 and AD-01 only partly. 2 new Major and 6 Minor defects, no Critical. Conditions: AF-01 (Hijri variants before «،»/«؛» still silently dropped — residue of AE-02) and AF-02 (Egger crashes or prints nan when all SEs are equal). Both fixes are small; each needs a regression test and a short re-check.

### Suites (from `kit/`, `python -I`, PYTHONIOENCODING=utf-8)

| Suite | Result |
|---|---|
| `run_all.py` | 336 passed, 0 failed, 7 skipped (5 lxml, 1 matplotlib, 1 camel), 2 min 32 s; 343 cases, matching README and CHANGELOG |
| venv python, `-k refi` | 5/5 passed (the lxml cases) |
| venv python, `-k AE-` | 9/9 passed |
| `check_routing.py` | 75 passed, 0 failed |
| `check_catalog.py` | OK (53 patterns, 26 ids) |
| `check_frontmatter.py` (venv) | 9/9 |

`plugin.json` and every `VERSION` constant are 1.7.0. The "342 passed on GitHub Actions" claim could not be checked (`.github` is not in the package; no CI run).

### Round-1 findings

| ID | Status | Evidence |
|---|---|---|
| AD-01 | Partly | `dominate.csv` converges: REML 0.3318 [0.0997, 0.5640] in 1.1 s. A false non-convergence stop remains when REML τ² is at the 0 boundary (AF-03) |
| AD-02 | Fixed | `hksj_narrow.csv --hksj`: q = 0.0025 (checked by hand), CI [−0.3868, 0.6068], t(2) = 0.95, p = .441; unmodified interval [0.0852, 0.1348] printed and arithmetically correct; PI no longer narrower than the CI. egger2001 `--method dl --hksj` reproduces the README: q 0.8338, se 0.1981, unmodified [−1.2403, −0.4643] |
| AD-03 | Fixed | `ident3.csv`, `twoeq_k3.csv` with `--hksj`: no traceback; LOO subset {0.5, 0.5} handled |
| AD-04 | Fixed | `k2.csv`: τ² CI [0.0038, 249.4283] = analytic 249.43; I² upper 99.98% |
| AD-05 | Fixed | "STOP: --exclude left no records to pool." |
| AD-06 | Fixed | `negse.csv` stops naming A and C |
| AD-07 | Fixed | `effects.csv --transform exp` stops |
| AD-08 | Fixed | `ident10.csv`: "not run, because all effects are identical". Related equal-SE case is new (AF-02) |
| AD-09 | Fixed | `semi_comma.csv` pools (FE 0.5340); `arabic.csv` pools; also Persian digits, `−0,3`, mixed `.`/`,` in a `;` file, `٧e-١`. Wording residue: AF-06 |
| AD-10 | Fixed | blank id stops; trailing `,,` ignored; `--id nosuch` names the column. Residue: AF-07 |
| AD-11 | Fixed | `k2.csv --pi z`: "not computed (k < 3)", no PI in the sentence |
| AD-12 | Fixed | English, `--lang ar` and `--method dl --hksj` sentences contain τ and the I² CI; `--method fe` (en/ar) correctly gives only Q |
| AD-13 | Fixed | no placeholders left |
| AD-14 | Fixed | CHANGELOG says "checks … and STOPs" |
| AE-01 | Fixed | README 343 / 342 / 75 (local 336 + 7 = 343) |
| AE-02 | Partly | `ae_h1`, `ae_h3` match; the same spellings followed by «،» or «؛» are still dropped (AF-01) |
| AE-03 | Fixed | 1500هـ matched in text and list |
| AE-04 | Fixed | "1440هـ or 1441هـ … AMBIGUOUS" |
| AE-05 | Partly | «1440 AH», «1441H», «1440هـ/2019م» work; other dual-date orders still dropped (AF-04) |
| AE-06 | Fixed | comment, README line 122 and ATTRIBUTIONS state the 1-day difference after 1451 AH in 19 years |
| AE-07 | Fixed | `cb3.csv --xsd`: VALID, exit 0; U+FFFE/U+FFFF dropped; a name that becomes empty is skipped with a note (the surrogate range in the regex cannot occur after decoding; harmless) |
| AE-08 | Fixed (static) | `check_latex.py` counts "In:"/"pp." exactly once and requires «ص.» after NFKC and bidi stripping; no pass-while-broken or fail-while-correct case found for the test .bib |
| AE-09 | Fixed | the second ```latex block of `latex-arabic.md` equals the `.tex` preamble byte for byte (with references.bib); no CRLF |
| AE-10 | Fixed | "every pull request and every push to main"; `.github` not in the .plugin stated |
| AE-11 | Fixed | full memo with Include when / Exclude when / Example |
| AE-12 | Fixed | `00000000`, `t.ali@example.org` |

### New findings (inputs in `scratchpad/val17b/work/`; `M` = meta_analysis.py, `R` = reference_audit.py)

**AF-01 — Major — Hijri variants before «،» or «؛» still silently dropped (AE-02 residue).** `python -I R hj_punct.txt` with «(الزهراني، 1440ه، ص. 15)», «القحطاني (1440 هـ، ص. 3)», «(العمري، 1441ه؛ الشهري، 2019)» → "Distinct in-text citations: 2"; الزهراني 1440هـ, القحطاني 1440هـ and العمري 1441هـ under [3] "never cited"; the three citations appear in no other section. Cause: the lookahead `(?![؀-ۿ])` in `hijri_canon` excludes the whole U+0600–U+06FF block, which includes «،» (U+060C), «؛» (U+061B) and «؟». A page locator after an Arabic comma is the standard Arabic APA form. Fix: exclude only Arabic letters, e.g. `(?![ء-يٱ-ۓ])`.

**AF-02 — Major — Egger crashes or prints nan when all standard errors are equal (k ≥ 10).** `M --in eqvar10.csv --effect yi --var vi` (10 different effects, vi = 0.04) → `numpy.linalg.LinAlgError: Singular matrix` at line 333, exit 1, no report sentence. `M --in eqse12.csv --effect yi --se sei` (12 effects, SE = 0.20, common when SEs are reported to 2 dp) → "t(10) = nan, p = nan; limit estimate b = 0.2223 [nan, nan]" followed by interpretation advice. `nearvar10.csv` (one variance differs by 1e-15) → "t(8) = 0.0000, p = 1.0000; limit estimate b = -1.8975 [-11859243.0788, 11859239.2837]". Cause: with constant SE the predictor equals the intercept; AD-08 only guarded identical effects. Expected: "not run, because all studies have the same standard error", guarded by SE spread or the condition number.

**AF-03 — Minor — REML still stops falsely when τ² is at the 0 boundary (AD-01 residue).** `M --in reml_slow.csv --effect yi --var vi` (one trial vi 0.0001, five small; 4 dp) → "STOP: the REML iteration did not converge"; after 100000 iterations the fixed point is at τ² ≈ 5.3e-06 creeping to 0. Direct maximisation gives τ² = 1.3e-13 ≈ 0, so REML is 0.2806 [0.2610, 0.3002]; the advised DL gives τ² 0.0127 and 0.2317 [0.0389, 0.4246]. 1 in 20000 simulated sets of this shape; the next-slowest needed 82793 iterations. `noconv.csv` behaves the same. Speed is fine (k = 300 in 1.2 s). Fix: return 0 when the score at 0 is ≤ 0; otherwise a bracketed root search on the score.

**AF-04 — Minor — Other dual-date orders dropped (AE-05 residue).** `python -I R hj_misc.txt`: «المطيري (2019م/1440هـ)» and «السالم (1440 هـ - 2019 م)» match nothing; both references under [3]. The list entry «الحربي … (2019م/1440هـ)» is parsed as 2019, so the text «(1440هـ / 2019م)» goes to [6] although the entry states both dates. Expected: read, or declare in README that only «1440هـ/2019م» is read.

**AF-05 — Minor — Section [1] prints the normalised citation, not the student's text.** `python -I R hj_raw.txt` → `- Brown, 1440ه   ← "Brown, 1440هـ"` for «(Brown, 1440 AH)», and `"Green, 1441هـ, p. 4"` for «(Green, 1441H, p. 4)». The quoted string is not in the document, so the student cannot search for it; the year lacks the tatweel, unlike [2] and [6].

**AF-06 — Minor — An unreadable number is reported as "no value".** `loc_comma_in_commafile.csv` (`"0,5"` quoted in a `,` file), `loc_eu_thou.csv` (`1.234,5`), `loc_arthou.csv` (`١٬٢٣٤`), `loc_leadcomma.csv` (`,5` in a `;` file) → "STOP: no value in 'yi' for: A". Stopping is right; the message should say the value is not a readable number. (`1,234` in a `;` file → 1.234, consistent with the documented decimal-comma rule; not a defect.)

**AF-07 — Minor — The blank-identifier stop names the wrong line.** `M --in blankid_line.csv --effect yi --var vi` (row without id on line 6; line 3 empty, line 4 `,,`) → "(file line 4)". Cause: `n+2` after empty rows are removed (DictReader already skips blank lines).

**AF-08 — Minor (docs) — The validation record is referenced but missing.** CHANGELOG 1.7.0 and `tests/fixtures/meta/README.md` cite `docs/validation/8-independent-validation-v1.7.0.md`, which is not in RC2; `docs/validation/README.md` has no 1.7.0 entry; CHANGELOG says all findings were "fixed … and re-validated", not yet true after this round.

### Checked with no defect

HKSJ arithmetic (q, q*, unmodified interval, t, p); APA sentence matches the table in English and Arabic; PI uses the q*-adjusted SE and t(k−2). Q-profile upper bound bracketed up to 1e15. New stops (blank id, missing `--id` column, `--exclude` of everything, SE ≤ 0, `--transform exp` without `--effect`, whitespace-only and padded ids with `--exclude`). Hijri false positives: «1450 هكتاراً», «1445 هجرياً», «ISO1440H» not converted; numbered style unaffected (`hj_num.txt`); years before 1600 CE and «808هـ» listed as "not audited", not dropped. qual_exchange: U+FFFF in theme/description removed; a U+FFFE-only name skipped with a note; validates against the XSD. Docs: statsmodels figures and the q* paragraph in `tests/fixtures/meta/README.md` reproduce; the "5 Major / 21 Minor" count is right. QualCoder commit a8d324f3 is 2026-12-10T20:59Z on GitHub; the README's 2026-12-11 is the same moment in Oman time (UTC+4).

---

## Report — Round 3 (AG)

## Final check of the AF fixes — 1.7.0 RC3 (independent)

### Verdict: Not ready

AF-01, AF-02, AF-04 and AF-07 are fixed. The AF-03 fix introduced a new Major regression (AG-01): in some datasets REML now returns τ² = 0 when the true REML maximum is well above 0, so the pooled estimate, CI and p-value printed are wrong, with no warning. Before the fix the same data gave the correct answer.

Suites (clean unzip, `python -I`): `run_all.py` 349 passed, 0 failed, 7 skipped; `check_routing.py` 75 passed, 0 failed; `check_catalog.py` OK. The suites do not catch AG-01.

### AF-01…AF-07

| ID | Status | Evidence |
|---|---|---|
| AF-01 | Fixed | `af_hj_punct.txt`: all 5 citations matched; [1], [2], [3] empty. «(الزهراني، 1440ه، ص. 15)» and «(العمري، 1441ه؛ الشهري، 2019)» read. No new false positives: «1440 هدفاً», «1500 هكتار», «1445 هجرية», «1440 Hz», «2019-2020», «ص 1440-1450» unchanged. «(العمري، 1440ه، 1441ه)» gives two citations, as it should |
| AF-02 | Fixed | `eqvar10`, `eqse12`, `nearvar10`: "Egger's test: not run …", rc 0, no LinAlgError, no nan. Egger still runs on egger2001 (t(13) = −3.1783, p = 0.0073), on SEs 0.18–0.22, 0.0010–0.0013 and 0.200–0.201 (`work/se_mod.csv`, `se_vtiny.csv`, `se_narrow.csv`) |
| AF-03 | Partly, with a regression | `reml_slow` and `noconv` give τ² = 0 without a false stop (direct maximisation confirms τ² = 0 for both). The new "score at 0 ≤ 0 → return 0" shortcut causes AG-01 |
| AF-04 | Fixed | `af_hj_misc.txt`: «2019م/1440هـ», «1440 هـ - 2019 م», «1440هـ / 2019م» all match; 5 of 5, no flags |
| AF-05 | Mostly | Section [1] quotes as written («Green, 1441H, p. 4», «الفلاني، 1444ه», «الكندي، 2019م/1440ه»). One display miss: «(المطيري، 2019 م / 1440 AH)» still shown normalised as «المطيري، 1440هـ» (cosmetic; the match is correct). No wrong occurrence or extra text found |
| AF-06 | Partly | Unreadable effects get the new stop. The variance and SE columns do not: `work/ag_var_comma.csv` (vi "0,04") and `work/ag_se_comma.csv` (sei "0,2") give the blank-cell message "no usable sampling variance for: A. A missing variance is never estimated…" (as `work/ag_var_blank.csv`). Safe stop; wrong explanation |
| AF-07 | Fixed | `blankid_line.csv` → "(file line 6)" |

Regressions checked: BCG −0.7145, se 0.1798, τ² 0.3132; egger2001 −0.8745, τ² 0.1911, Egger t(13) = −3.1783; `ad/dominate.csv` 0.3318 — all as expected.

### New findings (inputs in `scratchpad/val17c/work/`)

**AG-01 (Major) — the REML shortcut stops at a false τ² = 0 boundary.** `tau2_reml()` returns 0 whenever `reml_score(0) ≤ 0`, but the restricted log-likelihood is not always concave in τ²: it can fall just after 0 and rise to a higher interior maximum. Repro `ag_reml_k4.csv` (k = 4: S1 −0.64/0.377, S2 0.62/0.058, S3 0.53/0.020, S4 −0.72/0.422), `python -I meta_analysis.py --in ag_reml_k4.csv --effect yi --var vi --id study`: kit REML 0.4675, se 0.1176, CI [0.2370, 0.6981], p = 7e-5, τ² = 0.0000. Correct REML (direct maximisation, `work/truth.py`): τ² = 0.2502, μ = 0.1876, se 0.3158, CI [−0.431, 0.807], not significant; negative restricted log-likelihood 1.157 at 0.2502 vs 1.437 at 0. With only the shortcut bypassed the kit's own fixed point returns 0.2502 (`work/noshort.py`). DL gives 0.1256. More: `ag_reml_824.csv` (k = 25): kit τ² = 0, CI [0.2056, 0.2161]; correct τ² = 0.0361, μ = 0.2746, CI [0.167, 0.382] — the kit's own report prints τ² = 0.0000 next to a τ² CI [0.0094, 0.1116] that excludes it, and I² 0.0% next to an I² CI [93.5%, 99.4%]. `ag_reml_1421.csv`: kit 0, correct 0.0198. Frequency: 12 of 4000 random datasets with wide variance ranges (`work/remlchk.py`); 2 of 5000 with variances 4/n, n 10–400 (`work/freq.py`). Expected: run the fixed point / root search anyway, compare the restricted log-likelihood with its value at 0, keep the higher.

**AG-02 (Minor) — AF-06 does not cover the variance and SE columns.** See the AF-06 row.

**AG-03 (Minor) — a dual date with a tatweel after م is not one date.** `work/ag_disp2.txt`: «(الحربي، 1440هـ/2019مـ)» against a list entry (1440هـ) is read as two citations, 1440هـ and 2019, and the 2019 one goes to [6] "use one calendar consistently". Expected: one Hijri citation, as for «2019م».

**AG-04 (Minor, documentation) — the README's Hijri-range statement holds only for the list.** `work/ag_range.txt` with «(السالم، 1438–1440هـ)» and «الكندي (1438-1440ه)» in the body: "Distinct in-text citations: 0", both references in [3] "NEVER cited", nothing says the ranges were not checked. Expected: report them as not audited, or limit the README statement to the reference list.

### README and CHANGELOG

Accurate: test counts (356; 349 + 7 skipped locally) and the Hijri forms listed. No longer true: "a final check confirmed the AF fixes" (AG-01, partial AF-06). Wrong: the README range statement (AG-04).

---

## Report — Round 4 (AH)

## Fourth check: the AG fixes — 1.7.0 RC4 (independent)

### Verdict: Ready with conditions

All four AG fixes work on their original repros; on normal data REML τ² matches an independent global maximisation in every case; the suites pass (`run_all.py` 356 passed, 0 failed, 7 skipped; routing 75 passed). The new REML code has two edge problems in its grid (one silent wrong answer, one unnecessary STOP) and a large speed regression; two minor message problems (one from the AG-02 fix, one in the new AG-04 note). None Critical. Conditions: fix AH-01 and AH-02 or declare them as limits; AH-03 and AH-04 may be fixed or recorded.

### AG findings

| ID | Status | Evidence |
|---|---|---|
| AG-01 | Fixed (residual edge cases in AH-01) | `ag_reml_k4.csv` τ² 0.2502, μ 0.1876, se 0.3158; `ag_reml_824.csv` 0.0361, μ 0.2746; `ag_reml_1421.csv` 0.0198. Published values hold: BCG −0.7145, se 0.1798, τ² 0.3132; egger2001 −0.8745, τ² 0.1911; `ad/dominate` 0.3318; `af/reml_slow`, `af/noconv` τ² 0 |
| AG-02 | Fixed | «0,04» in `vi`, «0,2» in `sei` stop with "cannot read as a number"; a blank cell still gives "no usable sampling variance". Side effect: AH-04 |
| AG-03 | Fixed | `ag_disp2.txt`: «الحربي، 1440هـ/2019مـ» is one Hijri citation, quoted as written |
| AG-04 | Fixed for the reported forms (partly for others, AH-03) | `ag_range.txt`: «1438–1440هـ» and «1438-1440ه» listed "(in the text)" under "not audited" |

### What was tested for AG-01

Fuzz: 4,800 random datasets against my own global maximiser (own log-likelihood, a 5,000-point grid scaled to the data, refinement of every local maximum). Shapes: k 2–60; variances 1e-8 to 1e14; τ² 0 to 1000; outliers; duplicated effects; one dominating study; large-scale effects (×10–10⁴, shifted ±1e4); tiny variances with spread up to 100; small bimodal sets (k 2–5). Normal shapes (2,800): 0 cases worse than the maximum by more than 1e-7 (worst 2.3e-13), 0 non-converged, 0 exceptions. Extreme shapes (2,000): 5 failures, all "far outlier with an enormous variance", all flagged non-converged, so the script stops rather than printing a wrong number (AH-01b). The upper bound `top = max(1, 10·(range² + max v))`: the score is provably negative beyond it; no case above `top`; the weakness is the low end of the grid. The `converged` flag is never False on normal data. Leave-one-out τ² matches the global maximum (≤ 1.4e-14) on all nine fixture files; `--hksj` runs cleanly.

### New findings (inputs and scripts in `scratchpad/val17d/work/`)

**AH-01 (Minor) — the REML grid misses small interior maxima.** The grid covers [top·1e-12, top] and `top` has a floor of 1.0; the fixed point uses an absolute tolerance (1e-10). (a) Silent wrong answer, flagged converged — REML should be scale-invariant but is not at very small scales: `ah_tiny_scale.csv` (`ag_reml_824.csv` with effects ×1e-6, variances ×1e-12): τ² 0.00319e-12 (converged=True) vs correct 0.0361e-12 (log-likelihood shortfall 4.75); printed z = 8.49 and I² = 83.1% vs 5.00 and 98.2% on the original scale. `ah_tiny_k4.csv`: 0.153e-12 vs 0.250e-12; z 0.94, I² 63.0% instead of 0.59, 73.6%. Holds through ×1e-5, breaks at ×1e-6 (variances below about 1e-11), so rare; RC3 returned 0 here, so not new, but not covered. (b) Unnecessary STOP: one far outlier with an enormous variance makes `top` huge, so the true τ² falls below `grid[1]`, the fixed point fails, and the script says "did not converge; run again with --method dl". `ah_hugevar.csv` (k = 22; one study y = 1.9e5, v = 9.6e13; others near 0.29): true τ² 0.00107, log-likelihood gain over 0 of 0.877. Four more: `bad_11_486.json`, `bad_11_836.json`, `bad_12_476.json`, `bad_12_581.json` (in `bad_12_476`, `grid[1]` = 0.025, true τ² 0.00076).

**AH-02 (Minor) — speed regression.** One 402-point grid per fit and k leave-one-out fits: k = 500 from 1.6 s (RC3) to 66–77 s; k = 200 from 1.3 s to 10.7 s; k = 100 from 1.2 s to 2.1 s; DL unchanged at 1.3 s (`ah_k500.csv`, `ah_k200.csv`). A profile shows 202,905 calls to `reml_ll` taking 217 of 229 s.

**AH-03 (Minor) — a Hijri range with هـ on both years is reported twice, in contradiction.** «(البلوشي، 1438ه - 1440ه)» and «(السالم، 1440هـ-1441هـ)» (`ah_hrange_both.txt`) are listed as "not audited" and also audited as two years, giving false mismatches («البلوشي, 1438هـ | list has 1440هـ», «السالم, 1441هـ | list has 1440هـ»). RC3 gave the same mismatches without the note. The AG-04 form (هـ on the second year only) is not audited and the reference then appears under "NEVER cited". Also (`fp1.txt`): the quoted snippet is the normalised text («1438-1440ه» shown as «1438-1440هـ»), and a range in ordinary prose («وفي الأعوام 1438-1440هـ») is listed as a not-audited citation. Clean: «ص 1440-1450», «2019-2020», «1440-1441» without هـ; a range in the reference list goes to "not audited" as before.

**AH-04 (Minor) — the AG-02 message tells a student with `[missing]` to type a number.** The kit's convention is `[missing]` for unknown values (phd-literature `SKILL.md` line 106). A variance cell `[missing]` or `NA` now gives "cannot read as a number … Write a plain decimal such as 0.04 … (AG-02)" instead of "no usable sampling variance … never estimated: compute it … or --exclude"; it also shows the internal tag "(AG-02)". `ah_var_missing.csv`.

### Suites and documentation

`run_all.py` 356 passed, 0 failed, 7 skipped; routing 75 passed. CHANGELOG: the AG-01 description is accurate; "a fourth check confirmed the AG fixes" is correct only if it also mentions AH-01 to AH-04; "agreed with an independent global maximisation every time" holds for ordinary data, not the AH-01 shapes. README counts consistent.

---

## Report — Round 5 (AI)

## Fifth check: the AH fixes — 1.7.0 RC5 (independent)

### Verdict: Ready with conditions

AH-02, AH-03 and AH-04 fixed; AH-01 fixed at the data's own scale, partly across scales. 2 new Minor findings, both at extreme effect scales only. Nothing Critical or Major. Baseline: bcg REML −0.7145, se 0.1798, τ² 0.3132 [0.1197, 1.1115], I² 92.22% [81.92, 97.68]; egger2001 −0.8745, τ² 0.1911, Egger t(13) = −3.1783; `run_all.py` 361 passed, 0 failed, 7 skipped (368 cases); routing 75 passed. Conditions: fix AI-01 (and soften or recheck the CHANGELOG scale sentence); fix AI-02 or declare it.

| ID | Status | Evidence |
|---|---|---|
| AH-01 | Partly | At the data's own scale: the five bad_*.json and five nc_*.json cases match the true maximum (≤ 7e-14), converged=True; ah_hugevar at scale 1 matches. fuzz.py/fuzz2.py, 8 seeds × 400 datasets (3200): 0 bad, 0 non-converged, worst 4.5e-13. bcg, egger2001, ag_reml_k4, ag_reml_824 scaled 1e-8…1e6: τ²/scale², CI, z, I² identical to 9–10 digits. Across scales: the refinement is not scale-free (AI-01): 10 of 420 cases (60 datasets × 7 scales) more than 1e-7 below the maximum, all at 1e-6 and 1e-8, all converged=True |
| AH-02 | Fixed | ah_k200 1.8 s; ah_k500 11.4 s; ah_k500_t0 7.5 s; k = 1000 50.2 s; k = 2000 205.5 s (≈ k², from leave-one-out); one fit at k = 1000 takes 0.017 s |
| AH-03 | Fixed | ah_hrange_both.txt: 0 citations, both ranges "(in the text)", quoted as written. fp1.txt: mismatches 5 → 4. No false positives on «١٤٣٨ه - ١٤٤٠ه», «١٤٣٨-١٤٤٠هـ», «1440ه-2019م», «1440هـ - وهي», «(أ، 1440هـ - ب، 1441هـ)», «ص 1440-1450», «pp. 1310-1320», «1440-1441», «الحربي، 1440هـ؛ الحربي، 1441هـ», «1438ه – 1440ه، ص 12» |
| AH-04 | Fixed | `[missing]`/`NA` in the variance → "never estimated"; in the effect → "no value in 'yi'"; «غير متوفر», `N/A` in SE → "never estimated"; real unreadable `0.0x`, `--` still "cannot read as a number" |

**AI-01 (Minor) — REML refinement is not scale-free.** `tau2_reml()` still used `brentq(..., xtol=1e-14)` and `minimize_scalar(..., xatol=1e-14)`. When τ² is below about 1e-14 the refinement stops inside the grid cell; if the fixed point also fails, the coarse value is returned with converged=True. `ai_hugevar_1e-5.csv`: z = 14.7931, I² 13.84% vs 14.8106, 13.74% at scale 1; τ²/scale² 0.000975 vs 0.0010711 at 1e-6 and 1e-8 (log-likelihood 3.4e-3 short); scalefuzz 10/420 bad, worst τ² off by 7%, shortfall up to 0.024; `ai01_11_1e-06.csv` z −0.4336 vs −0.4338. A copy with both tolerances × min(v): 0/420 bad. Also makes the CHANGELOG sentence about scales inaccurate.

**AI-02 (Minor, regression from AH-01) — `tau2_ci()` crashes at extremely small variances.** `xtol=1e-12·min(v)` with the fixed bracket floor `top = max(100.0, …)`: a root near 1e-30 from a bracket starting at 100 needs more than 100 brentq iterations → unhandled `RuntimeError`. `ai_tiny_k4_1e-8.csv` (min v 2e-30). bcg and egger2001 crash from scale 1e-13. rc4 did not crash there but gave a wrong z (0.9415 vs 0.5942). Practical impact very low.

Notes (not findings): at tiny scales the 4-decimal display shows 0.0000 (as rc4); «(الحربي، 2017-2019م/1438-1440هـ)» still gives three spurious mismatches and a not-audited line (as rc4); in ah_hugevar the REML τ² 0.00107 lies outside its Q-profile CI [0, 4.5e-5] — mixing REML with the Q-profile method, not a bug.

---

## Report — Round 6 (AJ)

## Sixth check: the AI fixes — 1.7.0 RC6 (independent)

### Verdict: Ready with conditions (documentation only)

The code is ready: both fixes hold, no new numerical or crash defects.

**AI-01: Fixed.** `ai_hugevar_1e-5.csv` and the same data at scale 1 give REML z = 14.8106, I² 13.7%, Q(21) = 10.64, FE z = 17.9820. `scalefuzz.py`, 60 datasets × 7 scales (1e-8 to 1e6), seeds 5, 21, 77: 420/420 each, nonconv 0, bad 0, worst gap 2.27e-13 (seed 5 gave 10/420 bad before). `fuzz.py` 300 datasets, seeds 31, 32: 0 bad, 0 nonconv, 0 exceptions, worst 1.1e-13. `fuzz2.py` 300 datasets, seeds 41, 42: 0 bad, worst 3.4e-13.

**AI-02: Fixed.** `ai_tiny_k4_1e-8.csv` no longer crashes: τ² CI [0, 0] at display precision, I² 73.6% [0.0%, 98.8%]. Independent Q-profile (data normalised to unit scale, Q_gen in long double, 400-step bisection against the χ² quantiles): k from {2, 2, 3, 4, 5, 8, 15, 30}, true τ² including 0 (lower bound 0 often), variances 1e-8 to 1e4, one variance 1e-10 × min with its effect × 1e3; scales 1e-8 to 1e6; 2400 cases: 0 crashes, 0 "inf", largest relative difference 3.9e-14. CLI edges: k = 2 with variances 1e-30/4e-31 finite CI; identical effects CI [0, 0]; k = 2 with variances about 1e10: τ² 7.3e10, CI [8.92e9, 8.15e13], I² 91.25% [56.04, 99.99]. Published values exact: bcg τ² 0.3132 [0.1197, 1.1115], I² 92.22% [81.92, 97.68]; egger2001 τ² 0.1911 [0.0000, 0.7467].

Suites: `run_all.py` 363 passed, 0 failed, 7 skipped (370 cases); routing 75 passed.

**AJ-01 (Minor, documentation).** The CHANGELOG paragraph says "three rounds" but describes six checks; it cites `docs/validation/8-independent-validation-v1.7.0.md`, which is not in rc6; `docs/validation/README.md` has no 1.7.0 row; "a sixth check reviewed the AI fixes" gives no outcome. The figures it does give (scale test, test counts) are accurate.
