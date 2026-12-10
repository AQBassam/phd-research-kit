#!/usr/bin/env python3
"""apa_stats.py — run common thesis analyses on a CSV/XLSX and print APA-7 results.

Every result includes assumption checks and an effect size. Use --lang ar for
Arabic-punctuated output (statistics stay Latin italics-ready, Western numerals).

Commands (column names as in the file header):
  describe     --cols q1 q2 ... [--likert5]            M, SD, skew, kurtosis, level
  reliability  --cols q1 q2 q3 ...                     Cronbach's α, item-total r, α-if-deleted
  normality    --dv score [--group g]                   Shapiro–Wilk (per group)
  ttest        --dv score --group g                     independent t (Student/Welch auto), d, g
  paired       --pre pre --post post                    paired t, dz, 95% CI
  anova        --dv score --group g                     one-way ANOVA/Welch, η², ω², Tukey HSD
  mannwhitney  --dv score --group g                     U, z, r
  wilcoxon     --pre pre --post post                    W, z, r
  kruskal      --dv score --group g                     H, ε²
  corr         --cols a b c [--method pearson|spearman] matrix with p and N
  chisq        --row x --col y                          χ², Cramér's V, expected-count check
  regression   --dv y --ivs x1 x2 ...                   OLS: B, SE, β, t, p, R², adj R², F, VIF
  ancova       --dv post --group g --covariate pre      adjusted means, partial η², slopes check

Usage: python3 apa_stats.py data.csv ttest --dv score --group gender [--lang ar] [--sheet name]
"""
import argparse
import itertools
import math
import sys

import numpy as np
import pandas as pd
from scipy import stats

LANG = "en"


# ---------------------------------------------------------------- formatting

def fp(p):
    if p < .001:
        return "p < .001"
    s = f"{p:.3f}"
    return "p = " + (s[1:] if s.startswith("0") else s)


def f2(x, nd=2, lead=True):
    s = f"{x:.{nd}f}"
    if not lead:
        s = s.replace("0.", ".", 1) if abs(x) < 1 and s.startswith(("0", "-0")) else s
        s = s.replace("-0.", "-.", 1)
    return s


def join(parts):
    return ("، " if LANG == "ar" else ", ").join(parts)


def head(title_en, title_ar):
    print(("\n== " + (title_ar if LANG == "ar" else title_en) + " =="))


def note(en, ar):
    print("  " + (ar if LANG == "ar" else en))


def size_label(val, cuts, labels_en, labels_ar):
    labels = labels_ar if LANG == "ar" else labels_en
    for c, lab in zip(cuts, labels):
        if abs(val) < c:
            return lab
    return labels[-1]


def d_label(d):
    return size_label(d, [0.2, 0.5, 0.8], ["negligible", "small", "medium", "large"],
                      ["ضئيل", "صغير", "متوسط", "كبير"])


def eta_label(e):
    return size_label(e, [0.01, 0.06, 0.14], ["negligible", "small", "medium", "large"],
                      ["ضئيل", "صغير", "متوسط", "كبير"])


def r_label(r):
    return size_label(r, [0.1, 0.3, 0.5], ["negligible", "small", "medium", "large"],
                      ["ضئيل", "صغير", "متوسط", "كبير"])


# ---------------------------------------------------------------- data

def load(path, sheet):
    if path.lower().endswith((".xlsx", ".xls")):
        return pd.read_excel(path, sheet_name=sheet or 0)
    for enc in ("utf-8-sig", "cp1256", "latin-1"):
        try:
            return pd.read_csv(path, encoding=enc)
        except UnicodeDecodeError:
            continue
    sys.exit("Could not read the file encoding.")


def num(df, col):
    if col not in df.columns:
        sys.exit(f"Column not found: {col}. Available: {', '.join(map(str, df.columns))}")
    return pd.to_numeric(df[col], errors="coerce")


def groups(df, dv, g):
    d = pd.DataFrame({"y": num(df, dv), "g": df[g]}).dropna()
    return {k: v["y"].values for k, v in d.groupby("g")}


# ---------------------------------------------------------------- analyses

def describe(df, a):
    head("Descriptive statistics", "الإحصاء الوصفي")
    rows = []
    for c in a.cols:
        x = num(df, c).dropna()
        row = {"variable": c, "N": len(x), "M": x.mean(), "SD": x.std(ddof=1),
               "min": x.min(), "max": x.max(), "skew": stats.skew(x, bias=False),
               "kurtosis": stats.kurtosis(x, bias=False)}
        if a.likert5:
            m = row["M"]
            levels = (["very low", "low", "moderate", "high", "very high"] if LANG == "en"
                      else ["منخفضة جداً", "منخفضة", "متوسطة", "مرتفعة", "مرتفعة جداً"])
            row["level"] = levels[0 if m <= 1.80 else 1 if m <= 2.60 else 2 if m <= 3.40 else 3 if m <= 4.20 else 4]
        rows.append(row)
    out = pd.DataFrame(rows)
    if a.likert5:
        out = out.sort_values("M", ascending=False)
        out.insert(1, "rank", range(1, len(out) + 1))
    print(out.round(2).to_string(index=False))
    flagged = out[(out["skew"].abs() > 2) | (out["kurtosis"].abs() > 7)]["variable"].tolist()
    if flagged:
        note(f"Non-normality flag (|skew| > 2 or |kurtosis| > 7, Kim 2013 / West et al. 1995): {', '.join(flagged)}",
             f"تنبيه عدم اعتدالية (|الالتواء| > 2 أو |التفلطح| > 7): {'، '.join(flagged)}")
    if a.likert5:
        note("Level bands: 1.00–1.80, 1.81–2.60, 2.61–3.40, 3.41–4.20, 4.21–5.00 (class width 0.80)",
             "فئات الحكم: 1.00–1.80، 1.81–2.60، 2.61–3.40، 3.41–4.20، 4.21–5.00 (طول الفئة 0.80)")


def cronbach(m):
    k = m.shape[1]
    return k / (k - 1) * (1 - m.var(axis=0, ddof=1).sum() / m.sum(axis=1).var(ddof=1))


def reliability(df, a):
    m = pd.DataFrame({c: num(df, c) for c in a.cols}).dropna()
    if m.shape[1] < 2:
        sys.exit("Need at least 2 items.")
    alpha = cronbach(m)
    head("Reliability (internal consistency)", "الثبات (الاتساق الداخلي)")
    print(f"  N = {len(m)}, items = {m.shape[1]}, Cronbach's α = {f2(alpha, 2, False)}")
    rows = []
    for c in m.columns:
        rest = m.drop(columns=c)
        r = stats.pearsonr(m[c], rest.sum(axis=1))[0]
        rows.append({"item": c, "M": m[c].mean(), "SD": m[c].std(ddof=1),
                     "corrected item-total r": r,
                     "α if deleted": cronbach(rest) if rest.shape[1] > 1 else float("nan")})
    print(pd.DataFrame(rows).round(3).to_string(index=False))
    weak = [r["item"] for r in rows if r["corrected item-total r"] < 0.30]
    if weak:
        note(f"Items with corrected item-total r < .30 (review): {', '.join(weak)}",
             f"فقرات معامل ارتباطها المصحح بالمجموع < 0.30 (تُراجع): {'، '.join(weak)}")
    note("Thresholds: α ≥ .70 acceptable, ≥ .80 good. For ω, run a factor model (e.g. R psych::omega).",
         "المعيار: α ≥ 0.70 مقبول، ≥ 0.80 جيد. لحساب ω يلزم نموذج عاملي.")


def normality(df, a):
    head("Normality (Shapiro–Wilk)", "اعتدالية التوزيع (شابيرو–ويلك)")
    sets = groups(df, a.dv, a.group) if a.group else {"all": num(df, a.dv).dropna().values}
    for k, x in sets.items():
        if len(x) < 3:
            continue
        w, p = stats.shapiro(x)
        print(f"  {k}: n = {len(x)}, W = {f2(w, 3, False)}, {fp(p)}")
    note("With n > 50 per group, Shapiro–Wilk flags trivial deviations; also inspect skew/kurtosis and Q–Q plots.",
         "مع n > 50 لكل مجموعة يكون الاختبار شديد الحساسية؛ يُراجع الالتواء والتفلطح ومخطط Q–Q.")


def cohen_d(x, y):
    nx, ny = len(x), len(y)
    sp = math.sqrt(((nx - 1) * np.var(x, ddof=1) + (ny - 1) * np.var(y, ddof=1)) / (nx + ny - 2))
    d = (np.mean(x) - np.mean(y)) / sp
    g = d * (1 - 3 / (4 * (nx + ny) - 9))
    return d, g


def ttest(df, a):
    gs = groups(df, a.dv, a.group)
    if len(gs) != 2:
        sys.exit(f"Need exactly 2 groups, found {len(gs)}: {list(gs)}")
    (n1, x), (n2, y) = gs.items()
    lev = stats.levene(x, y, center="median")
    welch = lev.pvalue < .05
    t = stats.ttest_ind(x, y, equal_var=not welch)
    ci = t.confidence_interval(0.95)
    d, g = cohen_d(x, y)
    head("Independent-samples t test", "اختبار (ت) لعينتين مستقلتين")
    for k, v in gs.items():
        print(f"  {k}: n = {len(v)}, M = {f2(np.mean(v))}, SD = {f2(np.std(v, ddof=1))}")
    print(f"  Levene (median): F = {f2(lev.statistic)}, {fp(lev.pvalue)} → "
          + ("Welch's t used" if welch else "equal variances assumed"))
    df_ = t.df
    dfs = f2(df_) if welch else str(int(round(df_)))
    apa = join([f"t({dfs}) = {f2(t.statistic)}", fp(t.pvalue), f"d = {f2(d)}",
                f"95% CI [{f2(ci.low)}, {f2(ci.high)}]"])
    print(f"  APA: {apa}")
    note(f"Hedges' g = {f2(g)}; effect is {d_label(d)}. Mean difference = {f2(np.mean(x) - np.mean(y))} ({n1} − {n2}).",
         f"حجم الأثر {d_label(d)} (g = {f2(g)})؛ فرق المتوسطين = {f2(np.mean(x) - np.mean(y))} ({n1} − {n2}).")


def paired(df, a):
    d = pd.DataFrame({"pre": num(df, a.pre), "post": num(df, a.post)}).dropna()
    diff = d["post"] - d["pre"]
    t = stats.ttest_rel(d["post"], d["pre"])
    ci = t.confidence_interval(0.95)
    dz = diff.mean() / diff.std(ddof=1)
    head("Paired-samples t test", "اختبار (ت) لعينتين مترابطتين")
    print(f"  {a.pre}: M = {f2(d['pre'].mean())}, SD = {f2(d['pre'].std(ddof=1))}; "
          f"{a.post}: M = {f2(d['post'].mean())}, SD = {f2(d['post'].std(ddof=1))}; N = {len(d)}")
    sw = stats.shapiro(diff) if len(diff) >= 3 else None
    if sw:
        print(f"  Normality of differences: W = {f2(sw.statistic, 3, False)}, {fp(sw.pvalue)}"
              + ("  → consider Wilcoxon" if sw.pvalue < .05 and len(diff) < 50 else ""))
    print("  APA: " + join([f"t({len(d) - 1}) = {f2(t.statistic)}", fp(t.pvalue), f"dz = {f2(dz)}",
                            f"95% CI [{f2(ci.low)}, {f2(ci.high)}]"]))
    note(f"Effect is {d_label(dz)}.", f"حجم الأثر {d_label(dz)}.")


def welch_anova(gs):
    k = len(gs)
    n = np.array([len(v) for v in gs])
    m = np.array([np.mean(v) for v in gs])
    s2 = np.array([np.var(v, ddof=1) for v in gs])
    w = n / s2
    mw = (w * m).sum() / w.sum()
    a_ = (w * (m - mw) ** 2).sum() / (k - 1)
    lam = (((1 - w / w.sum()) ** 2) / (n - 1)).sum()
    b = 1 + 2 * (k - 2) / (k ** 2 - 1) * lam
    F = a_ / b
    df2 = (k ** 2 - 1) / (3 * lam)
    return F, k - 1, df2, stats.f.sf(F, k - 1, df2)


def anova(df, a):
    gs = groups(df, a.dv, a.group)
    if len(gs) < 2:
        sys.exit("Need at least 2 groups.")
    vals = list(gs.values())
    allv = np.concatenate(vals)
    N, k = len(allv), len(vals)
    gm = allv.mean()
    ssb = sum(len(v) * (np.mean(v) - gm) ** 2 for v in vals)
    ssw = sum(((v - np.mean(v)) ** 2).sum() for v in vals)
    sst = ssb + ssw
    dfb, dfw = k - 1, N - k
    msw = ssw / dfw
    F = (ssb / dfb) / msw
    p = stats.f.sf(F, dfb, dfw)
    eta = ssb / sst
    omega = (ssb - dfb * msw) / (sst + msw)
    lev = stats.levene(*vals, center="median")
    head("One-way ANOVA", "تحليل التباين الأحادي")
    for g_, v in gs.items():
        print(f"  {g_}: n = {len(v)}, M = {f2(np.mean(v))}, SD = {f2(np.std(v, ddof=1))}")
    print(f"  Levene (median): F({dfb}, {dfw}) = {f2(lev.statistic)}, {fp(lev.pvalue)}")
    print(f"  Source table: SSb = {f2(ssb)}, SSw = {f2(ssw)}, MSw = {f2(msw)}")
    print("  APA: " + join([f"F({dfb}, {dfw}) = {f2(F)}", fp(p), f"η² = {f2(eta, 2, False)}",
                            f"ω² = {f2(max(omega, 0), 2, False)}"]))
    if lev.pvalue < .05:
        Fw, d1, d2, pw = welch_anova(vals)
        print("  Variances unequal → Welch: " + join([f"F({d1}, {f2(d2)}) = {f2(Fw)}", fp(pw)]))
    note(f"Effect is {eta_label(eta)}.", f"حجم الأثر {eta_label(eta)}.")
    if p < .05 and k > 2:
        res = stats.tukey_hsd(*vals)
        names = list(gs.keys())
        print("  Tukey HSD:")
        ci = res.confidence_interval(0.95)
        for i, j in itertools.combinations(range(k), 2):
            print(f"    {names[i]} − {names[j]}: diff = {f2(res.statistic[i, j])}, {fp(res.pvalue[i, j])}, "
                  f"95% CI [{f2(ci.low[i, j])}, {f2(ci.high[i, j])}]")
        if lev.pvalue < .05:
            note("Variances unequal: Games–Howell is preferable to Tukey for post hoc tests.",
                 "التباينات غير متجانسة: يُفضَّل Games–Howell للمقارنات البعدية.")


def mannwhitney(df, a):
    gs = groups(df, a.dv, a.group)
    if len(gs) != 2:
        sys.exit("Need exactly 2 groups.")
    (n1, x), (n2, y) = gs.items()
    u = stats.mannwhitneyu(x, y, alternative="two-sided", method="asymptotic")
    N = len(x) + len(y)
    mu, sd = len(x) * len(y) / 2, math.sqrt(len(x) * len(y) * (N + 1) / 12)
    z = (u.statistic - mu) / sd
    r = abs(z) / math.sqrt(N)
    head("Mann–Whitney U", "اختبار مان–ويتني")
    for k_, v in gs.items():
        print(f"  {k_}: n = {len(v)}, Mdn = {f2(np.median(v))}, mean rank = "
              f"{f2(stats.rankdata(np.concatenate([x, y]))[:len(x)].mean() if k_ == n1 else stats.rankdata(np.concatenate([x, y]))[len(x):].mean())}")
    print("  APA: " + join([f"U = {f2(u.statistic, 1)}", f"z = {f2(z)}", fp(u.pvalue), f"r = {f2(r, 2, False)}"]))
    note(f"Effect is {r_label(r)}.", f"حجم الأثر {r_label(r)}.")


def wilcoxon(df, a):
    d = pd.DataFrame({"pre": num(df, a.pre), "post": num(df, a.post)}).dropna()
    w = stats.wilcoxon(d["post"], d["pre"], method="approx")
    z = w.zstatistic if hasattr(w, "zstatistic") else stats.norm.isf(w.pvalue / 2)
    r = abs(z) / math.sqrt(len(d))
    head("Wilcoxon signed-rank", "اختبار ويلكوكسون")
    print(f"  N = {len(d)}, Mdn pre = {f2(d['pre'].median())}, Mdn post = {f2(d['post'].median())}")
    print("  APA: " + join([f"W = {f2(w.statistic, 1)}", f"z = {f2(abs(z))}", fp(w.pvalue), f"r = {f2(r, 2, False)}"]))
    note(f"Effect is {r_label(r)}.", f"حجم الأثر {r_label(r)}.")


def kruskal(df, a):
    gs = groups(df, a.dv, a.group)
    h = stats.kruskal(*gs.values())
    N = sum(len(v) for v in gs.values())
    eps = h.statistic / ((N ** 2 - 1) / (N + 1))
    head("Kruskal–Wallis H", "اختبار كروسكال–والس")
    for k_, v in gs.items():
        print(f"  {k_}: n = {len(v)}, Mdn = {f2(np.median(v))}")
    print("  APA: " + join([f"H({len(gs) - 1}) = {f2(h.statistic)}", fp(h.pvalue), f"ε² = {f2(eps, 2, False)}"]))
    note("Follow up significant results with Dunn's test (Bonferroni/Holm).",
         "تُتبع النتيجة الدالة باختبار Dunn مع تصحيح Bonferroni/Holm.")


def corr(df, a):
    m = pd.DataFrame({c: num(df, c) for c in a.cols})
    head(f"Correlations ({a.method})", f"معاملات الارتباط ({a.method})")
    f = stats.pearsonr if a.method == "pearson" else stats.spearmanr
    sym = "r" if a.method == "pearson" else "rs"
    for x, y in itertools.combinations(a.cols, 2):
        d = m[[x, y]].dropna()
        res = f(d[x], d[y])
        rv, pv = (res.statistic, res.pvalue)
        print(f"  {x} – {y}: " + join([f"{sym}({len(d) - 2}) = {f2(rv, 2, False)}", fp(pv), f"N = {len(d)}"])
              + f"  [{r_label(rv)}]")


def chisq(df, a):
    tab = pd.crosstab(df[a.row], df[a.col])
    chi2, p, dof, exp = stats.chi2_contingency(tab, correction=False)
    n = tab.values.sum()
    v = math.sqrt(chi2 / (n * (min(tab.shape) - 1)))
    low = (exp < 5).mean()
    head("Chi-square test of independence", "اختبار مربع كاي للاستقلال")
    print(tab.to_string())
    print("  APA: " + join([f"χ²({dof}, N = {n}) = {f2(chi2)}", fp(p), f"V = {f2(v, 2, False)}"]))
    if low > 0.2:
        fisher = ""
        if tab.shape == (2, 2):
            fisher = f"; Fisher's exact {fp(stats.fisher_exact(tab.values).pvalue)}"
        note(f"{low:.0%} of expected counts < 5 (> 20%): χ² unreliable{fisher}.",
             f"{low:.0%} من التكرارات المتوقعة أقل من 5: نتيجة χ² غير موثوقة{fisher}.")


def ols(y, X):
    Xc = np.column_stack([np.ones(len(y)), X])
    beta, *_ = np.linalg.lstsq(Xc, y, rcond=None)
    resid = y - Xc @ beta
    n, p = Xc.shape
    sse = (resid ** 2).sum()
    mse = sse / (n - p)
    cov = mse * np.linalg.inv(Xc.T @ Xc)
    se = np.sqrt(np.diag(cov))
    return beta, se, sse, n, p


def regression(df, a):
    d = pd.DataFrame({c: num(df, c) for c in [a.dv] + a.ivs}).dropna()
    y, X = d[a.dv].values, d[a.ivs].values
    beta, se, sse, n, p = ols(y, X)
    sst = ((y - y.mean()) ** 2).sum()
    r2 = 1 - sse / sst
    adj = 1 - (1 - r2) * (n - 1) / (n - p)
    k = p - 1
    F = (r2 / k) / ((1 - r2) / (n - p))
    pF = stats.f.sf(F, k, n - p)
    tvals = beta / se
    pvals = 2 * stats.t.sf(np.abs(tvals), n - p)
    sd_y = y.std(ddof=1)
    head("Multiple linear regression (OLS)", "الانحدار الخطي المتعدد")
    print("  APA model: " + join([f"F({k}, {n - p}) = {f2(F)}", fp(pF), f"R² = {f2(r2, 2, False)}",
                                  f"adj. R² = {f2(adj, 2, False)}", f"N = {n}"]))
    rows = [{"predictor": "(constant)", "B": beta[0], "SE": se[0], "β": np.nan, "t": tvals[0], "p": pvals[0], "VIF": np.nan}]
    for i, c in enumerate(a.ivs, 1):
        others = [o for o in a.ivs if o != c]
        if others:
            _, _, sse_i, _, _ = ols(d[c].values, d[others].values)
            r2_i = 1 - sse_i / ((d[c] - d[c].mean()) ** 2).sum()
            vif = 1 / (1 - r2_i) if r2_i < 1 else float("inf")
        else:
            vif = 1.0
        rows.append({"predictor": c, "B": beta[i], "SE": se[i], "β": beta[i] * d[c].std(ddof=1) / sd_y,
                     "t": tvals[i], "p": pvals[i], "VIF": vif})
    out = pd.DataFrame(rows)
    print(out.round(3).to_string(index=False))
    if (out["VIF"] > 5).any():
        note("VIF > 5: multicollinearity concern.", "VIF > 5: مؤشر على ازدواج خطي.")
    resid = y - np.column_stack([np.ones(n), X]) @ beta
    sw = stats.shapiro(resid) if n <= 5000 else None
    if sw:
        print(f"  Residual normality: W = {f2(sw.statistic, 3, False)}, {fp(sw.pvalue)}")
    dw = (np.diff(resid) ** 2).sum() / (resid ** 2).sum()
    print(f"  Durbin–Watson = {f2(dw)} (≈ 2 indicates independent residuals)")


def ancova(df, a):
    d = pd.DataFrame({"y": num(df, a.dv), "cov": num(df, a.covariate), "g": df[a.group]}).dropna()
    levels = sorted(d["g"].unique(), key=str)
    dummies = np.column_stack([(d["g"] == l).astype(float) for l in levels[1:]])
    y, cov = d["y"].values, d["cov"].values
    full_X = np.column_stack([cov, dummies])
    _, _, sse_full, n, p_full = ols(y, full_X)
    _, _, sse_red, _, _ = ols(y, cov.reshape(-1, 1))
    df1, df2 = len(levels) - 1, n - p_full
    F = ((sse_red - sse_full) / df1) / (sse_full / df2)
    pv = stats.f.sf(F, df1, df2)
    peta = (sse_red - sse_full) / ((sse_red - sse_full) + sse_full)
    inter = dummies * cov.reshape(-1, 1)
    _, _, sse_int, _, p_int = ols(y, np.column_stack([full_X, inter]))
    Fi = ((sse_full - sse_int) / df1) / (sse_int / (n - p_int))
    pi = stats.f.sf(Fi, df1, n - p_int)
    beta, *_ = ols(y, full_X)
    cm = cov.mean()
    head("ANCOVA (one covariate)", "تحليل التباين المصاحب")
    print(f"  Homogeneity of regression slopes: F({df1}, {n - p_int}) = {f2(Fi)}, {fp(pi)}"
          + ("  → VIOLATED: interpret with caution / use Johnson–Neyman" if pi < .05 else "  → assumption met"))
    print("  Group effect: " + join([f"F({df1}, {df2}) = {f2(F)}", fp(pv), f"partial η² = {f2(peta, 2, False)}"]))
    print("  Adjusted means (at covariate mean = " + f2(cm) + "):")
    for i, l in enumerate(levels):
        adj = beta[0] + beta[1] * cm + (beta[1 + i] if i > 0 else 0)
        raw = d.loc[d["g"] == l, "y"]
        print(f"    {l}: n = {len(raw)}, observed M = {f2(raw.mean())}, adjusted M = {f2(adj)}")
    note(f"Effect is {eta_label(peta)}.", f"حجم الأثر {eta_label(peta)}.")


# ---------------------------------------------------------------- cli

def main():
    global LANG
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("file")
    ap.add_argument("command", choices=["describe", "reliability", "normality", "ttest", "paired", "anova",
                                        "mannwhitney", "wilcoxon", "kruskal", "corr", "chisq", "regression", "ancova"])
    ap.add_argument("--cols", nargs="+")
    ap.add_argument("--dv"); ap.add_argument("--group"); ap.add_argument("--pre"); ap.add_argument("--post")
    ap.add_argument("--ivs", nargs="+"); ap.add_argument("--covariate")
    ap.add_argument("--row"); ap.add_argument("--col")
    ap.add_argument("--method", choices=["pearson", "spearman"], default="pearson")
    ap.add_argument("--likert5", action="store_true")
    ap.add_argument("--lang", choices=["en", "ar"], default="en")
    ap.add_argument("--sheet")
    a = ap.parse_args()
    LANG = a.lang
    df = load(a.file, a.sheet)
    print(f"File: {a.file} — {len(df)} rows, {df.shape[1]} columns")
    globals()[a.command](df, a)


if __name__ == "__main__":
    main()
