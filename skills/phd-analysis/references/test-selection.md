# Test Selection — اختيار الاختبار الإحصائي

## Decision table

| Goal | DV level | Groups / design | Parametric | Non-parametric fallback | Effect size |
|---|---|---|---|---|---|
| Compare 2 independent groups | Interval/ratio | 2, independent | Independent t (Welch if unequal variances) | Mann–Whitney U | d / g; r |
| Compare 2 related measures | Interval/ratio | Pre–post, same people | Paired t | Wilcoxon signed-rank | dz; r |
| Compare 3+ independent groups | Interval/ratio | 3+, independent | One-way ANOVA (Welch if unequal) + Tukey / Games–Howell | Kruskal–Wallis + Dunn | η², ω²; ε² |
| Compare 3+ related measures | Interval/ratio | Repeated | Repeated-measures ANOVA (check sphericity) | Friedman | partial η²; Kendall's W |
| 2+ factors | Interval/ratio | Factorial | Two-way / factorial ANOVA | Aligned rank transform | partial η² |
| Mixed (group × time) | Interval/ratio | Between + within | Mixed ANOVA | — | partial η² |
| Compare groups controlling a covariate | Interval/ratio | Pre–post with non-equivalent groups | ANCOVA (check slopes homogeneity) | Quade / rank ANCOVA | partial η² |
| Several DVs at once | Interval/ratio | Groups | MANOVA | — | Pillai's trace, partial η² |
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
| Normality (of residuals / within groups) | Shapiro–Wilk (n < 50), skew/kurtosis, Q–Q plot | Large n (≥ 30 per group): t/ANOVA robust; else non-parametric or transform |
| Homogeneity of variance | Levene (median-centred) | Welch t / Welch ANOVA / Games–Howell |
| Independence | Design | Multilevel model or cluster-robust SE |
| Linearity | Scatterplot, residual plot | Transform, add polynomial term, Spearman |
| Multicollinearity | VIF (> 5 concern, > 10 serious) | Drop/combine predictors |
| Homoscedasticity | Residual vs fitted plot | Robust SE (HC3) |
| Homogeneity of slopes (ANCOVA) | Group × covariate interaction | Johnson–Neyman / moderated regression |
| Sphericity (RM ANOVA) | Mauchly | Greenhouse–Geisser correction |
| Expected counts (χ²) | ≤ 20% cells < 5, none < 1 | Fisher's exact, merge categories |

## Likert data
- Single Likert items are ordinal: prefer non-parametric tests or report medians.
- Scale scores (mean of ≥ 4 items) are routinely treated as interval in education research; state this assumption (cite e.g. Norman, 2010 — verify).

## Common examiner objections to pre-empt
- Multiple t tests instead of ANOVA (inflated Type I error).
- No effect sizes.
- Using pre-test as a group comparison only, instead of ANCOVA, in quasi-experiments.
- Treating clustered students as independent.
- Interpreting non-significance as equivalence (use equivalence testing/TOST if that is the claim).
