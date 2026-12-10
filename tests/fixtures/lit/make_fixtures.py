#!/usr/bin/env python3
"""Builds the synthetic OpenAlex / Crossref responses used by the lit_search tests.

All works, DOIs (prefix 10.9999 is not a real registrant) and authors are invented.
The JSON follows the public OpenAlex /works and Crossref /works/{doi} response schemas.
Run:  python3 tests/fixtures/lit/make_fixtures.py   (rewrites index.json and r*.json here)
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / "skills/phd-literature/scripts"))
import lit_search as ls  # noqa: E402

OA, CR = ls.OPENALEX, ls.CROSSREF


def work(n, title, year, authors, venue="Journal of Test Education", retracted=False, refs=(), lang="en", doi=True):
    return {"id": f"https://openalex.org/W{n}", "doi": f"https://doi.org/10.9999/test.{n}" if doi else None,
            "display_name": title, "publication_year": year,
            "authorships": [{"author": {"display_name": a}} for a in authors],
            "primary_location": {"source": {"display_name": venue}}, "type": "article", "language": lang,
            "cited_by_count": 10 * n, "is_retracted": retracted,
            "abstract_inverted_index": {"Synthetic": [0], "abstract": [1], "for": [2], "testing": [3]},
            "referenced_works": [f"https://openalex.org/W{r}" for r in refs]}


W = {
    1: work(1, "Teacher assessment literacy in classroom practice", 2018, ["Amal Rahman", "John Smith"], refs=(2, 10, 11)),
    2: work(2, "Measuring assessment literacy of in-service teachers", 2020, ["Sara Lee"], refs=(10,)),
    3: work(3, "Feedback cultures in secondary schools", 2016, ["Omar Haddad"]),
    4: work(4, "A fabricated study of grading practices", 2019, ["X. Fake"], retracted=True),
    5: work(5, "Teacher assessment identity: a longitudinal study", 2022, ["Lina Park", "Ken Ito"]),
    10: work(10, "Classroom assessment: foundations", 2015, ["Paul Black"], refs=(1,)),
    11: work(11, "Formative assessment and self-regulation", 2017, ["Mia Chen"]),
    12: work(12, "Assessment literacy training: a meta-analysis", 2023, ["Ravi Kumar"]),
}
SEL = ls.SELECT
R = {}


def put(base, params, payload):
    key = ls.Fetcher.canonical(base, params)
    if payload is None:
        R[key] = None
        return
    name = f"r{len([v for v in R.values() if v]) + 1:03d}.json"
    (HERE / name).write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
    R[key] = name


def page(ids, count=None):
    return {"meta": {"count": len(ids) if count is None else count, "next_cursor": None},
            "results": [W[i] for i in ids]}


# search Q1 (years 2015-2025); search Q2 (English only); Q3 Arabic: few hits
put(f"{OA}/works", {"search": "assessment literacy", "filter": "from_publication_date:2015-01-01,to_publication_date:2025-12-31",
                    "per-page": 200, "select": SEL, "cursor": "*"}, page([1, 2, 3, 4]))
put(f"{OA}/works", {"search": "teacher assessment", "filter": "language:en",
                    "per-page": 200, "select": SEL, "cursor": "*"}, page([2, 5]))
put(f"{OA}/works", {"search": "الثقافة التقييمية", "filter": "language:ar",
                    "per-page": 200, "select": SEL, "cursor": "*"}, page([]))
# --max 2 on Q1: one page of 2, OpenAlex reports 4
put(f"{OA}/works", {"search": "assessment literacy", "per-page": 2, "select": SEL, "cursor": "*"},
    {"meta": {"count": 4, "next_cursor": "c2"}, "results": [W[1], W[2]]})

# snowball round 1: seeds W1, W2 (the Arabic record has no DOI -> unresolved)
put(f"{OA}/works/W1", {"select": "id,referenced_works"}, {"id": W[1]["id"], "referenced_works": W[1]["referenced_works"]})
put(f"{OA}/works/W2", {"select": "id,referenced_works"}, {"id": W[2]["id"], "referenced_works": W[2]["referenced_works"]})
# W1 is "highly cited": OpenAlex reports 500 citing works; the replay holds one page only
put(f"{OA}/works", {"filter": "cites:W1", "per-page": 200, "select": SEL, "cursor": "*"}, page([12], count=500))
put(f"{OA}/works", {"filter": "cites:W2", "per-page": 200, "select": SEL, "cursor": "*"}, page([]))
put(f"{OA}/works", {"filter": "openalex_id:W10|W11", "per-page": 50, "select": SEL}, page([10, 11]))
# snowball round 2: seed W10 only -> its reference W1 and citing work W2 are known -> 0 new
put(f"{OA}/works/W10", {"select": "id,referenced_works"}, {"id": W[10]["id"], "referenced_works": W[10]["referenced_works"]})
put(f"{OA}/works", {"filter": "cites:W10", "per-page": 200, "select": SEL, "cursor": "*"}, page([2]))


def cr(title, year, family, updated_by=None):
    m = {"title": [title], "author": [{"family": family, "given": "A."}],
         "issued": {"date-parts": [[year]]}, "container-title": ["Journal of Test Education"]}
    if updated_by:
        m["updated-by"] = [{"type": updated_by, "DOI": "10.9999/notice"}]
    return {"status": "ok", "message-type": "work", "message": m}


put(f"{CR}/works/10.9999/test.1", {}, cr("Teacher Assessment Literacy in Classroom Practice", 2018, "Rahman"))
put(f"{CR}/works/10.9999/test.2", {}, cr("Measuring assessment literacy of in-service teachers", 2020, "Lee", "retraction"))
put(f"{CR}/works/10.9999/test.10", {}, cr("Inside the black box of classroom grading", 2009, "Black"))
put(f"{CR}/works/10.9999/test.11", {}, None)

(HERE / "index.json").write_text(json.dumps(R, ensure_ascii=False, indent=1), encoding="utf-8")
print(f"{len(R)} responses written to {HERE}")
