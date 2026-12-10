# Test Selection — اختيار الاختبار الإحصائي

## Decision table

| Goal | DV level | Groups / design | Parametric | Non-parametric fallback | Effect size |
|---|---|---|---|---|---|
| Compare 2 independent groups | Interval/ratio | 2, independent | Welch's t (default; no equal-variance assumption) | Mann–Whitney U | d / g with CI; r |
| Compare 2 related measures | Interval/ratio | Pre–post, same people | Paired t | Wilcoxon signed-rank | dz; r |
| Compare 3+ independent groups | Interval/ratio | 3+, independent | One-way ANOVA + Tukey; Welch ANOVA + Games–Howell when variances differ | Kruskal–Wallis + Dunn (Holm) | η², ω²; ε² |
| Compare 3+ related measures | Interval/ratio | Repeated | Repeated-measures ANOVA (check sphericity) | Friedman | partial η²; Kendall's W |
| 2+ factors | Interval/ratio | Factorial | Two-way / factorial ANOVA | Aligned rank transform | partial η² |
| Mixed (group × time) | Interval/ratio | Between + within | Mixed ANOVA | — | partial η² |
| Compare groups adjusting for a covariate | Interval/ratio | Pre–post with non-equivalent groups | ANCOVA (check slopes homogeneity; reduces but does not remove selection bias with intact groups; multilevel model if classes were assigned) | Quade / rank ANCOVA | partial η² (no Cohen labels) |
| Several DVs at once | Interval/ratio | Groups | MANOVA (test statistic: Pillai's trace) | — | multivariate partial η² + univariate follow-ups |
| Relationship | Both interval | — | Pearson r | Spearman ρ / Kendall τ | r |
| Prediction | Interval DV | Several predictors | Multiple regression | — | R², f², β |
| Prediction | Binary DV | Several predictors | Logistic regression | — | OR, Nagelkerke R² |
| Association | Nominal × nominal | — | χ² test of independence | Fisher's exact (2×2, small expected) | Cramér's V / φ |
| One sample vs a value (e.g. scale midpoint 3) | Interval | 1 | One-sample t | Wilcoxon signed-rank vs value | d |
| Agreement between raters | Categorical / continuous | 2+ raters | Cohen's κ / Fleiss' κ / ICC | — | κ / ICC |
| Mediation / moderation | Interval | Model | Regression with bootstrap (Hayes PROCESS logic) / SEM | — | indirect effect + 95% bootstrap CI |
| Measurement model | Items | — | EFA (KMO, Bartlett, parallel analysis) → CFA | — | loadings, fit indices |
| Nested data (students in classes) | Any | Clusters | Multilevel model | — | ICC, variance components |

## Assumption checks
| Assumption | Check | If violated |
|---|---|---|
| Normality (of residuals / within groups) | Shapiro–Wilk at any n (over-flags at large n) with Q–Q plots; skew/kurtosis z-tests by n (Kim, 2013: \|z\| > 1.96 for n < 50, > 3.29 for 50–300; \|skew\| > 2 or \|kurtosis\| > 7 for n > 300) | t/ANOVA are fairly robust with moderate, balanced n; with strong skew use Welch with bootstrapped CIs or rank-based tests |
| Homogeneity of variance | Levene (median-centred), reported descriptively | Welch t / Welch ANOVA / Games–Howell (Welch t is the default anyway: Delacre, Lakens & Leys, 2017 — verify) |
| Independence | Design | Multilevel model or cluster-robust SE |
| Linearity | Scatterplot, residual plot | Transform, add polynomial term, Spearman |
| Multicollinearity | VIF (> 5 concern, > 10 serious) | Drop/combine predictors |
| Homoscedasticity | Residual vs fitted plot | Robust SE (HC3) |
| Homogeneity of slopes (ANCOVA) | Group × covariate interaction | Johnson–Neyman / moderated regression |
| Sphericity (RM ANOVA) | Mauchly | Greenhouse–Geisser correction |
| Expected counts (χ²) | ≤ 20% cells < 5, none < 1 | Fisher's exact, merge categories |

## Likert data
- Single Likert items are ordinal: non-parametric tests or medians are the conservative choice, although Norman (2010) argues parametric tests are robust for Likert data.
- Scale scores (mean of several items) are routinely analysed as interval in education research; state this assumption in Chapter 3.

## Common examiner objections to pre-empt
- Multiple t tests instead of ANOVA (inflated Type I error).
- Running one test per demographic variable per dimension (often 20–40 tests at α = .05) with no multiplicity control — define the family, prefer one model (factorial ANOVA/MANOVA), Holm-adjust the rest.
- Comparing groups on a translated instrument without testing measurement invariance.
- No effect sizes.
- Analysing pre/post quasi-experiments with post-test t tests only — use ANCOVA or a gain-score/mixed model, report pretest equivalence, and state that adjustment for one covariate does not remove all selection bias.
- Treating clustered students as independent.
- Interpreting non-significance as equivalence (use equivalence testing/TOST if that is the claim).
