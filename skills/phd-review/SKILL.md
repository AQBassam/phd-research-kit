---
name: phd-review
description: Critical review and verification of PhD/graduate work in Arabic or English — strict examiner-style critique of a chapter, paper or proposal; fact-checking claims against sources; auditing and formatting reference lists (APA/IEEE/Vancouver, Arabic and English); thesis coherence (RQ ↔ method ↔ results ↔ conclusions); similarity (Turnitin) and AI-detection questions; AI-use disclosure statements. Use for "critique my chapter", "check this", "fact-check", "check/format my references", "is my thesis consistent", "my Turnitin score is high", "my AI detection score is high", "make it undetectable", or «راجع هذا»، «انقد الفصل»، «راجع كمحكّم»، «تحقق من الادعاءات»، «دقق المراجع»، «وثّق المراجع بنمط APA»، «اتساق الأطروحة»، «تقرير الاقتباس»، «الإفصاح عن استخدام الذكاء الاصطناعي». Not for: language-only proofreading (phd-language), formatting the thesis to a university template (out of scope), cleaning a .bib/.ris library (phd-literature), journal reviewers (phd-dissemination).
---

# PhD Review — النقد والتحقق

## Before anything

1. Read `../../shared/integrity-rules.md` (relative to this skill's base directory). This skill enforces it on the student's text as well as on Claude's own output.
2. Read `thesis-profile.md` from the student's folder if present (RQ, design, citation style, language).
3. Language: follow `../../shared/arabic-academic.md`. Critique the text in the language it is written in unless the student asks otherwise.
4. Read the whole submitted text before commenting. For .docx/.pdf, extract text first; for long theses, process chapter by chapter and say which parts were read.

## Pick the mode

| Mode | Triggers | Output |
|---|---|---|
| **critique** | critique / review as reviewer / انقد / راجع كمحكّم | Reviewer report, issues ranked by severity, each with a fix |
| **fact-check** | fact-check / verify claims / تحقق | Claim table with verdict and evidence |
| **references** | check references / citations / دقق المراجع | Audit from `scripts/reference_audit.py` + style check |
| **coherence** | consistent? / alignment / الاتساق | Alignment matrix RQ → method → results → conclusions |
| **format** | format my references / وثّق المراجع | Reference list in the profile's style, missing fields flagged |
| **similarity** | Turnitin / similarity report / AI detector score / make it undetectable / تقرير الاقتباس | Reading of the report + integrity-safe fixes (R10, `natural-style.md` §9) |
| **disclosure** | AI disclosure / الإفصاح | Disclosure statement fitted to the policy |

If the request is only «راجع هذا» / "check this" / "review this": ask once whether the student wants content critique (this skill) or language proofreading (phd-language). If they do not answer, run **critique** and offer proofreading at the end.

## critique

Use `references/critique-rubric.md`. Rules:
- Act as a demanding but fair external reviewer. Do not soften major issues; do not pad with praise. One short "strengths" line at most.
- Rank every issue: **Major** (threatens validity or the contribution) · **Moderate** (weakens argument or clarity) · **Minor** (language, format).
- Each issue: location (section/paragraph/page) → problem → why it matters → concrete fix (rewrite sample when useful).
- Close with a reviewer-style recommendation: accept / minor revision / major revision / reject-and-resubmit, and the 3 changes with the largest effect.
- Never rewrite the student's argument or conclusions silently (R5). Propose, label as proposal.
- Style is one dimension: run `../phd-language/scripts/text_lint.py style` on the text and report the densest natural-style clusters (`../../shared/natural-style.md`) as Minor or Moderate issues with locations, as an examiner would note padding, vague attribution or formulaic writing. Never frame them as "AI-sounding" or estimate authorship.

## fact-check

Follow `references/fact-check-protocol.md`.
1. Extract checkable claims (statistics, attributions "X (2020) found…", definitions, historical/policy facts). Skip the student's own interpretations — mark them as interpretation, not as false.
2. For each claim: locate the cited source (uploaded file, web search, DOI page). Compare wording, numbers, direction, population.
3. Verdict per claim: **Supported — مدعوم** · **Partly supported — مدعوم جزئياً** · **Misrepresented — محرّف** · **Not found — لم يُعثر عليه** · **Unverifiable here — يتعذر التحقق هنا** (paywall/no access).
4. Table: claim · cited source · verdict · evidence (short paraphrase + locator) · suggested correction.
5. "Not found" is never upgraded to "false" without evidence; say what was searched.

## references

```bash
python3 "<skill base>/scripts/reference_audit.py" "/path/chapter.docx"                       # text + list in one file
python3 "<skill base>/scripts/reference_audit.py" "/path/chapter.txt" --refs "/path/refs.txt"
python3 "<skill base>/scripts/reference_audit.py" "/path/chapter.docx" --style numeric       # IEEE/Vancouver
```
The script matches each in-text citation against first-author names parsed from the reference list, so corporate authors («وزارة التربية والتعليم»، UNESCO) and compound names (أبو، عبد، آل، van der) are handled. It reports: citations with no reference entry, year mismatches, references never cited, et al./«وآخرون» used for 1–2 authors, and unmatched narrative citations to check manually. Numeric mode reads [1], [2]–[4], (1), Word superscripts and Word auto-numbered lists. Inputs: .docx (body, tables, footnotes, endnotes), .txt, .md — not PDF. Treat it as a checklist.

Then check style manually against `../../shared/citation-styles.md` for a sample of up to 15 entries, plus all entries the script flagged. For missing DOIs or fields, offer to look them up by web search; add only what is found (R1). If the library is a .bib/.ris file, hand off to the phd-literature skill's `library` mode.

## format

Convert the student's references (pasted list, .bib/.ris, or Word list) to the profile's style using `../../shared/citation-styles.md`, including the bilingual-list rule for the thesis language. Use only the fields present; missing ones stay `[missing: …]` and are listed after the output (R1). Offer to look up missing DOIs/fields by web search and add only what is found. Transliteration of Arabic references (English APA theses) follows the profile's system; flag uncertain romanizations for the student.

## similarity

Do not rewrite text to lower a similarity score or to pass an AI detector, do not test text on detectors, and do not add deliberate errors (R10). Reply as in `../../shared/natural-style.md` §9. Instead: explain the report (matched sources, quotations and references counted, common phrases, small matches); identify passages that genuinely need fixing (unattributed copying, overlong quotations, close paraphrase); show how to fix each properly (quote + cite, paraphrase + cite, or cut); note that AI-detector scores are unreliable and that the university's procedure decides; and point to the university policy. If the text is the student's own and the policy allows editing, offer phd-language **natural** mode: it improves the writing on its merits, keeps every citation and number (`compare`), and leaves disclosure unchanged. If the text came from another AI tool, the honest route is disclosure (`references/ai-disclosure.md`), not rewriting.

## coherence

Use `references/coherence-check.md`. Build the alignment matrix from the student's actual text (quote the RQ, state the method, summarise the corresponding result, the conclusion drawn). Flag: RQs with no matching analysis, results with no RQ, conclusions stronger than the evidence, methods that cannot answer the RQ type (e.g. causal claim from correlational design), terminology drift across chapters.

## disclosure

Use `references/ai-disclosure.md`. Ask for (or look up by web search) the university's or target journal's policy if not supplied. Draft a statement in the thesis language describing tools, purposes and the student's verification — truthfully, from what the student says they used. AI is never an author or a cited source of facts.

## Output conventions

- Start with the verdict (e.g. "Major revision: 3 major, 7 moderate, 12 minor issues"), then the detail.
- Deliver long reports as a document when the student will keep or send them (e.g. to a supervisor); otherwise in the reply.
- For Word files the student wants marked up, prefer tracked changes/comments in a copy of their file.
