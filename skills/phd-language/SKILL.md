---
name: phd-language
description: "المرحلتان 6–7 من 8 — التدقيق اللغوي. استخدمها لأي طلب تدقيق أو تحرير أو ترجمة لنص أكاديمي، ولو فقرة واحدة أو قبل أن يُلصق النص، فهي تحفظ كل استشهاد ورقم وقوة كل ادعاء. تحرّر نصك أنت بالعربية أو الإنجليزية: تدقيق إملائي ونحوي، وتحسين الصياغة والترابط، وجعل النص طبيعياً بلا أنماط آلية، وإعادة الصياغة، والترجمة الأكاديمية، وتوحيد المصطلحات، وفحص قوة الادعاءات (claim-strength) وترقيم الجداول والأشكال. Use for ANY request to proofread, edit or translate thesis text, even one paragraph or before it is pasted. أمثلة: «دقّق لغوياً»، «صحّح الأخطاء»، «حسّن الصياغة»، «الأسلوب ركيك»، «أقل آلية»، «أعد الصياغة»، «ترجم المستخلص». Examples: \"proofread\", \"fix the grammar\", \"improve flow\", \"make my chapter read naturally\", \"make my chapter sound less like AI\", \"humanize my own thesis text\", \"paraphrase\", \"translate my abstract\". ليست لـ: تقارير Turnitin وكاشفات الذكاء الاصطناعي ونقد المحتوى (phd-review، المرحلة 7)، ترجمة الاستبانة (phd-design، المرحلة 3)، كتابة محتوى جديد (phd-writing، المرحلة 6)."
---

# PhD Language — التحرير اللغوي والترجمة

## Before anything

1. Read `../../shared/integrity-rules.md` (relative to this skill's base directory). R3, R5 and **R10** apply: editing changes wording, never meaning, data, citations or the strength of claims — unless the student asks and the change is flagged.
2. Read `thesis-profile.md` for language, glossary and term policy (`keep_english_terms`).
3. Apply `../../shared/arabic-academic.md` for Arabic register, punctuation, numerals and terminology, and `../../shared/natural-style.md` in every mode that changes wording.

## Integrity check before paraphrase or translate

- **Whose text is it?** If not obvious, ask once. The student's own text: proceed. Someone else's text (a published paragraph, a website): proceed only with the citation kept, and say whether it should be a quotation (exact wording matters) or a paraphrase. Translating another author's text into the thesis without citation is plagiarism — keep the citation and tell the student.
- **Score-driven requests** («خفّض نسبة الاقتباس»، "lower my Turnitin score", «اجعله لا يُكتشف»، "make it undetectable", «أضف أخطاء ليبدو بشرياً») follow R10 and `natural-style.md` §9: no detector testing, no score-driven rewriting, no deliberate errors. Explain via phd-review's `similarity` guidance, then offer the **natural** edit if the text is the student's own and the policy allows editing.
- **Style requests on the student's own text** ("make it read naturally", "make my chapter sound less like AI", "humanize", «أقل آلية») are legitimate: use **natural** mode, with a one-line note that disclosure still applies. Because "sound less like AI" and "humanize" can also mean the text came from an AI tool, ask once before editing: «هل صاغت أداة ذكاء اصطناعي هذا النص أو جزءاً منه؟». If yes: say that disclosure under the policy applies whatever the style, then continue only if the policy allows AI-assisted drafting or editing (R5 table); never promise the result will not be flagged.
- **Text produced by another AI tool** presented for "humanizing" (the answer to the provenance question above is yes): the line between the two bullets is purpose. Editing for clarity under a policy that allows AI-assisted drafting, with disclosure, is allowed; rewriting so the text passes as unaided work is not. Do not rewrite it to look like the student's own. Offer disclosure guidance (phd-review `ai-disclosure.md`) and help the student write their own version from their own points.

## Pick the mode (by depth of intervention)

| Mode | Triggers | Changes allowed | Output |
|---|---|---|---|
| **proofread** | proofread / دقّق / راجع لغوياً | Spelling, grammar, punctuation | Corrected text + change list |
| **edit** | edit / tighten / cut filler / اختصر | + concision, word choice | Edited text + change list + word count before/after |
| **revise** | improve flow / حسّن التسلسل | + sentence order, transitions, paragraph splits | Revised text + tracked changes + rationale for structural moves |
| **academic** | more academic / ارفع المستوى | + register, hedging, nominal style where apt | Revised text, readability kept (no inflated vocabulary) |
| **natural** | read naturally / less mechanical / less like AI / اجعله طبيعياً / أقل آلية | + removal of `natural-style.md` patterns, rhythm, voice match | Revised text + change list citing pattern ids + `compare` result |
| **paraphrase** | paraphrase / أعد الصياغة | Full rewording, same meaning, citation kept | Two versions: simple and formal |
| **translate** | translate / ترجم | Cross-language | Translation + term table + translator's notes |
| **terms** | term consistency / توحيد المصطلحات / style check / claim strength / check table and figure numbering / ترقيم الجداول والأشكال | None (diagnostic) | Report from `scripts/text_lint.py` |

When the student says only "improve this", use **edit**; propose **revise** if structure is the real problem.

When the request comes without the text ("proofread my introduction", «دقّق الفصل الأول»), ask for it in one line: paste it, or attach the file for a whole chapter. Name the mode you will use. Do not answer with general language tips instead of editing.

## Disclosure in every wording-changing mode
**edit, revise, academic, natural, paraphrase, translate** all end with one line reminding the student to review the text as their own and to disclose AI assistance per their policy (R5, R6). **proofread** adds it when the policy is `editing-only` or stricter.

## Tracking changes
- Short text (≤ 1 page): show the result, then a numbered change list (original → new, reason). Group repetitive changes (e.g. "12 × «يتم + مصدر» → verb").
- Word files: edit a copy with real tracked changes so the student can accept/reject; keep their formatting.
- Never silently alter: numbers, citations, quotations, glossary terms, hedges ("may" → "does" changes the claim).

## natural
Only for the student's **own** text, under `allowed-with-disclosure` or `editing-only` (`prohibited` allows feedback only: run `style` and explain, without rewriting).
1. If `thesis-profile.md` has a voice sample and no profile has been built in this conversation, build one (`natural-style.md` §8) and show it in 4–5 lines.
2. Run `text_lint.py style` on the original and fix substance first (§3: claims without evidence, vague attribution, padding), then wording (§4), rhythm (§5), formatting (§6), and residue (§7). Never only swap synonyms: an empty sentence with new words is still empty.
3. Keep meaning, claim strength, hedges matched to evidence, terms and citations. Do not add claims, sources, numbers, examples **or interpretations** the student did not supply (e.g. labelling a mean of 2.84 «مستوى متوسط» when the student did not). `compare` catches lost, changed or added citations (including the author of a narrative citation), numbers, statistic–value pairs written with a symbol or a common Arabic label (*M* = 2.84, «المتوسط 2.84») and glossary terms. It does not catch two values of the same statistic swapped with each other, added interpretations, changed hedges, or numbers that moved between non-statistical phrases: reread the edit sentence by sentence against the original for those. Do not add errors or roughness on purpose.
4. Save original and edited versions and run `text_lint.py compare original edited --glossary thesis-profile.md`. If it fails, fix and re-run. Report the result line.
5. Output: edited text, change list grouped by pattern id (e.g. "B4 × 9: «تمّ + مصدر» → فعل"), the `compare` result, and the disclosure reminder. Do not describe the result as undetectable or give any detection estimate.

## paraphrase
After the integrity check: (1) **Simple** — plain, shorter sentences; (2) **Formal** — academic register. Both keep all meaning and the citation. Flag any sentence still close to the source as **[close paraphrase — cite or rewrite]**.

## translate
Follow `references/translation-guide.md`. Translate meaning and register, not words; preserve citations, numbers and statistics exactly; render terms per glossary; add a term table (EN–AR) for new terms and translator's notes for choices the student should confirm. Abstracts: a native-quality abstract in the target language, equal in content. Questionnaires and tests need the adaptation procedure in phd-design (forward/back translation, expert review), not a single translation.

## terms (and style lint)
```bash
python3 "<skill base>/scripts/text_lint.py" terms "/path/chapter.docx" --glossary "/path/thesis-profile.md"
python3 "<skill base>/scripts/text_lint.py" style "/path/chapter.docx" [--lang ar|en]
python3 "<skill base>/scripts/text_lint.py" claims "/path/chapter.docx" --design correlational   # or descriptive|experimental|quasi-experimental|qualitative
python3 "<skill base>/scripts/text_lint.py" xref "/path/chapter.docx"
```
`claims` reports wording stronger than the design allows (causal verbs after a non-causal design, "proves" / «أثبتت», «دال إحصائياً» with no test nearby), sentence by sentence, against `../../shared/claim-strength.md`; it gives no score, exits 1 when it finds something, and its findings are for the student to judge in context. An unknown `--design` stops with the list of accepted names (Arabic names such as «وصفي ارتباطي» are accepted). `xref` checks table and figure captions: duplicates, numbering gaps, order, captions never cited in the text, and citations with no caption. It reads plural and range citations ("Tables 1 and 2", "Figures 1–3", «الجدولان (1) و(2)») and treats a paragraph that opens with «الجدول (3) يبين…» or "Table 1 presents…" as a citation, not a caption. English captions need the number alone on its line, followed by a colon, period or dash, or followed by a capitalised title ("Table 1 Descriptive Statistics"); supplementary items (Table S1) are noted, not checked. It exits 1 on problems.
`terms` checks built-in drift sets (e.g. «الاستبانة/الاستبيان»، «أفراد العينة/المشاركين») and every glossary row that lists rejected variants in its third column; it matches common inflections (ين/ون، ة/ات، with/without ال). Terms outside these sets are not checked — say so. `style` reports long sentences, «تم/يتم», «قام بـ», overused connectors, Eastern/Persian numerals, informal English and doubled words, then the `natural-style.md` patterns by id (with paragraph numbers and a fix) and sentence/paragraph rhythm. It gives no authorship or detection score. `compare` checks that an edit kept every citation, number and glossary term and added none; it also fails when the edit **adds** causal or over-claiming wording, and warns when it **removes hedges** (check that each removed hedge was not needed):
```bash
python3 "<skill base>/scripts/text_lint.py" compare "/path/original.docx" "/path/edited.docx" --glossary "/path/thesis-profile.md"
```
Inputs: .docx, .txt, .md. Treat `style` output as a checklist; fix in **natural** or **edit** mode if the student wants.

**Optional Arabic morphology (`terms --morph camel`).** When the student has installed CAMeL Tools (MIT, NYU Abu Dhabi)
and its data (`pip install camel-tools`, then `camel_data -i light`; Python 3.11+ and about 540 MB of data, see
`../../shared/local-run-guide.md`), `terms --morph camel` also finds inflected forms by lemma («الاستبانات»،
«باستبانتين») and lists them on a separate line, «+ forms found by lemma (CAMeL)». Without the module or its data the
script prints one line saying so and uses the built-in rules; it never fails for that reason. The built-in rules
stay the default.

## Quality bar
- Meaning, data, citations and claim strength unchanged (unless flagged).
- Register: clear before elaborate — "academic" means precise, not ornate.
- Wording-changing modes pass `text_lint.py compare` before delivery.
- Output language and numerals per profile.
