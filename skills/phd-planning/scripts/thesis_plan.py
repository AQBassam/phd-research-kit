#!/usr/bin/env python3
"""thesis_plan.py — backward plan from a deadline, with a weekly Gantt (.xlsx) and milestones.

Usage:
  python3 thesis_plan.py --deadline 2027-09-30 [--start 2026-12-14] [--buffer 0.15]
                         [--phases phases.csv] [--done "Proposal,Ethics approval"]
                         [--lang ar|en] [--out plan.xlsx]

Phases CSV (optional): name,weight[,parallel_with]
  weight = relative effort; durations are allocated proportionally after the buffer.
  parallel_with = name of an earlier phase this one runs alongside (starts together).
Without --phases, a standard PhD sequence is used.
"""
import argparse
import csv
import datetime as dt
import math
import sys

DEFAULT = [
    # name_en, name_ar, weight, parallel_with
    ("Proposal & approval", "إعداد خطة البحث وإقرارها", 8, None),
    ("Ethics approval & access", "الموافقة الأخلاقية وتسهيل المهمة", 4, None),
    ("Literature review (Ch.2)", "الإطار النظري والدراسات السابقة (ف2)", 12, "Ethics approval & access"),
    ("Instrument development & validation", "بناء الأدوات وتحكيمها", 6, None),
    ("Pilot study", "الدراسة الاستطلاعية", 3, None),
    ("Data collection", "جمع البيانات", 10, None),
    ("Methodology chapter (Ch.3)", "المنهجية والإجراءات (ف3)", 4, "Data collection"),
    ("Data analysis", "تحليل البيانات", 7, None),
    ("Results chapter (Ch.4)", "النتائج (ف4)", 5, None),
    ("Discussion & conclusions (Ch.5)", "المناقشة والتوصيات (ف5)", 7, None),
    ("Introduction (Ch.1) & abstract", "الإطار العام (ف1) والمستخلص", 3, None),
    ("Full draft revision with supervisor", "مراجعة المسودة الكاملة مع المشرف", 6, None),
    ("Formatting, references, plagiarism check", "التنسيق والمراجع وفحص الانتحال", 2, None),
    ("Submission", "التسليم", 1, None),
]


def parse_date(s):
    return dt.date.fromisoformat(s)


def load_phases(path):
    if not path:
        return [{"en": e, "ar": a, "w": w, "par": p} for e, a, w, p in DEFAULT]
    out = []
    with open(path, encoding="utf-8-sig") as fh:
        for row in csv.reader(fh):
            if not row or row[0].strip().lower() in ("name", "phase", "المرحلة"):
                continue
            out.append({"en": row[0].strip(), "ar": row[0].strip(), "w": float(row[1]),
                        "par": row[2].strip() if len(row) > 2 and row[2].strip() else None})
    return out


def plan(phases, start, deadline, buffer, done):
    total_days = (deadline - start).days
    if total_days < 28:
        sys.exit("Less than 4 weeks to the deadline — plan by days, not by this tool.")
    usable = total_days * (1 - buffer)
    todo = [p for p in phases if p["en"] not in done and p["ar"] not in done]
    seq_weight = sum(p["w"] for p in todo if not p["par"] or p["par"] in done)
    rows, by_name, cursor = [], {}, start
    for p in todo:
        dur = max(3, round(usable * p["w"] / seq_weight))
        if p["par"] and p["par"] in by_name:
            s = by_name[p["par"]]["start"]
            e = s + dt.timedelta(days=dur - 1)
        else:
            s = cursor
            e = s + dt.timedelta(days=dur - 1)
            cursor = e + dt.timedelta(days=1)
        r = {**p, "start": s, "end": e, "days": dur}
        rows.append(r)
        by_name[p["en"]] = r
    last_end = max(r["end"] for r in rows)
    return rows, last_end


def write_xlsx(rows, start, deadline, last_end, lang, out):
    try:
        from openpyxl import Workbook
        from openpyxl.styles import Alignment, Font, PatternFill, Border, Side
        from openpyxl.utils import get_column_letter
    except ImportError:
        print("openpyxl not installed — skipping .xlsx (pip install openpyxl)")
        return
    wb = Workbook()
    ws = wb.active
    ws.title = "خطة الأطروحة" if lang == "ar" else "Thesis plan"
    ws.sheet_view.rightToLeft = lang == "ar"
    accent = PatternFill("solid", fgColor="009BB7")
    light = PatternFill("solid", fgColor="CCEFF4")
    head_font = Font(bold=True, color="FFFFFF", name="Tajawal" if lang == "ar" else "Calibri")
    base_font = Font(name="Tajawal" if lang == "ar" else "Calibri")
    thin = Side(style="thin", color="DDDDDD")
    headers = (["#", "المرحلة", "البداية", "النهاية", "الأيام", "الحالة"] if lang == "ar"
               else ["#", "Phase", "Start", "End", "Days", "Status"])
    week0 = start - dt.timedelta(days=start.weekday() + 1 if start.weekday() != 6 else 0)  # Sunday-start weeks
    n_weeks = math.ceil(((max(deadline, last_end) - week0).days + 1) / 7)
    for c, h in enumerate(headers, 1):
        cell = ws.cell(row=1, column=c, value=h)
        cell.fill, cell.font = accent, head_font
        cell.alignment = Alignment(horizontal="center", vertical="center")
    for w in range(n_weeks):
        d = week0 + dt.timedelta(weeks=w)
        cell = ws.cell(row=1, column=len(headers) + 1 + w, value=d.strftime("%d/%m"))
        cell.fill, cell.font = accent, Font(bold=True, color="FFFFFF", size=8)
        cell.alignment = Alignment(text_rotation=90, horizontal="center")
        ws.column_dimensions[get_column_letter(len(headers) + 1 + w)].width = 3.2
    for i, r in enumerate(rows, 2):
        vals = [i - 1, r["ar"] if lang == "ar" else r["en"], r["start"], r["end"], r["days"],
                "لم تبدأ" if lang == "ar" else "Not started"]
        for c, v in enumerate(vals, 1):
            cell = ws.cell(row=i, column=c, value=v)
            cell.font = base_font
            cell.border = Border(bottom=thin)
            if isinstance(v, dt.date):
                cell.number_format = "yyyy-mm-dd"
        for w in range(n_weeks):
            ws_start = week0 + dt.timedelta(weeks=w)
            ws_end = ws_start + dt.timedelta(days=6)
            cell = ws.cell(row=i, column=len(headers) + 1 + w)
            cell.border = Border(left=thin, right=thin, bottom=thin)
            if r["start"] <= ws_end and r["end"] >= ws_start:
                cell.fill = accent if (i % 2 == 0) else light
    dl_row = len(rows) + 2
    ws.cell(row=dl_row, column=2, value=("الموعد النهائي" if lang == "ar" else "Deadline")).font = Font(bold=True)
    ws.cell(row=dl_row, column=4, value=deadline).number_format = "yyyy-mm-dd"
    dlw = (deadline - week0).days // 7
    ws.cell(row=dl_row, column=len(headers) + 1 + dlw).fill = PatternFill("solid", fgColor="C0392B")
    widths = [4, 42, 12, 12, 7, 12]
    for c, w in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(c)].width = w
    ws.freeze_panes = ws.cell(row=2, column=len(headers) + 1)
    wb.save(out)
    print(f"Gantt written: {out}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--deadline", required=True)
    ap.add_argument("--start", default=dt.date.today().isoformat())
    ap.add_argument("--buffer", type=float, default=0.15)
    ap.add_argument("--phases")
    ap.add_argument("--done", default="")
    ap.add_argument("--lang", choices=["ar", "en"], default="ar")
    ap.add_argument("--out", default="thesis_plan.xlsx")
    a = ap.parse_args()
    start, deadline = parse_date(a.start), parse_date(a.deadline)
    done = {d.strip() for d in a.done.split(",") if d.strip()}
    rows, last_end = plan(load_phases(a.phases), start, deadline, a.buffer, done)
    total = (deadline - start).days
    print(f"Window: {start} → {deadline} = {total} days ({total / 7:.1f} weeks); "
          f"buffer {a.buffer:.0%} = {round(total * a.buffer)} days held before the deadline")
    for r in rows:
        name = r["ar"] if a.lang == "ar" else r["en"]
        par_row = next((x for x in rows if x["en"] == r["par"]), None)
        par_name = (par_row["ar"] if a.lang == "ar" else par_row["en"]) if par_row else r["par"]
        par = (f"  (بالتوازي مع {par_name})" if a.lang == "ar" else f"  (parallel with {par_name})") if r["par"] else ""
        print(f"  {r['start']} → {r['end']}  {r['days']:>4} d  {name}{par}")
    slack = (deadline - last_end).days
    print(f"Last task ends {last_end}; slack before deadline: {slack} days")
    if slack < 0:
        print("WARNING: plan overruns the deadline — cut scope or reduce weights.")
    write_xlsx(rows, start, deadline, last_end, a.lang, a.out)


if __name__ == "__main__":
    main()
