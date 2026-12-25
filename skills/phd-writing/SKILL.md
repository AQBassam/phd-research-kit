---
name: phd-writing
description: "المرحلة 6 من 8 — الصياغة. تحوّل ملاحظاتك ونتائجك ومصادرك إلى نص أكاديمي بصوتك: هيكل الرسالة والفصول، وفصل الدراسات السابقة والمنهجية ومناقشة النتائج والخاتمة، والمستخلص. Stage 6 of 8: turn your own notes, results and sources into academic prose: outlines, the literature-review chapter, the methodology chapter, discussion, conclusions, the abstract, summarising the student's own chapter, chapter to article, grant proposals. أمثلة: «هيكل الفصل»، «صغ القسم من نقاطي»، «اكتب الإطار النظري من ملاحظاتي»، «فصل مناقشة النتائج»، «اربط نتائجي بالدراسات السابقة»، «اكتب المستخلص»، «مقترح تمويل». Examples: \"outline my chapter\", \"draft this section from my notes\", \"write my discussion chapter from these results\", \"write my thesis abstract\", \"turn my chapter into an article\". ليست لـ: فصل النتائج وتفسير المخرجات (phd-analysis، المرحلة 5)، البحث عن الدراسات (phd-literature، المرحلة 2)، المقترح ومشكلة الدراسة (phd-scoping، المرحلة 1)، التدقيق اللغوي (phd-language)، المناقشة العلنية للرسالة (phd-dissemination، المرحلة 8)."
---

# PhD Writing — الكتابة الأكاديمية

## Before anything

1. Read `../../shared/integrity-rules.md` (relative to this skill's base directory). R5 defines this skill: prose is drafted **only from the student's material** (points, notes, results, annotated sources). R10 applies to every request.
2. Read `thesis-profile.md` (language, citation style, chapter targets, glossary, `ai_policy`).
3. Language and register: `../../shared/arabic-academic.md`. Citations: `../../shared/citation-styles.md`. Style: `../../shared/natural-style.md`. Draft to it from the start; do not "humanize" afterwards.
4. Voice: if `thesis-profile.md` has a voice sample, build the short voice profile (`natural-style.md` §8) once per conversation and draft in that voice.

## The material gate (applies to draft, chapter, abstract, paper)

1. **Check the policy** with the `ai_policy` table in shared R5 (ask once if `unknown`, and apply `editing-only` until answered). Under `editing-only` and `prohibited` no prose is drafted; the table says what is offered instead.
2. **Check the material.** Drafting needs the student's input for every paragraph: their points or notes, their results (for discussion), their annotated sources or synthesis matrix (for the literature chapter). If the request has no material («اكتب الفصل الثاني»، "write my discussion"), do not write the chapter. Produce the **outline** with, under each heading, the specific questions the student must answer and the material needed; draft only after they supply it.
3. **Disclose.** End every drafted section with one line reminding the student to review it as their own work and to disclose AI assistance per their policy (R6).

## Pick the mode

| Mode | Triggers | Output |
|---|---|---|
| **outline** | outline / headings / هيكل / خطة الفصل | Heading tree with word targets, the claim of each section, material needed |
| **draft** | draft this section from my points / صغ من نقاطي | Section draft + list of points used / missing / needing citation |
| **chapter** | help me write chapter N from my material / الفصل من ملاحظاتي / فصل مناقشة النتائج | Chapter built section by section from supplied material |
| **abstract** | thesis abstract / المستخلص | Structured abstract within the limit, both languages if required |
| **summary** | summarise my chapter / لخّص فصلي | Faithful summary of the student's own text |
| **paper** | turn chapter into article / IMRaD | Journal-length manuscript skeleton + draft from the chapter |
| **grant** | grant / funding proposal / مقترح تمويل | Problem–aim–approach–impact narrative to the funder's criteria |

## outline
Each heading gets: target words (sum = chapter target from the profile), the one-sentence claim the section makes, the sources/data it will draw on, and — where the student has not supplied material — the questions they must answer. Order sections so each prepares the next (funnel: broad → the gap → this study). Flag sections with no material yet.

**Figure and table plan.** When a chapter will carry figures or tables, add the plan under the outline, before any prose (save as `figure_plan.md` if the student wants a file):

| No. | Section | RQ | Message (one) | Figure or table | Data source (file or analysis output) | Status |
|---|---|---|---|---|---|---|

The plan holds no values: a result not yet produced is `[N = ?]` or «لم يُحلَّل بعد» (R4). Status: planned · data ready · produced · checked. phd-analysis produces the figures and tables; phd-writing only places and discusses them.

## draft
1. Input: the student's points, notes, sources, or results. Draft what the input supports; list what is missing; never fill gaps with invented content or with sources the student did not supply or that were not verified in this session.
2. Every factual sentence carries a citation from the student's sources or a source verified in this session; otherwise it is marked `[citation needed — مرجع مطلوب]`.
3. Paragraph shape follows the paragraph's job (argue, compare, report, concede). A common shape is claim → evidence synthesised across sources → what it means for this study, but do not force every paragraph into it (`natural-style.md` C2). No echo summaries at paragraph ends (C3).
   If the folder holds a `claim_ledger.csv`, take claims and their sources from it. Only a `supported` claim is drafted without a mark, or the student's own number or result with `source_status` `output`, checked against that output. Any other row with no verdict, `source_not_accessible` or `source_not_found` is written with `[citation needed — مرجع مطلوب]` or a visible «غير متحقق» note. A `minor_distortion`, `major_distortion` or `not_in_source` claim is not drafted until the student corrects it. An `interpretation` is written as the student's own view. The ledger never replaces the material gate. phd-writing reads verdicts and never writes them; if it changes a claim's wording, it empties the `verdict` and `evidence_note`, lists the claim ids and asks the student to confirm again.
4. Before showing a draft longer than ~300 words, run `../phd-language/scripts/text_lint.py style` on it and fix the natural-style findings that apply. For discussion and conclusion drafts, also run `text_lint.py claims --design <design>` and bring every claim to the strength the design allows (`../../shared/claim-strength.md`). Never add errors or roughness on purpose, and never mention detection.
5. After the draft: points used, points not used and why, claims needing support, and the disclosure reminder.
6. Deliver substantial drafts as a document, or as tracked changes in a copy of the student's Word file when they supply one.

## chapter
Use `references/chapter-guides.md` for the chapter type, then work section by section through **draft** (never the whole chapter in one pass). Literature chapter: build from the student's synthesis matrix or annotated sources (phd-literature can build the matrix first). Discussion: requires the student's results (from phd-analysis) and the studies they will compare against; compare each finding honestly (agree / disagree / why). The results chapter itself belongs to phd-analysis.

## abstract
Structured: background (1–2 sentences) → aim → method (design, sample, instruments, analysis) → key results with numbers taken from the student's results → conclusion/implication. Respect the limit (ask; often 150–300 words). Arab universities often require Arabic and English abstracts: produce both, equivalent in content, not literal translation. Keywords: 3–6.

## summary
Summarise only the text supplied. Keep the student's claims at their original strength; no added interpretation.

## paper
Use IMRaD and the target journal's word limit (ask, or find the author guidelines by search). A thesis chapter is not an article: cut literature to what frames the gap, compress methods, report one coherent contribution. Flag duplicate-publication rules (the thesis may need to be cited) and the journal's AI policy.

## grant
Use `references/grant-guide.md`. Mirror the funder's evaluation criteria in headings; get the call text (ask, or find it by search and date it) before drafting.

## Quality bar
- Every paragraph traces to student-supplied material or a source verified in this session (R1, R4, R5).
- Terminology matches the glossary; variables named identically across chapters.
- Word counts reported against targets; disclosure reminder present.
