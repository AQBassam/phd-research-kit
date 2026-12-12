# Reference existence check — التحقق من وجود المراجع

## The kit's check: `scripts/ref_exists.py`

For one chapter, one reference list or one .bib/.ris library. Standard library only; it needs internet access to
api.crossref.org, api.openalex.org, api.semanticscholar.org and doi.org (if they are blocked, run it on the student's own
computer: `shared/local-run-guide.md`).

| Step | Rule |
|---|---|
| Read | The list after a «المراجع» / "References" heading (or the whole file); .bib/.ris through `bib_tools.py` |
| Look up | DOI first (Crossref → OpenAlex → Semantic Scholar). Without a DOI, if it does not resolve, or if it resolves to a **different work** (title similarity < 0.75 in the same script **and** a different first author or year): title search in the same order. A DOI that belongs to another work is reported as a DOI error; the script never suggests changing the reference to match that other work |
| Match | Normalised title similarity ≥ **0.90** (difflib ratio) · first-author surname · year ±1 · for 3+ cited authors, ≥ **60%** of them among the found authors (RefChecker's rule) |
| Verdict | VERIFIED · METADATA_MISMATCH (fields: year, title, authors, venue, DOI) · UNCONFIRMED (the entry holds only a DOI, or the DOI resolves to a record whose title and authors are in another script, e.g. an Arabic entry registered in English: only the year is comparable, so the student opens the DOI; nothing is suggested from the record) · NOT_FOUND (sources and exact queries listed; only when Crossref and OpenAlex both answered) · UNREACHABLE (network failure, or Crossref/OpenAlex could not be asked: an incomplete check, never a verdict) |
| DOI link | Separate from the verdict: each cited DOI, and each different DOI an index gives, is asked at doi.org (`/api/handles`): **works** · **does not resolve** · **cut off** (ends in - or /, as after a line wrap) · **not checked**. A written DOI that only works when shortened (/full, .pdf) is reported with `doi_read_as`; `retracted` is yes · no · not checked · DOI's work retracted. "Works" means registered; the landing page is not opened. Columns `doi_link`, `index_doi`, `index_doi_link` |
| Corrections | `correction_notices`: what Crossref `updated-by` lists (correction, erratum, expression of concern). Only for records from Crossref; publishers do not register every notice |
| Retraction | Crossref "updated-by" retraction/withdrawal notices, a DOI that is the notice itself, and OpenAlex `is_retracted` (the same rule as `lit_search.py verify`) |

How to report it:
- **NOT_FOUND is "not found", never "fabricated".** Indexes miss theses, reports, books, regional journals and
  very new work. Ask where the student found the work; the library record, the journal page or the PDF settles it.
  Write the locator in the `manual_check` column.
- **Arabic references.** Crossref, OpenAlex and Semantic Scholar cover Arabic journals poorly. An Arabic entry that
  is not found is reported as "not found in international indexes; check دار المنظومة / المنهل / معرفة / the journal
  site", and is never presented as suspicious.
- **Corrections come from a source, not from the script.** Every suggested fix is labelled "from Crossref",
  "from OpenAlex" or "from Semantic Scholar". The student checks it against the work itself before changing the
  list (R1). The script never edits the list.
- **Names in another script.** An Arabic author name is not compared by spelling with a transliterated index entry.
- Keep `--save-fixtures DIR` when the check is part of a submission record: it stores every response, so the result
  can be replayed (`--fixtures DIR`) and audited later.

## For whole papers or batches: RefChecker (optional external install)

RefChecker (Mark Russinovich, MIT; checked 2026-12-10, version 3.1.21) checks the references of whole papers
(PDF, LaTeX, BibTeX, arXiv IDs) and batches of papers. It is not part of the kit; install it only if the student
needs it:

```bash
pip install academic-refchecker            # CLI only (PDFs can fall back to GROBID)
pip install "academic-refchecker[llm]"     # adds LLM extraction and the deep "hallucination" check
academic-refchecker --paper refs.bib
academic-refchecker --paper thesis.pdf --report-file report.json --report-format json
academic-refchecker --paper-list papers.txt --report-file report.json
```

- `SEMANTIC_SCHOLAR_API_KEY` makes it faster (1–2 s per reference instead of 5–10 s).
- Its deep web check of suspicious references needs an LLM provider and an **API key** (OpenAI, Anthropic, Google
  or Azure; `--llm-provider`, `--hallucination-provider`). That sends the reference list (and, for PDFs, the paper's
  text) to that provider: use it only for text the student may share that way, and never with participant data.
- Its labels ("likely hallucinated") are its own. When the kit reports its results, it uses the kit's words:
  "not found in the indexes searched", with what was searched.
- **Do not use its AI-generated-text detection** (`--ai-detection`, `--detectors`): testing text against AI
  detectors is outside what the kit does (R10).
