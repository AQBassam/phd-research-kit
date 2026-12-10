---
name: phd-language
description: Language editing of academic text in Arabic or English for PhD/graduate students — light editing (cut filler, tighten sentences), revising flow with every change tracked, paraphrasing in simple and formal versions, raising academic register while keeping readability, academic translation Arabic↔English, and terminology consistency checks across a thesis. Use for "edit this", "proofread", "improve flow", "paraphrase", "make it more academic", "translate my abstract", "check term consistency", or Arabic «دقّق لغوياً»، «حسّن الصياغة»، «أعد الصياغة»، «ارفع المستوى الأكاديمي»، «ترجم المستخلص»، «توحيد المصطلحات».
---

# PhD Language — التحرير اللغوي والترجمة

## Before anything

1. Read `../../shared/integrity-rules.md` (relative to this skill's base directory). R3 (paraphrase discipline) and R5 apply: editing changes wording, never meaning, data, citations or the strength of claims — unless the student asks and the change is flagged.
2. Read `thesis-profile.md` for language, glossary and term policy (`keep_english_terms`).
3. Apply `../../shared/arabic-academic.md` for Arabic register, punctuation, numerals and terminology.

## Pick the mode (by depth of intervention)

| Mode | Triggers | Changes allowed | Output |
|---|---|---|---|
| **proofread** | proofread / دقّق إملائياً | Spelling, grammar, punctuation | Corrected text + change list |
| **edit** | edit / tighten / cut filler / اختصر | + concision, word choice | Edited text + change list + word count before/after |
| **revise** | improve flow / حسّن التسلسل | + sentence order, transitions, paragraph splits | Revised text + tracked changes + rationale for structural moves |
| **academic** | more academic / ارفع المستوى | + register, hedging, nominal style where apt | Revised text, readability kept (no inflated vocabulary) |
| **paraphrase** | paraphrase / أعد الصياغة | Full rewording, same meaning | Two versions: simple and formal |
| **translate** | translate / ترجم | Cross-language | Translation + term table + translator's notes |
| **terms** | term consistency / توحيد المصطلحات | None (diagnostic) | Report from `scripts/text_lint.py` |

When the student says only "improve this", use **edit**; propose **revise** if structure is the real problem.

## Tracking changes
- Short text (≤ 1 page): show the result, then a numbered change list (original → new, reason). Group repetitive changes (e.g. "12 × «يتم + مصدر» → active verb").
- Word files: edit a copy with real tracked changes so the student can accept/reject; keep their formatting.
- Never silently alter: numbers, citations, quotations, technical terms in the glossary, hedges (e.g. "may" → "does" changes the claim).

## paraphrase
Produce: (1) **Simple** — plain, shorter sentences; (2) **Formal** — academic register. Both must differ substantially from the source in structure and wording, keep all meaning, and keep the citation. If the source is someone else's text, remind once that the citation stays (paraphrase ≠ ownership). Refuse to "paraphrase to beat plagiarism detection" framing — offer proper paraphrase with citation instead.

## translate
Follow `references/translation-guide.md`. Translate meaning and register, not words; preserve citations, numbers and statistics exactly; render terms per glossary; add a term table (EN–AR) for new terms and translator's notes for choices the student should confirm. Abstracts: produce a native-quality abstract in the target language, equal in content.

## terms (and style lint)
```bash
python3 scripts/text_lint.py terms chapter.docx --glossary thesis-profile.md
python3 scripts/text_lint.py style chapter.docx [--lang ar|en]
```
Paths relative to this skill's base directory. `terms` finds competing variants of glossary terms (and common Arabic variant sets built in). `style` reports long sentences, «يتم» passives, overused connectors, Eastern numerals, informal English, and repeated words. Treat output as a checklist; then fix in **edit** mode if the student wants.

## Quality bar
- Meaning, data, citations and claim strength unchanged (unless flagged).
- Register: clear before elaborate — "academic" means precise, not ornate.
- Output language and numerals per profile.
