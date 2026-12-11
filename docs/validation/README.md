# Validation record — سجل التحقق

These are the reports behind every finding ID (A-xx, X-xx, N-xx … AA-xx, AB-xx, AC-xx) cited in `CHANGELOG.md`. They are included unedited.

| File | Reviewer | Version reviewed | Verdict |
|---|---|---|---|
| `1-academic-review-v1.0.0.md` | Independent academic/methodological reviewer | 1.0.0 | 2 Critical, 13 Major, 27 Minor |
| `2-adversarial-review-v1.0.0.md` | Independent adversarial reviewer ("prove it is not ready") | 1.0.0 | Not ready: 3 Critical, 17 Major, 16 Minor |
| `3-independent-validation-v1.1.0.md` | Independent validator, not involved in building or fixing | 1.1.0 | Accept with conditions → conditions re-validated; the last one (LaTeX numbering) fixed afterwards |
| `4-independent-validation-v1.3.0.md` | Independent validator of the literature dossier (V-xx findings) | 1.3.0 | Accept with conditions: 1 Critical, 6 Major, 7 Minor. All fixed with regression tests. This file is a faithful condensation of the report plus the fix map, not the unedited report |
| `5-independent-validation-v1.4.0.md` | Independent validator of the natural-style release (W-xx findings), with a blind before/after rating | 1.4.0 | Accept with conditions: 3 major, 8 minor. All fixed with regression tests. This file condenses the report and adds the fix map |
| `6-independent-validation-v1.5.0.md` | Independent validator of the 1.5.0 integration (Y-xx findings): adversarial inputs for `claims`, `xref`, `compare`, `agreement`, `blind_check` and the new catalogue ids | 1.5.0 | Accept with conditions: 7 major, 6 minor; re-validation found 3 major and 5 minor regressions. All fixed, with 30 regression tests. This file condenses the report and adds the fix map |
| `7-independent-validation-v1.6.0.md` | Three independent validators of the 1.6.0 bridges (AA-, AB-, AC-xx findings): reference existence with live and replayed Crossref/OpenAlex/Semantic Scholar answers, ASReview, PaperQA2, QualCoder/REFI-QDA and CAMeL | 1.6.0 | Round 1 not ready: 10 major, 9 minor. Round 2 accept with conditions: 3 major, 9 minor. Round 3 (focused) not ready: 1 major regression, 3 minor. All fixed with regression tests; the round-3 fixes were checked by the suites |
| `8-independent-validation-v1.7.0.md` | Six rounds of independent checks of 1.7.0 (AD- to AJ-xx findings): the new meta-analysis script against metafor and independent global REML maximisation on thousands of random datasets at scales 1e-8 to 1e6, Hijri years against hijridate and ICU, Arabic headers, REFI-QDA XSD, real-tool fixtures, the biblatex template and CI | 1.7.0 | Rounds 1a/1b ready with conditions: 5 major, 21 minor. Round 2: 2 major, 6 minor. Round 3 not ready: 1 major REML regression, 3 minor. Round 4: 4 minor. Round 5: 2 minor at extreme scales. Round 6: fixes confirmed, 1 minor (documentation). No critical; every finding has a regression test |

**Paths:** the reports mention working paths such as `/tmp/adv/` and `/tmp/val/`. Those were the reviewers' scratch folders and are not shipped. The inputs that matter are now in `tests/fixtures/`, and the checks are automated in `tests/run_all.py` and `tests/triggering/check_routing.py`. Version 1.2.0 was not re-reviewed by an independent agent; its evidence is the test suite (see `tests/EXPECTED.md`).

Each review was made by a separate AI agent that had not seen the builder's reasoning, working only from the files. They are not human peer reviews.
