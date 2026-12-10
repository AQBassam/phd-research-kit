---
name: phd-review
description: Critical review and verification for PhD/graduate work in Arabic or English — strict peer-reviewer critique of a chapter, paper or proposal; claim-by-claim fact-checking against sources; reference-list audit (in-text citations vs. reference list, missing fields, style); thesis coherence check (RQ ↔ method ↔ results ↔ conclusions); AI-use disclosure statements. Use for "critique my chapter", "review like a reviewer", "fact-check", "check my references", "is my thesis consistent", or Arabic «انقد الفصل»، «راجع كمحكّم»، «تحقق من الادعاءات»، «دقق المراجع»، «اتساق الأطروحة»، «الإفصاح عن استخدام الذكاء الاصطناعي».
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
| **disclosure** | AI disclosure / الإفصاح | Disclosure statement fitted to the policy |

If the student says only "review this", run **critique**, then offer **references** if the text has citations.

## critique

Use `references/critique-rubric.md`. Rules:
- Act as a demanding but fair external reviewer. Do not soften major issues; do not pad with praise. One short "strengths" line at most.
- Rank every issue: **Major** (threatens validity or the contribution) · **Moderate** (weakens argument or clarity) · **Minor** (language, format).
- Each issue: location (section/paragraph/page) → problem → why it matters → concrete fix (rewrite sample when useful).
- Close with a reviewer-style recommendation: accept / minor revision / major revision / reject-and-resubmit, and the 3 changes with the largest effect.
- Never rewrite the student's argument or conclusions silently (R5). Propose, label as proposal.

## fact-check

Follow `references/fact-check-protocol.md`.
1. Extract checkable claims (statistics, attributions "X (2020) found…", definitions, historical/policy facts). Skip the student's own interpretations — mark them as interpretation, not as false.
2. For each claim: locate the cited source (uploaded file, web search, DOI page). Compare wording, numbers, direction, population.
3. Verdict per claim: **Supported — مدعوم** · **Partly supported — مدعوم جزئياً** · **Misrepresented — محرّف** · **Not found — لم يُعثر عليه** · **Unverifiable here — يتعذر التحقق هنا** (paywall/no access).
4. Table: claim · cited source · verdict · evidence (short paraphrase + locator) · suggested correction.
5. "Not found" is never upgraded to "false" without evidence; say what was searched.

## references

```bash
python3 scripts/reference_audit.py chapter.docx                  # text + reference list in one file
python3 scripts/reference_audit.py chapter.txt --refs refs.txt   # separate reference list
python3 scripts/reference_audit.py chapter.docx --style numeric  # IEEE/Vancouver
```
Run from this skill's base directory (or pass absolute paths). The script reports: in-text citations with no reference entry, references never cited, year mismatches between text and list, and et al./«وآخرون» usage. It handles Arabic (الحارثي، 2020) and English (Smith & Lee, 2020) author-date citations and numeric [1] citations.

Then check style manually against `../../shared/citation-styles.md` for a sample of up to 15 entries, plus all entries the script flagged. For missing DOIs or fields, offer to look them up by web search; add only what is found (R1). If the library is a .bib/.ris file, hand off to the phd-literature skill's `library` mode.

## coherence

Use `references/coherence-check.md`. Build the alignment matrix from the student's actual text (quote the RQ, state the method, summarise the corresponding result, the conclusion drawn). Flag: RQs with no matching analysis, results with no RQ, conclusions stronger than the evidence, methods that cannot answer the RQ type (e.g. causal claim from correlational design), terminology drift across chapters.

## disclosure

Use `references/ai-disclosure.md`. Ask for (or look up by web search) the university's or target journal's policy if not supplied. Draft a statement in the thesis language describing tools, purposes and the student's verification — truthfully, from what the student says they used. AI is never an author or a cited source of facts.

## Output conventions

- Start with the verdict (e.g. "Major revision: 3 major, 7 moderate, 12 minor issues"), then the detail.
- Deliver long reports as a document when the student will keep or send them (e.g. to a supervisor); otherwise in the reply.
- For Word files the student wants marked up, prefer tracked changes/comments in a copy of their file.
