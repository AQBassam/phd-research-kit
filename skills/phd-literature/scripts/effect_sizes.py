#!/usr/bin/env python3
"""effect_sizes.py — turn statistics reported in prior studies into comparable effect sizes.

Purpose: feed the sample-size calculation (phd-design) with evidence instead of
Cohen's defaults. Formulas follow Borenstein, Hedges, Higgins & Rothstein (2009),
Introduction to Meta-Analysis, ch. 4–7. Every result carries a 95% CI.

Single conversions:
  means     --m1 --sd1 --n1 --m2 --sd2 --n2        independent groups → d, g
  t         --t --n1 --n2                           independent t → d
  paired    --t --n                                 paired / one-sample t → dz
  f2groups  --f --n1 --n2                           F(1, df) comparing two groups → d (sign unknown)
  r         --r --n                                 correlation → r and d
  or        --or --lo --hi  |  --a --b --c --d      odds ratio (with CI or 2×2 counts) → d
  eta2      --eta2                                  η² → Cohen's f (for ANOVA power)

Batch and summary (for the literature dossier):
  batch     --in effects_input.csv --out effects.csv
            columns: record_id,outcome,stat,m1,sd1,n1,m2,sd2,n2,t,n,f,r,or,or_lo,or_hi,a,b,c,d,eta2
            stat ∈ means | t | paired | f2groups | r | or | or2x2 | eta2
  summary   --in effects.csv [--metric d|r] [--outcome NAME]      k, median, IQR, range + a planning value

The summary is a descriptive guide for power planning, not a meta-analysis. To pool the effects, run
meta_analysis.py on effects.csv (it uses the var_d / var_g columns that batch writes since 1.7.0).
"""
import argparse
import csv
import math
import statistics
import sys
for _stream in (sys.stdout, sys.stderr):  # UTF-8 output on Windows consoles and pipes (P-01)
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass

Z = 1.959963984540054


def ci(est, var):
    se = math.sqrt(var)
    return est - Z * se, est + Z * se


def need(**kw):
    miss = [k for k, v in kw.items() if v is None]
    if miss:
        raise ValueError("missing value(s): " + ", ".join(miss))


def check_groups(n1, n2):
    if n1 < 2 or n2 < 2:
        raise ValueError("each group needs n ≥ 2")


def from_means(m1, sd1, n1, m2, sd2, n2):
    need(m1=m1, sd1=sd1, n1=n1, m2=m2, sd2=sd2, n2=n2)
    check_groups(n1, n2)
    if sd1 <= 0 or sd2 <= 0:
        raise ValueError("standard deviations must be > 0")
    sw = math.sqrt(((n1 - 1) * sd1 ** 2 + (n2 - 1) * sd2 ** 2) / (n1 + n2 - 2))
    if sw == 0:
        raise ValueError("pooled SD is 0")
    d = (m1 - m2) / sw
    var = (n1 + n2) / (n1 * n2) + d ** 2 / (2 * (n1 + n2))
    J = 1 - 3 / (4 * (n1 + n2 - 2) - 1)
    return {"d": d, "var_d": var, "g": J * d, "var_g": J ** 2 * var, "n": n1 + n2}


def from_t(t, n1, n2):
    need(t=t, n1=n1, n2=n2)
    check_groups(n1, n2)
    d = t * math.sqrt((n1 + n2) / (n1 * n2))
    var = (n1 + n2) / (n1 * n2) + d ** 2 / (2 * (n1 + n2))
    J = 1 - 3 / (4 * (n1 + n2 - 2) - 1)
    return {"d": d, "var_d": var, "g": J * d, "var_g": J ** 2 * var, "n": n1 + n2}


def from_paired(t, n):
    need(t=t, n=n)
    if n < 2:
        raise ValueError("n must be ≥ 2")
    dz = t / math.sqrt(n)
    var = 1 / n + dz ** 2 / (2 * n)
    return {"d": dz, "var_d": var, "n": n, "note": "dz (standardised by SD of differences); not interchangeable with independent-groups d"}


def from_f2(f, n1, n2):
    need(f=f, n1=n1, n2=n2)
    if f < 0:
        raise ValueError("F must be ≥ 0")
    out = from_t(math.sqrt(f), n1, n2)
    out["note"] = "sign unknown from F: direction must be taken from the study's means"
    return out


def from_r(r, n):
    need(r=r, n=n)
    if not -1 < r < 1:
        raise ValueError("r must be between -1 and 1")
    var_r = (1 - r ** 2) ** 2 / (n - 1)
    d = 2 * r / math.sqrt(1 - r ** 2)
    var_d = 4 * var_r / (1 - r ** 2) ** 3
    z = math.atanh(r)
    zlo, zhi = z - Z / math.sqrt(n - 3), z + Z / math.sqrt(n - 3)
    return {"r": r, "r_lo": math.tanh(zlo), "r_hi": math.tanh(zhi), "d": d, "var_d": var_d, "n": n}


def from_or(or_=None, lo=None, hi=None, a=None, b=None, c=None, d=None):
    if a is not None or b is not None or c is not None or d is not None:
        need(a=a, b=b, c=c, d=d)
        if min(a, b, c, d) < 0:
            raise ValueError("cell counts must be ≥ 0")
        if min(a, b, c, d) == 0:
            a, b, c, d = a + .5, b + .5, c + .5, d + .5  # Haldane correction
        or_ = (a * d) / (b * c)
        var_lor = 1 / a + 1 / b + 1 / c + 1 / d
        n = a + b + c + d
    else:
        if lo is None or hi is None:
            raise ValueError("an odds ratio needs its 95% CI (--lo --hi) or 2×2 counts")
        need(odds_ratio=or_)
        if not (0 < lo < or_ < hi):
            raise ValueError("need 0 < lower CI < OR < upper CI (check the bounds are not reversed)")
        var_lor = ((math.log(hi) - math.log(lo)) / (2 * Z)) ** 2
        n = None
    if or_ is None or or_ <= 0:
        raise ValueError("the odds ratio must be > 0")
    lor = math.log(or_)
    dd = lor * math.sqrt(3) / math.pi
    return {"or": or_, "d": dd, "var_d": var_lor * 3 / math.pi ** 2, "n": n}


def from_eta2(eta2):
    need(eta2=eta2)
    if not 0 <= eta2 < 1:
        raise ValueError("η² must be in [0, 1)")
    return {"f": math.sqrt(eta2 / (1 - eta2)), "eta2": eta2}


def d_to_r(d, n1=None, n2=None):
    a = (n1 + n2) ** 2 / (n1 * n2) if n1 and n2 else 4
    return d / math.sqrt(d ** 2 + a)


def show(res):
    for k in ("d", "g"):
        if k in res:
            lo, hi = ci(res[k], res[f"var_{k}"])
            print(f"  {k} = {res[k]:.3f}, 95% CI [{lo:.3f}, {hi:.3f}], var = {res[f'var_{k}']:.4f}")
    if "r" in res:
        print(f"  r = {res['r']:.3f}, 95% CI [{res['r_lo']:.3f}, {res['r_hi']:.3f}]")
    if "or" in res:
        print(f"  OR = {res['or']:.3f}")
    if "f" in res:
        print(f"  Cohen's f = {res['f']:.3f} (from η² = {res['eta2']:.3f})")
    if res.get("note"):
        print(f"  Note: {res['note']}")


def fnum(row, k):
    v = (row.get(k) or "").strip().translate(str.maketrans("٠١٢٣٤٥٦٧٨٩٫", "0123456789."))
    return float(v) if v else None


def convert_row(row):
    s = (row.get("stat") or "").strip().lower()
    g = lambda k: fnum(row, k)
    if s == "means":
        return from_means(g("m1"), g("sd1"), g("n1"), g("m2"), g("sd2"), g("n2"))
    if s == "t":
        return from_t(g("t"), g("n1"), g("n2"))
    if s == "paired":
        return from_paired(g("t"), g("n"))
    if s == "f2groups":
        return from_f2(g("f"), g("n1"), g("n2"))
    if s == "r":
        return from_r(g("r"), g("n"))
    if s == "or":
        return from_or(g("or"), g("or_lo"), g("or_hi"))
    if s == "or2x2":
        return from_or(a=g("a"), b=g("b"), c=g("c"), d=g("d"))
    if s == "eta2":
        return from_eta2(g("eta2"))
    raise ValueError(f"unknown stat '{s}'")


def cmd_batch(a):
    rows = list(csv.DictReader(open(a.inp, encoding="utf-8-sig")))
    out_cols = ["record_id", "outcome", "stat", "d", "d_lo", "d_hi", "var_d", "g", "var_g", "r", "f", "n", "note", "error"]
    ok = bad = 0
    with open(a.out, "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.DictWriter(fh, fieldnames=out_cols)
        w.writeheader()
        for row in rows:
            rec = {"record_id": row.get("record_id", ""), "outcome": row.get("outcome", ""), "stat": row.get("stat", "")}
            try:
                res = convert_row(row)
                if "d" in res:
                    lo, hi = ci(res["d"], res["var_d"])
                    rec.update(d=f"{res['d']:.4f}", d_lo=f"{lo:.4f}", d_hi=f"{hi:.4f}", var_d=f"{res['var_d']:.8g}")
                    n = res.get("n")
                    rec["r"] = f"{res['r']:.4f}" if "r" in res else (f"{d_to_r(res['d']):.4f}" if res['d'] is not None else "")
                if "g" in res:
                    rec["g"] = f"{res['g']:.4f}"
                    rec["var_g"] = f"{res['var_g']:.8g}"
                if "f" in res:
                    rec["f"] = f"{res['f']:.4f}"
                rec["n"] = "" if res.get("n") is None else f"{res['n']:g}"
                rec["note"] = res.get("note", "")
                ok += 1
            except TypeError:
                rec["error"] = "cannot convert: a required value is missing for this stat"
                bad += 1
                w.writerow(rec)
                continue
            except (ValueError, ZeroDivisionError) as e:
                rec["error"] = f"cannot convert: {e}"
                bad += 1
            w.writerow(rec)
    print(f"{ok} converted, {bad} not converted (see 'error' column). Written: {a.out}")


def cmd_summary(a):
    rows = list(csv.DictReader(open(a.inp, encoding="utf-8-sig")))
    col = a.metric
    if a.outcome:
        rows = [r for r in rows if (r.get("outcome") or "").strip() == a.outcome]
        print(f"Outcome: {a.outcome}")
    else:
        outs = sorted({(r.get("outcome") or "").strip() for r in rows if (r.get("outcome") or "").strip()})
        if len(outs) > 1:
            print(f"Note: {len(outs)} outcomes pooled ({', '.join(outs)}); use --outcome NAME to plan for one outcome.")
    usable = [r for r in rows if r.get(col) and not r.get("error")]
    dz = [r for r in usable if (r.get("stat") or "").lower() == "paired"]
    if not a.include_dz:
        usable = [r for r in usable if r not in dz]
        if dz:
            print(f"Excluded {len(dz)} paired dz value(s): dz is not comparable with independent-groups effects (use --include-dz to keep them).")
    vals = [abs(float(r[col])) for r in usable]
    fs = [float(r["f"]) for r in rows if r.get("f") and not r.get("error")]
    print(f"Effect sizes available: k = {len(vals)} ({col}, absolute values)" + (f"; Cohen's f values: {len(fs)}" if fs else ""))
    if not vals:
        print("No usable effect sizes. Power planning must fall back on a justified minimum meaningful effect or Cohen's "
              "conventions, stated as a limitation.")
        return
    vals.sort()
    med = statistics.median(vals)
    print(f"  median = {med:.3f}, range = {vals[0]:.3f} – {vals[-1]:.3f}")
    if len(vals) >= 4:
        q = statistics.quantiles(vals, n=4)
        print(f"  IQR = {q[0]:.3f} – {q[2]:.3f}")
        plan = q[0]
        basis = "lower quartile of the observed effects (conservative: published effects tend to be inflated)"
    else:
        plan = vals[0]
        basis = f"smallest of only {len(vals)} effect(s) — few studies; treat as provisional"
    print(f"  Planning value suggested: {plan:.3f} — {basis}")
    if col == "d":
        print(f"  Next step: python sample_size.py ttest --d {plan:.2f}   (phd-design)")
    else:
        print(f"  Next step: python sample_size.py correlation --r {plan:.2f}   (phd-design)")
    print("  This is a descriptive summary for planning, not a pooled meta-analytic estimate.")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("means")
    for k in ("m1", "sd1", "n1", "m2", "sd2", "n2"):
        p.add_argument(f"--{k}", type=float, required=True)
    p = sub.add_parser("t"); p.add_argument("--t", type=float, required=True); p.add_argument("--n1", type=float, required=True); p.add_argument("--n2", type=float, required=True)
    p = sub.add_parser("paired"); p.add_argument("--t", type=float, required=True); p.add_argument("--n", type=float, required=True)
    p = sub.add_parser("f2groups"); p.add_argument("--f", type=float, required=True); p.add_argument("--n1", type=float, required=True); p.add_argument("--n2", type=float, required=True)
    p = sub.add_parser("r"); p.add_argument("--r", type=float, required=True); p.add_argument("--n", type=float, required=True)
    p = sub.add_parser("or")
    for k in ("or", "lo", "hi", "a", "b", "c", "d"):
        p.add_argument(f"--{k}", type=float)
    p = sub.add_parser("eta2"); p.add_argument("--eta2", type=float, required=True)
    p = sub.add_parser("batch"); p.add_argument("--in", dest="inp", required=True); p.add_argument("--out", required=True)
    p = sub.add_parser("summary"); p.add_argument("--in", dest="inp", required=True); p.add_argument("--metric", choices=["d", "r"], default="d"); p.add_argument("--include-dz", action="store_true"); p.add_argument("--outcome")
    a = ap.parse_args()
    try:
        if a.cmd == "means":
            show(from_means(a.m1, a.sd1, a.n1, a.m2, a.sd2, a.n2))
        elif a.cmd == "t":
            show(from_t(a.t, a.n1, a.n2))
        elif a.cmd == "paired":
            show(from_paired(a.t, a.n))
        elif a.cmd == "f2groups":
            show(from_f2(a.f, a.n1, a.n2))
        elif a.cmd == "r":
            show(from_r(a.r, a.n))
        elif a.cmd == "or":
            if any(x is not None for x in (a.a, a.b, a.c, a.d)):
                show(from_or(a=a.a, b=a.b, c=a.c, d=a.d))
            else:
                show(from_or(getattr(a, "or"), a.lo, a.hi))
        elif a.cmd == "eta2":
            show(from_eta2(a.eta2))
        elif a.cmd == "batch":
            cmd_batch(a)
        else:
            cmd_summary(a)
    except (ValueError, ZeroDivisionError) as e:
        sys.exit(f"STOP: {e}")


if __name__ == "__main__":
    main()
