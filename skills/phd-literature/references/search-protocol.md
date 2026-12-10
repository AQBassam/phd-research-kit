# Search Protocol — بروتوكول البحث

## 1. From research question to concepts

Split the RQ into 2–4 concept blocks. Example:
RQ: "What is the effect of AI-supported feedback on in-service teachers' assessment literacy in Oman?"

| Block | English synonyms | Arabic synonyms |
|---|---|---|
| Intervention | "AI feedback" OR "automated feedback" OR "intelligent tutoring" | «التغذية الراجعة الآلية» OR «الذكاء الاصطناعي» |
| Population | teacher* OR "in-service" OR educator* | «المعلمين» OR «المعلمات» OR «أثناء الخدمة» |
| Outcome | "assessment literacy" OR "assessment competence" | «الثقافة التقويمية» OR «كفايات التقويم» |
| Context (optional) | Oman OR Gulf OR GCC OR "Arab countries" | «سلطنة عمان» OR «الخليج» |

String: `(block1) AND (block2) AND (block3)`; add context as a separate run, not always in the main string — it can hide relevant international work.

## 2. Database syntax notes

| Database | Notes |
|---|---|
| Google Scholar | No truncation `*`; use quotes; max ~256 chars; sort by date for recency |
| Scopus | `TITLE-ABS-KEY(...)`; `PUBYEAR > 2020` |
| Web of Science | `TS=(...)`; truncation `*` |
| ERIC | Use thesaurus descriptors, e.g. `DE "Assessment Literacy"` |
| PubMed | MeSH terms `[MeSH]` + `[tiab]` |
| Semantic Scholar / OpenAlex | Good for open metadata and citation counts; free APIs |
| دار المنظومة / معرفة / المنهل | Arabic keywords; usually no Boolean nesting — run each synonym pair separately |

## 3. Recency strategy

1. Last 3 years first, sorted by date.
2. Then seminal work: most-cited in the field, and works cited by ≥3 of the recent papers (backward snowballing).
3. Forward snowballing: "cited by" on the 2–3 most relevant papers.

## 4. Evidence hierarchy (quick appraisal)

Systematic reviews/meta-analyses → RCTs/quasi-experiments → cohort/correlational → qualitative → expert opinion/grey literature. Note the level next to each study; it determines how strong a synthesis claim can be.

## 5. Systematic and scoping reviews

**Framing:** PICO (intervention studies), PCC (scoping: Population–Concept–Context), SPIDER (qualitative).

**Protocol sections:**
1. Review question and type
2. Eligibility: population, intervention/concept, comparator, outcomes, study designs, languages (state Arabic inclusion explicitly), years
3. Information sources: databases + grey literature + hand-searching
4. Full search string per database (reproducible)
5. Screening: title/abstract → full text, two reviewers or one reviewer + verification sample (state which), tool (Rayyan, Covidence, Excel)
6. Data extraction form (use synthesis-matrix columns)
7. Quality appraisal: CASP, JBI checklists, RoB 2 (RCTs), ROBINS-I (non-randomized), MMAT (mixed)
8. Synthesis method: narrative, thematic, meta-analysis
9. Registration: PROSPERO (health-related), OSF Registries (others)

**PRISMA 2020 flow placeholders:**
```
Records identified: databases [n=?], registers [n=?], other [n=?]
Duplicates removed [n=?]
Records screened [n=?] → excluded [n=?]
Reports sought [n=?] → not retrieved [n=?]
Reports assessed for eligibility [n=?] → excluded with reasons [n=?]
Studies included [n=?]
```
Never fill these with invented numbers (R4).
