# Literature Dossier — ملف الأدبيات الجاهز للمنهجية

Goal: when the student leaves this stage they have, in one folder, everything the methodology
chapter needs: the studies (found systematically, checked, appraised), the instruments that exist,
effect sizes for sample-size planning, documented gaps, and a candidate decision for each
methodological choice, all traceable to a record and a logged search.

The dossier is a folder of CSV files. `scripts/lit_dossier.py init` creates them; the student (with
Claude's help) fills them; `lit_search.py` and `effect_sizes.py` write some of them; `lit_dossier.py
readiness` checks them against each other and says READY or NOT READY.

| File | Filled by | Feeds |
|---|---|---|
| protocol.csv, concepts.csv | student + Claude (Stage 1) | strings, inclusion decisions, C1 |
| known_studies.csv | student, **before searching** | recall test, C4 |
| search_log.csv, records.csv | `lit_search.py search / import / snowball` | PRISMA, C2, C3, C5 |
| screening.csv | student (Claude may propose; student decides) | PRISMA, C6 |
| verify.csv | `lit_search.py verify` + student's manual_check | C7 |
| matrix.csv, appraisal.csv | Claude drafts from full texts, student confirms | C8, C9, Chapter 2 |
| instruments.csv | Claude drafts from the included studies, student confirms | C10, phd-design instrument mode |
| effects_input.csv → effects.csv | Claude extracts the reported statistics; `effect_sizes.py batch` | C11, sample_size.py |
| gaps.csv | Claude drafts, student decides | C12, problem statement |
| handoff.csv | student + Claude, discussed with supervisor | C13, Chapter 3 |

## Stage 1 — Protocol (before any search)

1. Review question and framework: PICo (qualitative), PEO (exposure/association), PICO (intervention),
   SPIDER (qualitative/mixed), PCC (scoping). Write it in `protocol.csv`.
2. Concepts: 2–4 blocks, each with English **and** Arabic synonyms (spelling variants: الثقافة
   التقييمية / التقويمية; plural forms; truncation). Mark each block's `role`: population, outcome,
   phenomenon, exposure, independent, dependent, mediator, moderator, context. Roles that are measured
   (outcome, phenomenon, exposure, independent, dependent, mediator, moderator) must later appear in
   `instruments.csv`.
3. Inclusion/exclusion criteria, years, languages, publication types (theses count in Arab contexts:
   include them unless there is a reason not to).
4. `known_studies.csv`: 5–10 studies the student (or supervisor) already knows are relevant, from
   different authors, years and languages. Fixed **before** searching: it is the yardstick for recall.
5. Fix the protocol date. Later changes are allowed but recorded (protocol deviation) in the chapter.

## Stage 2 — Searching (≥ 3 sources, Arabic included)

- OpenAlex via `lit_search.py search` (one run per string; `--query-id` Q1, Q2…). Boolean syntax:
  uppercase AND / OR / NOT and quotes for phrases; OpenAlex applies stemming but has no `*` wildcard, so list spelling variants.
- Subscription databases (Scopus, Web of Science, ERIC/EBSCO, ProQuest Dissertations) and Arabic
  databases (دار المنظومة، المنهل، معرفة، شمعة للتربية، EKB): the student runs the string there,
  exports RIS/BibTeX/CSV, and imports with `lit_search.py import --source … --query … --hits N`.
  `--hits` is the number the database showed. PRISMA "records identified" uses these hit counts; when
  fewer records were exported than identified, `lit_dossier.py prisma` shows the difference, which the
  methods must report and justify.
- Run `lit_search.py recall`. Below 90 %: find why each known study was missed (a synonym? a database?
  a year filter?), fix the string or add a source, search again, log it. Do not edit known_studies to
  pass the test.
- Report like PRISMA-S (Rethlefsen et al., 2021): every database, platform, date, exact string,
  limits and hits are in `search_log.csv`.

## Stage 3 — Screening

- Title/abstract, then full text. One row per record per stage in `screening.csv`, with exactly these
  values: stage = title_abstract | full_text; decision = include | exclude | maybe | not_retrieved
  (any other spelling fails C6). Two reviewers who disagree on the same record and stage: add a row with
  reviewer = consensus carrying the agreed decision; until then C6 fails. A consensus row settles the record for
  every later row; two consensus rows that disagree also fail C6. `lit_search.py` (snowball, verify, export) and
  `lit_dossier.py` use the same rule, so they always agree on which studies are included. Every full-text exclusion has a reason in
  short, reusable wording ("wrong population", "not empirical", "duplicate of R0012", "retracted").
- Claude may propose decisions with the criterion that drives each one; the student decides. If a
  second screener checks a sample (recommended: 20 %), each screener decides **without seeing the other's
  decisions**, in a separate file with the same columns (`record_id, stage, decision, reason, reviewer`). Then:

  ```bash
  python3 "$L/lit_dossier.py" agreement --a screening_A.csv --b screening_B.csv --stage title_abstract --out disagreements.csv
  ```

  It treats include and maybe as "advance" and exclude as "stop", and reports the 2×2 table, observed agreement,
  Cohen's κ and PABAK (prevalence- and bias-adjusted κ). Report all three in the methods: when nearly all records
  are excluded (prevalence below 10 %), κ is low even when the screeners agree on almost everything, and PABAK
  shows that; the script prints a note when this applies. It lists every disagreement; resolve each one by
  discussion and add a `consensus` row to `screening.csv`. There is no universal κ threshold: report the values and
  how disagreements were resolved, and if agreement is low, refine the criteria and screen a new pilot sample.
- **Seed check.** Before screening, mark the known studies used for the recall test (C4). If any of them is
  excluded at title/abstract, stop: the criteria or their reading are wrong, not the studies.
- **Near-miss recheck.** At full text, reread the exclusions with the weakest reasons ("unclear population",
  "maybe not empirical") before closing the stage; record the second decision.
- `lit_search.py dedupe` lists possible leftover duplicates (thesis + article versions).

## Stage 4 — Citation chasing to saturation

`lit_search.py snowball --screening screening.csv --round 1` chases references (backward) and citing
works (forward) of every full-text include (Wohlin, 2014). Screen the new records, then run round 2
from the round-1 includes, and so on. Saturation: a round that adds no new record or no new included
study. Arabic studies are rarely in OpenAlex: chase their reference lists by hand and import.

## Stage 5 — Verification

`lit_search.py verify --screening screening.csv` checks each included study's DOI against Crossref
(title, year, first author) and flags retractions. Then:
- VERIFIED: nothing to do.
- NO_DOI (most Arabic work): open the database record or PDF and write where in `manual_check`.
- MISMATCH / NOT_FOUND: find the correct record; fix records.csv; note what you did in `manual_check`.
- RETRACTED: exclude (reason "retracted"), or keep only if the thesis discusses the retraction.

## Stage 6 — Extraction, appraisal, instruments, effects

From the **full text** of each included study (never from the abstract alone; if only the abstract
was available, say so in the row):
- `matrix.csv`: design, participants, sample_n, instruments_used, constructs, theory, key_findings,
  effect_reported, limitations, relevance. Mark every cell Claude could not find as `[missing]`.
- `appraisal.csv`: the tool that matches the design (`appraisal-tools.md`) and an overall judgement.
- `instruments.csv`: every instrument used for each measured construct — items, subscales,
  response scale, reported reliability and validity evidence, whether an Arabic version exists
  (with source), which included records used it, and permission/licence. If none exists for a
  construct, one row with instrument = "none found" and where you looked: that is a design decision
  (the student will build or adapt one in phd-design instrument mode).
- `effects_input.csv`: copy the statistics exactly as reported (means/SDs/ns, t, F with df, r, OR,
  η²) and the outcome name. Run `effect_sizes.py batch --in effects_input.csv --out effects.csv`, then
  `effect_sizes.py summary --in effects.csv --outcome NAME`. Qualitative or descriptive study: write
  the reason in protocol.csv → `effect_fallback`.

## Stage 7 — Synthesis, gaps and the handoff

- Synthesis by theme (mode **themes** / **map**), every claim tied to record_ids.
- `gaps.csv`: one row per gap. `type` from Miles's (2017) taxonomy as adapted here: evidence,
  knowledge, practical, methodological, empirical, theoretical, population (+ contextual for
  Oman/Gulf settings). `evidence_search` lists the search_log query_ids that show the gap;
  `claim_strength` states the honest scope ("none found in 4 databases and 2 citation rounds, to
  Feb 2026"). Never write "no study has ever…".
- `handoff.csv`, one row per area: theory_framework, design, population_sampling, instruments,
  sample_size, analysis. Each row: the candidate decision the literature supports, the record_ids
  (and gap_ids) behind it, alternatives considered, status (proposed / agreed with supervisor /
  open question). This is what phd-design reads.

C2 recognises Arabic databases by name (Dar Almandumah, Al Manhal, E-Marefa, Shamaa, EKB, ARCI, AskZad, Saudi
Digital Library, Arab World Research Source) or by the Arabic records imported from them. Any other Arabic source
counts only if it supplied Arabic-language records; otherwise write it in protocol.csv → arabic_sources_exception.

## The readiness gate (`lit_dossier.py readiness`)

| # | Criterion | PASS when |
|---|---|---|
| C1 | Protocol | question, criteria, years, languages and the date it was fixed filled (WARN if dated after the first search); ≥ 2 concepts with English (and Arabic if Arabic is a review language) terms |
| C2 | Sources | ≥ 3 distinct databases logged (spelling variants count once); an Arabic database when Arabic is a review language (or a written exception); an Arabic query in an international database does not count |
| C3 | Search log | every search has date, database, exact string, and hits as a whole number ≥ the records retrieved |
| C4 | Recall | ≥ 5 known studies and ≥ 90 % found |
| C5 | Saturation | round 1 started from included studies; no round's latest run was truncated (a re-run replaces it); added no new record or no new include, and is fully screened |
| C6 | Screening | every record has a final decision; every full-text exclusion has a reason; ≥ 1 include |
| C7 | Verification | every include VERIFIED or manually confirmed; none retracted |
| C8 | Matrix | every include has design, participants, key findings |
| C9 | Appraisal | every include has a recognised tool (appraisal-tools.md) and an overall judgement |
| C10 | Instruments | every measured concept has ≥ 1 instrument row (or "none found") |
| C11 | Effects | ≥ 1 converted effect, all from included studies, or a declared fallback (WARN) |
| C12 | Gaps | ≥ 1 gap; each tied to logged searches and real records |
| C13 | Handoff | all 6 areas have a candidate and evidence (open questions allowed, WARN) |

READY = no FAIL. Present the result to the student as a table in their language, the three FAILs to
fix first, and nothing else. Then `lit_dossier.py build --dir … --out dossier.xlsx --lang ar|en` for
the workbook (readiness and PRISMA sheets first; RTL and Arabic sheet names with `--lang ar`).

## What the gate cannot judge

It checks completeness and consistency, not quality of judgement: whether the criteria were sensible,
the appraisal fair, or the synthesis insightful. Say so when reporting READY, and suggest the
supervisor reviews handoff.csv and gaps.csv before Chapter 3 starts.
