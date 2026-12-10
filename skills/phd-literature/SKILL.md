---
name: phd-literature
description: Literature work for PhD/graduate research in Arabic or English — finding recent studies, deep mapping of agreements/debates/gaps, grouping papers by theme, 5-line paper summaries, side-by-side theory comparison, synthesis matrices, systematic/scoping review protocols (PRISMA), and cleaning .bib/.ris libraries. Use for "find studies on", "literature review", "summarize this paper", "compare theories", "research gap", "PRISMA", or Arabic «الدراسات السابقة»، «مراجعة الأدبيات»، «لخّص الورقة»، «الفجوة البحثية»، «قارن بين النظريات».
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
| **summary** | summarize this paper / لخّص | 5-line summary per paper (template below) |
| **compare** | compare theories/models / قارن | Comparison table on fixed dimensions |
| **matrix** | synthesis matrix / مصفوفة | Table or .xlsx/.csv of papers × dimensions |
| **protocol** | systematic / scoping review / PRISMA | Protocol: question, criteria, strings, screening plan, PRISMA counts |
| **library** | clean my .bib / dedupe / missing fields | Run `scripts/bib_tools.py`; report and cleaned file |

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
Follow `references/search-protocol.md` § Systematic. Include PICO/PCC/SPIDER framing, inclusion/exclusion criteria, database list with full strings per database, screening stages, PRISMA 2020 flow counts (placeholders until the student screens), quality appraisal tool, and registration advice (PROSPERO for health, OSF otherwise).

### library
```bash
python3 scripts/bib_tools.py audit  <file.bib|file.ris>             # missing fields, duplicates
python3 scripts/bib_tools.py dedupe <in> --out cleaned.bib           # merge duplicates
python3 scripts/bib_tools.py matrix <in> --out matrix.csv            # matrix skeleton
```
Paths are relative to this skill's base directory. Report the audit in plain language; never fill missing fields by guessing (R1). Offer to look up each missing DOI by web search and add only what is found.

## Quality bar

- Each study listed was actually seen in a tool result or file this session.
- Recency claims carry a search date.
- Arabic literature was searched (or its absence explained) when the context is Arab/Gulf.
- The output ends with what the student should do next in their review, in one or two lines.
