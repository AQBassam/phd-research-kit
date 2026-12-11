# Independent validation — 1.6.0 (AA-xx, AB-xx and AC-xx findings)

**Reviewer:** separate AI agents that played no part in building 1.6.0, one per round. Each worked only on a clean
unzip of the release candidate, wrote its own adversarial inputs, and made a small number of live calls to
Crossref, OpenAlex and Semantic Scholar (mailto `kit-test@example.org`).
**Version reviewed:** 1.6.0 release candidate, before and after the round-1 fixes.
**Verdict, round 1:** Not ready: 10 major, 9 minor, no critical finding. All were fixed with regression tests.
**Verdict, round 2:** Accept with conditions: AB-01 to AB-03 (major) had to be fixed before release; 9 minor findings. All 12 were fixed with regression tests.
**Verdict, round 3 (focused on the round-2 fixes):** Not ready: 1 major regression from the AB-01 fix (AC-01) and 3 minor findings. All were fixed with regression tests before release; these last fixes were checked by the suites, not by a fourth agent.

This file condenses the reports and adds the fix map. The inputs that matter are in `tests/fixtures/aa/`, and each
finding has at least one regression case in `tests/run_all.py`, named after it (`AA-01 …`).

## What passed in round 1

- All three suites on the clean copy (219 passed, 1 skipped for CAMeL; routing 74; catalogue OK).
- `ref_exists.py`: live VERIFIED on real works; the retraction flag; the Arabic hint; "fabricated" never printed;
  the input list never edited (also through a case-only change of the `--out` path on Windows); empty, corrupt and
  missing inputs stop cleanly; RIS, `@string` and Hijri years parse; a full outage is UNREACHABLE and replays.
- ASReview bridge: unknown ids, bad labels and conflicts are refused before writing; re-imports are idempotent;
  `.xlsx` labels as int, float, None or bool; reviewer name and e-mail are not copied; the stopping rule is enforced.
- PaperQA bridge: every row is tagged «غير متحقق», page and quote fields are left to the student (R11); re-import adds
  nothing.
- `qual_exchange.py`: XML special characters escaped; coder, memo and variable columns dropped; phone numbers in
  quotations flagged; cp1256 files with semicolons and Arabic headers read.
- CAMeL: the real ImportError path prints one line and falls back; with CAMeL, lemma matching finds inflections.
- UTF-8 output: all 12 scripts print through a cp1252 pipe.

## Round 1 findings and fixes

| ID | Severity | Finding | Fix |
|---|---|---|---|
| AA-01 | Major | A DOI that belongs to another work produced METADATA_MISMATCH with that work's authors, title and year as the "suggested" values, steering the student to cite a paper they never read | When the DOI's record has title similarity < 0.75, the script runs the title search. It reports "the cited DOI … belongs to a different work «…»" and the DOI of the cited work; if the title is not found it suggests finding the correct DOI and never changing the reference to match the other work |
| AA-02 | Major | A year with a letter (2011a) was not read, so a wrong year passed as VERIFIED | The year pattern no longer needs a word boundary after the digits |
| AA-03 | Major | With Crossref and Semantic Scholar unreachable and only OpenAlex answering, the verdict was NOT_FOUND, and the text claimed the DOI did not resolve "in Crossref, OpenAlex or Semantic Scholar" | NOT_FOUND needs both Crossref and OpenAlex to have answered; otherwise UNREACHABLE ("incomplete check"). The DOI message names only the indexes that answered |
| AA-04 | Minor | DOIs in brackets, before «،», URL-encoded (`%2F`) or in SICI form (`<…>`) were cut or missed | `find_doi()` decodes `%2F`, strips trailing punctuation and unbalanced brackets, and keeps `<…>` |
| AA-05 | Minor | Short surnames matched as substrings ("Li" inside "Williams") | Substring matching only when both names have 5+ letters |
| AA-06 | Minor | LaTeX escapes in `.bib` (`M{\"u}ller`, `\textit`) gave false mismatches | `delatex()` decodes accents, special letters and common commands |
| AA-07 | Major | The same id labelled 1 and 0 in one ASReview file wrote both rows | Conflicting labels for one id STOP before writing; identical repeats count once |
| AA-08 | Major | Full-text exclusions got the tool name as their reason, so PRISMA and C6 accepted them | A full-text exclusion takes `asreview_note` as its reason, or none; the import names those without a reason and C6 fails until they are written |
| AA-09 | Major | `asreview-export`, `paperqa-manifest` and `paperqa-import` could write over `records.csv` or `screening.csv` | `guard_out()` refuses any dossier file; `paperqa-import` also refuses an existing file that is not an evidence sheet |
| AA-10 | Major | DOI matching by substring gave the PDF of DOI `test.10` to the record with DOI `test.1` | The whole DOI must appear in the file name, not followed by another letter or digit |
| AA-11 | Minor | `--copy-to` the PDF folder itself crashed; stale PDFs in the target were not mentioned | A file already in place is not copied onto itself; other PDFs in the target are named in a warning |
| AA-12 | Major | Participant labels that are e-mail addresses or first names passed into all outputs without a warning (R9) | A label with an e-mail or phone/ID number STOPs before anything is written; any label without a digit is named in a warning |
| AA-13 | Major | Reading CSV with `str.splitlines()` joined quoted multi-line quotations and split rows on `\x0b` | Both scripts read through `csv` with `io.StringIO(newline="")` |
| AA-14 | Minor | A U+2028 in a PaperQA summary broke the whole JSONL import | Lines are split on `\n` only |
| AA-15 | Minor | A code repeated under one theme gave duplicate GUIDs, a failed check and an invalid file left on disk; the GUID key could collide | A repeat under one theme STOPs; the GUID key uses an unambiguous separator; a file that fails the structure check is removed |
| AA-16 | Minor | One code name under two themes was merged into the first theme | Frequencies are keyed by theme and code |
| AA-17 | Major (older than 1.6.0) | `terms` missed every term followed by «، ؛ ؟», with or without CAMeL | The Arabic character class excludes Arabic punctuation and Arabic-Indic digits |
| AA-18 | Minor | PRISMA kept the prioritisation-stop box after the stopping rule was removed, while C6 counted those records as unscreened | Stopped records count only while `protocol.csv` has a stopping rule |
| AA-19 | Minor | A semicolon CSV or mixed-case headers gave "no kit_record_id column" | The delimiter is sniffed (`,` `;` tab) and headers are read case-insensitively |

## Round 2 (re-validation)

A second agent re-ran every round-1 finding with the round-1 inputs and with new inputs of its own, compared the
outputs of `text_lint.py` before and after the AA-17 change on new Arabic text, and looked for regressions.

**Round-1 findings:** 15 of 19 confirmed fixed. AA-05, AA-06, AA-09 and AA-10 were fixed for the reported case but
still showed on nearby inputs (AB-04 to AB-06 and AB-03). AA-13(c) no longer invented a code but failed with an
opaque message (AB-08). The text_lint check found no regression in `terms`, `style`, `compare`, `claims` or
`xref` apart from AB-11. Routing (74) and the catalogue were OK.

| ID | Severity | Finding | Fix |
|---|---|---|---|
| AB-01 | Major (caused by the AA-01 fix) | A correct DOI was called "a different work" when the cited title was read only up to "?" or when an Arabic title is registered in English with Crossref | A DOI is "another work" only when the title is far off in the same script **and** the first author or the year disagrees. A title that is the start of the indexed title is not a mismatch. Titles in different scripts are not compared; VERIFIED then carries a note to confirm the title on the journal site |
| AB-02 | Major | NOT_FOUND "not found in Crossref" although the Crossref title search was unreachable; the CSV said every source "answered" | Which indexes answered is judged from the title-search queries when they ran; Crossref or OpenAlex unreachable gives UNREACHABLE. `sources_searched` reports "UNREACHABLE for n of m queries", and `queries` keeps the marks |
| AB-03 | Major (AA-09 leftover) | `paperqa-manifest` could write over `evidence_paperqa.csv`, losing confirmed pages and quotes; `asreview-export` over `effects.csv` | `evidence_paperqa.csv` and `effects.csv` are protected; an existing file in the dossier folder may be replaced only by the same command's own output (same header) |
| AB-04 | Minor (AA-10 leftover) | A PDF named with a longer DOI (`test.1_3`, `test.1-2`) matched the shorter DOI | The DOI may not continue with `_`, `-` or `.` followed by a letter or digit |
| AB-05 | Minor (AA-06 leftover) | `{ r}` and `{\c c}` (Zotero's form) were not decoded | Both the braced and the spaced accent forms are decoded |
| AB-06 | Minor (AA-05 leftover) | Smith matched Goldsmith, Stein matched Goldstein | Names are compared by whole name parts; particles (al, abu, van, der…) are ignored |
| AB-07 | Minor | A Windows-1256 ASReview CSV wrote replacement characters as reasons, which C6 accepted | `read_table` decodes UTF-8, then Windows-1256, and otherwise stops |
| AB-08 | Minor | A manual line break (``) in a codebook cell gave an opaque XML error | ``, `` and NEL become line breaks; other control characters are dropped |
| AB-09 | Minor | Dates in file names (P01_2024-03-05) stopped `import-coded` as phone numbers | ISO and yyyymmdd dates are excluded, as year ranges were |
| AB-10 | Minor | Semicolons inside quoted definitions switched the delimiter | The delimiter is chosen from the header line |
| AB-11 | Minor (side effect of AA-17) | `style` stopped counting Arabic-Indic numbers as words | Arabic-Indic digits are part of the word class again |
| AB-12 | Minor | The printed PaperQA2 command had unquoted paths with spaces | Both paths are quoted |

## Round 3 (focused re-validation of the round-2 fixes)

A third agent checked only the AB fixes, with its own nearby inputs. All 12 held for the reported cases and its
own variants (subtitles after «?» and «!», dashes for colons, truncated titles; 16 accent forms; real compound and
particle names; Omani phone formats; delimiter edge cases). It found:

| ID | Severity | Finding | Fix |
|---|---|---|---|
| AC-01 | Major (caused by the AB-01 fix) | (a) An Arabic entry whose DOI resolves to an unrelated English paper came out VERIFIED, because title and author could not be compared and only the year was left; with a different year, the record's year was suggested. (b) A shared opening phrase exempted a work with a different author **and** year, and its author and year were suggested | (a) New verdict **UNCONFIRMED**: when neither the title nor the first author can be compared, the script names the DOI's record, says what could not be compared, and suggests nothing from it; the student opens the DOI. (b) The prefix-title exemption applies only when the first author or the year agrees |
| AC-02 | Minor (caused by the AB-06 fix) | Al-Balushi/Albalushi, El-Sayed/Elsayed, O'Neil/ONeil no longer matched | Names are also compared with spaces, hyphens and apostrophes removed and a leading al/el/ال dropped |
| AC-03 | Minor (AB-07 leftover) | A UTF-8 file with one damaged byte was decoded as Windows-1256, writing garbled Arabic | Both readers recognise UTF-8 Arabic read as Windows-1256 and STOP, asking for the file to be saved again |
| AC-04 | Low (side effect of AB-11) | `style` counted «٣٫٥» as one word but "3.5" as two | A number with a decimal point is one word in either digit system |
| AC-05 | Observation | A date of birth in yyyymmdd form inside a quotation passed after AB-09 | Dates are exempt only in participant labels (file names); in quotations they are flagged |

Also from round 3: an evidence sheet re-saved by Excel with «;» now gets a clear message ("save it as CSV UTF-8")
instead of "not this command's output".

---

Prepared by **بسام بن عبدالله أبو قصيدة** · https://bassamailab.xyz
