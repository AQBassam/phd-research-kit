# Meta-analysis fixtures (meta_analysis.py)

## Reference data sets (published trials, aggregate counts only — no participant data)

- `bcg.csv` — the 13 BCG vaccine trials (Colditz et al., 1994, *JAMA*, 271, 698–702), as distributed in the R
  package **metadat** 1.6-0 (`dat.bcg`; read from https://github.com/cran/metadat, data/dat.bcg.rda, on 2026-12-11).
  `yi`/`vi` are log risk ratios and their variances computed from the 2×2 counts
  (`escalc(measure="RR", ai=tpos, bi=tneg, ci=cpos, di=cneg)`).
- `egger2001.csv` — the 15 magnesium trials of Egger et al. (2001) without ISIS-4 (metadat `dat.egger2001`,
  rows 1–15), log odds ratios; 0.5 is added to every cell of a table with a zero cell (Bertschat), the escalc default.

## Expected values and where they come from (copied from the source, never typed from memory)

Read on 2026-12-11 from the metafor 5.3-6 reference pages (https://wviechtb.github.io/metafor/reference/):

| Data | Call | Printed values used as expected |
|---|---|---|
| bcg | `rma(yi, vi, method="REML")` (rma.uni page) | estimate −0.7145, se 0.1798, z −3.9744, CI [−1.0669, −0.3622]; τ² 0.3132, τ 0.5597, I² 92.22%, H² 12.86, Q(12) = 152.2330 |
| bcg | `rma(yi, vi, method="FE")` (rma.uni page) | estimate −0.4303, se 0.0405, z −10.6247, CI [−0.5097, −0.3509]; I² 92.12%, H² 12.69 |
| bcg | `confint(res)` (confint.rma page) | τ² [0.1197, 1.1115]; τ [0.3460, 1.0543]; I² [81.9177, 97.6781]; H² [5.5303, 43.0680] |
| bcg | `predict(res, digits=2)` and `transf=exp` (predict.rma page) | PI [−1.87, 0.44]; exp: 0.49 [0.34, 0.70], PI [0.15, 1.55] |
| bcg | `leave1out(res)` (leave1out page) | all 13 rows (estimate, se, CI, τ², I²) |
| egger2001 | `rma(yi, vi)` (regtest page) | estimate −0.8745, se 0.2080, CI [−1.2822, −0.4669]; τ² 0.1911; I² 38.19%; Q(14) = 20.9184, p = 0.1037 |
| egger2001 | `regtest(res, model="lm")` (regtest page) | t = −3.1783, df = 13, p = 0.0073; limit estimate −0.1512 [−0.5130, 0.2106] |

Notes:
- metafor's `confint()` finds the Q-profile bounds with `uniroot`'s default tolerance; the kit solves them more tightly,
  so the H² bounds differ in the fourth significant figure (5.5311 vs 5.5303; 43.0677 vs 43.0680). The tests allow it.
- metafor's `predict()` uses z for the prediction interval; the kit's default is t with k − 2 df (Higgins, Thompson &
  Spiegelhalter, 2009), so the metafor comparison uses `--pi z`.
- DerSimonian–Laird and HKSJ have no printed metafor output for these data on the pages read. They were cross-checked
  against statsmodels 0.15.0 `combine_effects(method_re="chi2")` (independent implementation): bcg τ² 0.308760,
  estimate −0.714117, se 0.178742, HKSJ se 0.180697; egger2001 τ² 0.152841, estimate −0.852302, se 0.198109,
  HKSJ se 0.180898.
  For egger2001 the HKSJ factor q = 0.834 < 1, so the unmodified HKSJ se (0.180898) is smaller than the ordinary se
  (0.198109). Since the 1.7.0 validation (AD-02) the kit uses q* = max(1, q) (Röver, Knapp & Friede 2015, BMC Medical
  Research Methodology 15:99), reports se 0.1981, and prints the unmodified interval [−1.2403, −0.4643] built from
  statsmodels' se, so both are visible. For bcg q > 1 and nothing changes.

## Validation inputs (`ad/`)

The files in `ad/` are the validator's inputs behind findings AD-01 to AD-12 (`docs/validation/8-…`): one dominant
trial where REML converges slowly (AD-01), near-identical effects where unmodified HKSJ would be "significant"
(AD-02), identical effects (AD-03, AD-08), k = 2 (AD-04, AD-11), negative SEs (AD-06), locale formats (AD-09) and
identifier problems (AD-10). All synthetic.

## Integrity-stop fixtures (synthetic)

`mixed.csv`, `novar.csv`, `err.csv`, `dup.csv`, `f2.csv`, `paired.csv`, `one.csv`, `eta.csv` — invented values
used only to check that the script stops (or notes) instead of pooling silently.
