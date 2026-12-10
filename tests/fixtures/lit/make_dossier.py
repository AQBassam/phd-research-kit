#!/usr/bin/env python3
"""Builds tests/fixtures/dossier_ready: a complete synthetic literature dossier that passes the
readiness gate. Searches are replayed from the synthetic OpenAlex/Crossref fixtures in this folder.
Run: python3 tests/fixtures/lit/make_dossier.py
"""
import csv
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OUT = HERE.parent / "dossier_ready"
LS = [sys.executable, "-I", str(ROOT / "skills/phd-literature/scripts/lit_search.py"), "--fixtures", str(HERE)]
LD = [sys.executable, "-I", str(ROOT / "skills/phd-literature/scripts/lit_dossier.py")]
ES = [sys.executable, "-I", str(ROOT / "skills/phd-literature/scripts/effect_sizes.py")]


def run(cmd):
    p = subprocess.run([str(c) for c in cmd], cwd=OUT, capture_output=True, text=True)
    if p.returncode not in (0, 1):
        sys.exit(p.stdout + p.stderr)
    return p.stdout


def write(name, header, rows):
    with open(OUT / name, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)


shutil.rmtree(OUT, ignore_errors=True)
OUT.mkdir()
run(LD + ["init", "--dir", ".", "--lang", "ar"])
write("protocol.csv", ["item", "value"], [
    ["review_question", "What is known about teachers' assessment literacy and its measurement?"],
    ["framework", "PICo"], ["inclusion_criteria", "empirical; in-service teachers; K-12"],
    ["exclusion_criteria", "pre-service only; opinion pieces"], ["years", "2015-2025"], ["languages", "ar; en"],
    ["publication_types", "articles; theses"], ["databases_planned", "OpenAlex; Dar Almandumah; ERIC"],
    ["arabic_sources_exception", ""], ["effect_fallback", ""], ["date_protocol_fixed", "2026-01-15"]])
write("concepts.csv", ["concept", "role", "en_terms", "ar_terms", "notes"], [
    ["assessment literacy", "outcome", '"assessment literacy"; "assessment competence"', "الثقافة التقييمية; الثقافة التقويمية", ""],
    ["teachers", "population", "teacher*; educator*", "معلم*; المعلمين", ""]])
write("known_studies.csv", ["title", "year", "doi"], [
    ["Teacher assessment literacy in classroom practice", "2018", ""], ["", "2020", "10.9999/test.2"],
    ["الثقافة التقييمية لدى مُعلمي الحلقة الثانية في سلطنة عُمان", "2021", ""],
    ["Teacher assessment identity: a longitudinal study", "2022", ""],
    ["Feedback cultures in secondary schools", "2016", ""]])
run(LS + ["search", "--query", "assessment literacy", "--from", "2015", "--to", "2025", "--query-id", "Q1"])
run(LS + ["search", "--query", "teacher assessment", "--lang", "en", "--query-id", "Q2"])
run(LS + ["import", "--file", HERE / "arabic.ris", "--source", "Dar Almandumah", "--query",
          "الثقافة التقييمية AND معلم", "--hits", "41", "--query-id", "Q3", "--date", "2026-02-01"])
write("eric.csv", ["title", "authors", "year", "venue", "type"], [
    ["Assessment literacy of Gulf teachers: a survey", "Nadia Saleh", "2021", "Gulf Education Review", "article"]])
run(LS + ["import", "--file", "eric.csv", "--source", "ERIC (EBSCO)", "--query", '"assessment literacy" AND teacher*',
          "--hits", "12", "--query-id", "Q4", "--date", "2026-02-02"])
(OUT / "eric.csv").unlink()
scr = [["R0001", "title_abstract", "include", "", "B"], ["R0001", "full_text", "include", "", "B"],
       ["R0002", "full_text", "exclude", "retracted", "B"], ["R0003", "full_text", "exclude", "wrong population", "B"],
       ["R0004", "title_abstract", "exclude", "", "B"], ["R0005", "full_text", "exclude", "not empirical", "B"],
       ["R0006", "full_text", "include", "", "B"], ["R0007", "full_text", "exclude", "wrong outcome", "B"],
       ["R0008", "full_text", "include", "", "B"]]
write("screening.csv", ["record_id", "stage", "decision", "reason", "reviewer"], scr)
run(LS + ["snowball", "--screening", "screening.csv", "--round", "1", "--max-forward", "600"])
scr += [["R0009", "full_text", "include", "", "B"], ["R0010", "full_text", "exclude", "not empirical", "B"],
        ["R0011", "full_text", "exclude", "wrong population", "B"]]
write("screening.csv", ["record_id", "stage", "decision", "reason", "reviewer"], scr)
# round-1 include R0009 (W10) seeds round 2, which finds nothing new
write("seeds2.csv", ["record_id"], [["R0009"]])
run(LS + ["snowball", "--seeds", "seeds2.csv", "--round", "2"])
(OUT / "seeds2.csv").unlink()
run(LS + ["verify", "--screening", "screening.csv"])
ver = list(csv.DictReader(open(OUT / "verify.csv", encoding="utf-8-sig")))
for v in ver:
    if v["status"] == "NO_DOI":
        v["manual_check"] = "confirmed: database record page and PDF, 2026-02-03"
    if v["status"] == "MISMATCH":
        v["manual_check"] = "DOI in OpenAlex points to another paper; correct DOI checked at doi.org"
write("verify.csv", list(ver[0].keys()), [list(v.values()) for v in ver])
inc = ["R0001", "R0006", "R0008", "R0009"]
write("matrix.csv", ["record_id", "citation", "country", "setting", "design", "participants", "sample_n",
                     "instruments_used", "constructs", "theory", "key_findings", "effect_reported", "limitations", "relevance"],
      [[i, f"Study {i}", "Oman", "schools", "cross-sectional survey", "in-service teachers", "120", "TALQ",
        "assessment literacy", "", "synthetic finding", "", "self-report", "high"] for i in inc])
write("appraisal.csv", ["record_id", "tool", "overall", "main_concerns", "appraiser"],
      [[i, "JBI cross-sectional", "moderate", "self-report", "B"] for i in inc])
write("instruments.csv", ["construct", "instrument", "authors_year", "items", "subscales", "response_scale",
                          "reliability_reported", "validity_evidence", "arabic_version", "used_in_records", "permission"],
      [["assessment literacy", "Teacher Assessment Literacy Questionnaire (synthetic)", "Test 2018", "35", "5",
        "MCQ", "α = .84", "CFA", "yes", "R0001; R0006", "open"]])
write("effects_input.csv", ["record_id", "outcome", "stat", "m1", "sd1", "n1", "m2", "sd2", "n2", "t", "n", "f",
                            "r", "or", "or_lo", "or_hi", "a", "b", "c", "d", "eta2"],
      [["R0001", "literacy", "t", "", "", "30", "", "", "30", "2.84"] + [""] * 11,
       ["R0006", "literacy", "means", "103", "5.5", "50", "100", "4.5", "50"] + [""] * 12])
run(ES + ["batch", "--in", "effects_input.csv", "--out", "effects.csv"])
write("gaps.csv", ["gap_id", "type", "statement", "supporting_records", "evidence_search", "claim_strength",
                   "implication_for_design"],
      [["G1", "population", "No study found on Cycle-2 teachers in North Al Batinah in the databases searched (to Feb 2026).",
        "R0006; R0008", "Q1; Q3; Q4", "none found in 4 databases + 2 citation rounds", "sample Cycle-2 teachers"]])
write("handoff.csv", ["area", "decision_candidate", "evidence_records", "gap_ids", "alternatives_considered", "status"],
      [["theory_framework", "assessment literacy as situated practice", "R0001; R0009", "G1", "", "proposed"],
       ["design", "explanatory sequential mixed methods", "R0001; R0006", "G1", "survey only", "proposed"],
       ["population_sampling", "Cycle-2 teachers, stratified by school", "R0006", "G1", "", "proposed"],
       ["instruments", "TALQ Arabic version", "R0001; R0006", "", "build new", "proposed"],
       ["sample_size", "d ≈ 0.6 from effects.csv → sample_size.py", "R0001; R0006", "", "", "proposed"],
       ["analysis", "Welch t + thematic analysis", "R0001", "", "", "proposed"]])
print(run(LD + ["readiness", "--dir", "."]))

# A second copy with typical gaps, for the NOT READY tests
BAD = HERE.parent / "dossier_notready"
shutil.rmtree(BAD, ignore_errors=True)
shutil.copytree(OUT, BAD)


def edit(name, fn):
    rows = list(csv.DictReader(open(BAD / name, encoding="utf-8-sig")))
    cols = list(rows[0].keys())
    rows = fn(rows)
    with open(BAD / name, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)


edit("screening.csv", lambda r: [x for x in r if x["record_id"] != "R0007"]
     + [{"record_id": "R0002", "stage": "full_text", "decision": "include", "reason": "", "reviewer": "B"},
        {"record_id": "R0011", "stage": "full_text", "decision": "exclude", "reason": "", "reviewer": "B"}])
edit("known_studies.csv", lambda r: r[:4])
edit("gaps.csv", lambda r: [dict(r[0], evidence_search="Q9")])
edit("appraisal.csv", lambda r: r[:2])
edit("handoff.csv", lambda r: r[:5])
(BAD / "effects.csv").unlink()
print(run(LD + ["readiness", "--dir", str(BAD)]))

# ---- gate cases: one defect each, from the independent validation of 1.3.0 (V-01..V-04, V-14)
GC = HERE.parent / "gate_cases"
shutil.rmtree(GC, ignore_errors=True)


def variant(name, edits):
    d = GC / name
    shutil.copytree(OUT, d)
    for fname, fn in edits:
        rows = list(csv.DictReader(open(d / fname, encoding="utf-8-sig")))
        cols = list(rows[0].keys())
        rows = fn(rows)
        with open(d / fname, "w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, fieldnames=cols)
            w.writeheader()
            w.writerows(rows)


def seedless(rows):
    rows = [r for r in rows if not r["query_id"].startswith("SNOW")]
    return rows + [dict(rows[0], query_id="SNOW1", database="OpenAlex citations", query="no new seeds",
                        filters="both", hits_reported="0", retrieved="0", new_records="0",
                        notes="saturation: no new included studies")]


variant("v01_snowball_without_seeds", [("search_log.csv", seedless)])
variant("v02_screening_vocabulary", [("screening.csv", lambda r: [
    dict(x, stage="Full text") if x["record_id"] == "R0008" else
    dict(x, decision="excluded") if x["record_id"] == "R0005" else x for x in r])])
variant("v02_reviewer_conflict", [("screening.csv", lambda r: r + [
    {"record_id": "R0001", "stage": "full_text", "decision": "exclude", "reason": "wrong population", "reviewer": "R2"}])])
variant("v03_one_database_three_spellings", [("search_log.csv", lambda r: [
    dict(x, database=["OpenAlex", "openalex", "OpenAlex "][i % 3]) if not x["query_id"].startswith("SNOW") else x
    for i, x in enumerate(r)])])
variant("v04_no_appraisal_no_roles", [("appraisal.csv", lambda r: [dict(x, tool="none", overall="not appraised") for x in r]),
                                      ("concepts.csv", lambda r: [dict(x, role="") for x in r])])
variant("v14_effect_from_unknown_record", [("effects.csv", lambda r: [dict(r[0], record_id="R9999")] + r[1:])])
variant("n01_truncated_last_round", [("search_log.csv", lambda r: [
    dict(x, hits_reported="500", notes=x["notes"] + "; citing works TRUNCATED for R0009 (300 of 500): raise --max-forward")
    if x["query_id"] == "SNOW2" else x for x in r])])
variant("n02_consensus_rows_disagree", [("screening.csv", lambda r: r + [
    {"record_id": "R0001", "stage": "full_text", "decision": "exclude", "reason": "wrong population", "reviewer": "consensus"},
    {"record_id": "R0001", "stage": "full_text", "decision": "include", "reason": "", "reviewer": "consensus"}])])
variant("n03_consensus_then_reviewer", [("screening.csv", lambda r: r + [
    {"record_id": "R0001", "stage": "full_text", "decision": "exclude", "reason": "wrong population", "reviewer": "consensus"},
    {"record_id": "R0001", "stage": "full_text", "decision": "include", "reason": "", "reviewer": "B"}])])
variant("n04_bad_hit_counts", [("search_log.csv", lambda r: [
    dict(x, hits_reported={"Q1": "many", "Q3": "-5", "Q4": "0"}.get(x["query_id"], x["hits_reported"])) for x in r])])
variant("n05_appraisal_spellings", [("appraisal.csv", lambda r: [
    dict(x, tool=t, overall=o) for x, (t, o) in zip(r, [("MMAT2018", "moderate"), ("Cochrane RoB 2", "low risk"),
                                                         ("Joanna Briggs Institute checklist", "high"), ("JBI", "لم يُقيَّم")])])])
variant("n06_saudi_digital_library", [("search_log.csv", lambda r: [
    dict(x, database="المكتبة الرقمية السعودية") if x["query_id"] == "Q3" else x for x in r]),
    ("records.csv", lambda r: [dict(x, database="المكتبة الرقمية السعودية", title="Teacher feedback study " + x["record_id"], language="")
                               if x["query_id"] == "Q3" else x for x in r])])
variant("r01_truncated_earlier_round", [("search_log.csv", lambda r: [
    dict(x, notes=x["notes"] + "; citing works TRUNCATED for R0001 (300 of 500): raise --max-forward")
    if x["query_id"] == "SNOW1" else x for x in r])])
variant("r02_truncated_round_rerun", [("search_log.csv", lambda r: [
    dict(x, notes=x["notes"] + "; citing works TRUNCATED for R0009 (300 of 500): raise --max-forward") if x["query_id"] == "SNOW2" else x
    for x in r] + [x for x in r if x["query_id"] == "SNOW2"])])
variant("r03_not_a_tool", [("appraisal.csv", lambda r: [dict(r[0], tool="Robust regression")] + r[1:])])
for d in sorted(GC.iterdir()):
    out = run(LD + ["readiness", "--dir", str(d)])
    print(d.name, "->", [l for l in out.splitlines() if l.startswith("VERDICT")])
