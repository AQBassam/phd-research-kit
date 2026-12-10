# Instrument Guide — دليل بناء الأدوات

## 1. Blueprint (جدول المواصفات)
| Dimension | Definition | # items | Item sources (adapted from / new) | Reverse items |
|---|---|---|---|---|

Rule of thumb: ≥ 4 items per dimension (for later factor analysis, 3 is the minimum per factor).

## 2. Item writing rules
- One idea per item (no double-barrelled «و/أو» items).
- No negatives-within-negatives; reverse-keyed items phrased positively about the opposite pole.
- Concrete, observable behaviours for practice scales («أستخدم…» rather than «أؤمن بأهمية…» when measuring practice).
- Match reading level of respondents; avoid jargon.
- Avoid leading/loaded wording and social desirability triggers.
- Arabic: consistent gender address (use «أنا» first-person items to avoid gendering), MSA, no dialect.

## 3. Response scales
- Likert 5-point for attitudes/agreement; frequency scales for behaviour (never–always).
- Interpreting scale means: there is no single "Arab-university" rule. Two common equal-width conventions: **5 bands** of width (5−1)/5 = 0.80 (1.00–1.80 very low · 1.81–2.60 low · 2.61–3.40 moderate · 3.41–4.20 high · 4.21–5.00 very high) and **3 bands** of width (5−1)/3 = 1.33 (1.00–2.33 low · 2.34–3.66 moderate · 3.67–5.00 high). Use the one the university/supervisor specifies, cite the source the department accepts, record it in the profile (`likert_bands`), and state in Chapter 3 that equal-width bands assume interval spacing.
- Achievement tests: item difficulty .20–.80 and discrimination ≥ .30 are classical test theory heuristics (e.g. Ebel & Frisbie, 1991 — verify); cite the source used.

## 4. Validity evidence (الصدق) — organised by the *Standards* (AERA, APA & NCME, 2014)
| Type | Method | Threshold / report |
|---|---|---|
| Content (المحتوى/المحكمين) | Expert panel rates relevance | I-CVI ≥ .78 with 6–10 experts; with 3–5 experts all (or 4 of 5) must agree; S-CVI/Ave ≥ .90 (Polit, Beck & Owen, 2007; Lynn, 1986). If the department uses % agreement (often ≥ 80%) or Lawshe's CVR, report that and its critical value |
| Face | Expert + respondent review | Qualitative changes log |
| Internal structure — item homogeneity («صدق الاتساق الداخلي») | **Corrected** item–dimension and dimension–total correlations | Corrected r ≥ .30; do not rely on its p-value (almost any r is significant at n ≥ 100). Keep the local label if expected, but this is not sufficient construct-validity evidence on its own — pair it with EFA/CFA |
| Internal structure — EFA | Calibration sample (typically ≥ 200, or ≥ 5–10 respondents per item, more with low communalities; MacCallum et al., 1999; Costello & Osborne, 2005 — verify). Principal-axis or ML extraction; polychoric correlations for Likert items; number of factors by parallel analysis (not eigenvalue > 1); oblique rotation when factors correlate | KMO ≥ .60 (≥ .70 preferred), Bartlett p < .05, primary loadings ≥ .40; flag items with a secondary loading ≥ .30 or a primary–secondary difference < .20 |
| Internal structure — CFA | A sample different from the EFA sample | Report χ²(df), CFI, TLI, RMSEA [90% CI], SRMR. Commonly cited guides: CFI/TLI ≥ .95, RMSEA ≤ .06, SRMR ≤ .08 (Hu & Bentler, 1999), with .90/.08 often used as "acceptable"; these are heuristics, not tests, and behave differently with ordinal (WLSMV) estimation (Marsh, Hau & Wen, 2004) |
| Convergent / discriminant | AVE; HTMT | HTMT < .85 (conservative) or < .90 (Henseler, Ringle & Sarstedt, 2015 — verify) preferred; Fornell–Larcker (√AVE > inter-construct r) as secondary evidence; AVE ≥ .50 often fails for short educational scales — discuss rather than drop |
| Measurement invariance | Multi-group CFA: configural → metric → scalar (ΔCFI ≤ .01, Cheung & Rensvold, 2002 — verify), or DIF for test items | **Required before comparing group means** (gender, experience, language version) on an adapted instrument; report the level reached |

A 30–50 pilot supports item clarity and preliminary α only — not EFA/CFA.

## 5. Reliability (الثبات)
| Type | Method | Threshold |
|---|---|---|
| Internal consistency | Cronbach's α with 95% CI; McDonald's ω preferred; **per dimension** | ≥ .70 research use; ≥ .80 group comparisons; ≥ .90 (ideally .95) when scores inform decisions about individuals (Nunnally & Bernstein, 1994 — verify) |
| Test–retest | Same group, 2–3 weeks apart | ICC (two-way, absolute agreement, single measures): < .50 poor, .50–.75 moderate, .75–.90 good, > .90 excellent (Koo & Li, 2016 — verify). Pearson r alone is insufficient (ignores systematic shifts) |
| Inter-rater | Two coders/raters | Cohen's κ (categorical) with the benchmark you cite — Landis & Koch (1977) or McHugh (2012); ICC for continuous ratings |
| Split-half | Spearman–Brown corrected | ≥ .70 |

The pilot or main study computes these; until then write `[α = ?]` (R4).

## 6. Translation and adaptation (ترجمة الأدوات وتكييفها)
1. Permission from the original authors (keep the correspondence for the appendix).
2. Forward translation by two independent bilingual translators (one aware of the concepts, one not).
3. Synthesis version, with a written report of decisions.
4. Back-translation by **at least two** translators blind to the original and to the concepts (Beaton et al., 2000).
5. Expert committee review: semantic, idiomatic, experiential and conceptual equivalence.
6. Pretest: Beaton et al. recommend 30–40 respondents with probing; cognitive interviews (5–15 per round, Willis) help find problems early.
7. Submit the adaptation report to the instrument's developers if they request it (Beaton stage VI).
8. Psychometric testing (§4–5) on the target population, including **measurement invariance** if groups or language versions will be compared (ITC Guidelines, 2nd ed., 2017).

## 7. Interview guide (qualitative)
Opening (rapport) → 6–10 open main questions mapped to RQs → probes per question («هل يمكن أن تعطيني مثالاً؟») → closing («هل هناك ما تودّ إضافته؟»). Pilot with 1–2 participants. Keep a question–RQ mapping table.
