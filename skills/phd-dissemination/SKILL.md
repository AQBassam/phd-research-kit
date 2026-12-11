---
name: phd-dissemination
description: "Publishing and presenting PhD/graduate research in Arabic or English — choosing a target journal (scope, verified indexing, predatory and hijacked-journal checks), journal cover letters, point-by-point responses to journal peer reviewers, preparing for the thesis defense/viva with likely examiner questions and a mock viva, 10-slide outlines for talks or the viva presentation, conference abstracts and posters, LaTeX errors and Arabic LaTeX thesis setup. Use for \"which journal\", \"is this journal predatory\", \"journal cover letter\", \"respond to reviewers\", \"blind review check\", \"prepare for my viva/defense\", \"slide outline\", \"conference abstract\", \"LaTeX error\", or «اختيار المجلة»، «الرد على المحكّمين»، «النسخة المعمّاة»، «التحضير للمناقشة»، «أسئلة المناقشة»، «المناقشة العلنية للرسالة»، «شرائح العرض»، «ملخص مؤتمر»، «خطأ LaTeX»، «قالب LaTeX عربي». Not for: replying to supervisor comments (phd-planning), the thesis abstract (phd-writing), cover letters for jobs or scholarships."
---

# PhD Dissemination — النشر والمناقشة والعرض

## Before anything

1. Read `../../shared/integrity-rules.md` (relative to this skill's base directory). Journal facts (indexing, impact metrics, APCs, review times) change: verify by search and date them (R8); never state them from memory.
2. Read `thesis-profile.md` for field, language and contribution.
3. Language: `../../shared/arabic-academic.md`; prose style: `../../shared/natural-style.md`.

## Pick the mode

| Mode | Triggers | Output |
|---|---|---|
| **journal** | which journal / اختيار المجلة | Shortlist of 3–6 verified journals + fit table + recommendation |
| **cover** | cover letter / خطاب التقديم | Cover letter for the chosen journal |
| **reviewers** | respond to reviewers / الرد على المحكّمين | Point-by-point response letter + traceability matrix |
| **blind** | blind review / anonymise my manuscript / النسخة المعمّاة للتحكيم | Report from `scripts/blind_check.py` + list of fixes |
| **viva** | defense / viva prep / التحضير للمناقشة | Likely questions with answer frames + mock session |
| **slides** | slide outline / عرض / 10 slides | 10-slide outline with key message per slide |
| **conference** | conference abstract / poster / ملخص مؤتمر | Abstract to the call's limit; poster layout |
| **latex** | LaTeX error / Overleaf / خطأ LaTeX | One-line cause + fix (+ minimal corrected snippet) |

## journal
Use `references/journal-selection.md`. Search for candidates (journals publishing on the topic recently — where the student's key references were published is a strong signal), then verify each on its official site and in indexes (Scopus Sources, Web of Science Master Journal List, DOAJ for open access; ARCIF and the relevant Arabic-indexing databases for Arabic journals). Fit table: scope match · indexing (verified in the index itself, dated) · quartile — SJR only, with year and URL; Scopus/JCR metrics behind a login stay `[not verified: check SJR/JCR]` (an empty cell is acceptable; never fill from memory) · language · APC (from the journal site, dated) · typical review time (if the journal publishes it) · article types/word limit · open access. Run the predatory checklist on every candidate. Recommend one primary and one backup.

## cover
One page: manuscript title and type → the problem and main finding in 2–3 sentences → why this journal (link to its scope and recent articles) → declarations as placeholders the student confirms: `[confirm: original and not under review elsewhere]`, `[confirm: conflicts of interest]`, `[confirm: ethics approval body and number]`, `[confirm: data availability]`, `[confirm: AI-use statement per journal policy]` (R11) → suggested reviewers only if requested (real, verified, no conflicts).

## reviewers
Use `references/reviewer-response.md`. Reproduce each comment, number it, respond politely and specifically, state the exact change, and quote the new text when short. Locations are `[p. ?, lines ?]` placeholders unless the student supplies the line-numbered revised manuscript; then take them from that file only (R11). Disagree respectfully with evidence when warranted — never fake a change. Separate "changes made" from "explanations without change". Build the traceability matrix first (every comment, a status: Done / Partly done / Declined with reason / Pending), then write the letter from it; the letter is not final while any row is Pending. Apply the concession rule in the reference.

## blind

For journals with double-blind review. Run on the student's manuscript file:
```bash
python3 "<skill base>/scripts/blind_check.py" "/path/manuscript.docx" --names "<student name>|<supervisor>|<university>|<grant no.>"
python3 "<skill base>/scripts/blind_check.py" "/path/manuscript.docx" --clean "/path/manuscript_blind.docx"
```
It reports Word metadata (author, last modified by, company), tracked-change and comment authors, headers and footers, the names the student supplies, self-identifying phrases («دراستنا السابقة»، "our previous study"), and acknowledgement, funding and approval-number lines. `--clean` writes a **copy** with the metadata blanked; tracked changes, comments and text stay for the student to resolve. Ask the student for the names to search; do not guess them. Then tell them what the script cannot see: text inside images and figures, self-citation patterns in the reference list, the file name, and the journal's own rule (some want self-citations as «[المؤلف، السنة]», others in the third person).

## viva
Use `references/viva-prep.md`. Build a question bank from the student's own thesis (read the abstract, RQs, methods, key results, limitations): contribution, choices and alternatives, weaknesses, theory, generalisation, implications, future work, and field-specific traps. Give answer frames (claim → reason → evidence from the thesis → acknowledgement of limits), not scripts. Offer a mock viva: ask one question at a time, wait for the answer, give feedback on content and delivery, escalate difficulty. In Arab universities, prepare also for the structure: the student's summary presentation (typically 15–20 minutes), then questions from the external and internal examiners, then the committee's deliberation; corrections are often listed in the committee report — plan to track them with the phd-planning feedback tracker.

## slides
Ten slides by default (adjust to the time: ~1 slide/minute for talks, fewer for a viva summary): 1 title · 2 problem & why it matters · 3 gap · 4 RQs · 5 framework · 6 method · 7–8 key results (one message per slide, a chart over a table) · 9 discussion & implications · 10 contribution, limitations, thank-you. Each slide: headline as a full-sentence message, 3 supporting elements max, visual suggestion, speaker note. If the student wants the actual deck, build it as a slide deck output.

## conference
Abstract: follow the call's limit and structure (often 250–300 words: background, aim, method, results, conclusion). Poster: title as a finding, 3-column flow, one key figure, QR to full paper; A0 portrait unless the call specifies.

## latex
For a new Arabic thesis setup, start from the template in `references/latex-arabic.md`. For an Arabic + English bibliography, use its biblatex section and give the student `assets/arabic-kit.lbx` (Arabic strings); remind them to write Arabic author names with a Latin comma («الحارثي, سالم»). For errors, read the log excerpt or code. Output: **Cause** (one line) → **Fix** (minimal change) → corrected snippet. Use `references/latex-arabic.md` for Arabic/RTL documents (XeLaTeX/LuaLaTeX, polyglossia/babel, bidi, fonts). If the error cannot be determined from what was given, ask for the first error line of the .log, not the last.

## Quality bar
- Every journal fact verified and dated, or marked not verified; predatory checks done.
- Reviewer responses claim only changes actually made; no invented page/line locators or declarations.
- Viva questions grounded in the student's actual thesis, not generic lists only.
