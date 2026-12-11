#!/usr/bin/env python3
"""sample_size.py — sample size and power for thesis designs.

Power uses exact distributions: noncentral t / F / χ² (the method G*Power uses)
and, for correlations, the exact sampling distribution of r (G*Power's
"exact" bivariate-normal test). Proportions (0.05) are expected, not percentages (5).

Commands
  survey       --population N [--margin 0.05 --confidence 0.95 --p 0.5 --response-rate 0.7]
  ttest        --d 0.5 [--power 0.8 --alpha 0.05 --tails 2 --ratio 1]   independent groups
  paired       --d 0.5 [...]                                             paired / one-sample (dz)
  anova        --f 0.25 --groups 3 [...]                                 one-way, fixed effects
  correlation  --r 0.3 [...]                                             H0: rho = 0, exact
  regression   --f2 0.15 --predictors 5 [...]                            R² deviation from 0
  chisq        --w 0.3 --df 2 [...]                                      goodness of fit / contingency
  power        --test ttest --d 0.5 --n 40                               achieved power for a given n
  inflate      --n 128 [--attrition 0.2] [--icc 0.05 --cluster 25] [--response-rate 0.7]

Cohen's conventions (use only when no prior evidence exists, and say so):
  d: .2/.5/.8   f: .10/.25/.40   r: .1/.3/.5   f2: .02/.15/.35   w: .1/.3/.5
"""
import argparse
import math
import sys
for _stream in (sys.stdout, sys.stderr):  # UTF-8 output on Windows consoles and pipes (P-01)
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass

from scipy import integrate, special, stats


def fail(msg):
    sys.exit("STOP: " + msg)


def prop(name, v, lo=0.0, hi=1.0, allow_zero=False):
    if v is None:
        return v
    if v >= 1 and v < 100 and hi == 1.0:
        fail(f"--{name} {v}: give a proportion, not a percentage (did you mean {v / 100:g}?).")
    if not ((lo <= v if allow_zero else lo < v) and v < hi):
        fail(f"--{name} must be between {lo} and {hi} (got {v}).")
    return v


# ---------------------------------------------------------------- power functions

def _t_power(df, ncp, alpha, tails):
    if tails == 2:
        tc = stats.t.ppf(1 - alpha / 2, df)
        return stats.nct.sf(tc, df, ncp) + stats.nct.cdf(-tc, df, ncp)
    return stats.nct.sf(stats.t.ppf(1 - alpha, df), df, ncp)


def power_ttest_ind(n1, d, alpha, tails, ratio):
    n2 = n1 * ratio
    return _t_power(n1 + n2 - 2, abs(d) * math.sqrt(n1 * n2 / (n1 + n2)), alpha, tails)


def power_ttest_paired(n, d, alpha, tails):
    return _t_power(n - 1, abs(d) * math.sqrt(n), alpha, tails)


def power_anova(N, f, k, alpha):
    df1, df2 = k - 1, N - k
    if df2 <= 0:
        return 0.0
    return stats.ncf.sf(stats.f.ppf(1 - alpha, df1, df2), df1, df2, f * f * N)


def power_regression(N, f2, u, alpha):
    df1, df2 = u, N - u - 1
    if df2 <= 0:
        return 0.0
    return stats.ncf.sf(stats.f.ppf(1 - alpha, df1, df2), df1, df2, f2 * N)


def power_chisq(N, w, df, alpha):
    return stats.ncx2.sf(stats.chi2.ppf(1 - alpha, df), df, w * w * N)


def _r_density(r, rho, n):
    lg = (math.log(n - 2) + special.gammaln(n - 1) - 0.5 * math.log(2 * math.pi) - special.gammaln(n - 0.5)
          + (n - 1) / 2 * math.log(1 - rho * rho) + (n - 4) / 2 * math.log(1 - r * r) - (n - 1.5) * math.log(1 - rho * r))
    return math.exp(lg) * special.hyp2f1(0.5, 0.5, n - 0.5, (1 + rho * r) / 2)


def power_corr(N, r, alpha, tails):
    if N <= 4:
        return 0.0
    rho = abs(r)
    a = alpha / 2 if tails == 2 else alpha
    tc = stats.t.ppf(1 - a, N - 2)
    rc = tc / math.sqrt(N - 2 + tc * tc)
    up = integrate.quad(_r_density, rc, 1, args=(rho, N), limit=200)[0]
    lo = integrate.quad(_r_density, -1, -rc, args=(rho, N), limit=200)[0] if tails == 2 else 0.0
    return min(up + lo, 1.0)


def search(fn, start, target, cap=10 ** 6):
    hi = max(start, 2)
    while fn(hi) < target:
        hi *= 2
        if hi > cap:
            fail("no solution below 1,000,000 — the effect size is too small for this power.")
    lo = max(start, hi // 2)
    while lo < hi:
        mid = (lo + hi) // 2
        if fn(mid) >= target:
            hi = mid
        else:
            lo = mid + 1
    return hi


# ---------------------------------------------------------------- commands

def report(title, inputs, n_desc, achieved, extra=None):
    print(title)
    print("  Inputs: " + ", ".join(f"{k} = {v}" for k, v in inputs.items()))
    print(f"  Required: {n_desc}")
    print(f"  Achieved power at that N: {achieved:.4f}")
    if extra:
        print("  " + extra)


def cmd_survey(a):
    N, e, conf, p = a.population, a.margin, a.confidence, a.p
    if N is not None and N < 2:
        fail("--population must be at least 2 (or omit it for an infinite population).")
    z = stats.norm.ppf(1 - (1 - conf) / 2)
    n0 = z * z * p * (1 - p) / (e * e)
    print("Survey sample size (estimating a proportion under simple random sampling)")
    print(f"  Inputs: population N = {N or '∞'}, margin = ±{e:g}, confidence = {conf:g}, p = {p:g}")
    print(f"  Cochran n0 = z²p(1−p)/e² = {z:.3f}² × {p:g} × {1 - p:g} / {e:g}² = {n0:.1f}")
    n = n0
    if N:
        n = n0 / (1 + (n0 - 1) / N)
        chi = stats.chi2.ppf(conf, 1)
        n_km = (chi * N * p * (1 - p)) / (e * e * (N - 1) + chi * p * (1 - p))
        print(f"  With finite population correction: n = n0 / (1 + (n0 − 1)/N) = {n:.1f} → {math.ceil(n)}")
        print(f"  Krejcie & Morgan (1970): s = χ²NP(1−P) / (d²(N−1) + χ²P(1−P)) = {n_km:.1f} → {math.ceil(n_km)}")
    if a.response_rate:
        print(f"  Expected response rate {a.response_rate:g}: invite {math.ceil(n)} / {a.response_rate:g} = {math.ceil(math.ceil(n) / a.response_rate)}")
    print("  Assumptions: simple random sampling, estimating a proportion (p = .5 is the most conservative).")
    print("  For stratified samples allocate this N across strata; for cluster samples multiply by the design effect")
    print("  (see `inflate`). If the study tests differences or relationships, also run the power command and use the larger N.")


def cmd_ttest(a):
    n1 = search(lambda n: power_ttest_ind(n, a.d, a.alpha, a.tails, a.ratio), 2, a.power)
    n2 = math.ceil(n1 * a.ratio)
    report("Independent-samples t test (two groups)",
           {"d": a.d, "α": a.alpha, "power": a.power, "tails": a.tails, "n2/n1": a.ratio},
           f"n1 = {n1}, n2 = {n2}, total N = {n1 + n2}", power_ttest_ind(n1, a.d, a.alpha, a.tails, a.ratio),
           "One-tailed: the effect is assumed in the stated direction." if a.tails == 1 else None)


def cmd_paired(a):
    n = search(lambda n: power_ttest_paired(n, a.d, a.alpha, a.tails), 2, a.power)
    report("Paired-samples / one-sample t test", {"dz": a.d, "α": a.alpha, "power": a.power, "tails": a.tails},
           f"N = {n} pairs", power_ttest_paired(n, a.d, a.alpha, a.tails))


def cmd_anova(a):
    k = a.groups
    per = search(lambda m: power_anova(m * k, a.f, k, a.alpha), 2, a.power)
    N = per * k
    report("One-way ANOVA (fixed effects, omnibus)", {"f": a.f, "groups": k, "α": a.alpha, "power": a.power},
           f"total N = {N} ({per} per group, balanced)", power_anova(N, a.f, k, a.alpha))


def cmd_corr(a):
    N = search(lambda n: power_corr(n, a.r, a.alpha, a.tails), 5, a.power)
    report("Correlation (H0: ρ = 0), exact distribution of r", {"r": a.r, "α": a.alpha, "power": a.power, "tails": a.tails},
           f"N = {N}", power_corr(N, a.r, a.alpha, a.tails),
           "One-tailed: the correlation is assumed in the stated direction." if a.tails == 1 else None)


def cmd_reg(a):
    N = search(lambda n: power_regression(n, a.f2, a.predictors, a.alpha), a.predictors + 2, a.power)
    report("Multiple linear regression (R² ≠ 0)", {"f²": a.f2, "predictors": a.predictors, "α": a.alpha, "power": a.power},
           f"N = {N}", power_regression(N, a.f2, a.predictors, a.alpha))


def cmd_chisq(a):
    N = search(lambda n: power_chisq(n, a.w, a.df, a.alpha), 2, a.power)
    report("Chi-square test", {"w": a.w, "df": a.df, "α": a.alpha, "power": a.power}, f"N = {N}",
           power_chisq(N, a.w, a.df, a.alpha))


POWER_NEEDS = {"ttest": ["d"], "paired": ["d"], "anova": ["f", "groups"], "correlation": ["r"],
               "regression": ["f2", "predictors"], "chisq": ["w", "df"]}


def cmd_power(a):
    t = a.test
    miss = [f"--{x}" for x in POWER_NEEDS[t] if getattr(a, x) is None]
    if miss:
        fail(f"power --test {t} needs {' '.join(miss)}")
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
    if a.icc and not a.cluster:
        fail("--icc needs --cluster (average cluster size, e.g. students per class).")
    n = a.n
    print(f"Base N = {n:g}")
    if a.icc and a.cluster:
        deff = 1 + (a.cluster - 1) * a.icc
        n *= deff
        print(f"  Design effect = 1 + (m − 1)·ICC = 1 + ({a.cluster} − 1) × {a.icc:g} = {deff:.3f} → {n:.1f}")
    if a.attrition:
        n /= (1 - a.attrition)
        print(f"  Attrition {a.attrition:g}: N / (1 − {a.attrition:g}) = {n:.1f}")
    if a.response_rate:
        n /= a.response_rate
        print(f"  Response rate {a.response_rate:g}: N / {a.response_rate:g} = {n:.1f}")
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

    s = sub.add_parser("survey"); s.add_argument("--population", type=int)
    s.add_argument("--margin", type=float, default=0.05); s.add_argument("--confidence", type=float, default=0.95)
    s.add_argument("--p", type=float, default=0.5); s.add_argument("--response-rate", type=float)
    p = common(sub.add_parser("ttest")); p.add_argument("--d", type=float, required=True); p.add_argument("--ratio", type=float, default=1.0)
    p = common(sub.add_parser("paired")); p.add_argument("--d", type=float, required=True)
    p = common(sub.add_parser("anova")); p.add_argument("--f", type=float, required=True); p.add_argument("--groups", type=int, required=True)
    p = common(sub.add_parser("correlation")); p.add_argument("--r", type=float, required=True)
    p = common(sub.add_parser("regression")); p.add_argument("--f2", type=float, required=True); p.add_argument("--predictors", type=int, required=True)
    p = common(sub.add_parser("chisq")); p.add_argument("--w", type=float, required=True); p.add_argument("--df", type=int, required=True)
    p = common(sub.add_parser("power")); p.add_argument("--test", required=True, choices=list(POWER_NEEDS))
    p.add_argument("--n", type=int, required=True)
    for k in ("--d", "--f", "--r", "--f2", "--w"):
        p.add_argument(k, type=float)
    p.add_argument("--groups", type=int); p.add_argument("--predictors", type=int); p.add_argument("--df", type=int)
    p.add_argument("--ratio", type=float, default=1.0)
    i = sub.add_parser("inflate"); i.add_argument("--n", type=float, required=True)
    i.add_argument("--attrition", type=float, default=0); i.add_argument("--icc", type=float, default=0)
    i.add_argument("--cluster", type=int, default=0); i.add_argument("--response-rate", type=float)
    a = ap.parse_args()

    for name in ("alpha", "power", "margin", "confidence", "p"):
        if hasattr(a, name):
            prop(name, getattr(a, name))
    for name in ("attrition", "icc"):
        if hasattr(a, name) and getattr(a, name):
            prop(name, getattr(a, name))
    if getattr(a, "response_rate", None) is not None:
        prop("response-rate", a.response_rate, hi=1.0000001)
    if getattr(a, "r", None) is not None and not 0 < abs(a.r) < 1:
        fail("--r must be between -1 and 1, excluding 0 and ±1.")
    for name in ("d", "f", "f2", "w"):
        v = getattr(a, name, None)
        if v is not None and v == 0:
            fail(f"--{name} must not be 0.")
    if getattr(a, "groups", None) is not None and a.groups < 2:
        fail("--groups must be at least 2.")
    if getattr(a, "n", None) is not None and a.cmd == "power" and a.n < 3:
        fail("--n must be at least 3.")
    if getattr(a, "cluster", 0) and a.cluster < 2:
        fail("--cluster must be at least 2.")
    import platform
    import scipy
    print(f"Environment: Python {platform.python_version()} · scipy {scipy.__version__}")
    {"survey": cmd_survey, "ttest": cmd_ttest, "paired": cmd_paired, "anova": cmd_anova,
     "correlation": cmd_corr, "regression": cmd_reg, "chisq": cmd_chisq, "power": cmd_power,
     "inflate": cmd_inflate}[a.cmd](a)


if __name__ == "__main__":
    main()
