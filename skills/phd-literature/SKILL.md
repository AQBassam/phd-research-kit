---
name: phd-literature
description: "Finding and synthesising the literature for PhD/graduate research (Arabic/English) — searching studies, mapping debates and gaps, themes, 5-line paper summaries, comparing theories, synthesis matrices, systematic/scoping review protocols (PRISMA 2020), cleaning .bib/.ris files, and a literature dossier (logged searches, recall, citation chasing, retractions, appraisal, instruments, effect sizes, meta-analysis; ASReview and PaperQA bridges) with a readiness gate before methodology. Use for \"find studies on\", \"what does the literature say\", \"summarize this paper\", \"compare theories\", \"research gap in\", \"synthesis matrix\", \"PRISMA\", \"clean my bibliography\", \"meta-analysis\", \"full literature review\", \"am I ready for methodology\", or «ابحث عن دراسات»، «الدراسات السابقة حول»، «لخّص الورقة»، «الفجوة البحثية»، «مصفوفة الدراسات»، «مراجعة منهجية»، «تحليل بعدي»، «مراجعة شاملة للدراسات السابقة»، «هل أنا جاهز للمنهجية». Not for: chapter prose (phd-writing), topic choice (phd-scoping), formatting references (phd-review)."
---

# PhD Literature — الأدبيات والدراسات السابقة

## Before anything

1. Read `../../shared/integrity-rules.md` (base directory of this skill + that path). Apply it throughout. R1 (no reference without verifiable origin) and R2 (claim tags) are the core of this skill.
2. Look for `thesis-profile.md` in the student's working folder. If present, use its research question, field, language and citation style. If absent and the task is more than a one-off summary, offer once to create it from `../../shared/thesis-profile-template.md`.
3. Language: follow `../../shared/arabic-academic.md`. Citations: format per `../../shared/citation-styles.md`.

## Pick the mode

Choose from the student's wording. If two modes fit, run the narrower first.

| Mode | Triggers | Output |
|---|---|---|
| **search** | find / recent studies / ابحث عن دراسات | Verified list of 5–15 studies, each with one-line relevance |
| **map** | deep research / agreements, debates, gaps / خريطة البحث | Consensus · Debates · Gaps, every point tagged |
| **themes** | literature review / group by theme / صنّف | Thematic clusters + trend over time |
| **summary** | summarize this paper / لخّص الورقة أو الدراسة | 5-line summary per paper (template below) |
| **compare** | compare theories/models / قارن | Comparison table on fixed dimensions |
| **matrix** | synthesis matrix / مصفوفة | Table or .xlsx/.csv of papers × dimensions |
| **protocol** | systematic / scoping review / PRISMA | Protocol: question, criteria, strings, screening plan, flow-diagram placeholders |
| **library** | clean my .bib / duplicates / missing fields | Run `scripts/bib_tools.py`; report (and cleaned file only on request) |
| **dossier** | comprehensive / complete literature review, everything I need before methodology, am I ready to move on / مراجعة شاملة، ملف الدراسات السابقة، هل أنا جاهز للمنهجية | The literature dossier: 7 stages, readiness gate, workbook, handoff to phd-design |
| **effects** | effect sizes from previous studies / convert means or t to d / أحجام الأثر من الدراسات السابقة | `scripts/effect_sizes.py` conversions with CIs + a planning value for `sample_size.py` |

## Mode procedures

### search
1. Build the query from the research question (not just keywords the student typed). Use `references/search-protocol.md` for string construction.
2. Run several web searches: at minimum one English academic query, one Arabic query when the topic has Arabic literature, one limited to the last 3–5 years. Prefer publisher pages, DOI landing pages, Google Scholar, Semantic Scholar, OpenAlex, ERIC, PubMed, and Arabic databases listed in `arabic-academic.md`.
3. Fetch the landing page before listing a study when the snippet lacks authors/year/venue.
4. Output per study: citation in the profile's style · design & sample (if retrieved) · one-line relevance to the RQ · `[Source]`. Unretrieved fields stay `[missing: …]`.
5. End with: search date, databases covered, what was **not** searchable (paywalled Arabic databases) and a ready-to-paste search string for them.

### map
Run **search** first (or use the student's supplied papers). Then produce three sections:
- **Consensus — نقاط الاتفاق**: claims supported by ≥2 independent sources.
- **Debates — مواضع الخلاف**: name each side, its sources, and *why* they differ (sample, context, measure, theory).
- **Gaps — الفجوات**: classify each gap as *population*, *context* (e.g. Gulf/Oman), *method*, *theory*, or *evidence-recency*. A gap is only claimed after a targeted search for it fails; write "searched X, Y on DATE, found none" as evidence. Otherwise tag `[Inference]`.

### themes
Cluster by concept, not by paper. For each theme: definition, key studies, direction of findings, and how the theme evolved (early → recent). Finish with a suggested review structure (headings) that moves from broad to the student's gap.

### summary
Use exactly this template, one block per paper. Work only from the paper's text (uploaded file or fetched full text). If only the abstract is available, say so on line 1.

```
1. Aim — الهدف:
2. Method & sample — المنهج والعينة:
3. Key findings — أبرز النتائج:
4. Limitation — أهم قيد:
5. Relevance to my RQ — الصلة ببحثي:
```

### compare
Default dimensions (adjust to the field): origin & key authors · core assumptions · key constructs · unit of analysis · typical methods · empirical support · main critiques · fit with the student's RQ. Keep cells short; cite every non-trivial cell. Follow with a 3–4 sentence verdict on which framework best serves the RQ and why — a recommendation, not a neutral list.

### matrix
See `references/synthesis-matrix.md` for columns. When there are more than ~10 papers or the student asks for a file, produce a spreadsheet; otherwise a table in the reply.

### protocol
Follow `references/search-protocol.md` § Systematic. Name the reporting guideline: **PRISMA 2020** for systematic reviews (+ **PRISMA-P** for the protocol), **PRISMA-ScR** (Tricco et al., 2018) with JBI methodology for scoping reviews. Include PICO/PCC/SPIDER framing, inclusion/exclusion criteria, database list with full strings per database, screening stages, flow-diagram placeholders (until the student screens), quality appraisal tool, and registration advice (PROSPERO for health-related reviews, OSF otherwise). When the review pools effects, plan the meta-analysis in the protocol (model, heterogeneity, sensitivity analyses) and run `meta_analysis.py` (§ meta-analysis below); for subgroup analysis, meta-regression or dependent effects use R `metafor` with a statistician.

### library
```bash
S="<skill base>/scripts/bib_tools.py"
python3 "$S" audit  "/path/library.bib"                      # missing fields, malformed entries, duplicates
python3 "$S" dedupe "/path/library.bib"                      # REPORT duplicate groups only
python3 "$S" dedupe "/path/library.bib" --apply --out "/path/cleaned.bib"   # merge + merge log, on request
python3 "$S" matrix "/path/library.ris" --out "/path/matrix.csv"
```
Duplicates are only works with the same DOI, or the same title + year + first author + entry type. Works that share a title but differ in author or type (common for Arab-university theses) are listed as "same title, different works" and never merged. `--apply` fills empty fields only and never changes author, title or year; show the student the merge log. Report the audit in plain language; never fill missing fields by guessing (R1) — offer to look up each missing DOI by web search and add only what is found.

### dossier
The stage that turns "I read a lot" into "I can defend every methodological choice". Follow
`references/dossier-workflow.md` stage by stage; do not skip ahead to synthesis before the search is
documented.
1. **Set up** in the student's folder: `python3 "$L/lit_dossier.py" init --dir "<folder>/literature" --lang ar|en`
   (`L` = this skill's `scripts`). Fill protocol.csv and concepts.csv with the student (bilingual terms;
   a role per concept). Ask for 5–10 known studies **before** any search.
2. **Search** with `lit_search.py search` (OpenAlex) and `import` (exports from Scopus/WoS/ERIC/ProQuest and
   Arabic databases, with the hit count). Run `recall` after the first round and iterate below 90 %.
   If the shell has no internet (STOP: cannot reach / HTTP 403), follow `references/openalex-api.md`
   § fallback and say that the reportable log must come from a local run.
3. **Screen** (student decides; known seed studies must not be excluded). For large title/abstract sets the
   student may use **ASReview LAB** to order the records (`asreview-export` / `asreview-import`; dossier-workflow
   § Prioritised screening): it only orders them, every decision stays the student's, and a stopping rule must be
   written in protocol.csv before screening starts and reported in the methods. If a second screener works on a sample, run `lit_dossier.py agreement --a … --b … --stage …` and report observed agreement, κ and PABAK with how disagreements were resolved (`references/dossier-workflow.md` § Stage 3). Then **snowball** round by round to saturation and **verify** the includes.
4. **Extract and appraise** from full texts (`references/appraisal-tools.md`), inventory instruments,
   extract reported statistics and run `effect_sizes.py batch` + `summary --outcome`. Optionally, **PaperQA2**
   on the included PDFs only (`paperqa-manifest`, then `paperqa-import`; `references/paperqa-guide.md`): its
   passages arrive tagged [غير متحقق] and enter the matrix only after the student confirms the page (R1, R7).
   The PDFs' text goes to the student's model provider: never with participant data, and only PDFs the student
   may process that way.
5. **Synthesise** (themes/map), write gaps with their evidence searches, fill handoff.csv.
6. **Gate**: `lit_dossier.py readiness --dir …`; report each criterion in the student's language, the
   three FAILs to fix first, and what the gate cannot judge. Then `lit_dossier.py build --out dossier.xlsx
   --lang ar|en` and `lit_dossier.py prisma` for the flow-diagram numbers.
When READY, tell the student phd-design reads handoff.csv, instruments.csv and effects.csv.

Never write a cell the sources do not support: unknown values are `[missing]`; screening, appraisal and
handoff are proposals the student confirms (R1, R2, R11).

### effects
```bash
E="<skill base>/scripts/effect_sizes.py"
python3 "$E" means --m1 103 --sd1 5.5 --n1 50 --m2 100 --sd2 4.5 --n2 50   # d, g, CIs (Borenstein et al., 2009)
python3 "$E" t --t 2.84 --n1 30 --n2 30 ;  python3 "$E" r --r .30 --n 100 ;  python3 "$E" or --or 2 --lo 1.2 --hi 3.33
python3 "$E" batch --in effects_input.csv --out effects.csv ;  python3 "$E" summary --in effects.csv --outcome NAME
```
Copy statistics exactly as printed in the paper (note the table/page). Paired-design dz is reported
separately from independent-groups d. The summary is a planning guide (lower quartile when k ≥ 4),
not a meta-analysis; hand the value to phd-design `sample_size.py`.

### meta-analysis
```bash
M="<skill base>/scripts/meta_analysis.py"
python3 "$M" --in effects.csv --outcome NAME --dossier DIR                   # REML random effects (default), d
python3 "$M" --in effects.csv --outcome NAME --hksj --plots figs --lang ar  # HKSJ CI, forest + funnel plots
python3 "$M" --in my.csv --effect yi --var vi --transform exp               # log ratios → back-transformed
```
Use it only when the included studies answer the same question with comparable designs and outcomes; otherwise
synthesise narratively (SWiM). It pools one outcome at a time, only included studies (`--dossier`), and it stops
instead of guessing: a missing variance, a conversion error, two effects from one study, dz mixed with d, or an
F-based d of unknown sign. Report the model, τ² estimator, Q, I² with its CI, τ² and the prediction interval
(PRISMA 2020 items 13 and 20). Egger's test runs only when k ≥ 10. With k < 5 prefer `--hksj` and say the
estimate is imprecise; when the HKSJ factor q < 1 the script uses q* = max(1, q) and prints the unmodified
interval, so report which one you used. Whether pooling is meaningful and what heterogeneity means are the student's judgment.

## Quality bar

- Each study listed was actually seen in a tool result or file this session.
- Recency claims carry a search date.
- Arabic literature was searched (or its absence explained) when the context is Arab/Gulf.
- Dossier work: every number in the readiness report comes from the script, not from Claude's count.
- The output ends with what the student should do next in their review, in one or two lines.
