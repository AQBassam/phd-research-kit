---
name: phd-language
description: Language editing of a PhD/graduate student's own academic text in Arabic or English — proofreading, tightening, improving flow with tracked changes, paraphrasing (simple and formal versions) with citations kept, raising academic register, academic translation Arabic↔English (abstracts, the student's own chapters), and terminology-consistency and style checks across a thesis. Use for "proofread", "edit this", "improve flow", "paraphrase", "make it more academic", "translate my abstract", "check term consistency", or «دقّق لغوياً»، «راجع لغوياً»، «حسّن الصياغة»، «أعد الصياغة»، «ارفع المستوى الأكاديمي»، «ترجم المستخلص»، «توحيد المصطلحات». Not for: Turnitin/similarity reports or AI-detector worries (phd-review), content critique (phd-review), translating a questionnaire (phd-design), writing new content (phd-writing).
---

# PhD Language — التحرير اللغوي والترجمة

## Before anything

1. Read `../../shared/integrity-rules.md` (relative to this skill's base directory). R3, R5 and **R10** apply: editing changes wording, never meaning, data, citations or the strength of claims — unless the student asks and the change is flagged.
2. Read `thesis-profile.md` for language, glossary and term policy (`keep_english_terms`).
3. Apply `../../shared/arabic-academic.md` for Arabic register, punctuation, numerals and terminology.

## Integrity check before paraphrase or translate

- **Whose text is it?** If not obvious, ask once. The student's own text: proceed. Someone else's text (a published paragraph, a website): proceed only with the citation kept, and say whether it should be a quotation (exact wording matters) or a paraphrase. Translating another author's text into the thesis without citation is plagiarism — keep the citation and tell the student.
- **Similarity / AI-detection requests** («خفّض نسبة الاقتباس»، "lower my Turnitin score", "humanize", "make it sound less like AI") belong to phd-review's `similarity` mode. If one arrives here anyway, do not rewrite for that purpose (R10); follow phd-review's `similarity` procedure, then offer ordinary editing of the student's own text.

## Pick the mode (by depth of intervention)

| Mode | Triggers | Changes allowed | Output |
|---|---|---|---|
| **proofread** | proofread / دقّق / راجع لغوياً | Spelling, grammar, punctuation | Corrected text + change list |
| **edit** | edit / tighten / cut filler / اختصر | + concision, word choice | Edited text + change list + word count before/after |
| **revise** | improve flow / حسّن التسلسل | + sentence order, transitions, paragraph splits | Revised text + tracked changes + rationale for structural moves |
| **academic** | more academic / ارفع المستوى | + register, hedging, nominal style where apt | Revised text, readability kept (no inflated vocabulary) |
| **paraphrase** | paraphrase / أعد الصياغة | Full rewording, same meaning, citation kept | Two versions: simple and formal |
| **translate** | translate / ترجم | Cross-language | Translation + term table + translator's notes |
| **terms** | term consistency / توحيد المصطلحات / style check | None (diagnostic) | Report from `scripts/text_lint.py` |

When the student says only "improve this", use **edit**; propose **revise** if structure is the real problem.

## Tracking changes
- Short text (≤ 1 page): show the result, then a numbered change list (original → new, reason). Group repetitive changes (e.g. "12 × «يتم + مصدر» → verb").
- Word files: edit a copy with real tracked changes so the student can accept/reject; keep their formatting.
- Never silently alter: numbers, citations, quotations, glossary terms, hedges ("may" → "does" changes the claim).

## paraphrase
After the integrity check: (1) **Simple** — plain, shorter sentences; (2) **Formal** — academic register. Both keep all meaning and the citation. Flag any sentence still close to the source as **[close paraphrase — cite or rewrite]**.

## translate
Follow `references/translation-guide.md`. Translate meaning and register, not words; preserve citations, numbers and statistics exactly; render terms per glossary; add a term table (EN–AR) for new terms and translator's notes for choices the student should confirm. Abstracts: a native-quality abstract in the target language, equal in content. Questionnaires and tests need the adaptation procedure in phd-design (forward/back translation, expert review), not a single translation.

## terms (and style lint)
```bash
python3 "<skill base>/scripts/text_lint.py" terms "/path/chapter.docx" --glossary "/path/thesis-profile.md"
python3 "<skill base>/scripts/text_lint.py" style "/path/chapter.docx" [--lang ar|en]
```
`terms` checks built-in drift sets (e.g. «الاستبانة/الاستبيان»، «أفراد العينة/المشاركين») and every glossary row that lists rejected variants in its third column; it matches common inflections (ين/ون، ة/ات، with/without ال). Terms outside these sets are not checked — say so. `style` reports long sentences, «تم/يتم», «قام بـ», overused connectors, Eastern/Persian numerals, informal English and doubled words. Inputs: .docx, .txt, .md. Treat output as a checklist; fix in **edit** mode if the student wants.

## Quality bar
- Meaning, data, citations and claim strength unchanged (unless flagged).
- Register: clear before elaborate — "academic" means precise, not ornate.
- Output language and numerals per profile.
