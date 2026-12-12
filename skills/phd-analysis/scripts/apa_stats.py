#!/usr/bin/env python3
"""apa_stats.py — run common thesis analyses on a CSV/XLSX and print APA-7 results.

Data integrity first: Arabic-Indic / Persian digits and the Arabic decimal
separator are converted; any cell that still is not a number STOPS the run
(list of offending rows; cell values are hidden unless --show-values) unless --allow-coerce is given. Every analysis prints
how many rows were used out of the file.

Commands (column names as in the file header):
  inspect                                               column audit: types, missing, non-numeric, identifiers
  describe     --cols d1 d2 ... [--bands 5|3]           M, SD, skew/kurtosis (Kim 2013 n-dependent rule), level
  reliability  --cols q1 q2 q3 ...                      Cronbach's α + 95% CI (Feldt), corrected item-total r
  normality    --dv score [--group g]                   Shapiro–Wilk per group
  ttest        --dv score --group g [--student]         Welch t by default; Mdiff + CI; d + CI
  paired       --pre pre --post post                    paired t; Mdiff + CI; dz + CI
  anova        --dv score --group g                     one-way ANOVA + Welch; η², ω²; Tukey or Games–Howell
  mannwhitney  --dv score --group g                     U, tie-corrected z, r
  wilcoxon     --pre pre --post post                    W, z, r (non-zero pairs)
  kruskal      --dv score --group g                     H, ε²
  corr         --cols a b c [--method pearson|spearman] pairwise r with p and N
  chisq        --row x --col y                          χ², Cramér's V, expected-count check
  regression   --dv y --ivs x1 x2 ...                   OLS: B, SE, β, t, p, R², adj R², F, VIF
  ancova       --dv post --group g --covariate pre      adjusted means, partial η², slopes check

Usage: python3 apa_stats.py data.csv ttest --dv score --group gender [--lang ar] [--sheet name]
"""
import argparse
import csv
import io
import itertools
import math
import os
import re
import sys
for _stream in (sys.stdout, sys.stderr):  # UTF-8 output on Windows consoles and pipes (P-01)
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

LANG = "en"
ALLOW_COERCE = False
EN_COLUMNS = False  # --en-columns keeps English table headers under --lang ar (theses submitted in English)
# Arabic table headers for --lang ar (1.7.0). Statistical symbols stay as in APA (M, SD, t, p …) after the Arabic name.
COLS_AR = {
    "column": "العمود", "type": "النوع", "missing": "القيم المفقودة", "non-numeric": "قيم غير رقمية",
    "eastern digits": "أرقام مشرقية", "unique": "قيم مختلفة", "min": "أدنى قيمة", "max": "أعلى قيمة", "flags": "تنبيهات",
    "variable": "المتغير", "rank": "الرتبة", "N": "العدد (N)", "M": "المتوسط الحسابي (M)", "SD": "الانحراف المعياري (SD)",
    "skew": "الالتواء", "kurtosis": "التفلطح", "level": "المستوى",
    "item": "الفقرة", "corrected item-total r": "ارتباط الفقرة بالدرجة الكلية المصحَّح (r)", "α if deleted": "α عند حذف الفقرة",
    "Group": "المجموعة", "n": "العدد (n)", "Mdn": "الوسيط (Mdn)", "Mean rank": "متوسط الرتب", "Measure": "القياس",
    "Adjusted M": "المتوسط المعدّل",
    "predictor": "المتغير المستقل", "B": "المعامل غير المعياري (B)", "SE": "الخطأ المعياري (SE)",
    "β": "المعامل المعياري (β)", "t": "قيمة (t)", "p": "الدلالة (p)", "VIF": "معامل تضخم التباين (VIF)",
}


# ---------------------------------------------------------------- Word output (--docx, 1.8.0)
DOC = None  # list of blocks for apa_docx.write when --docx is given
_QUIET = [0]


class _Tee:
    """Copies what an analysis prints into DOC as paragraphs (tables, titles and notes are added explicitly)."""

    def __init__(self, real):
        self.real, self.buf = real, ""

    def write(self, s):
        self.real.write(s)
        if DOC is not None and not _QUIET[0]:
            self.buf += s
            while "\n" in self.buf:
                line, self.buf = self.buf.split("\n", 1)
                line = line.strip()
                if line:
                    DOC.append(("text", line[5:] if line.startswith("APA: ") else line))
        return len(s)

    def flush(self):
        self.real.flush()

    def __getattr__(self, k):
        return getattr(self.real, k)


class quiet:
    """Printed text inside this block is not copied to the Word file (it is added there in another form)."""

    def __enter__(self):
        _QUIET[0] += 1

    def __exit__(self, *exc):
        _QUIET[0] -= 1


def _cells(frame):
    """Every cell exactly as the printed table shows it."""
    cols = [str(c) for c in frame.columns]
    if not len(frame):
        return cols, []
    shown = {}
    for i, c in enumerate(frame.columns):
        shown[i] = [ln.strip() for ln in frame.iloc[:, [i]].to_string(index=False).splitlines()[1:]]
    return cols, [[shown[i][r] for i in range(len(cols))] for r in range(len(frame))]


def doc_table(frame):
    """A table that goes to the Word file only (the text output shows the same numbers as lines)."""
    if DOC is not None:
        if LANG == "ar" and not EN_COLUMNS:
            frame = frame.rename(columns={c: COLS_AR.get(c, c) for c in frame.columns})
        DOC.append(("table", _cells(frame)))


def show(frame):
    """Print a results table; Arabic headers under --lang ar unless --en-columns."""
    if LANG == "ar" and not EN_COLUMNS:
        frame = frame.rename(columns={c: COLS_AR.get(c, c) for c in frame.columns})
    with quiet():
        print(frame.to_string(index=False))
    if DOC is not None:
        DOC.append(("table", _cells(frame)))


def doc_groups(gs):
    """APA group-statistics table (n, M, SD) for the Word file."""
    doc_table(pd.DataFrame([{"Group": k, "n": len(v), "M": f2(np.mean(v)), "SD": f2(np.std(v, ddof=1))}
                            for k, v in gs.items()]))


SHOW_VALUES = False  # privacy: offending cell values are hidden unless --show-values
EASTERN = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹٫", "01234567890123456789.")
ID_PATTERNS = re.compile(r"(name|phone|mobile|email|e-mail|civil|national.?id|passport|address|student.?id|"
                         r"\bid\b|^id$|_id\b|\bid_|اسم|الاسم|هاتف|جوال|بريد|الرقم المدني|رقم الطالب|الرقم الأكاديمي|"
                         r"رقم الهوية|البطاقة|جواز|عنوان السكن|العنوان|اسم المدرسة)", re.I)


# ---------------------------------------------------------------- formatting

def fp(p):
    if p is None or not np.isfinite(p):
        return "p = n/a"
    if p < .001:
        return "p < .001"
    s = f"{p:.3f}"
    return "p = " + (s[1:] if s.startswith("0") else s)


def f2(x, nd=2, lead=True):
    if x is None or not np.isfinite(x):
        return "n/a"
    s = f"{x:.{nd}f}"
    if not lead:
        if s.startswith("0."):
            s = s[1:]
        elif s.startswith("-0."):
            s = "-" + s[2:]
    return s


def join(parts):
    return ("، " if LANG == "ar" else ", ").join(parts)


def head(title_en, title_ar):
    title = title_ar if LANG == "ar" else title_en
    with quiet():
        print("\n== " + title + " ==")
    if DOC is not None:
        DOC.append(("head", title))


def note(en, ar):
    text = ar if LANG == "ar" else en
    with quiet():
        print("  " + text)
    if DOC is not None:
        DOC.append(("note", text))


def die(en, ar=None):
    sys.exit("STOP: " + (ar if (LANG == "ar" and ar) else en))


def size_label(val, cuts):
    if val is None or not np.isfinite(val):
        return "غير معرّف" if LANG == "ar" else "undefined"
    labels = ["ضئيل", "صغير", "متوسط", "كبير"] if LANG == "ar" else ["negligible", "small", "medium", "large"]
    for c, lab in zip(cuts, labels):
        if abs(val) < c:
            return lab
    return labels[-1]


def d_label(d):
    return size_label(d, [0.2, 0.5, 0.8])


def eta_label(e):
    return size_label(e, [0.01, 0.06, 0.14])


def r_label(r):
    return size_label(r, [0.1, 0.3, 0.5])


# ---------------------------------------------------------------- loading

def load(path, sheet):
    p = Path(path)
    if not p.exists():
        die(f"file not found: {path}")
    if p.suffix.lower() == ".xls":
        try:
            return pd.read_excel(p, sheet_name=sheet or 0)
        except Exception:
            die("cannot read old .xls format here. Open it in Excel and save as .xlsx or CSV UTF-8.",
                "تعذّرت قراءة صيغة xls القديمة. احفظ الملف بصيغة xlsx أو CSV UTF-8.")
    if p.suffix.lower() in (".xlsx", ".xlsm"):
        try:
            return pd.read_excel(p, sheet_name=sheet or 0)
        except ValueError:
            names = pd.ExcelFile(p).sheet_names
            die(f"sheet '{sheet}' not found. Sheets in the file: {names}", f"الورقة '{sheet}' غير موجودة. الأوراق المتاحة: {names}")
    raw = p.read_bytes()
    if not raw.strip():
        die("the file is empty.", "الملف فارغ.")
    text = None
    if raw[:2] in (b"\xff\xfe", b"\xfe\xff"):
        text = raw.decode("utf-16")
    else:
        try:
            text = raw.decode("utf-8-sig")
        except UnicodeDecodeError:
            lossy = raw.decode("utf-8", errors="replace")
            bad = lossy.count("\ufffd")
            if bad <= max(3, len(raw) // 1000):
                text = lossy
                print(f"WARNING: {bad} invalid byte(s) in an otherwise UTF-8 file were replaced with '\ufffd'. "
                      "Check the affected cells; re-save the file as CSV UTF-8.")
            else:
                text = raw.decode("cp1256", errors="replace")
                print("NOTE: file read as Windows-1256 (Arabic Windows encoding). Check that column names look right; "
                      "re-save as CSV UTF-8 if not.")
    sample = text[:5000]
    try:
        delim = csv.Sniffer().sniff(sample, delimiters=",;\t|").delimiter
    except csv.Error:
        delim = ","
    try:
        df = pd.read_csv(io.StringIO(text), sep=delim)
    except pd.errors.EmptyDataError:
        die("the file has no data rows.", "لا توجد صفوف بيانات في الملف.")
    rows = [r for r in csv.reader(io.StringIO(text), delimiter=delim) if r]
    if rows and sum(len(r) > len(rows[0]) for r in rows[1:]) > 0:
        die("some rows have more fields than the header — often decimal commas (1,5) in a comma-separated file. "
            "Use dots for decimals or save the file with ';' as separator.",
            "بعض الصفوف فيها حقول أكثر من صف العناوين — غالباً بسبب الفاصلة العشرية (1,5) في ملف مفصول بالفواصل. "
            "استخدم النقطة للكسور العشرية أو احفظ الملف بفاصل ';'.")
    df.columns = [str(c).strip() for c in df.columns]
    return df


def need_cols(df, cols):
    missing = [c for c in cols if c not in df.columns]
    if missing:
        die(f"column(s) not found: {', '.join(missing)}. Available: {', '.join(map(str, df.columns))}",
            f"أعمدة غير موجودة: {'، '.join(missing)}. المتاح: {'، '.join(map(str, df.columns))}")


def to_number(series):
    """Return (numeric series, info). Converts Eastern digits; records failures."""
    s = series.copy()
    blank = s.isna() | s.astype(str).str.strip().isin(["", "nan", "NaN", "None"])
    as_str = s.astype(str).str.strip()
    eastern = as_str.str.contains(r"[٠-٩۰-۹٫٬]", regex=True) & ~blank
    conv = as_str.str.replace("٬", "", regex=False).str.translate(EASTERN)
    conv = conv.str.replace(r"^(-?\d{1,3}(?:,\d{3})+)(\.\d+)?$", lambda m: m.group(0).replace(",", ""), regex=True)
    num = pd.to_numeric(conv.where(~blank), errors="coerce")
    failed = num.isna() & ~blank
    info = {"n": len(s), "blank": int(blank.sum()), "eastern": int(eastern.sum()),
            "failed": int(failed.sum()), "failed_rows": list((failed[failed].index + 2)[:10]),
            "failed_values": list(as_str[failed].unique()[:5])}
    return num, info


def num(df, col):
    need_cols(df, [col])
    x, info = to_number(df[col])
    if info["eastern"]:
        note(f"[{col}] {info['eastern']} value(s) in Arabic-Indic digits converted to Western digits.",
             f"[{col}] حُوّلت {info['eastern']} قيمة مكتوبة بالأرقام المشرقية إلى أرقام غربية.")
    if info["failed"]:
        vals_en = f" {info['failed_values']}" if SHOW_VALUES else " (values hidden; add --show-values to print them)"
        vals_ar = f" {info['failed_values']}" if SHOW_VALUES else " (القيم مخفية؛ أضف --show-values لعرضها)"
        msg_en = (f"[{col}] {info['failed']} non-numeric value(s){vals_en} "
                  f"in file rows {info['failed_rows']}{' …' if info['failed'] > 10 else ''}.")
        msg_ar = (f"[{col}] {info['failed']} قيمة غير رقمية{vals_ar} "
                  f"في صفوف الملف {info['failed_rows']}.")
        if not ALLOW_COERCE:
            die(msg_en + " Fix or recode them (or rerun with --allow-coerce to treat them as missing, and report it).",
                msg_ar + " صحّحها أو أعد ترميزها (أو أعد التشغيل مع --allow-coerce لمعاملتها كقيم مفقودة مع الإفصاح).")
        note("WARNING (treated as missing): " + msg_en, "تنبيه (عوملت كمفقودة): " + msg_ar)
    return x


def used(n_used, n_file, what=""):
    pct = 0 if n_file == 0 else 100 * (n_file - n_used) / n_file
    note(f"Rows used{what}: {n_used} of {n_file} ({pct:.1f}% excluded: missing/invalid)",
         f"الصفوف المستخدمة{what}: {n_used} من {n_file} (استُبعد {pct:.1f}%: مفقودة/غير صالحة)")
    if pct > 5:
        note("More than 5% excluded: report the missing-data pattern and justify the handling (see SKILL.md).",
             "استُبعد أكثر من 5%: صِف نمط البيانات المفقودة وسوّغ طريقة معالجتها.")


def groups(df, dv, g):
    need_cols(df, [g])
    d = pd.DataFrame({"y": num(df, dv), "g": df[g]}).dropna()
    used(len(d), len(df))
    gs = {k: v["y"].values for k, v in d.groupby("g")}
    small = [k for k, v in gs.items() if len(v) < 2]
    if small:
        note(f"Group(s) with n < 2 excluded: {small}", f"استُبعدت مجموعات عددها أقل من 2: {small}")
        gs = {k: v for k, v in gs.items() if len(v) >= 2}
    if len(gs) < 2:
        die("fewer than 2 usable groups.", "أقل من مجموعتين صالحتين للتحليل.")
    for k, v in gs.items():
        if np.std(v) == 0:
            note(f"Group '{k}' has zero variance (all values equal).", f"المجموعة '{k}' بلا تباين (كل القيم متساوية).")
    if all(np.std(v) == 0 for v in gs.values()):
        die("the outcome is constant within every group; tests are undefined.",
            "المتغير ثابت داخل كل المجموعات؛ الاختبار غير معرّف.")
    return gs


def check_var(x, name):
    if len(x) < 3:
        die(f"'{name}' has fewer than 3 valid values.", f"'{name}' فيه أقل من 3 قيم صالحة.")
    if np.nanstd(x) == 0:
        die(f"'{name}' is constant (zero variance); the statistic is undefined.",
            f"'{name}' ثابت (تباين صفري)؛ الإحصاء غير معرّف.")


# ---------------------------------------------------------------- analyses

def inspect(df, a):
    head("Data inspection", "فحص البيانات")
    print(f"  Rows: {len(df)}, columns: {df.shape[1]}")
    rows = []
    for c in df.columns:
        x, info = to_number(df[c])
        numeric_share = 1 - (info["failed"] / max(info["n"] - info["blank"], 1))
        kind = "numeric" if numeric_share > 0.9 else ("text" if numeric_share < 0.1 else "MIXED")
        rows.append({"column": c, "type": kind, "missing": info["blank"],
                     "non-numeric": info["failed"] if kind != "text" else "-",
                     "eastern digits": info["eastern"],
                     "unique": df[c].nunique(dropna=True),
                     "min": x.min() if kind != "text" else "", "max": x.max() if kind != "text" else "",
                     "flags": ("IDENTIFIER?" if ID_PATTERNS.search(str(c)) else "")
                     + (" CONSTANT" if df[c].nunique(dropna=True) == 1 else "")})
    show(pd.DataFrame(rows))
    if any("IDENTIFIER" in r["flags"] for r in rows):
        note("Possible identifying columns found: remove or pseudonymise them before analysis (ethics).",
             "أعمدة قد تكشف هوية المشاركين: احذفها أو استبدلها برموز قبل التحليل (أخلاقيات البحث).")
    if any(r["type"] == "MIXED" for r in rows):
        note("MIXED columns contain numbers and text: recode before analysis.",
             "أعمدة مختلطة (أرقام ونصوص): أعد ترميزها قبل التحليل.")
    dup = df.duplicated().sum()
    if dup:
        note(f"{dup} fully duplicated row(s).", f"{dup} صف مكرر بالكامل.")


def kim_rule(n, sk, ku):
    se_s = math.sqrt(6 * n * (n - 1) / ((n - 2) * (n + 1) * (n + 3)))
    se_k = math.sqrt(4 * (n ** 2 - 1) * se_s ** 2 / ((n - 3) * (n + 5)))
    if n < 50:
        return abs(sk / se_s) > 1.96 or abs(ku / se_k) > 1.96, "|z| > 1.96 (n < 50)"
    if n <= 300:
        return abs(sk / se_s) > 3.29 or abs(ku / se_k) > 3.29, "|z| > 3.29 (50 ≤ n ≤ 300)"
    return abs(sk) > 2 or abs(ku) > 7, "|skew| > 2 or |excess kurtosis| > 7 (n > 300)"


def describe(df, a):
    bands = a.bands or (5 if a.likert5 else None)
    head("Descriptive statistics", "الإحصاء الوصفي")
    rows, flagged = [], []
    for c in a.cols:
        x = num(df, c).dropna()
        if len(x) < 4:
            die(f"'{c}' has fewer than 4 valid values.")
        if bands:
            bad = x[(x < 1) | (x > 5)]
            if len(bad):
                die(f"'{c}' has values outside 1–5 (file rows {list(bad.index[:10] + 2)}); level bands need a 1–5 scale mean.",
                    f"'{c}' فيه قيم خارج 1–5 (الصفوف {list(bad.index[:10] + 2)})؛ فئات الحكم تتطلب متوسطاً على مقياس 1–5.")
        if x.std() == 0:
            note(f"'{c}' is constant (SD = 0): skew/kurtosis undefined; check the column.",
                 f"'{c}' ثابت (الانحراف المعياري = 0)؛ راجع العمود.")
        sk, ku = stats.skew(x, bias=False), stats.kurtosis(x, bias=False)
        row = {"variable": c, "N": len(x), "M": x.mean(), "SD": x.std(ddof=1), "min": x.min(), "max": x.max(),
               "skew": sk, "kurtosis": ku}
        flag, rule = kim_rule(len(x), sk, ku)
        if flag:
            flagged.append(f"{c} [{rule}]")
        if bands:
            m = row["M"]
            if bands == 5:
                levels = (["very low", "low", "moderate", "high", "very high"] if LANG == "en"
                          else ["منخفضة جداً", "منخفضة", "متوسطة", "مرتفعة", "مرتفعة جداً"])
                row["level"] = levels[0 if m <= 1.80 else 1 if m <= 2.60 else 2 if m <= 3.40 else 3 if m <= 4.20 else 4]
            else:
                levels = ["low", "moderate", "high"] if LANG == "en" else ["منخفضة", "متوسطة", "مرتفعة"]
                row["level"] = levels[0 if m <= 2.33 else 1 if m <= 3.66 else 2]
        rows.append(row)
    out = pd.DataFrame(rows)
    if bands:
        out = out.sort_values("M", ascending=False)
        out.insert(1, "rank", range(1, len(out) + 1))
    show(out.round(2))
    if flagged:
        note("Non-normality flag (Kim, 2013, n-dependent rule): " + "; ".join(flagged),
             "تنبيه عدم اعتدالية (قاعدة Kim, 2013 حسب حجم العينة): " + "؛ ".join(flagged))
    if bands == 5:
        note("Bands (equal width 0.80): 1.00–1.80, 1.81–2.60, 2.61–3.40, 3.41–4.20, 4.21–5.00. A common convention, "
             "not a universal rule: state and justify it in Chapter 3, or use your university's rule.",
             "الفئات (طول 0.80): 1.00–1.80، 1.81–2.60، 2.61–3.40، 3.41–4.20، 4.21–5.00. عُرف شائع وليس قاعدة ملزمة؛ "
             "اذكره وسوّغه في الفصل الثالث أو اعتمد قاعدة جامعتك.")
    if bands == 3:
        note("Bands (equal width 1.33): 1.00–2.33, 2.34–3.66, 3.67–5.00. State and justify the rule in Chapter 3.",
             "الفئات (طول 1.33): 1.00–2.33، 2.34–3.66، 3.67–5.00. اذكر القاعدة وسوّغها في الفصل الثالث.")


def cronbach(m):
    k = m.shape[1]
    tv = m.sum(axis=1).var(ddof=1)
    return float("nan") if tv == 0 else k / (k - 1) * (1 - m.var(axis=0, ddof=1).sum() / tv)


def reliability(df, a):
    m = pd.DataFrame({c: num(df, c) for c in a.cols})
    n_file = len(m)
    m = m.dropna()
    if m.shape[1] < 2:
        die("need at least 2 items.")
    if len(m) < 10:
        die(f"only {len(m)} complete rows; reliability is not estimable meaningfully.")
    head("Reliability (internal consistency)", "الثبات (الاتساق الداخلي)")
    used(len(m), n_file, " (complete cases on all items)")
    const = [c for c in m.columns if m[c].std() == 0]
    if const:
        note(f"Constant items (no variance) excluded: {const}", f"فقرات ثابتة استُبعدت: {const}")
        m = m.drop(columns=const)
    alpha = cronbach(m)
    n, k = len(m), m.shape[1]
    lo = 1 - (1 - alpha) * stats.f.ppf(0.975, n - 1, (n - 1) * (k - 1))
    hi = 1 - (1 - alpha) * stats.f.ppf(0.025, n - 1, (n - 1) * (k - 1))
    print(f"  N = {n}, items = {k}, Cronbach's α = {f2(alpha, 2, False)}, 95% CI [{f2(lo, 2, False)}, {f2(hi, 2, False)}] (Feldt)")
    rows = []
    for c in m.columns:
        rest = m.drop(columns=c)
        r = stats.pearsonr(m[c], rest.sum(axis=1))[0] if rest.sum(axis=1).std() > 0 else float("nan")
        rows.append({"item": c, "M": m[c].mean(), "SD": m[c].std(ddof=1), "corrected item-total r": r,
                     "α if deleted": cronbach(rest) if rest.shape[1] > 1 else float("nan")})
    show(pd.DataFrame(rows).round(3))
    neg = [r["item"] for r in rows if np.isfinite(r["corrected item-total r"]) and r["corrected item-total r"] < 0]
    weak = [r["item"] for r in rows if np.isfinite(r["corrected item-total r"]) and 0 <= r["corrected item-total r"] < 0.30]
    if neg:
        note(f"NEGATIVE item-total r: {', '.join(neg)} — probably reverse-keyed and not recoded. Recode (6 − x on 1–5) and rerun.",
             f"ارتباط سالب بالمجموع: {'، '.join(neg)} — غالباً فقرات عكسية لم يُعكس تصحيحها. اعكسها (6 − x) وأعد التحليل.")
    if weak:
        note(f"Corrected item-total r < .30 (review wording/fit): {', '.join(weak)}",
             f"ارتباط مصحح بالمجموع < 0.30 (راجع صياغة الفقرة): {'، '.join(weak)}")
    note("Thresholds (Nunnally): ≥ .70 research use, ≥ .80 group comparisons, ≥ .90 decisions about individuals. "
         "Report α per dimension. ω needs a factor model.",
         "المعايير (Nunnally): ≥ 0.70 للاستخدام البحثي، ≥ 0.80 للمقارنات بين المجموعات، ≥ 0.90 للقرارات الفردية. "
         "احسب α لكل بُعد. حساب ω يتطلب نموذجاً عاملياً.")


def normality(df, a):
    head("Normality (Shapiro–Wilk)", "اعتدالية التوزيع (شابيرو–ويلك)")
    if a.group:
        need_cols(df, [a.group])
        d = pd.DataFrame({"y": num(df, a.dv), "g": df[a.group]}).dropna()
        used(len(d), len(df))
        sets = {k: v["y"].values for k, v in d.groupby("g")}
    else:
        x = num(df, a.dv).dropna()
        used(len(x), len(df))
        sets = {"all": x.values}
    for k, x in sets.items():
        if len(x) < 3 or np.std(x) == 0:
            note(f"{k}: n = {len(x)} — skipped (n < 3 or constant)", f"{k}: n = {len(x)} — لم يُختبر (n < 3 أو ثابت)")
            continue
        w, p = stats.shapiro(x)
        print(f"  {k}: n = {len(x)}, W = {f2(w, 3, False)}, {fp(p)}")
    note("Shapiro–Wilk over-flags trivial deviations at large n; read it with skew/kurtosis and Q–Q plots.",
         "يبالغ الاختبار في الإشارة مع العينات الكبيرة؛ اقرأه مع الالتواء والتفلطح ومخطط Q–Q.")


def d_ci(d, n1, n2):
    se = math.sqrt((n1 + n2) / (n1 * n2) + d * d / (2 * (n1 + n2)))
    return d - 1.96 * se, d + 1.96 * se


def ttest(df, a):
    gs = groups(df, a.dv, a.group)
    if len(gs) != 2:
        die(f"need exactly 2 groups, found {len(gs)}: {list(gs)}")
    (n1, x), (n2, y) = gs.items()
    lev = stats.levene(x, y, center="median")
    welch = not a.student
    t = stats.ttest_ind(x, y, equal_var=not welch)
    ci = t.confidence_interval(0.95)
    nx, ny = len(x), len(y)
    sp = math.sqrt(((nx - 1) * np.var(x, ddof=1) + (ny - 1) * np.var(y, ddof=1)) / (nx + ny - 2))
    d = (np.mean(x) - np.mean(y)) / sp if sp > 0 else float("nan")
    g = d * (1 - 3 / (4 * (nx + ny) - 9))
    dlo, dhi = d_ci(d, nx, ny) if np.isfinite(d) else (float("nan"), float("nan"))
    head("Independent-samples t test" + (" (Welch)" if welch else " (Student)"),
         "اختبار (ت) لعينتين مستقلتين" + (" (Welch)" if welch else " (Student)"))
    doc_groups(gs)
    with quiet():
        for k, v in gs.items():
            print(f"  {k}: n = {len(v)}, M = {f2(np.mean(v))}, SD = {f2(np.std(v, ddof=1))}")
    print(f"  Levene (median, descriptive): F = {f2(lev.statistic)}, {fp(lev.pvalue)}")
    dfs = f2(t.df) if welch else str(int(round(t.df)))
    md = np.mean(x) - np.mean(y)
    print("  APA: " + join([f"t({dfs}) = {f2(t.statistic)}", fp(t.pvalue),
                            f"Mdiff = {f2(md)}, 95% CI [{f2(ci.low)}, {f2(ci.high)}]",
                            f"d = {f2(d)}, 95% CI [{f2(dlo)}, {f2(dhi)}]"]))
    note(f"Mdiff = {n1} − {n2}. d uses the pooled SD; its CI uses the Hedges–Olkin SE. Hedges' g = {f2(g)}. "
         f"Effect: {d_label(d)}. Welch's t is the default (no equal-variance assumption).",
         f"فرق المتوسطين = {n1} − {n2}. d محسوب بالانحراف المجمّع، وفاصله بخطأ Hedges–Olkin. g = {f2(g)}. "
         f"حجم الأثر: {d_label(d)}. اختبار Welch هو الافتراضي (لا يفترض تجانس التباين).")


def paired(df, a):
    d = pd.DataFrame({"pre": num(df, a.pre), "post": num(df, a.post)})
    n_file = len(d)
    d = d.dropna()
    used(len(d), n_file)
    if len(d) < 3:
        die("fewer than 3 complete pairs.")
    diff = d["post"] - d["pre"]
    if diff.std() == 0:
        die("all differences are identical; the test is undefined.")
    t = stats.ttest_rel(d["post"], d["pre"])
    ci = t.confidence_interval(0.95)
    n = len(d)
    dz = diff.mean() / diff.std(ddof=1)
    se = math.sqrt(1 / n + dz * dz / (2 * n))
    head("Paired-samples t test", "اختبار (ت) لعينتين مترابطتين")
    doc_table(pd.DataFrame([{"Measure": m_, "N": n, "M": f2(d[k_].mean()), "SD": f2(d[k_].std(ddof=1))}
                            for m_, k_ in ((a.pre, "pre"), (a.post, "post"))]))
    with quiet():
        print(f"  {a.pre}: M = {f2(d['pre'].mean())}, SD = {f2(d['pre'].std(ddof=1))}; "
              f"{a.post}: M = {f2(d['post'].mean())}, SD = {f2(d['post'].std(ddof=1))}; N = {n}")
    sw = stats.shapiro(diff)
    print(f"  Normality of differences: W = {f2(sw.statistic, 3, False)}, {fp(sw.pvalue)}"
          + ("  → consider Wilcoxon" if sw.pvalue < .05 and n < 50 else ""))
    print("  APA: " + join([f"t({n - 1}) = {f2(t.statistic)}", fp(t.pvalue),
                            f"Mdiff = {f2(diff.mean())}, 95% CI [{f2(ci.low)}, {f2(ci.high)}]",
                            f"dz = {f2(dz)}, 95% CI [{f2(dz - 1.96 * se)}, {f2(dz + 1.96 * se)}]"]))
    note(f"Mdiff = {a.post} − {a.pre}. Effect: {d_label(dz)}.", f"فرق المتوسطين = {a.post} − {a.pre}. حجم الأثر: {d_label(dz)}.")


def welch_anova(vals):
    k = len(vals)
    n = np.array([len(v) for v in vals])
    m = np.array([np.mean(v) for v in vals])
    s2 = np.array([np.var(v, ddof=1) for v in vals])
    if (s2 == 0).any():
        return float("nan"), k - 1, float("nan"), float("nan")
    w = n / s2
    mw = (w * m).sum() / w.sum()
    a_ = (w * (m - mw) ** 2).sum() / (k - 1)
    lam = (((1 - w / w.sum()) ** 2) / (n - 1)).sum()
    b = 1 + 2 * (k - 2) / (k ** 2 - 1) * lam
    F = a_ / b
    df2 = (k ** 2 - 1) / (3 * lam)
    return F, k - 1, df2, stats.f.sf(F, k - 1, df2)


def games_howell(gs):
    names, vals = list(gs.keys()), list(gs.values())
    k = len(vals)
    print("  Games–Howell:")
    for i, j in itertools.combinations(range(k), 2):
        a_, b_ = vals[i], vals[j]
        va, vb = np.var(a_, ddof=1) / len(a_), np.var(b_, ddof=1) / len(b_)
        diff = np.mean(a_) - np.mean(b_)
        se = math.sqrt((va + vb) / 2)
        dfw = (va + vb) ** 2 / (va ** 2 / (len(a_) - 1) + vb ** 2 / (len(b_) - 1))
        q = abs(diff) / se
        p = stats.studentized_range.sf(q, k, dfw)
        qc = stats.studentized_range.ppf(0.95, k, dfw)
        print(f"    {names[i]} − {names[j]}: diff = {f2(diff)}, {fp(p)}, 95% CI [{f2(diff - qc * se)}, {f2(diff + qc * se)}]")


def anova(df, a):
    gs = groups(df, a.dv, a.group)
    vals = list(gs.values())
    allv = np.concatenate(vals)
    N, k = len(allv), len(vals)
    gm = allv.mean()
    ssb = sum(len(v) * (np.mean(v) - gm) ** 2 for v in vals)
    ssw = sum(((v - np.mean(v)) ** 2).sum() for v in vals)
    sst = ssb + ssw
    dfb, dfw = k - 1, N - k
    msw = ssw / dfw
    F = (ssb / dfb) / msw if msw > 0 else float("nan")
    p = stats.f.sf(F, dfb, dfw) if np.isfinite(F) else float("nan")
    eta = ssb / sst if sst > 0 else float("nan")
    omega = (ssb - dfb * msw) / (sst + msw) if sst > 0 else float("nan")
    lev = stats.levene(*vals, center="median")
    unequal = lev.pvalue < .05
    Fw, d1, d2, pw = welch_anova(vals)
    head("One-way ANOVA", "تحليل التباين الأحادي")
    doc_groups(gs)
    with quiet():
        for g_, v in gs.items():
            print(f"  {g_}: n = {len(v)}, M = {f2(np.mean(v))}, SD = {f2(np.std(v, ddof=1))}")
    print(f"  Levene (median): F({dfb}, {dfw}) = {f2(lev.statistic)}, {fp(lev.pvalue)}"
          + ("  → variances unequal: Welch is the primary test" if unequal else ""))
    classic = join([f"F({dfb}, {dfw}) = {f2(F)}", fp(p), f"η² = {f2(eta, 2, False)}", f"ω² = {f2(max(omega, 0), 2, False)}"])
    welchs = join([f"Welch F({d1}, {f2(d2)}) = {f2(Fw)}", fp(pw)])
    if unequal:
        print("  APA: " + welchs + ("، " if LANG == "ar" else "; ") + f"η² = {f2(eta, 2, False)}")
        print("  (Classical, for reference): " + classic)
    else:
        print("  APA: " + classic)
        print("  (Welch, robustness check): " + welchs)
    note(f"Effect (η²): {eta_label(eta)}. SSb = {f2(ssb)}, SSw = {f2(ssw)}, MSw = {f2(msw)}.",
         f"حجم الأثر (η²): {eta_label(eta)}.")
    p_primary = pw if unequal else p
    if np.isfinite(p_primary) and p_primary < .05 and k > 2:
        if unequal:
            games_howell(gs)
        else:
            res = stats.tukey_hsd(*vals)
            names = list(gs.keys())
            ci = res.confidence_interval(0.95)
            print("  Tukey HSD:")
            for i, j in itertools.combinations(range(k), 2):
                print(f"    {names[i]} − {names[j]}: diff = {f2(res.statistic[i, j])}, {fp(res.pvalue[i, j])}, "
                      f"95% CI [{f2(ci.low[i, j])}, {f2(ci.high[i, j])}]")


def mannwhitney(df, a):
    gs = groups(df, a.dv, a.group)
    if len(gs) != 2:
        die("need exactly 2 groups.")
    (n1, x), (n2, y) = gs.items()
    u = stats.mannwhitneyu(x, y, alternative="two-sided", method="asymptotic")
    nx, ny = len(x), len(y)
    N = nx + ny
    ranks = stats.rankdata(np.concatenate([x, y]))
    _, counts = np.unique(np.concatenate([x, y]), return_counts=True)
    tie = (counts ** 3 - counts).sum()
    sd = math.sqrt(nx * ny / 12 * ((N + 1) - tie / (N * (N - 1))))
    diff = u.statistic - nx * ny / 2
    z = (diff - 0.5 * np.sign(diff)) / sd if sd > 0 else float("nan")  # continuity-corrected, as scipy's p
    r = abs(z) / math.sqrt(N)
    head("Mann–Whitney U", "اختبار مان–ويتني")
    doc_table(pd.DataFrame([{"Group": n1, "n": nx, "Mdn": f2(np.median(x)), "Mean rank": f2(ranks[:nx].mean())},
                            {"Group": n2, "n": ny, "Mdn": f2(np.median(y)), "Mean rank": f2(ranks[nx:].mean())}]))
    with quiet():
        print(f"  {n1}: n = {nx}, Mdn = {f2(np.median(x))}, mean rank = {f2(ranks[:nx].mean())}")
        print(f"  {n2}: n = {ny}, Mdn = {f2(np.median(y))}, mean rank = {f2(ranks[nx:].mean())}")
    print("  APA: " + join([f"U = {f2(u.statistic, 1)}", f"z = {f2(z)}", fp(u.pvalue), f"r = {f2(r, 2, False)}"]))
    note(f"z is tie- and continuity-corrected (matches p); r = |z|/√N. Effect: {r_label(r)}.",
         f"z مصحح للرتب المتساوية وللاستمرارية (يطابق p)؛ r = |z|/√N. حجم الأثر: {r_label(r)}.")


def wilcoxon(df, a):
    d = pd.DataFrame({"pre": num(df, a.pre), "post": num(df, a.post)})
    n_file = len(d)
    d = d.dropna()
    used(len(d), n_file)
    diff = d["post"] - d["pre"]
    nz = int((diff != 0).sum())
    if nz < 6:
        die(f"only {nz} non-zero differences; too few for the test.")
    w = stats.wilcoxon(d["post"], d["pre"], method="approx")
    z = abs(w.zstatistic) if hasattr(w, "zstatistic") else stats.norm.isf(w.pvalue / 2)
    r = z / math.sqrt(nz)
    head("Wilcoxon signed-rank", "اختبار ويلكوكسون")
    doc_table(pd.DataFrame([{"Measure": a.pre, "N": len(d), "Mdn": f2(d["pre"].median())},
                            {"Measure": a.post, "N": len(d), "Mdn": f2(d["post"].median())}]))
    print(f"  N pairs = {len(d)} (non-zero differences = {nz}), Mdn pre = {f2(d['pre'].median())}, Mdn post = {f2(d['post'].median())}")
    print("  APA: " + join([f"W = {f2(w.statistic, 1)}", f"z = {f2(z)}", fp(w.pvalue), f"r = {f2(r, 2, False)}"]))
    note(f"r = z/√(non-zero pairs). Effect: {r_label(r)}.", f"r = z/√(الأزواج غير الصفرية). حجم الأثر: {r_label(r)}.")


def kruskal(df, a):
    gs = groups(df, a.dv, a.group)
    h = stats.kruskal(*gs.values())
    N = sum(len(v) for v in gs.values())
    eps = h.statistic / ((N ** 2 - 1) / (N + 1))
    head("Kruskal–Wallis H", "اختبار كروسكال–والس")
    doc_table(pd.DataFrame([{"Group": k_, "n": len(v), "Mdn": f2(np.median(v))} for k_, v in gs.items()]))
    with quiet():
        for k_, v in gs.items():
            print(f"  {k_}: n = {len(v)}, Mdn = {f2(np.median(v))}")
    print("  APA: " + join([f"H({len(gs) - 1}) = {f2(h.statistic)}", fp(h.pvalue), f"ε² = {f2(eps, 2, False)}"]))
    note("Follow significant results with Dunn's test (Holm).", "تُتبع النتيجة الدالة باختبار Dunn مع تصحيح Holm.")


def corr(df, a):
    m = pd.DataFrame({c: num(df, c) for c in a.cols})
    head(f"Correlations ({a.method})", f"معاملات الارتباط ({a.method})")
    f = stats.pearsonr if a.method == "pearson" else stats.spearmanr
    sym = "r" if a.method == "pearson" else "rs"
    pairs = list(itertools.combinations(a.cols, 2))
    mat = {}
    for x, y in pairs:
        d = m[[x, y]].dropna()
        if len(d) < 3 or d[x].std() == 0 or d[y].std() == 0:
            print(f"  {x} – {y}: undefined (N = {len(d)}, or a constant variable)")
            continue
        res = f(d[x], d[y])
        mat[(x, y)] = f2(res.statistic, 2, False) + ("**" if res.pvalue < .01 else "*" if res.pvalue < .05 else "")
        print(f"  {x} – {y}: " + join([f"{sym}({len(d) - 2}) = {f2(res.statistic, 2, False)}", fp(res.pvalue), f"N = {len(d)}"])
              + f"  [{r_label(res.statistic)}]")
    if DOC is not None:  # APA correlation matrix, lower triangle (Word file only)
        cols = a.cols
        rows = [{("variable" if LANG == "en" or EN_COLUMNS else "المتغير"): f"{i + 1}. {c}",
                 **{str(j + 1): ("—" if i == j else mat.get((cols[j], c), "") if j < i else "")
                    for j in range(len(cols))}} for i, c in enumerate(cols)]
        DOC.append(("table", _cells(pd.DataFrame(rows))))
        DOC.append(("tnote", ("* p < .05. ** p < .01. " if LANG == "en" else "* p < .05، ** p < .01. ") +
                    (f"{sym} = Spearman's rank correlation." if sym == "rs" else "")))
    if len(pairs) > 3:
        note(f"{len(pairs)} correlations tested: adjust p for multiplicity (Holm) if they form one hypothesis family.",
             f"اختُبر {len(pairs)} معاملاً: صحّح الدلالة للمقارنات المتعددة (Holm) إن كانت عائلة فرضيات واحدة.")


def chisq(df, a):
    need_cols(df, [a.row, a.col])
    d = df[[a.row, a.col]].dropna()
    used(len(d), len(df))
    tab = pd.crosstab(d[a.row], d[a.col])
    if min(tab.shape) < 2:
        die("each variable needs at least 2 categories.", "يلزم فئتان على الأقل في كل متغير.")
    chi2, p, dof, exp = stats.chi2_contingency(tab, correction=False)
    n = tab.values.sum()
    v = math.sqrt(chi2 / (n * (min(tab.shape) - 1)))
    low = (exp < 5).mean()
    head("Chi-square test of independence", "اختبار مربع كاي للاستقلال")
    with quiet():
        print(tab.to_string())
    doc_table(tab.reset_index().rename(columns={a.row: f"{a.row} \\ {a.col}"}))
    print("  APA: " + join([f"χ²({dof}, N = {n}) = {f2(chi2)}", fp(p), f"V = {f2(v, 2, False)}"]))
    if low > 0.2 or (exp < 1).any():
        extra = f"; Fisher's exact {fp(stats.fisher_exact(tab.values).pvalue)}" if tab.shape == (2, 2) else "; merge categories"
        note(f"{low:.0%} of expected counts < 5: χ² unreliable{extra}.",
             f"{low:.0%} من التكرارات المتوقعة أقل من 5: نتيجة χ² غير موثوقة{extra}.")


def ols(y, X):
    Xc = np.column_stack([np.ones(len(y)), X])
    beta, *_ = np.linalg.lstsq(Xc, y, rcond=None)
    resid = y - Xc @ beta
    n, p = Xc.shape
    sse = (resid ** 2).sum()
    mse = sse / (n - p) if n > p else float("nan")
    cov = mse * np.linalg.pinv(Xc.T @ Xc)
    se = np.sqrt(np.clip(np.diag(cov), 0, None))
    return beta, se, sse, n, p


def regression(df, a):
    need_cols(df, [a.dv] + a.ivs)
    text_ivs = []
    for c in a.ivs:
        _, info = to_number(df[c])
        if info["failed"] > 0.5 * (info["n"] - info["blank"]):
            text_ivs.append(c)
    if text_ivs:
        die(f"categorical predictor(s) {text_ivs}: dummy-code them first (k − 1 columns of 0/1).",
            f"متنبئات فئوية {text_ivs}: حوّلها إلى متغيرات وهمية (k − 1 عموداً بقيم 0/1) أولاً.")
    d = pd.DataFrame({c: num(df, c) for c in [a.dv] + a.ivs})
    n_file = len(d)
    d = d.dropna()
    used(len(d), n_file)
    y, X = d[a.dv].values, d[a.ivs].values
    if len(d) <= len(a.ivs) + 2:
        die(f"N = {len(d)} is too small for {len(a.ivs)} predictors.")
    const = [c for c in a.ivs if d[c].std() == 0]
    if const:
        die(f"constant predictor(s): {const}.")
    if np.linalg.matrix_rank(np.column_stack([np.ones(len(y)), X])) < len(a.ivs) + 1:
        culprits = []
        for c in a.ivs:
            others = [o for o in a.ivs if o != c]
            if others:
                _, _, sse_i, _, _ = ols(d[c].values, d[others].values)
                if sse_i < 1e-10 * ((d[c] - d[c].mean()) ** 2).sum():
                    culprits.append(c)
        die(f"perfect collinearity among predictors {culprits or a.ivs}: drop or combine.",
            f"ازدواج خطي تام بين المتنبئات {culprits or a.ivs}: احذف أحدها أو ادمجها.")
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
    rows = [{"predictor": "(constant)", "B": f2(beta[0], 3), "SE": f2(se[0], 3), "β": "", "t": f2(tvals[0]),
             "p": fp(pvals[0]).replace("p ", ""), "VIF": ""}]
    vifs = []
    for i, c in enumerate(a.ivs, 1):
        others = [o for o in a.ivs if o != c]
        if others:
            _, _, sse_i, _, _ = ols(d[c].values, d[others].values)
            r2_i = 1 - sse_i / ((d[c] - d[c].mean()) ** 2).sum()
            vif = 1 / (1 - r2_i) if r2_i < 1 else float("inf")
        else:
            vif = 1.0
        vifs.append(vif)
        rows.append({"predictor": c, "B": f2(beta[i], 3), "SE": f2(se[i], 3),
                     "β": f2(beta[i] * d[c].std(ddof=1) / sd_y, 2, False), "t": f2(tvals[i]),
                     "p": fp(pvals[i]).replace("p ", ""), "VIF": f2(vif)})
    show(pd.DataFrame(rows))
    if any(v > 5 for v in vifs):
        note("VIF > 5: multicollinearity concern.", "VIF > 5: مؤشر على ازدواج خطي.")
    resid = y - np.column_stack([np.ones(n), X]) @ beta
    if n <= 5000:
        sw = stats.shapiro(resid)
        print(f"  Residual normality: W = {f2(sw.statistic, 3, False)}, {fp(sw.pvalue)}")
    dw = (np.diff(resid) ** 2).sum() / (resid ** 2).sum()
    print(f"  Durbin–Watson = {f2(dw)} (≈ 2 suggests independent residuals; meaningful only if rows have a natural order)")


def ancova(df, a):
    need_cols(df, [a.group])
    d = pd.DataFrame({"y": num(df, a.dv), "cov": num(df, a.covariate), "g": df[a.group]})
    n_file = len(d)
    d = d.dropna()
    used(len(d), n_file)
    sizes = d["g"].value_counts()
    small = list(sizes[sizes < 3].index)
    if small:
        note(f"Groups with n < 3 excluded: {small}", f"استُبعدت مجموعات عددها أقل من 3: {small}")
        d = d[~d["g"].isin(small)]
    levels = sorted(d["g"].unique(), key=str)
    if len(levels) < 2:
        die("fewer than 2 usable groups.")
    check_var(d["y"].values, a.dv)
    check_var(d["cov"].values, a.covariate)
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
          + ("  → VIOLATED: report moderation (Johnson–Neyman) instead of a single adjusted effect" if pi < .05 else "  → assumption met"))
    print("  APA: " + join([f"F({df1}, {df2}) = {f2(F)}", fp(pv), f"partial η² = {f2(peta, 2, False)}"]))
    print(f"  Adjusted means (at covariate mean = {f2(cm)}):")
    adj_rows = []
    for i, l in enumerate(levels):
        adj = beta[0] + beta[1] * cm + (beta[1 + i] if i > 0 else 0)
        raw = d.loc[d["g"] == l, "y"]
        adj_rows.append({"Group": l, "n": len(raw), "M": f2(raw.mean()), "Adjusted M": f2(adj)})
        with quiet():
            print(f"    {l}: n = {len(raw)}, observed M = {f2(raw.mean())}, adjusted M = {f2(adj)}")
    doc_table(pd.DataFrame(adj_rows))
    note("Partial η² is not comparable to Cohen's η² benchmarks; interpret it in context. With intact (non-randomised) "
         "groups ANCOVA reduces but does not remove selection bias — report pretest equivalence and state this limitation.",
         "مربع إيتا الجزئي لا يُقارن بمعايير Cohen مباشرة. ومع المجموعات غير العشوائية يقلّل تحليل التباين المصاحب "
         "تحيز الاختيار ولا يزيله؛ اعرض تكافؤ القياس القبلي واذكر ذلك ضمن المحددات.")


# ---------------------------------------------------------------- cli

REQUIRED = {
    "inspect": [], "describe": ["cols"], "reliability": ["cols"], "normality": ["dv"],
    "ttest": ["dv", "group"], "paired": ["pre", "post"], "anova": ["dv", "group"],
    "mannwhitney": ["dv", "group"], "wilcoxon": ["pre", "post"], "kruskal": ["dv", "group"],
    "corr": ["cols"], "chisq": ["row", "col"], "regression": ["dv", "ivs"], "ancova": ["dv", "group", "covariate"],
}


def main():
    global LANG, ALLOW_COERCE
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("file")
    ap.add_argument("command", choices=list(REQUIRED))
    ap.add_argument("--cols", nargs="+")
    ap.add_argument("--dv"); ap.add_argument("--group"); ap.add_argument("--pre"); ap.add_argument("--post")
    ap.add_argument("--ivs", nargs="+"); ap.add_argument("--covariate")
    ap.add_argument("--row"); ap.add_argument("--col")
    ap.add_argument("--method", choices=["pearson", "spearman"], default="pearson")
    ap.add_argument("--likert5", action="store_true", help="alias for --bands 5")
    ap.add_argument("--bands", type=int, choices=[3, 5])
    ap.add_argument("--student", action="store_true", help="Student's t instead of Welch's t")
    ap.add_argument("--allow-coerce", action="store_true", help="treat non-numeric cells as missing (must be reported)")
    ap.add_argument("--show-values", action="store_true", help="print offending cell values (may expose personal text; off by default)")
    ap.add_argument("--lang", choices=["en", "ar"], default="en")
    ap.add_argument("--en-columns", action="store_true", help="with --lang ar: keep English table headers")
    ap.add_argument("--sheet")
    ap.add_argument("--docx", metavar="FILE", help="also write the tables and results to a Word file in APA 7 style "
                    "(right to left with --lang ar); needs python-docx")
    ap.add_argument("--docx-font", default="Times New Roman", help="font for the Word file (default Times New Roman)")
    a = ap.parse_args()
    global SHOW_VALUES, EN_COLUMNS
    LANG, ALLOW_COERCE, SHOW_VALUES, EN_COLUMNS = a.lang, a.allow_coerce, a.show_values, a.en_columns
    missing = [f"--{r}" for r in REQUIRED[a.command] if not getattr(a, r)]
    if missing:
        die(f"'{a.command}' needs {' '.join(missing)}")
    if a.command == "corr" and len(a.cols) < 2:
        die("corr needs at least 2 columns.")
    df = load(a.file, a.sheet)
    import platform
    print(f"File: {a.file} — {len(df)} rows, {df.shape[1]} columns")
    print(f"Environment: Python {platform.python_version()} · numpy {np.__version__} · scipy {__import__('scipy').__version__} · pandas {pd.__version__}")
    global DOC
    if a.docx:
        if not str(a.docx).lower().endswith(".docx"):
            die("--docx needs a file name ending in .docx", "--docx يحتاج اسم ملف ينتهي بـ .docx")
        docx_mod = _load_docx()
        _check_docx_target(Path(a.docx))
        DOC = []
        sys.stdout = _Tee(sys.stdout)
    globals()[a.command](df, a)
    if a.docx:
        sys.stdout = sys.stdout.real
        try:
            n = docx_mod.write(a.docx, DOC, lang=LANG, font=a.docx_font)
        except OSError as e:  # AK-03: locked or vanished target after the analysis
            die(f"could not write the Word file {a.docx}: {e.strerror or e}",
                f"تعذّر حفظ ملف Word {a.docx}: {e.strerror or e}")
        print("\n" + (f"Word: {Path(a.docx).resolve()} ({n} table(s))" if LANG == "en" else
                      f"ملف Word: {Path(a.docx).resolve()} (عدد الجداول: {n})"))


def _check_docx_target(p):
    """AK-03/AK-04: refuse a missing folder, a folder, or a read-only file BEFORE the analysis runs; say plainly
    when an existing file will be replaced."""
    if p.is_dir():
        die(f"--docx {p} is a folder; give a file name ending in .docx", f"--docx {p} مجلد؛ اكتب اسم ملف ينتهي بـ .docx")
    if not p.resolve().parent.is_dir():
        die(f"the folder for --docx does not exist: {p.resolve().parent}",
            f"مجلد ملف Word غير موجود: {p.resolve().parent}")
    if p.exists():
        if not os.access(p, os.W_OK):
            die(f"--docx {p} is read-only or locked; close it in Word or choose another name",
                f"الملف {p} للقراءة فقط أو مفتوح؛ أغلقه في Word أو اختر اسماً آخر")
        print(f"Note: {p} exists and will be replaced." if LANG == "en" else f"تنبيه: الملف {p} موجود وسيُستبدل.",
              file=sys.stderr)


def _load_docx():
    import importlib.util
    spec = importlib.util.spec_from_file_location("apa_docx", Path(__file__).resolve().parent / "apa_docx.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    if not mod.available():
        die("--docx needs python-docx: pip install python-docx (or: pip install -r requirements.txt)",
            "--docx يحتاج مكتبة python-docx: pip install python-docx (أو: pip install -r requirements.txt)")
    return mod


if __name__ == "__main__":
    main()
