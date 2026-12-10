#!/usr/bin/env python3
"""sample_size.py — sample size and power calculations for thesis designs.

Exact noncentral-distribution power (same method as G*Power) using scipy.

Commands
  survey       --population N --margin 0.05 --confidence 0.95 [--p 0.5]
  ttest        --d 0.5 [--power 0.8 --alpha 0.05 --tails 2 --ratio 1]   independent groups
  paired       --d 0.5 [...]                                             paired / one-sample
  anova        --f 0.25 --groups 3 [...]                                 one-way, fixed effects
  correlation  --r 0.3 [...]                                             H0: rho = 0
  regression   --f2 0.15 --predictors 5 [...]                            R² deviation from 0
  chisq        --w 0.3 --df 2 [...]                                      goodness of fit / contingency
  power        --test ttest --d 0.5 --n 40                               achieved power for a given n
  inflate      --n 128 [--attrition 0.2 --icc 0.05 --cluster 25]

Cohen's conventions (use only when no prior evidence exists):
  d: .2/.5/.8   f: .10/.25/.40   r: .1/.3/.5   f2: .02/.15/.35   w: .1/.3/.5
"""
import argparse
import math
import sys

from scipy import stats


# ---------------------------------------------------------------- power functions

def power_ttest_ind(n1, d, alpha, tails, ratio):
    n2 = n1 * ratio
    df = n1 + n2 - 2
    ncp = d * math.sqrt(n1 * n2 / (n1 + n2))
    if tails == 2:
        tc = stats.t.ppf(1 - alpha / 2, df)
        return stats.nct.sf(tc, df, ncp) + stats.nct.cdf(-tc, df, ncp)
    tc = stats.t.ppf(1 - alpha, df)
    return stats.nct.sf(tc, df, ncp)


def power_ttest_paired(n, d, alpha, tails):
    df = n - 1
    ncp = d * math.sqrt(n)
    if tails == 2:
        tc = stats.t.ppf(1 - alpha / 2, df)
        return stats.nct.sf(tc, df, ncp) + stats.nct.cdf(-tc, df, ncp)
    tc = stats.t.ppf(1 - alpha, df)
    return stats.nct.sf(tc, df, ncp)


def power_anova(N, f, k, alpha):
    df1, df2 = k - 1, N - k
    if df2 <= 0:
        return 0.0
    fc = stats.f.ppf(1 - alpha, df1, df2)
    return stats.ncf.sf(fc, df1, df2, f * f * N)


def power_regression(N, f2, u, alpha):
    df1, df2 = u, N - u - 1
    if df2 <= 0:
        return 0.0
    fc = stats.f.ppf(1 - alpha, df1, df2)
    return stats.ncf.sf(fc, df1, df2, f2 * N)


def power_chisq(N, w, df, alpha):
    cc = stats.chi2.ppf(1 - alpha, df)
    return stats.ncx2.sf(cc, df, w * w * N)


def power_corr(N, r, alpha, tails):
    # Fisher z approximation (G*Power's exact method differs by ~1 participant)
    if N <= 3:
        return 0.0
    z = math.atanh(r) * math.sqrt(N - 3)
    if tails == 2:
        zc = stats.norm.ppf(1 - alpha / 2)
        return stats.norm.sf(zc - z) + stats.norm.cdf(-zc - z)
    return stats.norm.sf(stats.norm.ppf(1 - alpha) - z)


def search(fn, start, target, cap=100000):
    n = start
    while n < cap:
        if fn(n) >= target:
            return n
        n += 1
    sys.exit("No solution below cap — check the effect size.")


# ---------------------------------------------------------------- commands

def cmd_survey(a):
    N, e, conf, p = a.population, a.margin, a.confidence, a.p
    z = stats.norm.ppf(1 - (1 - conf) / 2)
    n0 = z * z * p * (1 - p) / (e * e)
    n_cochran = n0 / (1 + (n0 - 1) / N) if N else n0
    chi = stats.chi2.ppf(conf, 1)
    n_km = (chi * N * p * (1 - p)) / (e * e * (N - 1) + chi * p * (1 - p)) if N else None
    print("Survey sample size (estimating a proportion)")
    print(f"  Inputs: population N = {N}, margin of error = ±{e:.0%}, confidence = {conf:.0%}, p = {p}")
    print(f"  Cochran (infinite population) n0 = z²p(1−p)/e² = {z:.3f}²×{p}×{1-p:.2f}/{e}² = {n0:.1f}")
    if N:
        print(f"  Cochran with finite population correction n = n0/(1+(n0−1)/N) = {n_cochran:.1f} → {math.ceil(n_cochran)}")
        print(f"  Krejcie & Morgan (1970) formula s = χ²NP(1−P)/(d²(N−1)+χ²P(1−P)) = {n_km:.1f} → {math.ceil(n_km)}")
    print("  Note: these give the precision for descriptive estimates. If the study tests differences or")
    print("  relationships, also run the matching power command and use the larger N.")


def report(title, inputs, n_desc, achieved):
    print(title)
    print("  Inputs: " + ", ".join(f"{k} = {v}" for k, v in inputs.items()))
    print(f"  Required: {n_desc}")
    print(f"  Achieved power at that N: {achieved:.4f}")


def cmd_ttest(a):
    n1 = search(lambda n: power_ttest_ind(n, a.d, a.alpha, a.tails, a.ratio), 2, a.power)
    n2 = math.ceil(n1 * a.ratio)
    report("Independent-samples t test (two groups)",
           {"d": a.d, "α": a.alpha, "power": a.power, "tails": a.tails, "n2/n1": a.ratio},
           f"n1 = {n1}, n2 = {n2}, total N = {n1 + n2}",
           power_ttest_ind(n1, a.d, a.alpha, a.tails, a.ratio))


def cmd_paired(a):
    n = search(lambda n: power_ttest_paired(n, a.d, a.alpha, a.tails), 2, a.power)
    report("Paired-samples / one-sample t test", {"dz": a.d, "α": a.alpha, "power": a.power, "tails": a.tails},
           f"N = {n} pairs", power_ttest_paired(n, a.d, a.alpha, a.tails))


def cmd_anova(a):
    N = search(lambda n: power_anova(n, a.f, a.groups, a.alpha), a.groups + 1, a.power)
    per = math.ceil(N / a.groups)
    report("One-way ANOVA (fixed effects, omnibus)", {"f": a.f, "groups": a.groups, "α": a.alpha, "power": a.power},
           f"total N = {N} (≈ {per} per group; balanced total = {per * a.groups})",
           power_anova(N, a.f, a.groups, a.alpha))


def cmd_corr(a):
    N = search(lambda n: power_corr(n, a.r, a.alpha, a.tails), 4, a.power)
    report("Correlation (H0: ρ = 0), Fisher-z method", {"r": a.r, "α": a.alpha, "power": a.power, "tails": a.tails},
           f"N = {N}", power_corr(N, a.r, a.alpha, a.tails))


def cmd_reg(a):
    N = search(lambda n: power_regression(n, a.f2, a.predictors, a.alpha), a.predictors + 2, a.power)
    report("Multiple linear regression (R² ≠ 0)", {"f²": a.f2, "predictors": a.predictors, "α": a.alpha, "power": a.power},
           f"N = {N}", power_regression(N, a.f2, a.predictors, a.alpha))


def cmd_chisq(a):
    N = search(lambda n: power_chisq(n, a.w, a.df, a.alpha), 2, a.power)
    report("Chi-square test", {"w": a.w, "df": a.df, "α": a.alpha, "power": a.power},
           f"N = {N}", power_chisq(N, a.w, a.df, a.alpha))


def cmd_power(a):
    t = a.test
    if t == "ttest":
        p = power_ttest_ind(a.n, a.d, a.alpha, a.tails, a.ratio)
    elif t == "paired":
        p = power_ttest_paired(a.n, a.d, a.alpha, a.tails)
    elif t == "anova":
        p = power_anova(a.n, a.f, a.groups, a.alpha)
    elif t == "correlation":
        p = power_corr(a.n, a.r, a.alpha, a.tails)
    elif t == "regression":
        p = power_regression(a.n, a.f2, a.predictors, a.alpha)
    else:
        p = power_chisq(a.n, a.w, a.df, a.alpha)
    unit = "per group" if t == "ttest" else "total"
    print(f"Achieved power for {t} with n = {a.n} ({unit}): {p:.4f}")


def cmd_inflate(a):
    n = a.n
    print(f"Base N = {n}")
    if a.icc and a.cluster:
        deff = 1 + (a.cluster - 1) * a.icc
        n = n * deff
        print(f"  Design effect = 1 + (m − 1)·ICC = 1 + ({a.cluster} − 1)×{a.icc} = {deff:.3f} → {n:.1f}")
    if a.attrition:
        n = n / (1 - a.attrition)
        print(f"  Attrition {a.attrition:.0%}: N / (1 − {a.attrition}) = {n:.1f}")
    print(f"Recruit: {math.ceil(n)}")
    if a.icc and a.cluster:
        print(f"  ≈ {math.ceil(math.ceil(n) / a.cluster)} clusters of size {a.cluster}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    def common(p):
        p.add_argument("--alpha", type=float, default=0.05)
        p.add_argument("--power", type=float, default=0.80)
        p.add_argument("--tails", type=int, choices=[1, 2], default=2)
        return p

    s = sub.add_parser("survey"); s.add_argument("--population", type=int, default=0)
    s.add_argument("--margin", type=float, default=0.05); s.add_argument("--confidence", type=float, default=0.95)
    s.add_argument("--p", type=float, default=0.5)
    p = common(sub.add_parser("ttest")); p.add_argument("--d", type=float, required=True); p.add_argument("--ratio", type=float, default=1.0)
    p = common(sub.add_parser("paired")); p.add_argument("--d", type=float, required=True)
    p = common(sub.add_parser("anova")); p.add_argument("--f", type=float, required=True); p.add_argument("--groups", type=int, required=True)
    p = common(sub.add_parser("correlation")); p.add_argument("--r", type=float, required=True)
    p = common(sub.add_parser("regression")); p.add_argument("--f2", type=float, required=True); p.add_argument("--predictors", type=int, required=True)
    p = common(sub.add_parser("chisq")); p.add_argument("--w", type=float, required=True); p.add_argument("--df", type=int, required=True)
    p = common(sub.add_parser("power")); p.add_argument("--test", required=True,
        choices=["ttest", "paired", "anova", "correlation", "regression", "chisq"])
    p.add_argument("--n", type=int, required=True)
    for k, t in (("--d", float), ("--f", float), ("--r", float), ("--f2", float), ("--w", float)):
        p.add_argument(k, type=t)
    p.add_argument("--groups", type=int); p.add_argument("--predictors", type=int); p.add_argument("--df", type=int)
    p.add_argument("--ratio", type=float, default=1.0)
    i = sub.add_parser("inflate"); i.add_argument("--n", type=float, required=True)
    i.add_argument("--attrition", type=float, default=0); i.add_argument("--icc", type=float, default=0)
    i.add_argument("--cluster", type=int, default=0)

    a = ap.parse_args()
    {"survey": cmd_survey, "ttest": cmd_ttest, "paired": cmd_paired, "anova": cmd_anova,
     "correlation": cmd_corr, "regression": cmd_reg, "chisq": cmd_chisq, "power": cmd_power,
     "inflate": cmd_inflate}[a.cmd](a)


if __name__ == "__main__":
    main()
