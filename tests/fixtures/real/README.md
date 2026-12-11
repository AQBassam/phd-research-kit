# Files produced by the real tools (1.7.0, 2026-12-11)

All records and codes are synthetic. No participant data.

## ASReview LAB 3.1 (Apache-2.0)

`asreview_lab31_export.csv` was written by ASReview LAB 3.1 itself:

1. `lit_dossier.py asreview-export` on `tests/fixtures/v160/asr_base` wrote the 4 unscreened records.
2. `asreview lab --no-browser` (authentication off) ran locally. A review project was created from that CSV through
   LAB's own web API (`POST /api/projects/create`, mode oracle), and three records were labelled (`POST /record/<id>`)
   with a note on one.
3. The dataset was exported with `GET /api/projects/<id>/export_dataset?format=csv` (relevant, not seen, irrelevant).

What it showed: the first column of a real export has **no header** (the row index), and without authentication
there are no `asreview_user_name` / `asreview_user_email` columns. `asreview-import` reads it correctly (test case
"real ASReview LAB 3.1 export …"). The reviewer's note is not copied into `screening.csv`.

A simulation project (`asreview simulate`) could not be imported into LAB 3.1: the import raised a `TypeError`
because a simulation project has no model configuration. So the review project was created through the API instead.

## QualCoder 4.0 (LGPL-3.0)

`kit_codebook_v160.qdc` was written by `qual_exchange.py export-codebook` from `tests/fixtures/v160/codebook.csv`.
It was imported with QualCoder's own, unmodified REFI-QDA importer (`qualcoder/refi.py`, `RefiImport.import_codebook`,
commit a8d324f3 of 2026-12-11) through `tests/interop/run_qualcoder_import.py`, which stubs only the file dialog,
message box and Qt designer forms. The project tables are the ones QualCoder creates (`code_cat`, `code_name`).
The output is `qualcoder40_import_result.txt`:

- the 2 themes became QualCoder categories (Arabic «الإصلاح المفروض» intact);
- the 4 codes became codes under their categories, and a code without a theme stays uncategorised;
- each definition, with its include/exclude rules, became the code memo; colours were mapped by QualCoder.

Not done: QualCoder's GUI was not opened, so its "Report codes" export was not produced by QualCoder itself. The
`import-coded` tests still use files in QualCoder's documented columns.
