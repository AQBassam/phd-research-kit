---
name: phd-literature
description: Finding and synthesising the literature for PhD/graduate research in Arabic or English — searching for recent studies, mapping agreements, debates and research gaps, grouping studies by theme, 5-line summaries of papers, side-by-side comparison of theories or models, synthesis matrices, systematic and scoping review protocols (PRISMA 2020, PRISMA-ScR), and auditing or de-duplicating .bib/.ris libraries. Use for "find studies on", "what does the literature say", "summarize this paper", "compare theories", "research gap in", "synthesis matrix", "PRISMA", "clean my bibliography", or «ابحث عن دراسات»، «الدراسات السابقة حول»، «لخّص الورقة»، «الفجوة البحثية»، «قارن بين النظريات»، «مصفوفة الدراسات»، «مراجعة منهجية». Not for: writing the literature-review chapter prose from notes (phd-writing), choosing a thesis topic (phd-scoping), formatting a reference list (phd-review).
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
Follow `references/search-protocol.md` § Systematic. Name the reporting guideline: **PRISMA 2020** for systematic reviews (+ **PRISMA-P** for the protocol), **PRISMA-ScR** (Tricco et al., 2018) with JBI methodology for scoping reviews. Include PICO/PCC/SPIDER framing, inclusion/exclusion criteria, database list with full strings per database, screening stages, flow-diagram placeholders (until the student screens), quality appraisal tool, and registration advice (PROSPERO for health-related reviews, OSF otherwise). Meta-analysis computation is outside this kit: recommend dedicated software (R `metafor`, JASP/jamovi) and a statistician.

### library
```bash
S="<skill base>/scripts/bib_tools.py"
python3 "$S" audit  "/path/library.bib"                      # missing fields, malformed entries, duplicates
python3 "$S" dedupe "/path/library.bib"                      # REPORT duplicate groups only
python3 "$S" dedupe "/path/library.bib" --apply --out "/path/cleaned.bib"   # merge + merge log, on request
python3 "$S" matrix "/path/library.ris" --out "/path/matrix.csv"
```
Duplicates are only works with the same DOI, or the same title + year + first author + entry type. Works that share a title but differ in author or type (common for Arab-university theses) are listed as "same title, different works" and never merged. `--apply` fills empty fields only and never changes author, title or year; show the student the merge log. Report the audit in plain language; never fill missing fields by guessing (R1) — offer to look up each missing DOI by web search and add only what is found.

## Quality bar

- Each study listed was actually seen in a tool result or file this session.
- Recency claims carry a search date.
- Arabic literature was searched (or its absence explained) when the context is Arab/Gulf.
- The output ends with what the student should do next in their review, in one or two lines.
