#!/usr/bin/env python3
"""lit_search.py — documented, reproducible literature searching for a thesis (OpenAlex + Crossref).

Every result it writes comes from a database response or from a file the student imported.
It never writes a reference from memory and never fills a missing field by guessing.

Commands (all write to CSV files in the student's dossier folder):
  search    one documented database search (OpenAlex) -> records.csv + a row in search_log.csv
  import    add records exported from another database (RIS / BibTeX / CSV), e.g. Arabic
            databases such as Dar Almandumah or Al Manhal, and log that search
  snowball  one round of backward (references) and forward (citing works) citation chasing
            from the studies the student has INCLUDED; reports how many new candidates appeared
  verify    check each record's DOI against Crossref (title, year, first author) and flag
            retracted works (OpenAlex is_retracted + Crossref "updated-by" notices)
  recall    offline: what share of the studies the student already knows did the searches find?
  export    write records (all, or included only) as RIS for Zotero / EndNote / Mendeley
  dedupe    offline: report possible duplicates left in records.csv

Network: needs internet access to api.openalex.org and api.crossref.org. Pass --mailto with
your e-mail (both services ask for it; it puts you in their faster, "polite" pool).
Offline replay: --fixtures DIR answers every request from DIR/index.json (used by the tests);
--save-fixtures DIR stores live responses so a search can be replayed and audited later.

Examples:
  python3 lit_search.py --mailto you@uni.edu search --query '"assessment literacy" AND (teacher OR teachers)' \
      --from 2015 --to 2025 --records records.csv --log search_log.csv --query-id Q1
  (global options --mailto, --api-key, --fixtures, --save-fixtures go BEFORE the command name)
  python3 lit_search.py import --file almandumah.ris --source "Dar Almandumah" \
      --query "الثقافة التقييمية للمعلمين" --hits 87 --records records.csv --log search_log.csv --query-id Q4
  python3 lit_search.py snowball --screening screening.csv --records records.csv --log search_log.csv --round 1
  python3 lit_search.py verify --records records.csv --out verify.csv --screening screening.csv
  python3 lit_search.py recall --records records.csv --known known_studies.csv
"""
import argparse
import csv
import difflib
import json
import os
import platform
import re
import sys
for _stream in (sys.stdout, sys.stderr):  # UTF-8 output on Windows consoles and pipes (P-01)
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bib_tools as bt  # noqa: E402  (same folder; shared parsing and normalisation)

VERSION = "1.11.1"
OPENALEX = "https://api.openalex.org"
CROSSREF = "https://api.crossref.org"
RECORD_COLS = ["record_id", "openalex_id", "doi", "title", "authors", "year", "venue", "type",
               "language", "cited_by", "is_retracted", "abstract", "source", "database", "round",
               "query_id", "added_on"]
LOG_COLS = ["query_id", "date", "database", "query", "filters", "hits_reported", "retrieved",
            "new_records", "notes"]
VERIFY_COLS = ["record_id", "doi", "status", "title_similarity", "year_db", "first_author_db",
               "retracted", "detail", "manual_check"]
SELECT = ("id,doi,display_name,publication_year,authorships,primary_location,type,language,"
          "cited_by_count,is_retracted,abstract_inverted_index,referenced_works")


def die(msg, code=2):
    print("STOP: " + msg, file=sys.stderr)
    sys.exit(code)


class Unreachable(Exception):
    """A network failure in soft mode: the caller reports it; it is never a verdict on a reference."""

# ---------------------------------------------------------------- HTTP (live or replayed)


class Fetcher:
    """soft=True: a failed request raises Unreachable instead of stopping the script (used by ref_exists.py).
    In a fixture index, the value "UNREACHABLE" replays a network failure."""

    def __init__(self, mailto=None, api_key=None, fixtures=None, save=None, soft=False):
        self.mailto, self.api_key = mailto, api_key or os.environ.get("OPENALEX_API_KEY")
        self.fixtures, self.save, self.soft = fixtures, save, soft
        self.index = {}
        if fixtures:
            p = Path(fixtures) / "index.json"
            if not p.exists():
                die(f"no fixture index at {p}")
            self.index = json.loads(p.read_text(encoding="utf-8"))
        if save:
            Path(save).mkdir(parents=True, exist_ok=True)
            ip = Path(save) / "index.json"
            self.saved = json.loads(ip.read_text(encoding="utf-8")) if ip.exists() else {}
        self.calls = 0

    @staticmethod
    def canonical(base, params):
        keep = sorted((k, str(v)) for k, v in params.items() if k not in ("mailto", "api_key") and v is not None)
        return base + ("?" + urllib.parse.urlencode(keep, safe=":,|*\"") if keep else "")

    def fail(self, msg):
        if self.save and not self.fixtures and getattr(self, "_key", None):
            self.saved[self._key] = "UNREACHABLE"  # replayed as the same failure
            (Path(self.save) / "index.json").write_text(json.dumps(self.saved, ensure_ascii=False, indent=1), encoding="utf-8")
        if self.soft:
            raise Unreachable(msg)
        die(msg)

    def get(self, base, params=None, headers=None, anonymous=False):
        """Return parsed JSON, or None for HTTP 404. anonymous=True sends no e-mail (hosts that do not ask for one)."""
        params = dict(params or {})
        key = self.canonical(base, params)
        self._key = key
        self.calls += 1
        if self.fixtures:
            if key not in self.index:
                die(f"offline replay has no response for:\n  {key}")
            name = self.index[key]
            if name == "UNREACHABLE":
                self.fail(f"cannot reach {base} (replayed network failure)")
            return None if name is None else json.loads((Path(self.fixtures) / name).read_text(encoding="utf-8"))
        mailto = None if anonymous else self.mailto
        if mailto:
            params["mailto"] = mailto
        if self.api_key and base.startswith(OPENALEX):
            params["api_key"] = self.api_key
        url = base + "?" + urllib.parse.urlencode(params, safe=":,|*\"")
        hdr = {"User-Agent": f"phd-research-kit/{VERSION} (mailto:{mailto or 'unset'})"}
        hdr.update(headers or {})
        req = urllib.request.Request(url, headers=hdr)
        data, wait = None, 2
        for attempt in range(4):
            try:
                with urllib.request.urlopen(req, timeout=60) as r:
                    data = json.loads(r.read().decode("utf-8"))
                break
            except urllib.error.HTTPError as e:
                if e.code == 404:
                    data = None
                    break
                if e.code in (429, 500, 502, 503, 504) and attempt < 3:
                    time.sleep(wait)
                    wait *= 2
                    continue
                self.fail(f"{base} answered HTTP {e.code}. If this is 403 inside a sandbox or a company network, "
                    "the site is blocked there: run the script on your own computer (shared/local-run-guide.md).")
            except (urllib.error.URLError, TimeoutError, ConnectionError, json.JSONDecodeError) as e:
                if attempt < 3:
                    time.sleep(wait)
                    wait *= 2
                    continue
                self.fail(f"cannot reach {base} ({e}). Check your internet connection, or run on your own computer.")
        if self.save:
            old = self.saved.get(key)
            if old and old != "UNREACHABLE":
                name = old  # the same request again: replace its own file, never another one (F-01)
            else:
                used = [int(m.group(1)) for v in self.saved.values() if v and (m := re.match(r"r(\d+)\.json$", v))]
                name = f"r{max(used, default=0) + 1:04d}.json"
            if data is None:
                self.saved[key] = None
            else:
                (Path(self.save) / name).write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
                self.saved[key] = name
            (Path(self.save) / "index.json").write_text(json.dumps(self.saved, ensure_ascii=False, indent=1), encoding="utf-8")
        time.sleep(1.05 if "semanticscholar" in base else 0.12)  # polite-pool limits (Semantic Scholar: 1 request/s)
        return data

# ---------------------------------------------------------------- record helpers


def read_csv(path, required=None):
    p = Path(path)
    if not p.exists():
        return []
    with open(p, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    if required and rows:
        miss = [c for c in required if c not in rows[0]]
        if miss:
            die(f"{path} lacks column(s): {', '.join(miss)}")
    return rows


def write_csv(path, rows, cols):
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({c: r.get(c, "") for c in cols})


def append_log(path, row):
    rows = read_csv(path)
    rows.append(row)
    write_csv(path, rows, LOG_COLS)


def short_id(oa):
    return (oa or "").rsplit("/", 1)[-1]


def abstract_from_index(inv):
    if not inv:
        return ""
    pos = []
    for word, places in inv.items():
        for p in places:
            pos.append((p, word))
    return " ".join(w for _, w in sorted(pos))


def from_openalex(w):
    auths = [a.get("author", {}).get("display_name", "") for a in (w.get("authorships") or [])]
    src = ((w.get("primary_location") or {}).get("source") or {}).get("display_name", "")
    return {
        "openalex_id": short_id(w.get("id")),
        "doi": bt.norm_doi(w.get("doi") or ""),
        "title": (w.get("display_name") or "").strip(),
        "authors": "; ".join(a for a in auths if a),
        "year": str(w.get("publication_year") or ""),
        "venue": src or "",
        "type": w.get("type") or "",
        "language": w.get("language") or "",
        "cited_by": str(w.get("cited_by_count") if w.get("cited_by_count") is not None else ""),
        "is_retracted": "yes" if w.get("is_retracted") else "no",
        "abstract": abstract_from_index(w.get("abstract_inverted_index")),
    }


def first_surname(authors):
    a = (authors or "").split(";")[0].strip()
    return bt.norm_text(bt.surname(a)) if a else ""


def first_author_sig(authors):
    """surname + first initial of the given name: 'Smith, J.' and 'John Smith' -> 'smith j'."""
    a = (authors or "").split(";")[0].strip().replace("،", ",")
    if not a:
        return ""
    sur = bt.surname(a)
    rest = a.split(",", 1)[1] if "," in a else a[: max(0, a.rfind(sur))]
    rest = bt.norm_text(rest)
    return (bt.norm_text(sur) + " " + rest[:1]).strip()


def dedupe_key(r):
    d = bt.norm_doi(r.get("doi", ""))
    if d:
        return ("doi", d)
    return ("tya", bt.norm_text(r.get("title", "")), str(r.get("year", "")), first_author_sig(r.get("authors", "")))


class Store:
    """records.csv with duplicate protection (same DOI, or same title + year + first author)."""

    def __init__(self, path):
        self.path = path
        self.rows = read_csv(path)
        self.keys = {}
        self.oa = {}
        for r in self.rows:
            self.keys[dedupe_key(r)] = r
            if r.get("openalex_id"):
                self.oa[r["openalex_id"]] = r
        nums = [int(m.group(1)) for r in self.rows if (m := re.match(r"R(\d+)$", r.get("record_id", "")))]
        self.next = max(nums, default=0) + 1

    def add(self, rec):
        k = dedupe_key(rec)
        existing = self.keys.get(k) or (self.oa.get(rec.get("openalex_id")) if rec.get("openalex_id") else None)
        if existing:
            for f in ("openalex_id", "doi", "abstract", "venue", "cited_by", "is_retracted", "language"):
                if not existing.get(f) and rec.get(f):
                    existing[f] = rec[f]  # fill empty fields only
            if existing.get("openalex_id"):
                self.oa[existing["openalex_id"]] = existing
            return False
        rec["record_id"] = f"R{self.next:04d}"
        rec["added_on"] = date.today().isoformat()
        self.next += 1
        self.rows.append(rec)
        self.keys[k] = rec
        if rec.get("openalex_id"):
            self.oa[rec["openalex_id"]] = rec
        return True

    def save(self):
        write_csv(self.path, self.rows, RECORD_COLS)

# ---------------------------------------------------------------- search


def build_filters(a):
    f = []
    if a.year_from:
        f.append(f"from_publication_date:{a.year_from}-01-01")
    if a.year_to:
        f.append(f"to_publication_date:{a.year_to}-12-31")
    if a.lang and a.lang != "any":
        f.append("language:" + "|".join(a.lang.split(",")))
    if a.type and a.type != "any":
        f.append("type:" + "|".join(a.type.split(",")))
    return ",".join(f)


def cmd_search(a, fx):
    if "*" in a.query or "?" in a.query:
        print("  Note: OpenAlex has no wildcard (* or ?); it applies stemming. List spelling variants with OR instead.")
    filters = build_filters(a)
    if a.field == "title_abstract":
        filters = ",".join(x for x in [f"title_and_abstract.search:{a.query}", filters] if x)
        params = {"filter": filters}
    else:
        params = {"search": a.query}
        if filters:
            params["filter"] = filters
    params.update({"per-page": min(200, a.max), "select": SELECT, "cursor": "*"})
    store = Store(a.records)
    got = new = 0
    hits = None
    while got < a.max:
        data = fx.get(f"{OPENALEX}/works", params)
        if data is None:
            die("OpenAlex returned no data for this query")
        meta = data.get("meta") or {}
        if hits is None:
            hits = meta.get("count")
        res = data.get("results") or []
        if not res:
            break
        for w in res[: a.max - got]:
            rec = from_openalex(w)
            rec.update({"source": "search", "database": "OpenAlex", "round": "0", "query_id": a.query_id})
            new += store.add(rec)
            got += 1
        cur = meta.get("next_cursor")
        if not cur:
            break
        params["cursor"] = cur
    store.save()
    notes = []
    if hits is not None and hits > got:
        notes.append(f"retrieved first {got} of {hits} (by relevance); raise --max or narrow the query")
    if a.lang in ("ar",) and (hits or 0) < 30:
        notes.append("OpenAlex indexes few Arabic-language works: also search Arabic databases and use `import`")
    append_log(a.log, {"query_id": a.query_id, "date": date.today().isoformat(), "database": "OpenAlex",
                       "query": a.query, "filters": params.get("filter", ""), "hits_reported": hits,
                       "retrieved": got, "new_records": new, "notes": "; ".join(notes)})
    print(f"[{a.query_id}] OpenAlex reported {hits} hit(s); retrieved {got}; new records {new} "
          f"(duplicates of earlier searches: {got - new}). Total records: {len(store.rows)}.")
    for n in notes:
        print("  Note: " + n)
    print(f"  Logged in {a.log}.  Requests made: {fx.calls}")

# ---------------------------------------------------------------- import (other databases)

TYPE_FROM_BIB = {"article": "article", "phdthesis": "dissertation", "mastersthesis": "dissertation",
                 "book": "book", "incollection": "book-chapter", "inbook": "book-chapter",
                 "inproceedings": "article", "conference": "article", "techreport": "report"}


def cmd_import(a, fx):
    store = Store(a.records)
    p = a.file
    recs = []
    if not Path(p).exists():
        die(f"file not found: {p}")
    if p.lower().endswith(".csv"):
        for r in read_csv(p, required=["title"]):
            recs.append({k: (r.get(k) or "").strip() for k in RECORD_COLS if k in r})
    else:
        if not Path(p).exists():
            die(f"file not found: {p}")
        for e in bt.load(p):
            f = e["fields"]
            au = [x.strip("{} ") for x in bt.split_authors(f.get("author", "") or f.get("editor", ""))]
            recs.append({"doi": bt.norm_doi(f.get("doi", "")), "title": f.get("title", "").strip("{} "),
                         "authors": "; ".join(au), "year": f.get("year", ""),
                         "venue": f.get("journal") or f.get("booktitle") or f.get("school") or f.get("publisher", ""),
                         "type": TYPE_FROM_BIB.get(e["type"], e["type"]), "abstract": f.get("abstract", ""),
                         "language": "ar" if bt.is_arabic(f.get("title", "")) else f.get("language", "")})
    recs = [r for r in recs if r.get("title")]
    if not recs:
        die(f"no records with a title in {p}: check the export format (RIS, BibTeX or CSV with a 'title' column). Nothing was logged.")
    new = 0
    for r in recs:
        r.update({"source": "manual", "database": a.source, "round": "0", "query_id": a.query_id})
        r.setdefault("is_retracted", "")
        new += store.add(r)
    store.save()
    append_log(a.log, {"query_id": a.query_id, "date": a.date or date.today().isoformat(), "database": a.source,
                       "query": a.query, "filters": a.filters or "", "hits_reported": a.hits if a.hits is not None else "",
                       "retrieved": len(recs), "new_records": new,
                       "notes": "imported from " + Path(p).name})
    print(f"[{a.query_id}] {a.source}: imported {len(recs)} record(s); new {new}; duplicates {len(recs) - new}. "
          f"Total records: {len(store.rows)}.")
    if a.hits is None:
        print("  Note: --hits (the number the database reported) was not given; PRISMA needs it.")

# ---------------------------------------------------------------- snowball


STAGES = {"title_abstract", "full_text"}
DECISIONS = {"include", "exclude", "maybe", "not_retrieved"}
FINAL_REVIEWER = re.compile(r"consensus|final|توافق|نهائي", re.I)


def screening_problems(screening):
    """Invalid vocabulary and unresolved reviewer conflicts (same record and stage, different decisions)."""
    invalid, by = [], {}
    for n, r in enumerate(screening, 2):
        rid = (r.get("record_id") or "").strip()
        st = (r.get("stage") or "").strip()
        dec = (r.get("decision") or "").strip()
        if st not in STAGES or dec not in DECISIONS:
            invalid.append(f"row {n} ({rid or '?'}: stage '{st}', decision '{dec}')")
            continue
        by.setdefault((rid, st), []).append(r)
    conflicts = []
    for (rid, st), rows in by.items():
        decs = {x["decision"].strip() for x in rows}
        fin = [x for x in rows if FINAL_REVIEWER.search(x.get("reviewer") or "")]
        fin_decs = {x["decision"].strip() for x in fin}
        if len(fin_decs) > 1:
            conflicts.append(f"{rid} {st}: consensus rows disagree ({' vs '.join(sorted(fin_decs))})")
        elif len(decs) > 1 and not fin:
            conflicts.append(f"{rid} {st}: {' vs '.join(sorted(decs))}")
    return invalid, conflicts


def final_decisions(screening):
    """record_id -> (stage, decision, reason): the latest valid stage; a row whose reviewer is
    'consensus'/'final' settles disagreements; invalid rows are ignored here and reported by C6."""
    order = {"title_abstract": 1, "full_text": 2}
    out, settled = {}, set()
    for r in screening:
        rid = (r.get("record_id") or "").strip()
        st = (r.get("stage") or "").strip()
        dec = (r.get("decision") or "").strip()
        if not rid or st not in STAGES or dec not in DECISIONS:
            continue
        is_final = bool(FINAL_REVIEWER.search(r.get("reviewer") or ""))
        if (rid, st) in settled and not is_final:
            continue
        if rid not in out or order[st] >= order.get(out[rid][0], 0):
            out[rid] = (st, dec, (r.get("reason") or "").strip())
        if is_final:
            settled.add((rid, st))
    return out


def included_ids(screening_path, stage=None):
    """Full-text includes, decided exactly as lit_dossier.py decides them (one shared rule)."""
    rows = read_csv(screening_path, required=["record_id", "stage", "decision"])
    invalid, conflicts = screening_problems(rows)
    if invalid:
        print(f"  Note: {len(invalid)} screening row(s) use a stage/decision outside the vocabulary and were ignored "
              "(stage: title_abstract | full_text; decision: include | exclude | maybe | not_retrieved).")
    if conflicts:
        print(f"  Note: {len(conflicts)} unresolved disagreement(s): " + "; ".join(conflicts[:5]) +
              " — add a 'consensus' row; until then the last row is used.")
    return [rid for rid, (st, d, _) in final_decisions(rows).items() if st == "full_text" and d == "include"]


def resolve_openalex(rec, fx):
    if rec.get("openalex_id"):
        return rec["openalex_id"]
    d = bt.norm_doi(rec.get("doi", ""))
    if not d:
        return ""
    w = fx.get(f"{OPENALEX}/works/doi:{urllib.parse.quote(d, safe='/')}", {"select": "id"})
    return short_id(w.get("id")) if w else ""


def fetch_by_ids(ids, fx):
    out = []
    for i in range(0, len(ids), 50):
        chunk = ids[i:i + 50]
        data = fx.get(f"{OPENALEX}/works", {"filter": "openalex_id:" + "|".join(chunk),
                                            "per-page": 50, "select": SELECT})
        out.extend((data or {}).get("results") or [])
    return out


def cmd_snowball(a, fx):
    store = Store(a.records)
    by_id = {r["record_id"]: r for r in store.rows}
    if a.seeds:
        seeds = [r.get("record_id", "").strip() for r in read_csv(a.seeds, required=["record_id"])]
    else:
        inc = included_ids(a.screening)
        if a.round > 1:
            seeds = [rid for rid in inc if by_id.get(rid, {}).get("round") == str(a.round - 1)]
        else:
            seeds = inc
    seeds = [s for s in seeds if s in by_id]
    if not seeds and a.round <= 1:
        die("round 1 needs seeds: no full-text includes found in the screening file (or seed list). "
            "Screen the search results first; citation chasing starts from the included studies. Nothing was logged.")
    if not seeds:
        print(f"Round {a.round}: no included studies from round {a.round - 1} to chase. "
              "Saturation reached for citation chasing (record this in the dossier).")
        append_log(a.log, {"query_id": f"SNOW{a.round}", "date": date.today().isoformat(),
                           "database": "OpenAlex citations", "query": "no new seeds", "filters": a.direction,
                           "hits_reported": 0, "retrieved": 0, "new_records": 0, "notes": "saturation: no new included studies"})
        return
    back_ids, fwd = set(), []
    unresolved, fwd_reported, truncated = [], 0, []
    for rid in seeds:
        rec = by_id[rid]
        oa = resolve_openalex(rec, fx)
        if not oa:
            unresolved.append(rid)
            continue
        rec["openalex_id"] = oa
        if a.direction in ("both", "backward"):
            w = fx.get(f"{OPENALEX}/works/{oa}", {"select": "id,referenced_works"})
            for ref in (w or {}).get("referenced_works") or []:
                back_ids.add(short_id(ref))
        if a.direction in ("both", "forward"):
            params = {"filter": f"cites:{oa}", "per-page": 200, "select": SELECT, "cursor": "*"}
            n, first = 0, True
            while n < a.max_forward:
                data = fx.get(f"{OPENALEX}/works", params)
                res = (data or {}).get("results") or []
                if first:
                    cnt = ((data or {}).get("meta") or {}).get("count") or 0
                    fwd_reported += cnt
                    if cnt > a.max_forward:
                        truncated.append(f"{rid} ({a.max_forward} of {cnt})")
                    first = False
                for w in res[: a.max_forward - n]:
                    fwd.append(w)
                    n += 1
                cur = ((data or {}).get("meta") or {}).get("next_cursor")
                if not res or not cur:
                    break
                params["cursor"] = cur
    back_new_ids = sorted(i for i in back_ids if i not in store.oa)
    back = fetch_by_ids(back_new_ids, fx) if back_new_ids else []
    counts = {"backward": [0, 0], "forward": [0, 0]}
    for src, works in (("backward", back), ("forward", fwd)):
        for w in works:
            rec = from_openalex(w)
            rec.update({"source": src, "database": "OpenAlex", "round": str(a.round), "query_id": f"SNOW{a.round}"})
            counts[src][0] += 1
            counts[src][1] += store.add(rec)
    store.save()
    total_new = counts["backward"][1] + counts["forward"][1]
    append_log(a.log, {"query_id": f"SNOW{a.round}", "date": date.today().isoformat(), "database": "OpenAlex citations",
                       "query": f"{len(seeds)} seed(s): " + " ".join(seeds[:20]) + (" ..." if len(seeds) > 20 else ""),
                       "filters": a.direction, "hits_reported": len(back_ids) + fwd_reported,
                       "retrieved": counts["backward"][0] + counts["forward"][0], "new_records": total_new,
                       "notes": (f"backward {counts['backward'][1]} new; forward {counts['forward'][1]} new"
                                 + (f"; not in OpenAlex: {' '.join(unresolved)}" if unresolved else "")
                                 + (f"; citing works TRUNCATED for {', '.join(truncated)}: raise --max-forward" if truncated else ""))})
    print(f"Snowball round {a.round}: {len(seeds)} seed(s) "
          f"(backward refs {len(back_ids)}, citing works {len(fwd)}).")
    print(f"  New candidate records: {total_new} (backward {counts['backward'][1]}, forward {counts['forward'][1]}).")
    if truncated:
        print(f"  WARNING: citing works truncated for {', '.join(truncated)}. Raise --max-forward or the round is incomplete.")
    if unresolved:
        print(f"  Not found in OpenAlex (chase by hand from the reference list): {' '.join(unresolved)}")
    if truncated:
        print("  Round INCOMPLETE because citing works were truncated: this is not saturation. Re-run this round "
              "with a higher --max-forward.")
    elif total_new == 0:
        print("  No new candidates: citation chasing has reached saturation (record this round in the dossier).")
    else:
        print("  Next: screen the new records (round " + str(a.round) + "), then run round " + str(a.round + 1) +
              ". Saturation = a round that yields no new included study.")

# ---------------------------------------------------------------- verify


def crossref_year(m):
    for k in ("published-print", "published-online", "issued", "created"):
        dp = (m.get(k) or {}).get("date-parts") or [[None]]
        if dp and dp[0] and dp[0][0]:
            return str(dp[0][0])
    return ""


def retraction_flags(msg):
    """Crossref message -> (retracted, is_notice). Shared by `verify` and ref_exists.py:
    'updated-by' a retraction/withdrawal, or a title starting 'Retracted', marks the work retracted;
    'update-to' a retraction means this DOI is the NOTICE, not the study."""
    t_db = (msg.get("title") or [""])[0]
    upd = [u for u in (msg.get("updated-by") or []) if re.search(r"retract|withdraw", u.get("type", ""), re.I)]
    notice = [u for u in (msg.get("update-to") or []) if re.search(r"retract|withdraw", u.get("type", ""), re.I)]
    return bool(upd or re.match(r"\s*(retracted|withdrawn)\b", t_db, re.I)), bool(notice)


def cmd_verify(a, fx):
    store = Store(a.records)
    rows = store.rows
    if a.screening:
        keep = set(included_ids(a.screening))
        rows = [r for r in rows if r["record_id"] in keep]
    old = {r["record_id"]: r for r in read_csv(a.out)} if Path(a.out).exists() else {}
    out, tally = [], {}
    for r in rows:
        d = bt.norm_doi(r.get("doi", ""))
        v = {"record_id": r["record_id"], "doi": d, "manual_check": old.get(r["record_id"], {}).get("manual_check", "")}
        retracted = r.get("is_retracted") == "yes"
        if not d:
            v.update(status="NO_DOI", detail="no DOI: confirm the source exists (database page, library record or "
                     "the PDF) and write where in manual_check")
        else:
            m = fx.get(f"{CROSSREF}/works/{urllib.parse.quote(d, safe='/')}")
            if m is None:
                if not r.get("openalex_id"):
                    v.update(status="NOT_FOUND", detail="DOI not registered with Crossref: check it character by character")
                else:
                    v.update(status="NOT_FOUND", detail="DOI not in Crossref (may be DataCite/mEDRA); confirm at doi.org")
            else:
                msg = m.get("message", m)
                t_db = (msg.get("title") or [""])[0]
                sim = difflib.SequenceMatcher(None, bt.norm_text(r.get("title", "")), bt.norm_text(t_db)).ratio()
                y_db = crossref_year(msg)
                au = (msg.get("author") or [{}])[0]
                fa_db = au.get("family") or au.get("name") or ""
                retr, notice = retraction_flags(msg)
                if retr:
                    retracted = True
                problems = []
                if sim < 0.85:
                    problems.append(f"title differs (similarity {sim:.2f}): «{t_db[:80]}»")
                yr = re.search(r"\d{4}", r.get("year") or "")
                if yr and y_db and abs(int(yr.group(0)) - int(y_db)) > 1:
                    problems.append(f"year {r['year']} vs {y_db}")
                if fa_db and r.get("authors") and bt.norm_text(fa_db) not in bt.norm_text(r["authors"]):
                    problems.append(f"first author {fa_db} not in record")
                if notice:
                    problems.insert(0, "this DOI is a retraction/withdrawal NOTICE, not the study itself: cite the original")
                v.update(title_similarity=f"{sim:.2f}", year_db=y_db, first_author_db=fa_db,
                         status="MISMATCH" if problems else "VERIFIED", detail="; ".join(problems))
            if not r.get("openalex_id") and not retracted:
                w = fx.get(f"{OPENALEX}/works/doi:{urllib.parse.quote(d, safe='/')}", {"select": "id,is_retracted"})
                if w and w.get("is_retracted"):
                    retracted = True
        v["retracted"] = "yes" if retracted else "no"
        if retracted:
            v["status"] = "RETRACTED"
            v["detail"] = "retracted or withdrawn: exclude, or cite only as retracted with the notice"
            r["is_retracted"] = "yes"
        tally[v["status"]] = tally.get(v["status"], 0) + 1
        out.append(v)
    write_csv(a.out, out, VERIFY_COLS)
    store.save()
    print(f"Verified {len(out)} record(s): " + ", ".join(f"{k} {n}" for k, n in sorted(tally.items())))
    for v in out:
        if v["status"] in ("RETRACTED", "MISMATCH", "NOT_FOUND"):
            print(f"  {v['record_id']}  {v['status']}: {v['detail']}")
    if tally.get("NO_DOI"):
        print(f"  {tally['NO_DOI']} record(s) without DOI: fill 'manual_check' in {a.out} with where you confirmed each.")
    print(f"Written: {a.out}")

# ---------------------------------------------------------------- recall, export, dedupe


def best_match(k, rows):
    kd = bt.norm_doi(k.get("doi", ""))
    kt = bt.norm_text(k.get("title", ""))
    best, score = None, 0.0
    for r in rows:
        if kd and kd == bt.norm_doi(r.get("doi", "")):
            return r, 1.0
        s = difflib.SequenceMatcher(None, kt, bt.norm_text(r.get("title", ""))).ratio()
        if k.get("year") and r.get("year") and k["year"].strip() != r["year"].strip():
            s -= 0.1
        if s > score:
            best, score = r, s
    return best, score


def cmd_recall(a, fx):
    rows = read_csv(a.records)
    known = read_csv(a.known, required=["title"])
    if not known:
        die(f"{a.known} has no studies. List 5–10 key studies you already know before searching.")
    found, missing = [], []
    for k in known:
        r, s = best_match(k, rows)
        (found if s >= 0.9 else missing).append((k, r, s))
    rec = len(found) / len(known)
    print(f"Recall check: {len(found)} of {len(known)} known studies found = {rec:.0%}")
    if len(known) < 5:
        print("  Note: fewer than 5 known studies; the check is weak. Aim for 5–10 from different authors and years.")
    for k, r, s in missing:
        hint = f" (closest: {r['record_id']} «{r['title'][:60]}», similarity {s:.2f})" if r and s >= 0.6 else ""
        print(f"  MISSING: {k.get('title','')[:80]} {k.get('year','')}{hint}")
    if missing:
        print("  Fix: add the missing studies' key terms and synonyms to the protocol, re-run the search, and recheck. "
              "If a study is not in any database you searched, add a database that covers it.")
    if a.out:
        write_csv(a.out, [{"title": k.get("title", ""), "year": k.get("year", ""), "doi": k.get("doi", ""),
                           "found": "yes" if s >= 0.9 else "no", "record_id": r["record_id"] if r and s >= 0.9 else "",
                           "similarity": f"{s:.2f}"} for k, r, s in found + missing],
                  ["title", "year", "doi", "found", "record_id", "similarity"])
        print(f"Written: {a.out}")
    print(f"RECALL={rec:.3f}")


RIS_TY = {"article": "JOUR", "journal-article": "JOUR", "book": "BOOK", "book-chapter": "CHAP",
          "dissertation": "THES", "report": "RPRT", "proceedings-article": "CONF", "preprint": "UNPB"}


def cmd_export(a, fx):
    rows = read_csv(a.records)
    if a.screening:
        keep = set(included_ids(a.screening))
        rows = [r for r in rows if r["record_id"] in keep]
    lines = []
    for r in rows:
        lines.append(f"TY  - {RIS_TY.get(r.get('type', ''), 'GEN')}")
        for au in [x.strip() for x in r.get("authors", "").split(";") if x.strip()]:
            lines.append(f"AU  - {au}")
        for tag, col in (("TI", "title"), ("PY", "year"), ("T2", "venue"), ("DO", "doi"), ("AB", "abstract"),
                         ("LA", "language")):
            if r.get(col):
                lines.append(f"{tag}  - {r[col]}")
        lines.append(f"ID  - {r['record_id']}")
        if r.get("is_retracted") == "yes":
            lines.append("N1  - RETRACTED")
        lines.append("ER  - ")
        lines.append("")
    Path(a.out).write_text("\n".join(lines), encoding="utf-8")
    print(f"Exported {len(rows)} record(s) to {a.out}")


def cmd_dedupe(a, fx):
    rows = read_csv(a.records)
    seen, dup = {}, []
    for r in rows:
        k = ("t", bt.norm_text(r.get("title", "")), r.get("year", ""))
        if k in seen:
            dup.append((seen[k], r))
        else:
            seen[k] = r
    if not dup:
        print(f"No possible duplicates among {len(rows)} record(s).")
    for x, y in dup:
        same_au = first_author_sig(x.get("authors", "")) == first_author_sig(y.get("authors", ""))
        print(f"  {x['record_id']} ~ {y['record_id']}: same title and year; "
              + ("same first author: likely duplicate (e.g. thesis and article versions or two databases)"
                 if same_au else "different first author: probably different works, keep both"))
    print("Records are never deleted automatically: mark the duplicate in screening.csv "
          "(decision exclude, reason 'duplicate of Rxxxx').")

# ---------------------------------------------------------------- CLI


def main():
    p = argparse.ArgumentParser(description="Documented literature searching (OpenAlex + Crossref).")
    p.add_argument("--mailto", help="your e-mail (asked by OpenAlex and Crossref)")
    p.add_argument("--api-key", help="OpenAlex API key if you have one (or set OPENALEX_API_KEY)")
    p.add_argument("--fixtures", help="answer requests from saved responses in DIR (offline replay)")
    p.add_argument("--save-fixtures", help="save every live response to DIR for later replay/audit")
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("search")
    s.add_argument("--query", required=True)
    s.add_argument("--query-id", required=True)
    s.add_argument("--from", dest="year_from", type=int)
    s.add_argument("--to", dest="year_to", type=int)
    s.add_argument("--lang", default="any", help="en, ar, or en,ar (OpenAlex language codes)")
    s.add_argument("--type", default="any", help="article, dissertation, book-chapter, review ...")
    s.add_argument("--field", choices=["all", "title_abstract"], default="all")
    s.add_argument("--max", type=int, default=500)
    s.add_argument("--records", default="records.csv")
    s.add_argument("--log", default="search_log.csv")

    s = sub.add_parser("import")
    s.add_argument("--file", required=True)
    s.add_argument("--source", required=True, help="database name, e.g. 'Dar Almandumah', 'ERIC (EBSCO)'")
    s.add_argument("--query", required=True, help="the exact search string you typed in that database")
    s.add_argument("--query-id", required=True)
    s.add_argument("--hits", type=int, help="number of results the database reported")
    s.add_argument("--filters", help="limits you applied there (years, language, peer-reviewed ...)")
    s.add_argument("--date", help="date you ran the search (YYYY-MM-DD), default today")
    s.add_argument("--records", default="records.csv")
    s.add_argument("--log", default="search_log.csv")

    s = sub.add_parser("snowball")
    g = s.add_mutually_exclusive_group(required=True)
    g.add_argument("--screening", help="screening.csv: seeds = full-text includes")
    g.add_argument("--seeds", help="CSV with a record_id column")
    s.add_argument("--round", type=int, default=1)
    s.add_argument("--direction", choices=["both", "backward", "forward"], default="both")
    s.add_argument("--max-forward", type=int, default=300, help="citing works fetched per seed")
    s.add_argument("--records", default="records.csv")
    s.add_argument("--log", default="search_log.csv")

    s = sub.add_parser("verify")
    s.add_argument("--records", default="records.csv")
    s.add_argument("--screening", help="verify included studies only")
    s.add_argument("--out", default="verify.csv")

    s = sub.add_parser("recall")
    s.add_argument("--records", default="records.csv")
    s.add_argument("--known", default="known_studies.csv")
    s.add_argument("--out")

    s = sub.add_parser("export")
    s.add_argument("--records", default="records.csv")
    s.add_argument("--screening", help="export included studies only")
    s.add_argument("--out", default="records.ris")

    s = sub.add_parser("dedupe")
    s.add_argument("--records", default="records.csv")

    a = p.parse_args()
    if a.cmd == "search" and a.max < 1:
        die("--max must be at least 1")
    online = a.cmd in ("search", "snowball", "verify")
    if online and not a.fixtures and not a.mailto:
        print("Note: add --mailto you@university.edu (OpenAlex and Crossref ask for it; requests are faster).")
    fx = Fetcher(a.mailto, a.api_key, a.fixtures, a.save_fixtures)
    print(f"Environment: lit_search {VERSION}, Python {platform.python_version()}"
          + (", offline replay" if a.fixtures else ""))
    {"search": cmd_search, "import": cmd_import, "snowball": cmd_snowball, "verify": cmd_verify,
     "recall": cmd_recall, "export": cmd_export, "dedupe": cmd_dedupe}[a.cmd](a, fx)


if __name__ == "__main__":
    main()
