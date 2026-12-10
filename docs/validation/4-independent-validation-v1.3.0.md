# Independent validation of 1.3.0 (literature dossier)

Reviewer: an independent Claude agent that did not build the release. It worked on a clean unzip of
the package. Date: 2026-12-10. **Verdict: accept with conditions.** V-01 to V-05 had to be fixed
before release, each with a test.

Both suites passed from the clean unzip at review time (80/80 and 57/57).

The reviewer confirmed the following as correct:

- **Effect sizes, checked independently with numpy and pingouin:**
  - Borenstein's worked example: d 0.5970 / var 0.0418 / J 0.9923 / g 0.5924 / var_g 0.0411.
  - d from t, dz, F → d, r → d and its variance, the Fisher-z CI, log-OR·√3/π, the Haldane correction (OR 15.878, d 1.524), and f from η².
- **OpenAlex requests:** cursor paging, `select`, `openalex_id:` chunks, `cites:`, and reconstruction of the abstract from the inverted index.
- **Crossref:** year, first author and `updated-by` notices.
- **Robustness:** a clean STOP when the network fails, and offline replay refuses unrecorded requests.
- **Data handling:** Arabic diacritics and BOM handling.
- **Documentation:** the appraisal-tool names and citations.

| ID | Severity | Finding (reproduced by the reviewer) | Fix in 1.3.0 | Regression test |
|---|---|---|---|---|
| V-01 | critical | `snowball` before any include logged a "saturation" round → READY without citation chasing | round 1 without seeds STOPS and logs nothing; C5 requires a round that started from seeds | `lit: snowball round 1 without included studies…`, `gate: a snowball 'round' with no seeds…` |
| V-02 | major | unknown stage/decision spellings silently ignored; reviewer conflicts resolved by "last row wins" | strict vocabulary; conflicts fail C6 until a `consensus` row | `gate: invalid screening vocabulary…`, `gate: unresolved reviewer disagreement…` |
| V-03 | major | "OpenAlex"/"openalex"/"OpenAlex " counted as 3 databases; an Arabic query in any database counted as Arabic source | names normalised; Arabic source = Arabic database (name list) or a database that supplied Arabic records by import | `gate: one database spelled three ways…` |
| V-04 | major | tool "none" / overall "not appraised" and blank roles gave WARN → READY | both FAIL; tool names matched as whole words ("NOS" no longer inside "diagnostic") | `gate: 'not appraised' and blank roles…` |
| V-05 | major | forward chasing silently capped at `--max-forward` | OpenAlex `meta.count` logged; truncation warned and noted in the log | `lit: snowball round 1…` (expects the 300-of-500 warning) |
| V-06 | major | PRISMA "identified" summed retrieved records, ignoring the hits each database reported | identified = hits reported; records not exported shown separately | `dossier: PRISMA 2020 counts use the hits…` |
| V-07 | major | `summary --metric r` kept paired dz | dz excluded for both metrics unless `--include-dz` | `es: summary --metric r also excludes paired dz` |
| V-08 | minor | negative SD and n = 1 accepted | refused with STOP | 2 `es:` cases |
| V-09 | minor | several raw tracebacks; reversed OR CI accepted | STOP messages; CI order checked | 2 `es:` cases + spot checks |
| V-10 | minor | importing a missing or empty file logged a search | refused, nothing logged | `lit: import of a missing file STOPS` |
| V-11 | minor | docstring put `--mailto` after the command; `*` accepted silently | docstring fixed; wildcard warning | `lit: wildcard in an OpenAlex query is flagged` |
| V-12 | minor | `www.doi.org/…` and trailing period not normalised; `#` in DOI broke the request path | normalised; DOI URL-encoded in paths | `lit: DOI written as a www.doi.org URL…` |
| V-13 | minor | two no-DOI works with same title/year/surname merged | key uses surname + first initial | `lit: two works with same title/year/surname…` |
| V-14 | minor | effects/handoff could cite non-existent ids; C1 ignored the protocol date; `update-to` notices labelled RETRACTED | all checked; notice DOIs reported as "this is the notice, cite the original" | `gate: effect from a record that is not included…` |

## Re-validation of the fixes

The same reviewer re-ran the reproductions on a clean unzip. **All 14 original findings were fixed**,
with V-05 only partially fixed until N-01 below. The re-validation then found six new issues in the
new checks; all are fixed, each with a test:

| ID | Severity | Finding | Fix | Test |
|---|---|---|---|---|
| N-01 | major | a truncated last snowball round passed C5 as saturation | C5 fails when the last round's log note says TRUNCATED; the snowball command says "round INCOMPLETE" instead of "saturation" | `gate: a truncated last snowball round…` |
| N-02 | major | two consensus rows with opposite decisions → READY | contradictory consensus rows fail C6 | `gate: contradictory consensus rows…` |
| N-03 | major | `lit_search` (export/verify/snowball) and the gate counted different includes | one shared screening rule in `lit_search.py`, used by both scripts | `gate and lit_search agree…`, `lit_search exports the same 3 includes…` |
| N-04 | major | hits "many", "-5", or fewer than retrieved passed C3 and distorted PRISMA | C3 requires a whole number ≥ retrieved; PRISMA uses retrieved where hits are invalid | `gate: hits that are not a whole number…` |
| N-05 | minor | "MMAT2018", "Cochrane RoB", "Joanna Briggs…" rejected; "لم يُقيَّم" accepted as a judgement | tool names widened; judgement compared after removing diacritics | `gate: valid tool spellings pass…` |
| N-06 | minor | Saudi Digital Library and Arab World Research Source not recognised | added; the recognised list and the fallback are documented in dossier-workflow.md | `gate: Saudi Digital Library recognised…` |

## Third pass

The reviewer confirmed N-01 to N-06 fixed. The verdict was accept with conditions, with one blocking item:

| ID | Severity | Finding | Fix | Test |
|---|---|---|---|---|
| R-01 | major | a truncated **earlier** round (SNOW1) still allowed READY, because C5 read only the last round | C5 fails if the latest run of **any** round is truncated | `gate: a truncated earlier round also blocks saturation` |
| R-02 | minor | a re-run of a truncated round, logged under the same id, never cleared the failure | the last row logged for each round replaces earlier ones | `gate: a re-run of a truncated round clears it` |
| R-03 | minor | "Robust regression" and "Robert Smith" were accepted as a tool name ("RoB") | whole-word match, version numbers allowed (RoB2, MMAT2018, AMSTAR 2) | `gate: 'Robust regression' is not an appraisal tool` |

R-01 also exposed a defect in the test data. The synthetic "ready" dossier had a truncated round 1
(500 citing works, cap 300), so its earlier READY verdict was itself false. The fixture builder now runs
round 1 with `--max-forward 600`. The R fixes are verified by the test suite. They were not reviewed again by the agent.

Not verified by the reviewer: live OpenAlex/Crossref behaviour, because those hosts are blocked in the
build environment. Year filters were switched to the documented `from_publication_date` and
`to_publication_date`. After all fixes: `run_all.py` 106/106 and `check_routing.py` 57/57.
