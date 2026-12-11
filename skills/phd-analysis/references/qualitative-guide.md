# Qualitative Analysis Guide — دليل التحليل النوعي

**First decide the approach.** Deliverables, rigour criteria and even vocabulary differ by approach; mixing them ("method slurring") is a common examiner objection. Name the approach and its key source in Chapter 3.

## 1. Reflexive thematic analysis (Braun & Clarke, 2006; 2021; 2022 — verify editions)

Six phases (2021/2022 wording):
1. **Familiarising** with the data — read all transcripts; note initial ideas.
2. **Coding** — systematic, whole dataset; semantic and latent codes; codes evolve.
3. **Generating initial themes** — cluster codes around a central organising concept.
4. **Developing and reviewing themes** — against coded extracts, then the full dataset.
5. **Refining, defining and naming themes** — a short definition and the theme's "story".
6. **Writing up** — analytic narrative with vivid extracts; themes answer RQs.

A theme is a pattern of shared meaning, not a topic summary ("Challenges" is a topic; "Assessment reform felt imposed rather than owned" is a theme).

**Deliverables:** code labels with brief descriptions · themes with central organising concept and definition · theme–RQ map · evidence table · reflexive memo (researcher position, how it shaped coding).
**Do not use with reflexive TA:** a fixed codebook with inclusion/exclusion rules, inter-coder reliability (κ), or frequency counts as evidence of importance; "themes emerged"; data saturation claims. Braun & Clarke reject these for reflexive TA.

## 2. Codebook approaches (codebook/template TA, framework analysis) and content analysis

Use when the design fixes categories in advance (applied/policy questions, deductive coding, teams).

**Codebook format**
| Code | Definition | Include when | Exclude when | Example extract (ID) |
|---|---|---|---|---|

Framework analysis: index → chart a matrix (case × theme) → map and interpret. Content analysis may report frequencies.

**Exchange with QDA software.** Keep the codebook as a CSV with the columns above (code, definition, theme, include_when, exclude_when, example). `scripts/qual_exchange.py export-codebook` writes it as a REFI-QDA codebook (.qdc) that QualCoder, NVivo, ATLAS.ti and MAXQDA import; `import-coded` turns QualCoder's coded-text export into the case × theme matrix and an evidence file with pseudonyms only.
**Inter-coder agreement** (codebook/content analysis only): two coders independently code 10–20% of the data; compute Cohen's κ per code in code (`sklearn.metrics.cohen_kappa_score`); report the benchmark scheme you cite — Landis & Koch (1977) label .61–.80 "substantial", .81–1.00 "almost perfect"; McHugh (2012) is stricter (verify both); resolve disagreements and update the codebook.

## 3. Other approaches (name the variant)

| Approach | Use | Key procedure |
|---|---|---|
| IPA (Smith, Flowers & Larkin) | Lived experience, small homogeneous sample (3–10) | Case-by-case analysis, then cross-case themes |
| Descriptive phenomenology (Giorgi; Colaizzi) | Essence of an experience | Bracketing; meaning units; Colaizzi's steps incl. participant validation |
| Hermeneutic phenomenology (van Manen) | Interpreted meaning | Thematic reflection, writing as method |
| Grounded theory — Strauss & Corbin | Theory of a process | Open → axial → selective coding; constant comparison |
| Grounded theory — Glaser | Theory of a process | Substantive (open, selective) → theoretical coding |
| Grounded theory — Charmaz (constructivist) | Theory of a process | Initial → focused → theoretical coding; memos; theoretical sampling to saturation |
| Document analysis (Bowen, 2009) | Policies, curricula | Skim → read → interpret; triangulate with interviews |

## Evidence table (all approaches)
| Theme / category | Sub-theme | Extract (≤ 2 sentences) | Participant ID | Transcript line |
|---|---|---|---|---|

Extracts come only from supplied transcripts; never turn a paraphrase into a quotation. Anonymise (T1, T2 / م1، م2); remove identifying school names.

## Sample size
Justify by **information power** (Malterud, Siersma & Guassora, 2016) — aim, sample specificity, theory, dialogue quality, analysis strategy. Saturation is a grounded-theory concept: define the type if used, and avoid it for reflexive TA.

## Trustworthiness (Lincoln & Guba, 1985)
- **Credibility:** prolonged engagement, persistent observation, triangulation, peer debriefing, negative case analysis, member checking.
- **Transferability:** thick description.
- **Dependability and confirmability:** inquiry audit / audit trail.
- **Reflexive journal:** supports all four.
For reflexive TA, Braun & Clarke prefer quality criteria for reflexive work (e.g. their 15-point checklist) to Lincoln & Guba — choose one framework and apply it consistently.

## AI-assisted coding statement
"An initial coding pass was assisted by [tool]; all codes, themes and extracts were reviewed, revised and verified against the transcripts by the researcher." Only with ethics approval covering transfer of (de-identified) transcripts to the tool (R9), and only if the student actually verified them (R6).
