# Attributions — الإسناد

The PhD Research Kit is MIT-licensed (`LICENSE`). Versions 1.5.0 to 1.8.0, and 1.14.0, adapt **ideas** from the open projects below and exchange files with some of them.
All wording, examples, Arabic adaptations and code in this kit were written for it. No text or code was copied
from a project whose license does not allow it; projects under non-commercial (NC) licenses were used for ideas
only, which copyright does not cover, and are credited here as a matter of scholarly practice.

| Project | Author / maintainer | License | What the kit took | Where |
|---|---|---|---|---|
| [Academic Research Skills](https://github.com/Imbad0202/academic-research-skills) (and its Codex port) | Cheng-I Wu (Imbad0202) | CC BY-NC 4.0 | Ideas only: claim registry with risk-stratified sampling and a sentinel sample; graded distortion verdicts; claim-strength drift between drafts; integrity checks before submission; a frame-lock question; dual blinded screening with κ and PABAK, seed studies and near-miss rechecks; reviewer traceability matrix and concession rule; a running record of AI collaboration for disclosure | `phd-review/references/fact-check-protocol.md`, `integrity-gate.md`; `phd-literature` `agreement`; `phd-dissemination/references/reviewer-response.md`; `shared/ai-use-log-template.md` |
| [academic-humanizer](https://github.com/AIScientists-Dev/academic-humanizer) | AIScientists-Dev | MIT | Ideas for pattern families (over-claiming verbs, novelty padding, empty intensifiers, boilerplate emphasis, hedging by vagueness, citation dumping), the "do not over-correct" list and claim–evidence discipline, rewritten and adapted to Arabic. The kit does **not** adopt the project's aim of avoiding AI detection (R10) | `shared/natural-style.md` A7, A8, B13–B15, C6, §5a; `shared/claim-strength.md`; `text_lint.py claims` |
| [medical-research-skills](https://github.com/aipoch/medical-research-skills) | aipoch | MIT | Ideas for a blind-review sanitiser and a figure/table reference checker | `phd-dissemination/scripts/blind_check.py`; `text_lint.py xref` |
| [AcademicForge](https://github.com/HughYau/AcademicForge) | HughYau | MIT | The catalogue of academic skill repositories was used to find other projects; nothing was taken into the kit | — |
| [Wikipedia: Signs of AI writing](https://en.wikipedia.org/wiki/Wikipedia:Signs_of_AI_writing) | WikiProject AI Cleanup | CC BY-SA 4.0 | Ideas for the English items in the natural-style catalogue (credited since 1.4.0) | `shared/natural-style.md` |

## Added in 1.6.0 (verified 2026-12-10)

Code was written for the kit in every case. For the GPL/LGPL/AGPL projects the kit only reads or writes the files
they exchange (CSV, XML); no code was copied and nothing of theirs is bundled.

| Project | Version checked | License | What the kit took | Where |
|---|---|---|---|---|
| [RefChecker](https://github.com/markrussinovich/refchecker) (Mark Russinovich) | 3.1.21 | MIT | Ideas: verdict classes for a reference that exists, differs or is not found; the rule that fewer than 60% of cited authors matching (3+ authors) is a mismatch; suggesting the indexed value as a labelled correction. Its CLI is described as an optional second check | `phd-review/scripts/ref_exists.py`, `references/ref-existence.md` |
| [CheckIfExist](https://github.com/zabbonat/References-Validation) (zabbonat; arXiv 2602.15871) | main, 2026 | MIT | Ideas: querying Crossref, Semantic Scholar and OpenAlex in turn, and reporting which fields differ | `ref_exists.py` |
| [ASReview LAB](https://github.com/asreview/asreview) (Utrecht University) | 3.1 | Apache-2.0 | File interchange only: the kit writes a CSV that ASReview imports and reads ASReview's export columns (`asreview_label`, `asreview_time`) | `lit_dossier.py asreview-export`, `asreview-import` |
| [CAMeL Tools](https://github.com/CAMeL-Lab/camel_tools) (NYU Abu Dhabi) | 1.6.0 | MIT | Called as an optional library (morphological analyser, normalisation) when the student has installed it; not bundled | `text_lint.py terms --morph camel` |
| [PaperQA2](https://github.com/Future-House/paper-qa) (FutureHouse) | v2026.08.12 | Apache-2.0 | File interchange only: a manifest CSV in its documented columns, and a short export script the student runs; answers come back as unverified evidence | `lit_dossier.py paperqa-manifest`, `paperqa-import`; `phd-literature/references/paperqa-guide.md` |
| [QualCoder](https://github.com/ccbogel/QualCoder) (Colin Curtain) | 4.0 | LGPL-3.0 | File interchange only: reads its "Report codes" CSV export; nothing copied | `phd-analysis/scripts/qual_exchange.py import-coded` |
| REFI-QDA Codebook standard (qdasoftware.org) | Codebook.xsd 1.0 | Open standard | The kit writes `.qdc` files in the published codebook schema. The XSD was read from a public mirror in openqda/refi-tools (that repository is AGPL; only the standard schema was used for validation, and it is not bundled) | `qual_exchange.py export-codebook` |

## Added in 1.7.0 (verified 2026-12-11)

| Project / source | Version checked | License | What the kit took | Where |
|---|---|---|---|---|
| REFI-QDA Codebook.xsd (Rotterdam Exchange Format Initiative, qdasoftware.org) | QDA-XML 1.0 (2017-10-05) | MIT (Copyright 2019 REFI) | The official schema file, bundled **as a test fixture only** with its copyright and permission notice unchanged; every `.qdc` the test suite writes is validated against it. The 1.6.0 row above is superseded: the schema's own header states the MIT licence | `tests/fixtures/refi/Codebook.xsd`, `tests/fixtures/refi/README.md` |
| [hijridate](https://github.com/dralshehri/hijridate) (Mohammed Alshehri) | 2.6.0 | MIT | Data only: the Gregorian dates of 1 Muharram for 1343–1500 AH (Umm al-Qura) were generated with it and embedded as a table; no code copied. Cross-checked with ICU 78 `islamic-umalqura` (identical for 1420–1451 AH; up to 2 days apart before 1420 AH and 1 day apart in 19 years after 1451 AH; equal to hijridate for all 158 years) | `phd-review/scripts/reference_audit.py` (Hijri ↔ Gregorian year matching) |
| [metafor](https://www.metafor-project.org) (Wolfgang Viechtbauer) and [metadat](https://github.com/cran/metadat) | metafor 5.3-6 reference pages; metadat 1.6-0 | GPL (≥ 2) | No code. Published outputs printed on metafor's reference pages (rma, confint, predict, leave1out, regtest) are the expected values of the meta-analysis tests; the BCG and magnesium trial counts (published aggregate data, Colditz et al. 1994; Egger et al. 2001) were read from metadat | `tests/fixtures/meta/` (README lists every value and its page) |
| statsmodels | 0.15.0 | BSD-3-Clause | Not used by the kit; its `combine_effects` was run once as an independent cross-check of the DerSimonian–Laird and HKSJ results | `tests/fixtures/meta/README.md` |
| Borenstein, Hedges, Higgins & Rothstein (2009), *Introduction to Meta-Analysis*; Viechtbauer (2005, 2007); Higgins, Thompson & Spiegelhalter (2009); Sterne et al. (2011) | — | Published methods | Formulas (inverse-variance pooling, DerSimonian–Laird and REML τ², Q-profile CIs, prediction interval, Egger's test and its k ≥ 10 rule), written for the kit | `phd-literature/scripts/meta_analysis.py` |
| ASReview LAB | 3.1 (run on 2026-12-11) | Apache-2.0 | Run for real (not bundled): a review project was created and screened through its own web API and its dataset export kept as a fixture | `tests/fixtures/real/asreview_lab31_export.csv` |

## Added in 1.8.0 (verified 2026-12-11)

| Project / source | Version checked | License | What the kit took | Where |
|---|---|---|---|---|
| [python-docx](https://github.com/python-openxml/python-docx) (Steve Canny and contributors) | 1.2.0 | MIT | Called as a library (listed in `requirements.txt`, not bundled) to write the Word file; no code copied. Its dependency lxml is BSD-3-Clause | `phd-analysis/scripts/apa_docx.py` (`apa_stats.py --docx`) |
| *Publication Manual of the American Psychological Association* (7th ed., 2020), chapter 7 "Tables and Figures" | — | Published style | The table layout rules (number in bold, title in italics, horizontal rules only, note below), written for the kit | `apa_docx.py` |

## Added in 1.14.0 (verified 2026-12-25)

| Project / source | Version checked | License | What the kit took | Where |
|---|---|---|---|---|
| [PaperOrchestra](https://github.com/google-research/paper-orchestra) (Google Research); Song, Song, Pfister & Yoon, *PaperOrchestra: A Multi-Agent Framework for Automated AI Research Paper Writing*, [arXiv:2604.05018](https://arxiv.org/abs/2604.05018) | main, last push 2026-12-21; arXiv v2 | Apache-2.0 | Ideas only: one record shared between the stages of a paper, a plan for figures before the prose, and a revision loop with a limit. No text or code. The kit does **not** adopt its aim of writing the paper automatically (R5): the student supplies the material and decides each change | `shared/claim-ledger-template.csv`; `phd-review/scripts/claim_ledger.py`, `references/revision-gate.md`; `phd-writing` figure and table plan |

## Reviewed and not used

- **hamuleite** (hoochanlon): its tool list links to Z-Library, Sci-Hub and Anna's Archive. The kit does not link
  to or recommend sources that distribute copyrighted works without permission, so nothing was taken from it.

---

Prepared by **بسام بن عبدالله أبو قصيدة** · https://bassamailab.xyz
