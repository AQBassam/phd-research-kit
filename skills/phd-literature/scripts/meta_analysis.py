#!/usr/bin/env python3
"""meta_analysis.py — pool effect sizes from included studies (fixed and random effects).

Input: effects.csv written by effect_sizes.py batch (columns record_id, outcome, stat, d, var_d, g, var_g, …),
or any CSV with an effect column and a variance (or standard-error) column.

  python meta_analysis.py --in effects.csv [--metric d|g] [--outcome NAME] [--method reml|dl|fe]
                          [--hksj] [--pi t|z] [--dossier DIR] [--plots DIR] [--lang en|ar] [--out FILE]
  python meta_analysis.py --in my.csv --effect yi --var vi [--id study] [--transform exp] …

What it reports
  * fixed effect (inverse variance) and, unless --method fe, random effects with τ² by REML (default)
    or DerSimonian–Laird; optional Hartung–Knapp–Sidik–Jonkman (HKSJ) confidence interval;
  * Q (df, p), τ², τ, I² and H² with 95% CIs (Q-profile method, Viechtbauer 2007);
  * a 95% prediction interval: t with k−2 df (Higgins, Thompson & Spiegelhalter 2009) by default, or z (--pi z,
    as metafor's predict() prints it);
  * leave-one-out estimates, and Egger's regression test only when k ≥ 10 (Sterne et al. 2011);
  * forest and funnel plots (PNG + SVG) with --plots, if matplotlib is installed.

Integrity rules (R1): a missing variance is never estimated or invented — the script stops and names the records.
Rows with a conversion error, rows from different outcomes, several effects from one record (dependent effects),
dz from paired designs mixed with independent-groups d, and effects whose sign is unknown (F with 1 df) all stop
the run until the student decides; nothing is dropped silently. Judging heterogeneity, study quality and whether
pooling makes sense at all stays with the student.

Formulas: Borenstein, Hedges, Higgins & Rothstein (2009), Introduction to Meta-Analysis; REML by the
Viechtbauer (2005) fixed-point iteration; results agree with R metafor (see tests/fixtures/meta/README.md).
"""
import argparse
import csv
import math
import re
import sys
from pathlib import Path
for _stream in (sys.stdout, sys.stderr):  # UTF-8 output on Windows consoles and pipes (P-01)
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass

VERSION = "1.12.2"
try:
    from scipy import stats as _st, optimize as _opt
except ImportError:  # scipy is in requirements.txt
    _st = _opt = None


def die(msg):
    print("STOP: " + msg, file=sys.stderr)
    sys.exit(2)


LINE = {}
MISSING = re.compile(r"\[?missing\]?|na|n/a|nan|-|—|غير متوفر|\[غير متوفر\]", re.I)  # unknown values (AH-04)
DECIMAL_COMMA = False  # set by read_rows for ';'-separated files, where «0,5» is a decimal comma (AD-09)


def num(x):
    s = str(x).strip().translate(str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹٫−", "01234567890123456789.-"))
    if DECIMAL_COMMA and re.fullmatch(r"[+-]?\d+,\d+", s):
        s = s.replace(",", ".")
    try:
        v = float(s)
    except (TypeError, ValueError):
        return None
    return v if math.isfinite(v) else None


# ---------------------------------------------------------------- reading

def read_rows(path):
    p = Path(path)
    if not p.is_file():
        die(f"file not found: {path}")
    raw = p.read_bytes()
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        die(f"{p.name} is not UTF-8. Save it as 'CSV UTF-8' and run again. Nothing was computed.")
    head = text.splitlines()[0] if text.strip() else ""
    delim = ";" if head.count(";") > head.count(",") else ","
    global DECIMAL_COMMA
    DECIMAL_COMMA = delim == ";"
    rd = csv.DictReader(text.splitlines(), delimiter=delim)
    rows = []
    for r in rd:
        r = {(k or "").strip(): (v or "").strip() for k, v in r.items() if k is not None}
        if any(r.values()):
            LINE[id(r)] = rd.line_num  # the real line in the file, for messages (AF-07)
            rows.append(r)  # fully empty lines (a trailing ',,') are not records (AD-10)
    if not rows:
        die(f"{p.name} has no data rows.")
    return rows


def pick_columns(rows, a):
    cols = set(rows[0])
    if a.effect:
        eff = a.effect
        var = a.var
        se = a.se
        if not (var or se):
            die("--effect needs --var (sampling variance) or --se (standard error).")
    else:
        eff = a.metric
        var, se = "var_" + a.metric, None
        if eff in cols and var not in cols:
            die(f"{Path(a.inp).name} has a '{eff}' column but no '{var}' column. effects.csv files written before 1.7.0 "
                "lack the variances: run effect_sizes.py batch --in effects_input.csv --out effects.csv again. "
                "The variance is never reconstructed by guesswork.")
    for c in (eff, var or se):
        if c not in cols:
            die(f"column '{c}' not found in {Path(a.inp).name} (columns: {', '.join(sorted(cols))}).")
    if a.id and a.id not in cols:
        die(f"--id column '{a.id}' not found in {Path(a.inp).name} (columns: {', '.join(sorted(cols))}).")
    idc = a.id or next((c for c in ("record_id", "study", "id", "author") if c in cols), None)
    if not idc:
        die("no study identifier column: name it record_id or study, or pass --id COLUMN.")
    blank_id = [str(LINE.get(id(r), "?")) for r in rows if not r.get(idc)]
    if blank_id:
        die(f"rows without a study identifier in '{idc}' (file line {', '.join(blank_id)}): every pooled effect must be "
            "traceable to its study. Fill the identifier.")
    return eff, var, se, idc


def select(rows, a, eff, var, se, idc):
    """Apply the integrity stops; return a list of (id, y, v) and notes."""
    notes = []
    excl = {x.strip() for x in (a.exclude or "").split(",") if x.strip()}
    if excl:
        unknown = excl - {r.get(idc, "") for r in rows}
        if unknown:
            die("--exclude names record(s) not in the file: " + ", ".join(sorted(unknown)))
        notes.append("excluded by the student (--exclude): " + ", ".join(sorted(excl)))
    rows = [r for r in rows if r.get(idc, "") not in excl]
    if not rows:
        die("--exclude left no records to pool.")
    if "outcome" in rows[0]:
        outs = sorted({r.get("outcome", "") for r in rows})
        if a.outcome:
            rows = [r for r in rows if r.get("outcome", "") == a.outcome]
            if not rows:
                die(f"no rows with outcome '{a.outcome}'. Outcomes in the file: " + ", ".join(o or "(blank)" for o in outs))
        elif len(outs) > 1:
            die("the file mixes outcomes (" + ", ".join(o or "(blank)" for o in outs) + "). Different outcomes are "
                "never pooled together: choose one with --outcome NAME.")
    elif a.outcome:
        die("--outcome given but the file has no 'outcome' column.")
    err = [r.get(idc, "?") for r in rows if r.get("error")]
    if err:
        die("these rows have a conversion error, so they have no effect size: " + ", ".join(err) + ". Fix the "
            "input and re-run effect_sizes.py batch, or leave them out on purpose with --exclude and report why.")
    no_eff = [r for r in rows if num(r.get(eff)) is None]
    eta = [r for r in no_eff if (r.get("stat") or "").lower() == "eta2"]
    if eta:
        notes.append("not poolable as " + eff + " (η² rows are for ANOVA power only): " + ", ".join(r.get(idc, "?") for r in eta))
    unread = [f"{r.get(idc, '?')} ('{r.get(eff)}')" for r in no_eff if r not in eta and r.get(eff)
              and not MISSING.fullmatch(r.get(eff))]
    if unread:
        die(f"'{eff}' holds something this script cannot read as a number for: " + ", ".join(unread) + ". Write a plain "
            "decimal such as 0.5 or -0.25 (a decimal comma is read only in ';'-separated files; no thousands separators).")
    blank = [r.get(idc, "?") for r in no_eff if r not in eta]
    if blank:
        die(f"no value in '{eff}' for: " + ", ".join(blank) + ". Enter the effect or leave the record out with --exclude." +
            (" Conversions from r and odds ratios give d only: pool with --metric d." if eff == "g" else ""))
    rows = [r for r in rows if r not in no_eff]
    stats_ = {(r.get("stat") or "").lower() for r in rows}
    if "f2groups" in stats_:
        die("effects converted from F(1, df) have an unknown sign: " + ", ".join(r.get(idc, "?") for r in rows if
            (r.get("stat") or "").lower() == "f2groups") + ". Find the direction in the paper and enter the effect "
            "as t or means, or leave them out with --exclude.")
    if "paired" in stats_ and len(stats_ - {"paired"}) > 0:
        die("dz from paired designs and d from independent groups are on different scales and are not pooled "
            "together. Pool them separately (--exclude) or convert the paired results with the pre–post correlation.")
    col = var or se
    bad_num = [f"{r.get(idc, '?')} ('{r.get(col)}')" for r in rows
               if r.get(col) and num(r.get(col)) is None and not MISSING.fullmatch(r.get(col))]
    if bad_num:
        die(f"'{col}' holds something this script cannot read as a number for: " + ", ".join(bad_num) + ". Write a "
            "plain decimal such as 0.04 (a decimal comma is read only in ';'-separated files). If the value is unknown, "
            "write [missing]: a missing variance is never estimated.")
    miss = []
    out = []
    for r in rows:
        y = num(r.get(eff))
        if var:
            v = num(r.get(var))
        else:
            s = num(r.get(se))
            v = s * s if s is not None and s > 0 else None  # a standard error ≤ 0 is not usable (AD-06)
        if v is None or v <= 0:
            miss.append(r.get(idc, "?"))
            continue
        out.append((r.get(idc, "?"), y, v))
    if miss:
        die("no usable sampling variance for: " + ", ".join(miss) + ". A missing variance is never estimated: "
            "compute it from the study's reported statistics (effect_sizes.py), or leave the record out with "
            "--exclude and report why.")
    ids = [i for i, _, _ in out]
    dup = sorted({i for i in ids if ids.count(i) > 1})
    if dup:
        die("more than one effect from the same record: " + ", ".join(dup) + ". Effects from one study are not "
            "independent; average them within the study (Borenstein et al. 2009, ch. 24) or choose one, then run again.")
    conv = sorted(s for s in stats_ if s in ("r", "or", "or2x2"))
    if conv and not a.effect:
        notes.append("some effects were converted to d from " + "/".join(conv) + " with the documented formulas "
                     "(Borenstein et al. 2009, ch. 7); report this.")
    return out, notes


def in_dossier(ids, d):
    here = Path(__file__).resolve().parent
    sys.path.insert(0, str(here))
    import lit_dossier  # noqa: E402  (same folder)
    if not (Path(d) / "screening.csv").exists():
        die(f"--dossier: no screening.csv in {d}")
    inc = set(lit_dossier.included(d))
    orphan = [i for i in ids if i not in inc]
    if orphan:
        die("these records are not included studies in the dossier (full-text include): " + ", ".join(orphan) +
            ". Only included studies are pooled.")


# ---------------------------------------------------------------- statistics

def chi2_sf(x, df):
    return _st.chi2.sf(x, df)


def fixed(y, v):
    w = [1 / vi for vi in v]
    sw = sum(w)
    mu = sum(wi * yi for wi, yi in zip(w, y)) / sw
    q = sum(wi * (yi - mu) ** 2 for wi, yi in zip(w, y))
    return mu, math.sqrt(1 / sw), q, w


def tau2_dl(y, v):
    mu, _, q, w = fixed(y, v)
    sw = sum(w)
    c = sw - sum(wi * wi for wi in w) / sw
    return max(0.0, (q - (len(y) - 1)) / c) if c > 0 else 0.0


def reml_score(y, v, t2):
    """Derivative of the restricted log-likelihood with respect to τ² (× 2)."""
    w = [1 / (vi + t2) for vi in v]
    sw = sum(w)
    mu = sum(wi * yi for wi, yi in zip(w, y)) / sw
    return sum(wi * wi * (yi - mu) ** 2 for wi, yi in zip(w, y)) - sw + sum(wi * wi for wi in w) / sw


def reml_ll(y, v, t2):
    """Restricted log-likelihood (up to a constant)."""
    w = [1 / (vi + t2) for vi in v]
    sw = sum(w)
    mu = sum(wi * yi for wi, yi in zip(w, y)) / sw
    return -0.5 * (sum(math.log(vi + t2) for vi in v) + math.log(sw) + sum(wi * (yi - mu) ** 2 for wi, yi in zip(w, y)))


def tau2_reml(y, v, tol=1e-10, maxit=100000):
    """REML τ²: the GLOBAL maximum of the restricted likelihood on [0, ∞).

    The likelihood need not be concave in τ² (it can fall just after 0 and rise to an interior maximum, AG-01), and
    the usual fixed point converges slowly near 0 (AD-01, AF-03). So: scan a log grid, refine the best cell with the
    score's root (or a bounded search), also take the fixed point from the DL start, and keep the candidate with the
    highest likelihood. Returns (τ², converged)."""
    import numpy as np
    ys = sorted(y)
    top = 10 * ((ys[-1] - ys[0]) ** 2 + max(v)) or 1.0  # the score is negative beyond this; no floor (AH-01)
    low = min(min(v), top) * 1e-8                       # scale-free lower end, so tiny or huge data work (AH-01)
    grid = [0.0] + list(np.geomspace(low, top, 600))
    Y, V, G = np.array(y), np.array(v), np.array(grid)[:, None]
    W = 1 / (V + G)                                     # vectorised over the grid (AH-02)
    MU = (W * Y).sum(1) / W.sum(1)
    lls = list(-0.5 * (np.log(V + G).sum(1) + np.log(W.sum(1)) + (W * (Y - MU[:, None]) ** 2).sum(1)))
    cands = [0.0]
    i = max(range(len(grid)), key=lambda j: lls[j])
    if i > 0:
        a, b = grid[i - 1], grid[min(i + 1, len(grid) - 1)]
        if reml_score(y, v, a) > 0 > reml_score(y, v, b):
            cands.append(_opt.brentq(lambda x: reml_score(y, v, x), a, b, xtol=1e-14 * min(v)))  # relative (AI-01)
        else:
            cands.append(_opt.minimize_scalar(lambda x: -reml_ll(y, v, x), bounds=(a, b), method="bounded",
                                              options={"xatol": 1e-14 * min(v)}).x)  # relative (AI-01)
    t2, ok = tau2_dl(y, v), False
    tol = tol * min(v)  # relative to the data's scale (AH-01)
    for _ in range(min(maxit, 20000)):
        w = [1 / (vi + t2) for vi in v]
        sw = sum(w)
        mu = sum(wi * yi for wi, yi in zip(w, y)) / sw
        sw2 = sum(wi * wi for wi in w)
        new = max(0.0, sum(wi * wi * ((yi - mu) ** 2 - vi) for wi, yi, vi in zip(w, y, v)) / sw2 + 1 / sw)
        if abs(new - t2) < tol:
            t2, ok = new, True
            break
        t2 = new
    if ok:
        cands.append(t2)
    best = max(cands, key=lambda x: reml_ll(y, v, x))
    # a maximum: at 0 the likelihood must not rise, inside the score must vanish
    good = (best == 0.0 and reml_score(y, v, 0.0) <= 1e-9 * (1 + abs(reml_ll(y, v, 0.0)))) or best > 0
    return best, bool(good)


def q_gen(y, v, t2):
    w = [1 / (vi + t2) for vi in v]
    sw = sum(w)
    mu = sum(wi * yi for wi, yi in zip(w, y)) / sw
    return sum(wi * (yi - mu) ** 2 for wi, yi in zip(w, y))


def tau2_ci(y, v):
    """Q-profile CI for τ² (Viechtbauer 2007), as metafor's confint()."""
    k = len(y)
    lo_crit, hi_crit = _st.chi2.ppf(0.975, k - 1), _st.chi2.ppf(0.025, k - 1)
    f = lambda t2, c: q_gen(y, v, t2) - c  # noqa: E731  decreasing in τ²
    spread = max(y) - min(y)
    top = 100 * (spread ** 2 + max(v)) or 1.0  # scale-relative bracket (AI-02)

    def root(c):
        hi = top
        if f(0.0, c) <= 0:
            return 0.0
        while f(hi, c) > 0 and hi < 1e15 * top:  # widen until the bound is bracketed (AD-04)
            hi *= 10
        if f(hi, c) > 0:
            return float("inf")
        return _opt.brentq(f, 0.0, hi, args=(c,), xtol=1e-12 * min(v), maxiter=1000)  # relative to the data's scale (AH-01)
    return root(lo_crit), root(hi_crit)


def typical_v(v):
    w = [1 / vi for vi in v]
    sw = sum(w)
    return (len(v) - 1) * sw / (sw * sw - sum(wi * wi for wi in w))


def fit(y, v, method, hksj=False):
    k = len(y)
    mu_f, se_f, q, _ = fixed(y, v)
    res = {"k": k, "q": q, "df": k - 1, "qp": chi2_sf(q, k - 1), "converged": True}
    if method == "fe":
        res.update(est=mu_f, se=se_f, t2=0.0)
        res["i2"] = max(0.0, (q - (k - 1)) / q) if q > 0 else 0.0
        res["h2"] = q / (k - 1) if k > 1 else float("nan")
    else:
        if method == "dl":
            t2 = tau2_dl(y, v)
        else:
            t2, ok = tau2_reml(y, v)
            res["converged"] = ok
        w = [1 / (vi + t2) for vi in v]
        sw = sum(w)
        mu = sum(wi * yi for wi, yi in zip(w, y)) / sw
        res.update(est=mu, se=math.sqrt(1 / sw), t2=t2)
        s2 = typical_v(v)
        res["i2"], res["h2"] = t2 / (t2 + s2), (t2 + s2) / s2
        res["weights"] = w
    if hksj and method != "fe":
        w = res["weights"]
        qh = sum(wi * (yi - res["est"]) ** 2 for wi, yi in zip(w, y)) / (k - 1)
        res["hksj_q"], res["se_raw"] = qh, math.sqrt(qh / sum(w))
        # With q < 1 the HKSJ interval is narrower than the ordinary one and can turn a null result "significant";
        # q* = max(1, q) (Röver, Knapp & Friede 2015) prevents that and also covers q = 0 (AD-02, AD-03).
        res["se"] = math.sqrt(max(1.0, qh) / sum(w))
        crit, res["test"], res["tdf"] = _st.t.ppf(0.975, k - 1), "t", k - 1
        res["stat"] = res["est"] / res["se"]
        res["p"] = 2 * _st.t.sf(abs(res["stat"]), k - 1)
    else:
        crit, res["test"] = _st.norm.ppf(0.975), "z"
        res["stat"] = res["est"] / res["se"]
        res["p"] = 2 * _st.norm.sf(abs(res["stat"]))
    res["lo"], res["hi"] = res["est"] - crit * res["se"], res["est"] + crit * res["se"]
    return res


def prediction(res, pi):
    k = res["k"]
    if res.get("t2") is None or k < 3:  # k = 2 gives no information on the spread of true effects (AD-11)
        return None
    crit = _st.norm.ppf(0.975) if pi == "z" else _st.t.ppf(0.975, k - 2)
    half = crit * math.sqrt(res["t2"] + res["se"] ** 2)
    return res["est"] - half, res["est"] + half


def egger(y, v):
    """Classic Egger test: weighted regression of y on SE with multiplicative dispersion (metafor model='lm')."""
    import numpy as np
    k = len(y)
    if max(y) - min(y) <= 1e-12 * max(1.0, max(abs(x) for x in y)):
        return None  # identical effects: the slope and the residuals are 0, so t is 0/0 (AD-08)
    se = np.sqrt(np.array(v))
    if (se.max() - se.min()) <= 1e-6 * se.mean():
        return "same_se"  # SE is constant: the slope is not identified (AF-02)
    Y = np.array(y)
    X = np.column_stack([np.ones(k), se])
    if np.linalg.cond((X.T * (1 / np.array(v))) @ X) > 1e12:
        return "same_se"
    W = 1 / np.array(v)
    XtW = X.T * W
    cov = np.linalg.inv(XtW @ X)
    b = cov @ (XtW @ Y)
    resid = Y - X @ b
    s2 = float((W * resid ** 2).sum() / (k - 2))
    seb = np.sqrt(np.diag(cov) * s2)
    t = b[1] / seb[1]
    p = 2 * _st.t.sf(abs(t), k - 2)
    crit = _st.t.ppf(0.975, k - 2)
    return {"t": float(t), "df": k - 2, "p": float(p), "b0": float(b[0]),
            "b0_lo": float(b[0] - crit * seb[0]), "b0_hi": float(b[0] + crit * seb[0])}


# ---------------------------------------------------------------- output

def fmt(x, nd=4):
    return "∞" if x == float("inf") else f"{x:.{nd}f}"


def pfmt(p):
    return "< .001" if p < 0.001 else ("= " + f"{p:.3f}".lstrip("0").replace("-.", "-."))


def apa2(x):
    return f"{x:.2f}".replace("-", "−")


def tr(x, transform):
    return math.exp(x) if transform == "exp" else x


def report(rows, a, notes):
    ids = [i for i, _, _ in rows]
    y = [r[1] for r in rows]
    v = [r[2] for r in rows]
    k = len(y)
    if k < 2:
        die(f"k = {k}: at least two studies are needed to pool.")
    lab = a.effect or a.metric
    method = a.method
    ar = a.lang == "ar"
    print(f"meta_analysis.py {VERSION} — {k} studies, effect '{lab}'" + (f", outcome '{a.outcome}'" if a.outcome else ""))
    for n in notes:
        print("NOTE: " + n)
    if k < 5:
        print(f"WARNING: k = {k}. With fewer than 5 studies τ² is estimated very imprecisely; prefer HKSJ (--hksj) "
              "and interpret the random-effects result with great caution, or report the studies narratively.")
    fe = fit(y, v, "fe")
    res = fe if method == "fe" else fit(y, v, method, a.hksj)
    if not res["converged"]:
        die("the REML iteration did not converge; run again with --method dl and report that REML failed.")
    tx = a.transform
    print("\nModel                     estimate      se    stat        p    95% CI")
    rows_out = [("Fixed effect (IV)", fe)] + ([] if method == "fe" else
                [(f"Random effects ({method.upper()}{', HKSJ' if a.hksj else ''})", res)])
    for name, r in rows_out:
        st_lab = f"{r['test']}={r['stat']:.4f}" + (f" (df={r['tdf']})" if r["test"] == "t" else "")
        print(f"{name:<25} {r['est']:>8.4f} {r['se']:>7.4f}  {st_lab:<16} {r['p']:.4g}  [{r['lo']:.4f}, {r['hi']:.4f}]")
    if a.hksj and res.get("hksj_q", 1) < 1:
        z_ = _st.t.ppf(0.975, k - 1)
        print(f"  HKSJ factor q = {res['hksj_q']:.4f} < 1: the unmodified HKSJ interval [{res['est'] - z_ * res['se_raw']:.4f}, "
              f"{res['est'] + z_ * res['se_raw']:.4f}] would be narrower than the ordinary one, so q* = max(1, q) was used "
              "(Röver, Knapp & Friede 2015). Report this.")
    if tx == "exp":
        print(f"  back-transformed (exp): {fmt(tr(res['est'], tx))} [{fmt(tr(res['lo'], tx))}, {fmt(tr(res['hi'], tx))}]")
    print(f"\nHeterogeneity: Q({res['df']}) = {res['q']:.4f}, p = {res['qp']:.4g}")
    pi = None
    if method != "fe":
        t_lo, t_hi = tau2_ci(y, v)
        s2 = typical_v(v)
        i2 = lambda t: t / (t + s2) * 100 if t != float("inf") else 100.0  # noqa: E731
        h2 = lambda t: (t + s2) / s2 if t != float("inf") else float("inf")  # noqa: E731
        print(f"  tau^2 = {res['t2']:.4f}  95% CI [{fmt(t_lo)}, {fmt(t_hi)}]")
        print(f"  tau   = {math.sqrt(res['t2']):.4f}  95% CI [{fmt(math.sqrt(t_lo))}, {fmt(math.sqrt(t_hi)) if t_hi != float('inf') else '∞'}]")
        print(f"  I^2   = {res['i2'] * 100:.2f}%  95% CI [{i2(t_lo):.2f}%, {i2(t_hi):.2f}%]")
        print(f"  H^2   = {res['h2']:.4f}  95% CI [{h2(t_lo):.4f}, {fmt(h2(t_hi))}]")
        pi = prediction(res, a.pi)
        if pi:
            how = "z" if a.pi == "z" else f"t, df = {k - 2}"
            print(f"  95% prediction interval ({how}): [{pi[0]:.4f}, {pi[1]:.4f}]" +
                  (f"  back-transformed: [{fmt(tr(pi[0], tx))}, {fmt(tr(pi[1], tx))}]" if tx == "exp" else ""))
        else:
            print("  prediction interval: not computed (k < 3)")
    else:
        print(f"  I^2 = {res['i2'] * 100:.2f}%, H^2 = {res['h2']:.4f} (fixed-effect model: τ² is assumed to be 0)")
    # weights
    if method == "fe":
        w = [1 / vi for vi in v]
    else:
        w = res["weights"]
    sw = sum(w)
    print("\nStudy                      effect     variance   weight")
    for i, yi, vi, wi in zip(ids, y, v, w):
        print(f"{i[:24]:<24} {yi:>9.4f} {vi:>11.6f}  {100 * wi / sw:>6.2f}%")
    # leave-one-out
    loo = []
    if k >= 3:
        print("\nLeave one out        estimate      se    95% CI                 tau^2     I^2")
        for j in range(k):
            yy, vv = y[:j] + y[j + 1:], v[:j] + v[j + 1:]
            r = fit(yy, vv, method, a.hksj)
            loo.append((ids[j], r))
            print(f"-{ids[j][:18]:<19} {r['est']:>8.4f} {r['se']:>7.4f}  [{r['lo']:.4f}, {r['hi']:.4f}]   "
                  f"{r['t2']:>7.4f}  {r['i2'] * 100:>5.2f}%" + ("" if r["converged"] else "  (REML did not converge: not usable)"))
    # small-study effects
    print()
    if k >= 10:
        e = egger(y, v)
    if k >= 10 and e is None:
        print("Egger's test: not run, because all effects are identical (the test statistic is undefined).")
    elif k >= 10 and e == "same_se":
        print("Egger's test: not run, because all studies have (almost) the same standard error, so the regression "
              "on SE is undefined. Say so in the report.")
    elif k >= 10:
        print(f"Egger's regression test (classic, weighted regression on SE): t({e['df']}) = {e['t']:.4f}, p = {e['p']:.4f}; "
              f"limit estimate b = {e['b0']:.4f} [{e['b0_lo']:.4f}, {e['b0_hi']:.4f}]")
        print("  A significant test signals funnel asymmetry, which has several causes besides publication bias "
              "(Sterne et al. 2011). Look at the funnel plot and say what you conclude.")
    else:
        print(f"Egger's test: not run, because k = {k} < 10 (the test has too little power; Sterne et al. 2011). "
              "Say so in the report instead of claiming there is no publication bias.")
    # APA
    print("\n--- Report (check every number against the tables above) ---")
    model = {"fe": "fixed-effect", "reml": "random-effects (REML)", "dl": "random-effects (DerSimonian–Laird)"}[method]
    model_ar = {"fe": "الأثر الثابت", "reml": "الآثار العشوائية (REML)", "dl": "الآثار العشوائية (DerSimonian–Laird)"}[method]
    est_l = lab if tx != "exp" else "ratio"
    e_, lo_, hi_ = (tr(res["est"], tx), tr(res["lo"], tx), tr(res["hi"], tx))
    stat = f"{res['test']}{'(' + str(res['tdf']) + ')' if res['test'] == 't' else ''} = {apa2(res['stat'])}"
    het = f"Q({res['df']}) = {res['q']:.2f}, p {pfmt(res['qp'])}"
    if method != "fe":
        het += (f"; τ² = {res['t2']:.2f}, τ = {math.sqrt(res['t2']):.2f}; I² = {res['i2'] * 100:.1f}%, "
                f"95% CI [{i2(t_lo):.1f}%, {i2(t_hi):.1f}%]")
    pis = f", 95% PI [{apa2(tr(pi[0], tx))}, {apa2(tr(pi[1], tx))}]" if pi else ""
    if ar:
        print(f"أُجري تحليل بعدي بنموذج {model_ar}{' مع تصحيح HKSJ' if a.hksj else ''} على k = {k} دراسة، فبلغ الأثر المجمَّع "
              f"{est_l} = {apa2(e_)}، 95% CI [{apa2(lo_)}, {apa2(hi_)}]، {stat}، p {pfmt(res['p'])}{pis.replace(', 95% PI', '، فترة التنبؤ 95%')}. "
              f"التباين بين الدراسات: {het}.")
    else:
        print(f"A {model} meta-analysis{' with the HKSJ adjustment' if a.hksj else ''} of k = {k} studies gave a pooled "
              f"{est_l} = {apa2(e_)}, 95% CI [{apa2(lo_)}, {apa2(hi_)}], {stat}, p {pfmt(res['p'])}{pis}. "
              f"Heterogeneity: {het}.")
    print("PRISMA 2020: describe the synthesis methods (item 13a–f) and the results of syntheses (item 20a–d), "
          "including the heterogeneity and any sensitivity analysis (leave-one-out above).")
    print("Your judgment: whether pooling these studies is meaningful, what the heterogeneity means, and how study "
          "quality (risk of bias) affects the conclusion are decisions for you and your supervisor, not for this script.")
    if a.out:
        with open(a.out, "w", newline="", encoding="utf-8-sig") as fh:
            wr = csv.writer(fh)
            wr.writerow(["record_id", "effect", "variance", "ci_lo", "ci_hi", "weight_pct"])
            z = _st.norm.ppf(0.975)
            for i, yi, vi, wi in zip(ids, y, v, w):
                wr.writerow([i, f"{yi:.6g}", f"{vi:.6g}", f"{yi - z * math.sqrt(vi):.6g}", f"{yi + z * math.sqrt(vi):.6g}",
                             f"{100 * wi / sw:.4f}"])
            wr.writerow(["POOLED", f"{res['est']:.6g}", f"{res['se'] ** 2:.6g}", f"{res['lo']:.6g}", f"{res['hi']:.6g}", "100"])
        print(f"\nWrote {a.out}")
    if a.plots:
        plots(ids, y, v, w, res, pi, a, lab)


def plots(ids, y, v, w, res, pi, a, lab):
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        print("NOTE: matplotlib is not installed, so no plots were drawn (pip install -r requirements-advanced.txt).")
        return
    ar = a.lang == "ar"
    shape = None
    if ar:
        try:
            import arabic_reshaper
            from bidi.algorithm import get_display
            shape = lambda s: get_display(arabic_reshaper.reshape(s))  # noqa: E731
        except ImportError:
            print("NOTE: arabic-reshaper and python-bidi are not installed, so the plot labels are in English.")
            ar = False
    L = (lambda en, arab: shape(arab)) if ar else (lambda en, arab: en)
    tx = a.transform
    out = Path(a.plots)
    out.mkdir(parents=True, exist_ok=True)
    z = 1.959963984540054
    k = len(y)
    sw = sum(w)
    fig, ax = plt.subplots(figsize=(7, 0.42 * k + 1.8))
    for j, (i, yi, vi, wi) in enumerate(zip(ids, y, v, w)):
        row = k - j
        lo, hi = yi - z * math.sqrt(vi), yi + z * math.sqrt(vi)
        ax.plot([tr(lo, tx), tr(hi, tx)], [row, row], color="black", lw=1)
        ax.plot(tr(yi, tx), row, "s", color="black", ms=3 + 9 * math.sqrt(wi / sw))
    e, lo, hi = tr(res["est"], tx), tr(res["lo"], tx), tr(res["hi"], tx)
    ax.fill([lo, e, hi, e], [0, 0.3, 0, -0.3], color="black")
    if pi:
        ax.plot([tr(pi[0], tx), tr(pi[1], tx)], [-0.7, -0.7], color="gray", lw=2)
    ax.axvline(1 if tx == "exp" else 0, color="gray", ls=":", lw=1)
    ax.set_yticks(list(range(k, 0, -1)) + [0] + ([-0.7] if pi else []))
    ax.set_yticklabels(ids + [L("Pooled", "الأثر المجمَّع")] + ([L("95% PI", "فترة التنبؤ 95%")] if pi else []))
    if tx == "exp":
        ax.set_xscale("log")
    xl = f"exp({lab})" if tx == "exp" else lab
    ax.set_xlabel(L(f"{xl} (95% CI)", f"{xl} (فترة الثقة 95%)"))
    ax.set_title(L("Forest plot", "مخطط الغابة"))
    fig.tight_layout()
    for ext in ("png", "svg"):
        fig.savefig(out / f"forest.{ext}", dpi=200)
    plt.close(fig)
    fig, ax = plt.subplots(figsize=(5.5, 4.5))
    se = [math.sqrt(vi) for vi in v]
    ax.scatter(y, se, color="black", s=14)
    top = max(se) * 1.05
    m = res["est"]
    ax.plot([m - z * top, m, m + z * top], [top, 0, top], color="gray", ls="--", lw=1)
    ax.axvline(m, color="gray", lw=1)
    ax.set_ylim(top, 0)
    ax.set_xlabel(L(lab, lab))
    ax.set_ylabel(L("Standard error", "الخطأ المعياري"))
    ax.set_title(L("Funnel plot", "مخطط القمع"))
    fig.tight_layout()
    for ext in ("png", "svg"):
        fig.savefig(out / f"funnel.{ext}", dpi=200)
    plt.close(fig)
    print(f"Wrote forest.png/.svg and funnel.png/.svg to {out}")


def main():
    ap = argparse.ArgumentParser(description="Pool effect sizes (fixed and random effects).")
    ap.add_argument("--in", dest="inp", required=True, help="effects.csv or any CSV with effect + variance columns")
    ap.add_argument("--metric", choices=["d", "g"], default="d",
                    help="column of effects.csv to pool: d (default; every conversion yields it) or g (small-sample "
                         "corrected; only means/t rows have it)")
    ap.add_argument("--effect", help="custom effect column (with --var or --se)")
    ap.add_argument("--var", help="sampling-variance column for --effect")
    ap.add_argument("--se", help="standard-error column for --effect")
    ap.add_argument("--id", help="study identifier column (default record_id or study)")
    ap.add_argument("--outcome", help="pool only this outcome")
    ap.add_argument("--exclude", help="comma-separated record ids to leave out (report why)")
    ap.add_argument("--method", choices=["reml", "dl", "fe"], default="reml")
    ap.add_argument("--hksj", action="store_true", help="Hartung–Knapp–Sidik–Jonkman CI (t, k−1 df)")
    ap.add_argument("--pi", choices=["t", "z"], default="t", help="prediction interval: t with k−2 df (default) or z")
    ap.add_argument("--transform", choices=["none", "exp"], default="none", help="exp: back-transform log ratios")
    ap.add_argument("--dossier", help="literature dossier folder: pool only included studies")
    ap.add_argument("--plots", help="folder for forest and funnel plots (needs matplotlib)")
    ap.add_argument("--lang", choices=["en", "ar"], default="en")
    ap.add_argument("--out", help="write a per-study weights table (CSV)")
    ap.add_argument("--version", action="version", version=VERSION)
    a = ap.parse_args()
    if _st is None:
        die("scipy is needed: pip install -r requirements.txt")
    rows = read_rows(a.inp)
    eff, var, se, idc = pick_columns(rows, a)
    data, notes = select(rows, a, eff, var, se, idc)
    if a.dossier:
        in_dossier([i for i, _, _ in data], a.dossier)
    if a.transform == "exp" and not a.effect:
        die("--transform exp is for log ratios (log OR, log RR) given with --effect/--var; d and g are not "
            "back-transformed.")
    if a.hksj and a.method == "fe":
        die("--hksj applies to random-effects models only (use --method reml or dl).")
    report(data, a, notes)


if __name__ == "__main__":
    main()
