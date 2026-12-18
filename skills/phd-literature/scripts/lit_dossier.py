#!/usr/bin/env python3
"""lit_dossier.py — the literature dossier: templates, PRISMA counts, workbook and readiness gate.

The dossier is a folder of plain CSV files the student fills in (with Claude's help) while
reviewing the literature. This script never fills a cell with content: it creates the
templates, counts, cross-checks the files against each other, and says what is missing.

  init       create the template files in a folder (existing files are never overwritten)
  prisma     PRISMA 2020 flow counts from search_log + records + screening
  readiness  13-criterion gate: READY to move to the methodology chapter, or what is missing
  build      one Excel workbook of the whole dossier (readiness and PRISMA sheets first)
  agreement  two screeners: observed agreement, Cohen's kappa and PABAK, and the records to resolve
  asreview-export   unscreened records as a CSV that ASReview LAB imports (it only ORDERS them)
  asreview-import   the records the student labelled in ASReview LAB -> screening.csv (unlabelled stay unscreened)
  paperqa-manifest  the manifest PaperQA2 reads (file_location, doi, title) for the INCLUDED studies only
  paperqa-import    PaperQA2 answers -> evidence_paperqa.csv, every row tagged [غير متحقق] until the student
                    confirms the page in the PDF (nothing enters the matrix before that)

Examples:
  python3 lit_dossier.py init --dir my_review --lang ar
  python3 lit_dossier.py readiness --dir my_review
  python3 lit_dossier.py build --dir my_review --out dossier.xlsx --lang ar
"""
import argparse
import csv
import io
import json
import platform
import re
import statistics
import sys
for _stream in (sys.stdout, sys.stderr):  # UTF-8 output on Windows consoles and pipes (P-01)
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass
from collections import Counter, OrderedDict
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lit_search as ls  # noqa: E402

VERSION = "1.10.1"

TEMPLATES = OrderedDict([
    ("protocol.csv", (["item", "value"], [
        ["review_question", ""], ["framework", "PICo | PEO | PICO | SPIDER"], ["inclusion_criteria", ""],
        ["exclusion_criteria", ""], ["years", ""], ["languages", "ar; en"], ["publication_types", ""],
        ["databases_planned", ""], ["arabic_sources_exception", ""], ["effect_fallback", ""],
        ["prioritisation_tool", ""], ["stopping_rule", ""], ["date_protocol_fixed", ""]])),
    ("concepts.csv", (["concept", "role", "en_terms", "ar_terms", "notes"], [])),
    ("search_log.csv", (ls.LOG_COLS, [])),
    ("records.csv", (ls.RECORD_COLS, [])),
    ("known_studies.csv", (["title", "year", "doi"], [])),
    ("screening.csv", (["record_id", "stage", "decision", "reason", "reviewer"], [])),
    ("verify.csv", (ls.VERIFY_COLS, [])),
    ("matrix.csv", (["record_id", "citation", "country", "setting", "design", "participants", "sample_n",
                     "instruments_used", "constructs", "theory", "key_findings", "effect_reported",
                     "limitations", "relevance"], [])),
    ("appraisal.csv", (["record_id", "tool", "overall", "main_concerns", "appraiser"], [])),
    ("instruments.csv", (["construct", "instrument", "authors_year", "items", "subscales", "response_scale",
                         "reliability_reported", "validity_evidence", "arabic_version", "used_in_records",
                         "permission"], [])),
    ("effects_input.csv", (["record_id", "outcome", "stat", "m1", "sd1", "n1", "m2", "sd2", "n2", "t", "n", "f",
                           "r", "or", "or_lo", "or_hi", "a", "b", "c", "d", "eta2"], [])),
    ("gaps.csv", (["gap_id", "type", "statement", "supporting_records", "evidence_search", "claim_strength",
                   "implication_for_design"], [])),
    ("handoff.csv", (["area", "decision_candidate", "evidence_records", "gap_ids", "alternatives_considered",
                      "status"], [
        ["theory_framework", "", "", "", "", ""], ["design", "", "", "", "", ""],
        ["population_sampling", "", "", "", "", ""], ["instruments", "", "", "", "", ""],
        ["sample_size", "", "", "", "", ""], ["analysis", "", "", "", "", ""]])),
])

ROLES_NEEDING_INSTRUMENT = {"outcome", "phenomenon", "exposure", "independent", "dependent", "mediator", "moderator"}
GAP_TYPES = {"evidence", "knowledge", "methodological", "empirical", "theoretical", "population", "contextual", "practical"}
APPRAISAL_TOOLS = r"\b(CASP|JBI|Joanna Briggs|MMAT\d*|RoB\s?\d*|risk of bias|ROBINS(-I)?|AXIS|AACODS|COSMIN|AMSTAR\s?\d*|NOS|Newcastle)\b"
ABSOLUTE = re.compile(r"\b(no stud(y|ies) (has|have)|never been|لا توجد (أي )?دراسة|لم تتناول أي دراسة|لم يسبق)", re.I)


STAGES, DECISIONS = ls.STAGES, ls.DECISIONS
ARABIC_DBS = re.compile(r"mandumah|منظومة|manhal|منهل|marefa|معرفة|shamaa|شمعة|\bEKB\b|بنك المعرفة|ARCI|askzad|"
                        r"المكتبة الرقمية السعودية|saudi digital library|arab world research source|\bAWRS\b|"
                        r"arabic citation|المجلات العلمية المصرية", re.I)


def rd(d, name):
    rows = ls.read_csv(Path(d) / name)
    if name == "records.csv" and rows and "record_id" not in rows[0]:
        ls.die("records.csv has no 'record_id' column: it must come from lit_search.py (or keep its header).")
    return rows


def db_key(name):
    return re.sub(r"\s+", " ", (name or "").strip()).casefold()


def num(x):
    try:
        return float(str(x).strip())
    except (TypeError, ValueError):
        return None


def cells(row, *cols):
    return all((row.get(c) or "").strip() for c in cols)


def split_ids(s):
    return [x for x in re.split(r"[;,\s|]+", s or "") if x]

# ---------------------------------------------------------------- init


def cmd_init(a):
    d = Path(a.dir)
    d.mkdir(parents=True, exist_ok=True)
    made, kept = [], []
    for name, (cols, rows) in TEMPLATES.items():
        p = d / name
        if p.exists():
            kept.append(name)
            continue
        if name == "protocol.csv":
            rows = [[k, ("ar; en" if a.lang == "ar" else "en") if k == "languages" else v] for k, v in rows]
        with open(p, "w", encoding="utf-8-sig", newline="") as f:
            w = csv.writer(f)
            w.writerow(cols)
            w.writerows(rows)
        made.append(name)
    print(f"Dossier folder: {d.resolve()}")
    print(f"  created: {', '.join(made) if made else 'none'}")
    if kept:
        print(f"  kept as they were (not overwritten): {', '.join(kept)}")
    print("Start with protocol.csv, concepts.csv and known_studies.csv (5–10 key studies you already know), "
          "before running any search.")

# ---------------------------------------------------------------- screening logic


def screening_problems(screening):
    return ls.screening_problems(screening)


def final_decisions(screening):
    return ls.final_decisions(screening)


def included(d):
    fin = final_decisions(rd(d, "screening.csv"))
    return [rid for rid, (st, dec, _) in fin.items() if st == "full_text" and dec == "include"]

# ---------------------------------------------------------------- prioritised screening (ASReview LAB)

ASR_NOTE = "screened in ASReview LAB (prioritised order)"
STOP_FILE = "prioritisation_stop.csv"
STOP_COLS = ["record_id", "stage", "date", "tool"]


def has_stop_rule(d):
    return any((r.get("item") or "").strip() == "stopping_rule" and (r.get("value") or "").strip()
               for r in rd(d, "protocol.csv"))


def stopped_ids(d, fin=None):
    """Records left unscreened because the pre-registered stopping rule was met (and still undecided).
    Without a stopping rule in protocol.csv there is no prioritisation stop (AA-18)."""
    if not has_stop_rule(d):
        return set()
    fin = fin if fin is not None else final_decisions(rd(d, "screening.csv"))
    return {r["record_id"].strip() for r in ls.read_csv(Path(d) / STOP_FILE)
            if (r.get("record_id") or "").strip() and r["record_id"].strip() not in fin}


def asreview_used(d, scr=None):
    scr = scr if scr is not None else rd(d, "screening.csv")
    return (Path(d) / STOP_FILE).exists() or any("asreview" in (r.get("reason") or "").lower() for r in scr)

# ---------------------------------------------------------------- PRISMA


def prisma_counts(d):
    log, recs, scr = rd(d, "search_log.csv"), rd(d, "records.csv"), rd(d, "screening.csv")
    fin = final_decisions(scr)
    stop = stopped_ids(d, fin)
    db_rows = [r for r in log if not (r.get("query_id") or "").startswith("SNOW")]
    by_db, ret_db, names = Counter(), Counter(), {}
    for r in db_rows:
        k = db_key(r.get("database"))
        names.setdefault(k, (r.get("database") or "").strip())
        got = int(num(r.get("retrieved")) or 0)
        h = (r.get("hits_reported") or "").strip()
        by_db[k] += int(h) if re.fullmatch(r"\d+", h) and int(h) >= got else got  # invalid hits are flagged by C3
        ret_db[k] += got
    identified_db = sum(by_db.values())
    retrieved_db = sum(ret_db.values())
    db_recs = [r for r in recs if r.get("source") in ("search", "manual")]
    other_recs = [r for r in recs if r.get("source") in ("backward", "forward")]
    dup_removed = retrieved_db - len(db_recs)
    stage_of = {rid: v for rid, v in fin.items()}

    def flow(group):
        ids = [r["record_id"] for r in group]
        ta = [i for i in ids if any(s.get("record_id") == i and s.get("stage", "").lower() == "title_abstract" for s in scr)]
        ta_excl = [i for i in ids if stage_of.get(i, ("", "", ""))[:2] == ("title_abstract", "exclude")]
        ft_rows = [i for i in ids if stage_of.get(i, ("",))[0] == "full_text"]
        not_ret = [i for i in ft_rows if stage_of[i][1] == "not_retrieved"]
        ft_excl = [i for i in ft_rows if stage_of[i][1] == "exclude"]
        inc = [i for i in ft_rows if stage_of[i][1] == "include"]
        reasons = Counter(stage_of[i][2] or "(no reason given)" for i in ft_excl)
        screened = len([i for i in ids if i in stage_of])
        return {"screened": screened, "ta_screened_explicit": len(ta), "excluded_title_abstract": len(ta_excl),
                "sought": len(ft_rows), "not_retrieved": len(not_ret), "assessed": len(ft_rows) - len(not_ret),
                "excluded_full_text": len(ft_excl), "reasons": reasons, "included": len(inc),
                "stopped": len([i for i in ids if i in stop]),
                "unscreened": len([i for i in ids if i not in stage_of and i not in stop])}

    snow_ret = sum(int(r.get("retrieved") or 0) for r in log if (r.get("query_id") or "").startswith("SNOW"))
    return {"by_db": Counter({names[k]: v for k, v in by_db.items()}),
            "ret_db": Counter({names[k]: v for k, v in ret_db.items()}),
            "identified_db": identified_db, "retrieved_db": retrieved_db, "duplicates_removed": dup_removed,
            "db": flow(db_recs), "other_identified": snow_ret, "other_unique": len(other_recs),
            "other": flow(other_recs)}


def prisma_lines(c):
    L = ["PRISMA 2020 flow (counts from your files)", "", "Identification — databases and registers:"]
    for db, n in c["by_db"].items():
        got = c["ret_db"][db]
        L.append(f"  {db}: n = {n}" + (f"  (only {got} exported for screening)" if got < n else ""))
    L += [f"  Records identified: n = {c['identified_db']}"]
    if c["retrieved_db"] < c["identified_db"]:
        L.append(f"  Records not exported for screening (beyond the retrieval limit): "
                 f"n = {c['identified_db'] - c['retrieved_db']}  <- report and justify this in the methods")
    L += [f"  Duplicates removed before screening: n = {c['duplicates_removed']}"]
    for label, f in (("Screening — databases", c["db"]), ("Other methods — citation searching", c["other"])):
        L.append(f"{label}:")
        if label.startswith("Other"):
            L.append(f"  Records identified: n = {c['other_identified']} (unique new: {c['other_unique']})")
        L += [f"  Records screened: n = {f['screened']}" + (f"  (not yet screened: {f['unscreened']})" if f["unscreened"] else "")]
        if f["stopped"]:
            L.append(f"  Records not screened — prioritisation stop (pre-registered stopping rule): n = {f['stopped']}")
        L += [f"  Excluded at title/abstract: n = {f['excluded_title_abstract']}",
              f"  Reports sought for retrieval: n = {f['sought']}",
              f"  Reports not retrieved: n = {f['not_retrieved']}",
              f"  Reports assessed for eligibility: n = {f['assessed']}",
              f"  Reports excluded: n = {f['excluded_full_text']}"]
        for reason, n in f["reasons"].most_common():
            L.append(f"      {reason}: n = {n}")
        L.append(f"  Included: n = {f['included']}")
    L.append(f"Studies included in the review: n = {c['db']['included'] + c['other']['included']}")
    return L


def cmd_prisma(a):
    print("\n".join(prisma_lines(prisma_counts(a.dir))))

# ---------------------------------------------------------------- readiness

AR_LABELS = {
    "C1": "بروتوكول البحث مثبت قبل البحث", "C2": "تنوّع المصادر (ومنها العربية)", "C3": "سجل البحث مكتمل وقابل للإعادة",
    "C4": "اختبار الاستدعاء على الدراسات المعروفة", "C5": "تشبّع تتبّع الاستشهادات", "C6": "الفرز مكتمل بأسباب الاستبعاد",
    "C7": "التحقق من وجود الدراسات المشمولة وعدم سحبها", "C8": "مصفوفة الاستخلاص لكل دراسة مشمولة",
    "C9": "تقييم الجودة لكل دراسة مشمولة", "C10": "جرد الأدوات لكل مفهوم يُقاس", "C11": "أحجام الأثر لتخطيط العينة",
    "C12": "الفجوات موثقة ببحث يثبتها", "C13": "حزمة الانتقال للمنهجية",
}


def readiness(d, lang_override=None):
    res = []

    def add(cid, name, status, detail, fix=""):
        res.append({"id": cid, "criterion": name, "criterion_ar": AR_LABELS[cid], "status": status,
                    "detail": detail, "fix": fix})

    proto = {r.get("item", "").strip(): (r.get("value") or "").strip() for r in rd(d, "protocol.csv")}
    langs = (lang_override or proto.get("languages", "")).lower()
    arabic = "ar" in re.split(r"[;,\s]+", langs) or "عرب" in langs
    concepts = rd(d, "concepts.csv")
    log, recs = rd(d, "search_log.csv"), rd(d, "records.csv")
    rec_ids = {r["record_id"] for r in recs}
    fin = final_decisions(rd(d, "screening.csv"))
    inc = [rid for rid, (st, dec, _) in fin.items() if st == "full_text" and dec == "include"]

    # C1 protocol
    miss = [k for k in ("review_question", "inclusion_criteria", "exclusion_criteria", "years", "languages")
            if not proto.get(k)]
    bad_c = [c.get("concept", "?") for c in concepts if not (c.get("en_terms") or "").strip()
             or (arabic and not (c.get("ar_terms") or "").strip())]
    if not proto:
        add("C1", "Protocol fixed before searching", "FAIL", "protocol.csv missing or empty", "run init and fill protocol.csv")
    elif miss or len(concepts) < 2 or bad_c:
        det = []
        if miss:
            det.append("empty: " + ", ".join(miss))
        if len(concepts) < 2:
            det.append(f"{len(concepts)} concept(s) in concepts.csv (need ≥ 2)")
        if bad_c:
            det.append("concepts without " + ("English and Arabic" if arabic else "English") + " terms: " + ", ".join(bad_c))
        add("C1", "Protocol fixed before searching", "FAIL", "; ".join(det),
            "complete protocol.csv and concepts.csv (synonyms in both languages)")
    else:
        fixed = proto.get("date_protocol_fixed", "")
        dates = [r.get("date") for r in log if re.match(r"\d{4}-\d{2}-\d{2}$", r.get("date") or "")]
        first = min(dates) if dates else ""
        if not re.match(r"\d{4}-\d{2}-\d{2}$", fixed):
            add("C1", "Protocol fixed before searching", "FAIL", "date_protocol_fixed is empty or not YYYY-MM-DD",
                "write the date the protocol was fixed (before the first search)")
        elif first and first < fixed:
            add("C1", "Protocol fixed before searching", "WARN",
                f"protocol dated {fixed}, after the first search ({first})",
                "report the protocol changes made after searching started as deviations")
        else:
            add("C1", "Protocol fixed before searching", "PASS",
                f"{len(concepts)} concepts; languages: {proto['languages']}; fixed {fixed}")

    # C2 sources
    dbmap = {}
    for r in log:
        if not (r.get("query_id") or "").startswith("SNOW") and (r.get("database") or "").strip():
            dbmap.setdefault(db_key(r["database"]), r["database"].strip())
    dbs = sorted(dbmap.values())
    ar_rec_dbs = {db_key(x.get("database")) for x in recs
                  if x.get("source") == "manual" and (x.get("language") == "ar" or ls.bt.is_arabic(x.get("title", "")))}
    ar_db = sorted(v for k, v in dbmap.items() if ARABIC_DBS.search(v) or k in ar_rec_dbs)
    if len(dbs) < 3:
        add("C2", "Sources: at least 3 databases", "FAIL", f"{len(dbs)} database(s): {', '.join(dbs) or 'none'}",
            "add databases (e.g. ERIC/Scopus/Web of Science + an Arabic database) and log each search")
    elif arabic and not ar_db and not proto.get("arabic_sources_exception"):
        add("C2", "Sources: at least 3 databases", "FAIL", f"{len(dbs)} databases but no Arabic database (an Arabic query in an international database does not count)",
            "search an Arabic database (Dar Almandumah, Al Manhal, E-Marefa, Shamaa) and import the results, "
            "or justify in protocol.csv → arabic_sources_exception")
    else:
        add("C2", "Sources: at least 3 databases", "PASS",
            f"{len(dbs)} databases: {', '.join(dbs)}" + (f"; Arabic: {', '.join(ar_db)}" if ar_db else
                                                        ("; Arabic exception: " + proto.get("arabic_sources_exception", "") if arabic else "")))

    # C3 search log
    db_log = [r for r in log if not (r.get("query_id") or "").startswith("SNOW")]
    incomplete = [r.get("query_id") or "?" for r in db_log if not cells(r, "query_id", "date", "database", "query", "hits_reported")]
    badhits = []
    for r in db_log:
        h, got = (r.get("hits_reported") or "").strip(), num(r.get("retrieved")) or 0
        if h and (not re.fullmatch(r"\d+", h) or int(h) < got):
            badhits.append(f"{r.get('query_id') or '?'} (hits '{h}', retrieved {int(got)})")
    if not db_log:
        add("C3", "Search log complete", "FAIL", "no searches logged", "run lit_search.py search / import")
    elif incomplete or badhits:
        add("C3", "Search log complete", "FAIL",
            "; ".join(x for x in ["rows missing date, query or hits: " + ", ".join(incomplete) if incomplete else "",
                                  "hits must be a whole number ≥ records retrieved: " + ", ".join(badhits) if badhits else ""] if x),
            "fill the missing cells (hits = the number the database showed)")
    else:
        add("C3", "Search log complete", "PASS", f"{len(db_log)} searches, each with date, exact string and hits")

    # C4 recall
    known = rd(d, "known_studies.csv")
    known = [k for k in known if (k.get("title") or k.get("doi") or "").strip()]
    if len(known) < 5:
        add("C4", "Recall ≥ 90% on ≥ 5 known studies", "FAIL", f"{len(known)} known studies listed",
            "list 5–10 key studies you knew before searching in known_studies.csv")
    else:
        found = [k for k in known if ls.best_match(k, recs)[1] >= 0.9]
        rec = len(found) / len(known)
        missing = [k.get("title") or k.get("doi") for k in known if k not in found]
        if rec >= 0.9:
            add("C4", "Recall ≥ 90% on ≥ 5 known studies", "PASS", f"{len(found)}/{len(known)} = {rec:.0%}")
        else:
            add("C4", "Recall ≥ 90% on ≥ 5 known studies", "FAIL", f"{len(found)}/{len(known)} = {rec:.0%}; missing: "
                + "; ".join(m[:60] for m in missing), "add the missing studies' terms to concepts.csv and search again")

    # C5 snowball saturation
    rounds = sorted({int(r["round"]) for r in recs if (r.get("round") or "0").isdigit() and int(r["round"]) > 0})
    snow_log = [r for r in log if (r.get("query_id") or "").startswith("SNOW")]
    if not snow_log:
        add("C5", "Citation chasing reached saturation", "FAIL", "no backward/forward citation searching logged",
            "run lit_search.py snowball --round 1 on your included studies")
    else:
        seeded = [r for r in snow_log if re.match(r"\s*[1-9]\d* seed", r.get("query") or "")]
        latest = {}  # the last row logged for each round wins (a re-run replaces a truncated run)
        for r in snow_log:
            latest[int(re.sub(r"\D", "", r["query_id"]) or 0)] = r
        last_log = latest[max(latest)]
        last_round = int(re.sub(r"\D", "", last_log["query_id"]) or 0)
        new_last = int(last_log.get("new_records") or 0)
        rr = [r["record_id"] for r in recs if r.get("round") == str(last_round)]
        unscreened = [i for i in rr if i not in fin]
        inc_last = [i for i in rr if i in inc]
        trunc = sorted(k for k, r in latest.items() if re.search(r"TRUNCATED", r.get("notes") or ""))
        if not seeded:
            add("C5", "Citation chasing reached saturation", "FAIL",
                "no snowball round started from included studies (a round without seeds is not citation chasing)",
                "include studies first, then run lit_search.py snowball --round 1")
        elif trunc:
            add("C5", "Citation chasing reached saturation", "FAIL",
                f"round(s) {', '.join(map(str, trunc))} truncated (citing works not all fetched): the chase is incomplete",
                f"re-run snowball --round {trunc[0]} with a higher --max-forward, then continue to saturation")
        elif new_last == 0 or (not unscreened and not inc_last and rr):
            add("C5", "Citation chasing reached saturation", "PASS",
                f"round {last_round} added {'no new records' if new_last == 0 else 'no new included study'}")
        elif unscreened:
            add("C5", "Citation chasing reached saturation", "FAIL",
                f"round {last_round}: {len(unscreened)} new record(s) not screened yet", "screen them, then run the next round")
        else:
            add("C5", "Citation chasing reached saturation", "FAIL",
                f"round {last_round} found {len(inc_last)} new included study(ies)", f"run snowball --round {last_round + 1}")

    # C6 screening
    scr_rows = rd(d, "screening.csv")
    rule = proto.get("stopping_rule", "")
    stop = stopped_ids(d, fin) if rule else set()
    uns = [i for i in rec_ids if i not in fin and i not in stop]
    pending = [i for i, (st, dec, _) in fin.items() if dec in ("maybe", "", "pending") or (st == "title_abstract" and dec == "include")]
    noreason = [i for i, (st, dec, why) in fin.items() if st == "full_text" and dec in ("exclude", "not_retrieved") and not why]
    unknown = [i for i in fin if i not in rec_ids]
    invalid, conflicts = screening_problems(rd(d, "screening.csv"))
    if uns or pending or noreason or unknown or not inc or invalid or conflicts:
        det = []
        if invalid:
            det.append(f"{len(invalid)} row(s) with stage/decision outside {sorted(STAGES)} / {sorted(DECISIONS)}: "
                       + "; ".join(invalid[:5]))
        if conflicts:
            det.append(f"{len(conflicts)} unresolved disagreement(s) (add a row with reviewer 'consensus'): "
                       + "; ".join(conflicts[:5]))
        if uns:
            det.append(f"{len(uns)} record(s) never screened")
        if pending:
            det.append(f"{len(pending)} awaiting a full-text decision")
        if noreason:
            det.append(f"{len(noreason)} full-text exclusion(s) without a reason: {' '.join(sorted(noreason)[:10])}")
        if unknown:
            det.append(f"screening.csv names unknown record(s): {' '.join(sorted(unknown)[:10])}")
        if not inc:
            det.append("no study included")
        add("C6", "Screening complete with reasons", "FAIL", "; ".join(det), "finish screening.csv")
    else:
        det6 = f"{len(rec_ids) - len(stop)} records screened; {len(inc)} included"
        if stop:
            det6 += f"; {len(stop)} not screened under the stopping rule (PRISMA box 'prioritisation stop')"
        if asreview_used(d, scr_rows) and not rule:
            add("C6", "Screening complete with reasons", "WARN", det6 + "; ASReview LAB was used but no stopping rule "
                "is logged in protocol.csv", "write the pre-registered stopping rule in protocol.csv → stopping_rule "
                "and report it in the methods")
        else:
            add("C6", "Screening complete with reasons", "PASS", det6)

    # C7 verification
    ver = {r["record_id"]: r for r in rd(d, "verify.csv")}
    rec_by = {r["record_id"]: r for r in recs}
    probs = []
    for i in inc:
        v = ver.get(i)
        if rec_by.get(i, {}).get("is_retracted") == "yes" or (v and v.get("status") == "RETRACTED"):
            probs.append(f"{i} RETRACTED")
        elif not v:
            probs.append(f"{i} not verified")
        elif v.get("status") != "VERIFIED" and not (v.get("manual_check") or "").strip():
            probs.append(f"{i} {v.get('status')} without manual_check")
    if probs:
        add("C7", "Included studies exist and are not retracted", "FAIL", "; ".join(probs[:12]) + (" ..." if len(probs) > 12 else ""),
            "run lit_search.py verify --screening screening.csv; resolve each flag and note where in manual_check; "
            "exclude retracted studies (or cite them only as retracted)")
    else:
        add("C7", "Included studies exist and are not retracted", "PASS", f"{len(inc)} included studies verified")

    # C8 matrix
    mat = {r.get("record_id", "").strip(): r for r in rd(d, "matrix.csv")}
    gaps8 = [i for i in inc if i not in mat or not cells(mat[i], "design", "participants", "key_findings")]
    add("C8", "Extraction matrix for every included study", "FAIL" if gaps8 else "PASS",
        (f"{len(gaps8)} included stud(ies) missing a row or design/participants/key_findings: " + " ".join(gaps8[:12]))
        if gaps8 else f"{len(inc)} rows complete", "complete matrix.csv from the full texts" if gaps8 else "")

    # C9 appraisal
    app = {r.get("record_id", "").strip(): r for r in rd(d, "appraisal.csv")}
    not_done = re.compile(r"^\s*(none|n a|na|not appraised|pending|tbd|لا يوجد|لم يقيم|لم يتم التقييم)?\s*$", re.I)
    gaps9 = [i for i in inc if i not in app or not cells(app[i], "tool", "overall")
             or not_done.match(ls.bt.norm_text(app[i]["overall"]))]
    badtool = [i for i in inc if i in app and i not in gaps9 and not re.search(APPRAISAL_TOOLS, app[i].get("tool", ""), re.I)]
    det9 = []
    if gaps9:
        det9.append(f"{len(gaps9)} without a tool and an overall judgement: " + " ".join(gaps9[:12]))
    if badtool:
        det9.append(f"{len(badtool)} with a tool not listed in appraisal-tools.md (reporting checklists such as "
                    "STROBE/COREQ do not count): " + " ".join(badtool[:12]))
    add("C9", "Quality appraisal for every included study", "FAIL" if det9 else "PASS",
        "; ".join(det9) if det9 else f"{len(inc)} appraised",
        "appraise with the tool matching each design (see appraisal-tools.md)" if det9 else "")

    # C10 instruments
    inst = rd(d, "instruments.csv")
    need = [c.get("concept", "").strip() for c in concepts if (c.get("role") or "").strip().lower() in ROLES_NEEDING_INSTRUMENT]
    have = {bt_norm(r.get("construct", "")) for r in inst if (r.get("instrument") or "").strip()}
    lack = [c for c in need if bt_norm(c) not in have]
    if not need:
        add("C10", "Instrument inventory for each measured concept", "FAIL",
            "no concept has role outcome/phenomenon/exposure in concepts.csv", "set the role column so the check can run")
    elif lack:
        add("C10", "Instrument inventory for each measured concept", "FAIL", "no instrument row for: " + ", ".join(lack),
            "list the instruments found for each (or one row with instrument 'none found' and where you looked)")
    else:
        nf = [r.get("construct") for r in inst if re.search(r"none found|لا توجد|لم يُعثر", r.get("instrument", ""), re.I)]
        add("C10", "Instrument inventory for each measured concept", "PASS",
            f"{len(need)} concept(s) covered" + (f"; none found for: {', '.join(nf)} (instrument to be built)" if nf else ""))

    # C11 effects
    eff = [r for r in rd(d, "effects.csv") if num(r.get("d")) is not None and not r.get("error")]
    orphan = sorted({r.get("record_id", "") for r in eff if r.get("record_id", "") not in inc})
    fb = proto.get("effect_fallback", "")
    if eff and orphan:
        add("C11", "Effect sizes for sample-size planning", "FAIL",
            "effects.csv names record(s) that are not included studies: " + " ".join(orphan[:10]),
            "every effect must come from an included study (record_id from records.csv)")
    elif eff:
        by = {}
        for r in eff:
            if (r.get("stat") or "").lower() != "paired":
                by.setdefault(r.get("outcome") or "(all)", []).append(abs(num(r["d"])))
        parts = []
        for o, v in by.items():
            if not v:
                continue
            v.sort()
            plan = statistics.quantiles(v, n=4)[0] if len(v) >= 4 else v[0]
            parts.append(f"{o}: k = {len(v)}, median d = {statistics.median(v):.2f}, planning d ≈ {plan:.2f}")
        add("C11", "Effect sizes for sample-size planning", "PASS", "; ".join(parts) or f"{len(eff)} effect(s)")
    elif fb:
        add("C11", "Effect sizes for sample-size planning", "WARN", "no converted effects; fallback declared: " + fb,
            "state the fallback and its justification in the methodology chapter")
    else:
        add("C11", "Effect sizes for sample-size planning", "FAIL", "effects.csv missing or empty and no effect_fallback",
            "fill effects_input.csv and run effect_sizes.py batch --in effects_input.csv --out effects.csv; for a "
            "qualitative study write the reason in protocol.csv → effect_fallback")

    # C12 gaps
    gaps = rd(d, "gaps.csv")
    qids = {r.get("query_id") for r in log}
    p12, w12 = [], []
    for g in gaps:
        gid = g.get("gap_id") or "?"
        if not cells(g, "statement", "supporting_records", "evidence_search", "claim_strength"):
            p12.append(f"{gid} incomplete")
            continue
        badq = [q for q in split_ids(g["evidence_search"]) if q not in qids]
        badr = [x for x in split_ids(g["supporting_records"]) if x not in rec_ids]
        if badq:
            p12.append(f"{gid} cites unknown search(es) {' '.join(badq)}")
        if badr:
            p12.append(f"{gid} cites unknown record(s) {' '.join(badr)}")
        if (g.get("type") or "").strip().lower() not in GAP_TYPES:
            w12.append(f"{gid} type '{g.get('type', '')}' not in {sorted(GAP_TYPES)}")
        if ABSOLUTE.search(g["statement"]):
            w12.append(f"{gid} absolute wording: say 'no study found in [databases] up to [date]'")
    if not gaps:
        add("C12", "Gaps backed by documented searches", "FAIL", "gaps.csv is empty", "write each gap with the searches that show it")
    elif p12:
        add("C12", "Gaps backed by documented searches", "FAIL", "; ".join(p12), "link each gap to search_log query_ids and record_ids")
    else:
        add("C12", "Gaps backed by documented searches", "WARN" if w12 else "PASS",
            f"{len(gaps)} gap(s)" + ("; " + "; ".join(w12) if w12 else ""), "reword as noted" if w12 else "")

    # C13 handoff
    ho = {r.get("area", "").strip(): r for r in rd(d, "handoff.csv")}
    areas = ["theory_framework", "design", "population_sampling", "instruments", "sample_size", "analysis"]
    lack13 = [x for x in areas if x not in ho or not cells(ho[x], "decision_candidate", "evidence_records")]
    gap_ids = {(g.get("gap_id") or "").strip() for g in gaps}
    badref = [x for x in areas if x in ho and any(i not in rec_ids and i not in gap_ids
                                                  for i in split_ids(ho[x].get("evidence_records", "")) +
                                                  split_ids(ho[x].get("gap_ids", "")))]
    if lack13 or badref:
        add("C13", "Methodology handoff pack", "FAIL",
            ("missing decision or evidence for: " + ", ".join(lack13) if lack13 else "")
            + ("; unknown record or gap ids in: " + ", ".join(badref) if badref else ""),
            "for each area write the candidate decision the literature supports and the records behind it "
            "(write 'open question' with the reason if undecided)")
    else:
        open_q = [x for x in areas if re.search(r"open|مفتوح", ho[x].get("decision_candidate", "") + ho[x].get("status", ""), re.I)]
        add("C13", "Methodology handoff pack", "WARN" if open_q else "PASS",
            "6 areas filled" + (f"; open: {', '.join(open_q)} (discuss with the supervisor)" if open_q else ""))
    return res


def bt_norm(s):
    return ls.bt.norm_text(s or "")


def verdict(res):
    fails = [r for r in res if r["status"] == "FAIL"]
    return ("READY" if not fails else "NOT READY"), fails


def cmd_readiness(a):
    res = readiness(a.dir, a.lang_override)
    v, fails = verdict(res)
    print(f"Literature dossier readiness — {Path(a.dir).resolve().name} — {date.today().isoformat()}\n")
    for r in res:
        print(f"[{r['status']:4}] {r['id']:3} {r['criterion']} — {r['detail']}")
        if r["status"] != "PASS" and r["fix"]:
            print(f"             fix: {r['fix']}")
    n_pass = sum(r["status"] == "PASS" for r in res)
    n_warn = sum(r["status"] == "WARN" for r in res)
    print(f"\nVERDICT: {v}  ({n_pass} pass, {n_warn} warn, {len(fails)} fail of {len(res)})")
    if fails:
        print("Do first: " + "; ".join(f"{r['id']} {r['criterion']}" for r in fails[:3]))
    sys.exit(0 if v == "READY" else 1)

# ---------------------------------------------------------------- workbook

SHEETS = [("Readiness", "الجاهزية", None), ("PRISMA", "مخطط PRISMA", None), ("Protocol", "البروتوكول", "protocol.csv"),
          ("Concepts", "المفاهيم", "concepts.csv"), ("Search log", "سجل البحث", "search_log.csv"),
          ("Records", "السجلات", "records.csv"), ("Screening", "الفرز", "screening.csv"),
          ("Verification", "التحقق", "verify.csv"), ("Matrix", "مصفوفة الاستخلاص", "matrix.csv"),
          ("Appraisal", "تقييم الجودة", "appraisal.csv"), ("Instruments", "الأدوات", "instruments.csv"),
          ("Effects", "أحجام الأثر", "effects.csv"), ("Gaps", "الفجوات", "gaps.csv"),
          ("Handoff", "حزمة الانتقال", "handoff.csv"), ("Known studies", "الدراسات المعروفة", "known_studies.csv")]


def cmd_build(a):
    try:
        from openpyxl import Workbook
        from openpyxl.styles import Alignment, Font, PatternFill
        from openpyxl.utils import get_column_letter
    except ImportError:
        print("STOP: openpyxl is needed for the workbook: pip install openpyxl", file=sys.stderr)
        sys.exit(2)
    ar = a.lang == "ar"
    res = readiness(a.dir, None)
    v, fails = verdict(res)
    wb = Workbook()
    wb.remove(wb.active)
    head = PatternFill("solid", fgColor="009BB7")
    fills = {"PASS": "D8F3E6", "WARN": "FFF2CC", "FAIL": "F8D7DA"}
    font = "Tajawal" if ar else "Calibri"

    def sheet(title, rows, cols):
        ws = wb.create_sheet(title[:31])
        ws.sheet_view.rightToLeft = ar
        ws.append(cols)
        for c in ws[1]:
            c.font = Font(bold=True, color="FFFFFF", name=font)
            c.fill = head
            c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        for r in rows:
            ws.append([r.get(c, "") if isinstance(r, dict) else r[i] for i, c in enumerate(cols)])
        for i, c in enumerate(cols, 1):
            width = max([len(str(c))] + [min(60, len(str(x.value or ""))) for x in ws[get_column_letter(i)]])
            ws.column_dimensions[get_column_letter(i)].width = max(10, min(60, width + 2))
        for row in ws.iter_rows(min_row=2):
            for c in row:
                c.alignment = Alignment(wrap_text=True, vertical="top", horizontal="right" if ar else "left")
                c.font = Font(name=font)
        ws.freeze_panes = "A2"
        return ws

    name = (lambda en, arn: arn if ar else en)
    rcols = ["id", "criterion_ar" if ar else "criterion", "status", "detail", "fix"]
    if ar:
        res = [dict(r, status={"PASS": "مستوفى", "WARN": "تنبيه", "FAIL": "غير مستوفى"}[r["status"]]) for r in res]
        fills = {"مستوفى": fills["PASS"], "تنبيه": fills["WARN"], "غير مستوفى": fills["FAIL"]}
    ws = sheet(name("Readiness", "الجاهزية"), res, rcols)
    for row in ws.iter_rows(min_row=2):
        st = row[2].value
        row[2].fill = PatternFill("solid", fgColor=fills.get(st, "FFFFFF"))
    ws.append([])
    ws.append(["", ("الحكم" if ar else "VERDICT"), ("جاهز" if v == "READY" else "غير جاهز") if ar else v,
               date.today().isoformat(), ""])
    ws.cell(ws.max_row, 3).font = Font(bold=True, name=font, color="006100" if v == "READY" else "9C0006")
    sheet(name("PRISMA", "مخطط PRISMA"), [[x] for x in prisma_lines(prisma_counts(a.dir))], ["PRISMA 2020"])
    for en, arn, fname in SHEETS[2:]:
        rows = rd(a.dir, fname)
        cols = list(rows[0].keys()) if rows else TEMPLATES.get(fname, ([fname], []))[0]
        sheet(name(en, arn), rows, cols)
    out = Path(a.out)
    wb.save(out)
    print(f"Workbook: {out.resolve()}  ({len(wb.sheetnames)} sheets; readiness: {v})")


# ---------------------------------------------------------------- agreement (two screeners)


def cmd_agreement(a):
    """Observed agreement, Cohen's kappa and PABAK for advance (include/maybe) vs exclude."""
    import unicodedata
    def rid(x):
        x = re.sub(r"[\u200B-\u200F\u2060\uFEFF\u00A0]", "", unicodedata.normalize("NFKC", x or "")).strip()
        return x.translate(str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789"))

    def load(path):
        if not Path(path).exists():
            ls.die(f"file not found: {path}")
        rows = ls.read_csv(path, required=["record_id", "stage", "decision"])
        inv, _ = ls.screening_problems(rows)
        if inv:
            ls.die(f"{path}: {len(inv)} row(s) outside the screening vocabulary, e.g. {inv[0]}")
        out, clash, nr = {}, set(), []
        for r in rows:
            if r["stage"].strip() != a.stage or ls.FINAL_REVIEWER.search(r.get("reviewer") or ""):
                continue
            k, d = rid(r["record_id"]), r["decision"].strip()
            if d == "not_retrieved":
                nr.append(k)
                continue
            if k in out and out[k] != d:
                clash.add(k)
            out[k] = d
        if clash:
            ls.die(f"{path}: {len(clash)} record(s) have two different decisions from this reviewer at stage {a.stage}: "
                   + " ".join(sorted(clash)[:10]) + ". Keep one decision per record per stage in each screener's file.")
        return out, nr
    (A, nrA), (B, nrB) = load(a.a), load(a.b)
    nr = sorted(set(nrA) | set(nrB))
    for k in nr:
        A.pop(k, None)
        B.pop(k, None)
    common = sorted(set(A) & set(B))
    only = sorted(set(A) ^ set(B))
    if not common:
        ls.die(f"no record screened by both reviewers at stage {a.stage} (check the stage name and that record_id values match)")
    if nr:
        print(f"Not retrieved (left out of the table, report separately): {len(nr)} record(s): {' '.join(nr[:10])}")
    adv = lambda d: d in ("include", "maybe")
    n11 = sum(adv(A[r]) and adv(B[r]) for r in common)
    n10 = sum(adv(A[r]) and not adv(B[r]) for r in common)
    n01 = sum(not adv(A[r]) and adv(B[r]) for r in common)
    n00 = sum(not adv(A[r]) and not adv(B[r]) for r in common)
    n = len(common)
    po = (n11 + n00) / n
    pe = ((n11 + n10) / n) * ((n11 + n01) / n) + ((n00 + n01) / n) * ((n00 + n10) / n)
    kappa = (po - pe) / (1 - pe) if pe < 1 else None
    pabak = 2 * po - 1
    print(f"Screening agreement — stage {a.stage}: {n} record(s) screened by both"
          + (f"; {len(only)} screened by only one reviewer (not counted): {' '.join(only[:10])}" if only else ""))
    print(f"                    reviewer B advance   reviewer B exclude")
    print(f"reviewer A advance  {n11:>18}   {n10:>18}")
    print(f"reviewer A exclude  {n01:>18}   {n00:>18}")
    ktxt = f"{kappa:.3f}" if kappa is not None else "undefined (both reviewers used one category only)"
    print(f"Observed agreement = {po:.3f}; Cohen's kappa = {ktxt}; PABAK = {pabak:.3f}")
    prev = ((n11 + n10) / n + (n11 + n01) / n) / 2      # mean share advanced by the two reviewers
    if kappa is not None and (prev < 0.1 or prev > 0.9):
        print("  Note: one decision dominates (prevalence effect), so kappa is deflated even when agreement is high. "
              "Report all three values with the counts.")
    dis = [r for r in common if adv(A[r]) != adv(B[r])]
    if dis:
        print(f"Disagreements to resolve ({len(dis)}): " + " ".join(dis[:30]) + (" ..." if len(dis) > 30 else ""))
        print("  Resolve each by discussion and add one row per record with reviewer 'consensus' to screening.csv.")
    if a.out:
        with open(a.out, "w", encoding="utf-8-sig", newline="") as f:
            w = csv.writer(f)
            w.writerow(["record_id", "stage", "reviewer_a", "reviewer_b"])
            for r in dis:
                w.writerow([r, a.stage, A[r], B[r]])
        print(f"Written: {a.out}")

# ---------------------------------------------------------------- ASReview LAB bridge


def broken_utf8(text):
    """UTF-8 Arabic decoded as Windows-1256 shows as pairs starting with «ط» or «ظ» (AC-03)."""
    pairs = len(re.findall(r"[طظ][\u0600-\u06ff\u0080-\u00ff]", text))
    letters = len(re.findall(r"[\u0600-\u06ff]", text))
    return letters >= 6 and pairs * 2 >= letters * 0.6


def guard_out(d, out, own_header=None):
    """Never let a bridge command write over one of the dossier's files (AA-09). Inside the dossier folder an
    existing file may be replaced only if it is this command's own kind of output (same header) (AB-03)."""
    o = Path(out).resolve()
    own = {(Path(d) / n).resolve() for n in list(TEMPLATES) + [STOP_FILE, "evidence_paperqa.csv", "effects.csv"]}
    if o in own and not (own_header and o.name == "evidence_paperqa.csv" and own_header[0] == "evidence_id"):
        ls.die(f"--out {out} is one of the dossier's own files ({o.name}): choose another file name. Nothing was written.")
    if o.exists() and o.parent == Path(d).resolve():
        first = o.read_bytes()[:4000].decode("utf-8-sig", errors="replace").split("\n", 1)[0].strip().lower()
        if own_header and ";" in first and [c.strip() for c in first.split(";")] == [c.lower() for c in own_header]:
            ls.die(f"{out} was re-saved with ';' as the separator (Excel in an Arabic locale): save it as CSV UTF-8 "
                   "(comma) and run again. Nothing was written; your edits are still in the file.")
        if not own_header or [c.strip() for c in first.split(",")] != [c.lower() for c in own_header]:
            ls.die(f"--out {out} already exists in the dossier folder and is not this command's output: choose "
                   "another file name. Nothing was written.")
    return o


ASR_LABEL_COLS = ["asreview_label", "included", "label", "final_included", "label_included", "included_label",
                  "included_final", "included_flag", "include"]
ASR_ID_COLS = ["kit_record_id", "record_id"]
ASR_PERSONAL = ["asreview_user_email", "asreview_user_name"]


def read_table(path):
    p = Path(path)
    if not p.exists():
        ls.die(f"file not found: {path}")
    if p.suffix.lower() == ".xlsx":
        try:
            from openpyxl import load_workbook
        except ImportError:
            ls.die("openpyxl is needed to read .xlsx: pip install openpyxl (or export CSV from ASReview LAB)")
        ws = load_workbook(p, read_only=True, data_only=True).active
        it = ws.iter_rows(values_only=True)
        head = [str(h or "").strip().lower() for h in next(it, [])]
        return [{h: ("" if v is None else str(v)) for h, v in zip(head, row)} for row in it]
    data = p.read_bytes()
    for enc in ("utf-8-sig", "cp1256"):  # Excel on Arabic Windows saves CSV as cp1256 (AB-07)
        try:
            raw = data.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    else:
        ls.die(f"{p.name} is neither UTF-8 nor Windows-1256: save it as CSV UTF-8. Nothing was written.")
    if enc == "cp1256" and broken_utf8(raw):
        ls.die(f"{p.name} looks like a UTF-8 file with a damaged byte (Arabic would be garbled): open it, save it again "
               "as CSV UTF-8, and re-run. Nothing was written.")
    first = raw.split("\n", 1)[0]
    if p.suffix.lower() in (".tsv", ".tab") or first.count("\t") > max(first.count(","), first.count(";")):
        delim = "\t"
    else:
        delim = ";" if first.count(";") > first.count(",") else ","  # Excel in Arabic/European locales (AA-19)
    # csv reads quoted line breaks itself; str.splitlines() would also split on \x0b, \x1c, U+2028 (AA-13)
    return [{(k or "").strip().lower(): (v or "") for k, v in r.items()}
            for r in csv.DictReader(io.StringIO(raw, newline=""), delimiter=delim)]


def cmd_asreview_export(a):
    recs = rd(a.dir, "records.csv")
    fin = final_decisions(rd(a.dir, "screening.csv"))
    stop = stopped_ids(a.dir, fin)
    if a.stage == "title_abstract":
        todo = [r for r in recs if r["record_id"] not in fin and r["record_id"] not in stop]
    else:
        todo = [r for r in recs if fin.get(r["record_id"], ("", ""))[:2] == ("title_abstract", "include")]
    if not todo:
        ls.die(f"no records waiting for {a.stage} screening: nothing to export.")
    cols = ["kit_record_id", "title", "abstract", "authors", "doi", "year"]
    guard_out(a.dir, a.out, cols)
    with open(a.out, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(cols)
        for r in todo:
            w.writerow([r["record_id"], r.get("title", ""), r.get("abstract", ""), r.get("authors", ""),
                        r.get("doi", ""), r.get("year", "")])
    no_abs = sum(1 for r in todo if not (r.get("abstract") or "").strip())
    print(f"Exported {len(todo)} unscreened record(s) for {a.stage} to {a.out} "
          f"(columns: {', '.join(cols)}; ASReview LAB reads title/abstract/authors/doi and keeps kit_record_id).")
    if no_abs:
        print(f"  Note: {no_abs} record(s) have no abstract; ASReview ranks them on the title only.")
    print("  ASReview LAB only ORDERS the records; every include/exclude is your decision. Before you start, write your "
          "stopping rule in protocol.csv → stopping_rule (e.g. 'stop after 100 consecutive irrelevant records AND all "
          "known/seed studies found; then screen a random 10% of the rest').")


def cmd_asreview_import(a):
    rows = read_table(a.file)
    if not rows:
        ls.die(f"{a.file} has no rows.")
    head = list(rows[0].keys())
    idc = next((c for c in ASR_ID_COLS if c in head), None)
    lab = next((c for c in ASR_LABEL_COLS if c in head), None)
    if not idc:
        ls.die(f"{a.file} has no kit_record_id column (columns read: {', '.join(head[:8])}): export with "
               "`lit_dossier.py asreview-export` and keep that column.")
    if not lab:
        ls.die(f"{a.file} has no label column (expected one of {', '.join(ASR_LABEL_COLS)}): export the dataset "
               "from ASReview LAB (Collection → Export) as CSV, TSV or Excel.")
    recs = {r["record_id"] for r in rd(a.dir, "records.csv")}
    ids = [(r.get(idc) or "").strip() for r in rows]
    unknown = sorted({i for i in ids if i and i not in recs})
    if unknown:
        ls.die(f"{len(unknown)} id(s) in {Path(a.file).name} are not in this dossier's records.csv: "
               + " ".join(unknown[:15]) + ". Wrong dossier or wrong file? Nothing was written.")
    bad, decided, unlabelled = [], [], []
    for r, i in zip(rows, ids):
        if not i:
            continue
        v = (r.get(lab) or "").strip().lower()
        if v in ("", "nan", "none", "-1"):
            unlabelled.append(i)
        elif v in ("1", "1.0", "true", "yes"):
            decided.append((i, "include"))
        elif v in ("0", "0.0", "false", "no"):
            decided.append((i, "exclude"))
        else:
            bad.append(f"{i}: '{r.get(lab)}'")
    if bad:
        ls.die(f"label values other than 1/0/blank in column {lab}: " + "; ".join(bad[:10]) + ". Nothing was written.")
    seen_d = {}
    for i, d in decided:
        seen_d.setdefault(i, set()).add(d)
    twice = sorted(i for i, ds in seen_d.items() if len(ds) > 1)
    if twice:
        ls.die(f"the same id is labelled both include and exclude in {Path(a.file).name}: {' '.join(twice[:15])}. "
               "Fix the file (one decision per record). Nothing was written.")
    decided = list(dict.fromkeys(decided))  # the same id and label twice counts once (AA-07)
    proto = {r.get("item", "").strip(): (r.get("value") or "").strip() for r in rd(a.dir, "protocol.csv")}
    if a.stop_rule_met and not has_stop_rule(a.dir):
        ls.die("--stop-rule-met needs the pre-registered rule: write it in protocol.csv → stopping_rule first. "
               "Nothing was written.")
    scr_path = Path(a.dir) / "screening.csv"
    scr = ls.read_csv(scr_path)
    mine = {((x.get("record_id") or "").strip(), (x.get("stage") or "").strip(), (x.get("reviewer") or "").strip()):
            (x.get("decision") or "").strip() for x in scr}
    clash = [f"{i} (screening.csv has {mine[(i, a.stage, a.reviewer)]}, ASReview has {d})" for i, d in decided
             if (i, a.stage, a.reviewer) in mine and mine[(i, a.stage, a.reviewer)] != d]
    if clash:
        ls.die(f"reviewer {a.reviewer} already has a different {a.stage} decision for: " + "; ".join(clash[:10])
               + ". Resolve these by hand (or import under another --reviewer). Nothing was written.")
    note_col = "asreview_note" if "asreview_note" in head else None
    notes = {(r.get(idc) or "").strip(): (r.get(note_col) or "").strip() for r in rows} if note_col else {}
    added, no_reason = 0, []
    for i, d in decided:
        if (i, a.stage, a.reviewer) in mine:
            continue
        reason = ASR_NOTE
        if a.stage == "full_text" and d == "exclude":
            # a full-text exclusion needs the reviewer's reason; the tool name is not one (AA-08)
            reason = notes.get(i, "")
            if not reason:
                no_reason.append(i)
        scr.append({"record_id": i, "stage": a.stage, "decision": d, "reason": reason, "reviewer": a.reviewer})
        added += 1
    if added:
        ls.write_csv(scr_path, scr, list(scr[0].keys()) if scr and "record_id" in scr[0] else
                     ["record_id", "stage", "decision", "reason", "reviewer"])
    inc = sum(1 for _, d in decided if d == "include")
    print(f"ASReview import ({Path(a.file).name}, label column '{lab}'): {len(decided)} labelled by the reviewer "
          f"({inc} include, {len(decided) - inc} exclude); {added} new row(s) written to screening.csv as reviewer "
          f"{a.reviewer}, stage {a.stage}. {len(unlabelled)} unlabelled record(s) stay unscreened.")
    if no_reason:
        print(f"  {len(no_reason)} full-text exclusion(s) have no reason (ASReview note empty): "
              f"{' '.join(no_reason[:15])}. Write the reason in screening.csv; readiness C6 fails until you do.")
    personal = [c for c in ASR_PERSONAL if c in head]
    if personal:
        print(f"  Not copied: {', '.join(personal)} (personal data is not needed in the dossier).")
    if a.stop_rule_met:
        fin = final_decisions(ls.read_csv(scr_path))
        rest = [i for i in unlabelled if i not in fin]
        old = ls.read_csv(Path(a.dir) / STOP_FILE)
        have = {r.get("record_id") for r in old}
        old += [{"record_id": i, "stage": a.stage, "date": date.today().isoformat(), "tool": "ASReview LAB"}
                for i in rest if i not in have]
        ls.write_csv(Path(a.dir) / STOP_FILE, old, STOP_COLS)
        print(f"  Stopping rule met: {len(rest)} record(s) recorded in {STOP_FILE}; PRISMA reports them as "
              "'not screened — prioritisation stop'. Report the rule and the random check in the methods.")
    elif unlabelled:
        print("  If your pre-registered stopping rule has been met, re-run with --stop-rule-met so PRISMA reports the "
              "rest as 'not screened — prioritisation stop'. Otherwise keep screening.")
    if not proto.get("stopping_rule"):
        print("  WARNING: no stopping rule in protocol.csv → stopping_rule. Pre-register one and report it "
              "(readiness C6 will warn until it is there).")

# ---------------------------------------------------------------- PaperQA2 bridge

RID_RX = re.compile(r"(?<![A-Za-z0-9])(R\d{4,})(?!\d)")
EVID_COLS = ["evidence_id", "question", "record_id", "citation", "doi", "pages_or_chunk", "paperqa_summary", "score",
             "status", "page_confirmed", "confirmed_quote", "note"]
UNVERIFIED = "[غير متحقق]"


def doi_slug(doi):
    return re.sub(r"[^a-z0-9]+", "", (doi or "").lower())


def cmd_paperqa_manifest(a):
    import shutil
    recs = {r["record_id"]: r for r in rd(a.dir, "records.csv")}
    inc = included(a.dir)
    if not inc:
        ls.die("no full-text included studies yet: the manifest lists included studies only.")
    root = Path(a.pdfs)
    if not root.is_dir():
        ls.die(f"PDF folder not found: {a.pdfs}")
    pdfs = sorted(x for x in root.rglob("*") if x.suffix.lower() == ".pdf")
    match, used = {}, set()
    for f in pdfs:
        m = RID_RX.search(f.stem)
        if m and m.group(1) in inc and m.group(1) not in match:
            match[m.group(1)] = f
            used.add(f)
    for rid in inc:
        if rid in match:
            continue
        doi = (recs.get(rid, {}).get("doi") or "").strip().lower()
        if not doi:
            continue
        forms = {doi, doi.replace("/", "_"), doi.replace("/", "-"), doi.replace("/", "")}
        rx = re.compile(r"(?<![a-z0-9.])(?:" + "|".join(re.escape(x) for x in forms) + r")(?![a-z0-9]|[._-][a-z0-9])")  # not test.1_3 (AB-04)
        for f in pdfs:  # the whole DOI, not a prefix of a longer one: 10.9999/test.1 ≠ test.10 (AA-10)
            if f not in used and rx.search(f.stem.lower()):
                match[rid], _ = f, used.add(f)
                break
    guard_out(a.dir, a.out, ["file_location", "doi", "title"])
    base = root
    if a.copy_to:
        base = Path(a.copy_to)
        base.mkdir(parents=True, exist_ok=True)
        for rid, f in match.items():
            dst = base / f"{rid}.pdf"
            if dst.resolve() != f.resolve():  # already there under its record id (AA-11)
                shutil.copy2(f, dst)
            match[rid] = dst
        stale = sorted(x.name for x in base.rglob("*") if x.suffix.lower() == ".pdf"
                       and x.resolve() not in {m.resolve() for m in match.values()})
        if stale:
            print(f"  WARNING: {len(stale)} other PDF(s) are already in {base} ({', '.join(stale[:5])}"
                  f"{' …' if len(stale) > 5 else ''}). PaperQA2 indexes the whole folder: use an empty folder.")
    with open(a.out, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["file_location", "doi", "title"])
        for rid in inc:
            if rid in match:
                r = recs.get(rid, {})
                w.writerow([match[rid].relative_to(base).as_posix(), r.get("doi", ""), r.get("title", "")])
    missing = [rid for rid in inc if rid not in match]
    extra = [f for f in pdfs if f not in used]
    print(f"Manifest: {a.out} — {len(match)} of {len(inc)} included studies have a PDF "
          f"(columns file_location, doi, title; paths relative to {base}).")
    if missing:
        print(f"  No PDF found for: {' '.join(missing)} (name the file with the record id, e.g. {missing[0]}.pdf).")
    if extra and not a.copy_to:
        print(f"  WARNING: {len(extra)} PDF(s) in {root} are not included studies, and PaperQA2 indexes the WHOLE "
              "paper directory. Re-run with --copy-to <new folder> to make a folder of included PDFs only.")
    print(f"  Use it with: pqa --agent.index.paper_directory \"{base}\" --agent.index.manifest_file \"{Path(a.out).resolve()}\" "
          "ask '...'  — see references/paperqa-guide.md (privacy: the PDFs' text goes to your model provider).")


def cmd_paperqa_import(a):
    p = Path(a.answers)
    if not p.exists():
        ls.die(f"file not found: {a.answers}")
    recs = rd(a.dir, "records.csv")
    by_doi = {ls.bt.norm_doi(r.get("doi", "")): r["record_id"] for r in recs if r.get("doi")}
    inc = set(included(a.dir))
    answers = []
    for n, line in enumerate(p.read_text(encoding="utf-8-sig").split("\n"), 1):  # not splitlines(): U+2028 (AA-14)
        if not line.strip():
            continue
        try:
            obj = json.loads(line)
        except json.JSONDecodeError as e:
            ls.die(f"line {n} of {p.name} is not valid JSON ({e.msg}). Nothing was written.")
        if not isinstance(obj, dict) or not isinstance(obj.get("contexts", []), list):
            ls.die(f"line {n} of {p.name} has no 'contexts' list. Use the export snippet in paperqa-guide.md. Nothing was written.")
        answers.append(obj)
    out = Path(a.out) if a.out else Path(a.dir) / "evidence_paperqa.csv"
    guard_out(a.dir, out, EVID_COLS)
    rows = ls.read_csv(out)
    if rows and "evidence_id" not in rows[0]:
        ls.die(f"{out} exists and is not an evidence sheet (no evidence_id column): choose another --out. Nothing was written.")
    seen = {(r.get("question"), r.get("record_id"), r.get("pages_or_chunk"), r.get("paperqa_summary")) for r in rows}
    nums = [int(m.group(1)) for r in rows if (m := re.match(r"E(\d+)$", r.get("evidence_id", "")))]
    nxt = max(nums, default=0) + 1
    added, unmatched, outside = 0, 0, set()
    for obj in answers:
        q = (obj.get("question") or "").strip()
        for c in obj.get("contexts") or []:
            if not isinstance(c, dict):
                continue
            doi = ls.bt.norm_doi(c.get("doi") or "")
            rid = by_doi.get(doi, "")
            if not rid:
                m = RID_RX.search(str(c.get("file_location") or "") + " " + str(c.get("docname") or ""))
                rid = m.group(1) if m else ""
            if not rid and c.get("title"):
                best = ls.best_match({"title": c["title"]}, recs)
                rid = best[0]["record_id"] if best[0] and best[1] >= 0.9 else ""
            name = str(c.get("name") or "")
            pm = re.search(r"pages?\s+(\d+(?:\s*[-–]\s*\d+)?)", name)
            where = ("pages " + pm.group(1).replace(" ", "")) if pm else (("chunk: " + name) if name else "")
            note = []
            if not rid:
                unmatched += 1
                note.append("source not matched to a dossier record")
            elif rid not in inc:
                outside.add(rid)
                note.append("record is not a full-text include")
            if not pm:
                note.append("no page given: find the page in the PDF")
            key = (q, rid, where, (c.get("summary") or c.get("context") or "").strip())
            if key in seen:
                continue
            seen.add(key)
            rows.append({"evidence_id": f"E{nxt:04d}", "question": q, "record_id": rid,
                         "citation": c.get("citation") or "", "doi": doi, "pages_or_chunk": where,
                         "paperqa_summary": key[3], "score": c.get("score", ""), "status": UNVERIFIED,
                         "page_confirmed": "", "confirmed_quote": "", "note": "; ".join(note)})
            nxt += 1
            added += 1
    ls.write_csv(out, rows, EVID_COLS)
    print(f"PaperQA2 import: {len(answers)} answer(s); {added} new evidence row(s) written to {out}, every one "
          f"tagged {UNVERIFIED}.")
    if unmatched:
        print(f"  {unmatched} context(s) could not be matched to a record (no DOI, record id or close title).")
    if outside:
        print(f"  Contexts from records that are not included studies: {' '.join(sorted(outside))}.")
    print("  Nothing here enters the matrix, extraction or synthesis until you open the PDF, find the page, fill "
          "page_confirmed and confirmed_quote, and change the status yourself (R1, R7). PaperQA2's summaries are "
          "machine output, not quotations.")

# ---------------------------------------------------------------- CLI


def main():
    p = argparse.ArgumentParser(description="Literature dossier: templates, PRISMA, readiness gate, workbook.")
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("init"); s.add_argument("--dir", required=True); s.add_argument("--lang", choices=["ar", "en"], default="en")
    s = sub.add_parser("prisma"); s.add_argument("--dir", required=True)
    s = sub.add_parser("readiness"); s.add_argument("--dir", required=True)
    s.add_argument("--lang", dest="lang_override", help="override protocol languages, e.g. 'ar; en'")
    s = sub.add_parser("agreement"); s.add_argument("--a", required=True, help="reviewer A screening CSV")
    s.add_argument("--b", required=True, help="reviewer B screening CSV"); s.add_argument("--stage", default="title_abstract",
                   choices=["title_abstract", "full_text"]); s.add_argument("--out", help="write disagreements to CSV")
    s = sub.add_parser("build"); s.add_argument("--dir", required=True); s.add_argument("--out", default="dossier.xlsx")
    s.add_argument("--lang", choices=["ar", "en"], default="en")
    s = sub.add_parser("asreview-export"); s.add_argument("--dir", required=True)
    s.add_argument("--stage", choices=["title_abstract", "full_text"], default="title_abstract")
    s.add_argument("--out", default="asreview_input.csv")
    s = sub.add_parser("asreview-import"); s.add_argument("--dir", required=True)
    s.add_argument("--file", required=True, help="the dataset exported from ASReview LAB (CSV, TSV or Excel)")
    s.add_argument("--reviewer", required=True, help="who made the decisions in ASReview (e.g. A)")
    s.add_argument("--stage", choices=["title_abstract", "full_text"], default="title_abstract")
    s.add_argument("--stop-rule-met", action="store_true",
                   help="the pre-registered stopping rule was met: record the unlabelled records as a prioritisation stop")
    s = sub.add_parser("paperqa-manifest"); s.add_argument("--dir", required=True)
    s.add_argument("--pdfs", required=True, help="folder with the PDFs (file names contain the record id, e.g. R0003.pdf)")
    s.add_argument("--out", default="manifest.csv")
    s.add_argument("--copy-to", help="copy the included studies' PDFs into this new folder (PaperQA2 indexes the whole folder)")
    s = sub.add_parser("paperqa-import"); s.add_argument("--dir", required=True)
    s.add_argument("--answers", required=True, help="JSONL written by the snippet in paperqa-guide.md")
    s.add_argument("--out", help="evidence sheet (default: <dir>/evidence_paperqa.csv)")
    a = p.parse_args()
    if a.cmd not in ("init", "agreement") and not Path(a.dir).is_dir():
        print(f"STOP: folder not found: {a.dir}. Create it with: lit_dossier.py init --dir {a.dir}", file=sys.stderr)
        sys.exit(2)
    print(f"Environment: lit_dossier {VERSION}, Python {platform.python_version()}")
    {"init": cmd_init, "prisma": cmd_prisma, "readiness": cmd_readiness, "build": cmd_build, "agreement": cmd_agreement,
     "asreview-export": cmd_asreview_export, "asreview-import": cmd_asreview_import,
     "paperqa-manifest": cmd_paperqa_manifest, "paperqa-import": cmd_paperqa_import}[a.cmd](a)


if __name__ == "__main__":
    main()
