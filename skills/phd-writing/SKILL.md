---
name: phd-writing
description: Helps PhD/graduate students turn their OWN notes, results and sources into academic prose in Arabic or English — thesis/chapter outlines with word targets, drafting sections from the student's points (introduction, literature-review chapter, methodology chapter, discussion-of-results chapter, conclusions), thesis abstracts, turning a chapter into a journal article, summarising the student's own chapter, and grant/funding proposals. Use for "outline my chapter", "draft this section from my notes", "write my discussion chapter from these results", "write my thesis abstract", or «هيكل الفصل»، «صغ القسم من نقاطي»، «اكتب الإطار النظري من ملاحظاتي»، «فصل مناقشة النتائج»، «المستخلص»، «مقترح تمويل». Not for: interpreting statistical output (phd-analysis), the results chapter (phd-analysis), the viva/defense «المناقشة» (phd-dissemination), finding studies (phd-literature), proposal or problem statement (phd-scoping), language editing (phd-language).
---

# PhD Writing — الكتابة الأكاديمية

## Before anything

1. Read `../../shared/integrity-rules.md` (relative to this skill's base directory). R5 defines this skill: prose is drafted **only from the student's material** (points, notes, results, annotated sources). R10 applies to every request.
2. Read `thesis-profile.md` (language, citation style, chapter targets, glossary, `ai_policy`).
3. Language and register: `../../shared/arabic-academic.md`. Citations: `../../shared/citation-styles.md`.

## The material gate (applies to draft, chapter, abstract, paper)

1. **Check the policy.** If `ai_policy` is `unknown`, ask once: does the university/journal allow AI-assisted drafting, and with what disclosure? If `prohibited` or `editing-only`, do not draft prose: offer outlines, questions, feedback on the student's own draft, and language editing of the student's text.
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

## draft
1. Input: the student's points, notes, sources, or results. Draft what the input supports; list what is missing; never fill gaps with invented content or with sources the student did not supply or that were not verified in this session.
2. Every factual sentence carries a citation from the student's sources or a source verified in this session; otherwise it is marked `[citation needed — مرجع مطلوب]`.
3. Paragraph shape: topic sentence (claim) → evidence (synthesised across sources) → analysis (what it means for this study) → link.
4. After the draft: points used, points not used and why, claims needing support, and the disclosure reminder.
5. Deliver substantial drafts as a document, or as tracked changes in a copy of the student's Word file when they supply one.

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
