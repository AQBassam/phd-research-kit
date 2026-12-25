# Revision Gate — بوابة المراجعة

For a revision that follows a critique: the text goes through rounds, and each change passes only when the
student accepts it. Use it when the student asks to revise after a critique or a supervisor's or reviewer's
comments. Language-only editing stays with phd-language.

## Before the first round

1. **Material gate first (R5).** Read `ai_policy`. Under `editing-only`, `prohibited` or `unknown`, no new
   prose is proposed: give the findings and questions, and the student rewrites.
2. **Name the targets.** List the issues to resolve, from the critique, the supervisor tracker or the reviewer
   matrix, each with its id. A change that serves no listed issue is not proposed.
3. **Keep the previous version.** Never overwrite the student's file. Save each round as a new copy
   (`chapter2_r1.docx`, `chapter2_r2.docx`), or as tracked changes in a copy.

## Each round

| Step | What happens |
|---|---|
| Propose | For each change: issue id, the old wording, the new wording, and what it improves |
| Check | No new claim, number or source without the student's material or a verified source (R1, R4). Run `../../phd-language/scripts/text_lint.py compare old new`; a failure means **needs the student's confirmation** (a number or citation may have changed on purpose) |
| Decide | **The student accepts or rejects each change (القرار للباحث).** Claude never accepts its own change and never takes a score as the decision |
| Summarise | A short difference summary: accepted · rejected · still open, with issue ids |

## When to stop

Stop at the first of: no **Major** issue left open · a round resolves nothing · **3 rounds**. Say which, and
list what is still open. A rejected change is not proposed again unless the student gives new material.

## With the claim ledger

If a `claim_ledger.csv` exists, empty the `verdict` and `evidence_note` of every claim whose wording changed and re-check it
(`fact-check-protocol.md` §8). An earlier `student_confirmation` does not cover the new wording: list those claim
ids and ask the student to confirm again. Never fill `student_confirmation` (R11).
