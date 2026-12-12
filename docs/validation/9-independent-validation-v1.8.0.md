# Independent validation — 1.8.0 (AK-xx findings)

Prepared by **بسام بن عبدالله أبو قصيدة** · https://bassamailab.xyz

**Reviewers:** separate AI agents that played no part in building 1.8.0. Each worked on a clean unzip of a release
candidate, wrote its own adversarial inputs, and never saw the builder's reasoning. They are not human peer reviews.

| Round | Scope | Version reviewed | Verdict |
|---|---|---|---|
| 1a | `apa_stats.py --docx` (F1) and `thesis_status.py` «أين أنا؟» (F2): 14 commands with Arabic data, Word output read back and rendered to PDF in Word, folders with denied access | rc1 | 3 Major, 5 Minor |
| 1b | Arabic-first descriptions (U1), the two-part guide (U2), and the honesty of the routing-evaluation claims recomputed from the raw JSON | rc1 | Release file stale (Blocker); 2 Major, 5 Minor. Evaluation figures match the raw data exactly |
| 2 | Re-validation of every fix and search for regressions (Sonnet) | rc2 | Pass: fixes hold, no regression, 4 Low |

No Critical finding. A usability check of Part 1 of the guide by an agent playing a non-technical master's student
(19 findings, 2 Blockers about install) was made before round 1; all were addressed in the guide.

## Fix map

| Finding | Severity | Fix | Regression case |
|---|---|---|---|
| Stale `.plugin` (empty fixture folder missing, old README) | Blocker | Fixtures created at test time (AK-CI); the package is now built from git-tracked files only | CI on four environments; round 2 |
| AK-01 «incomplete», «not done», «لم يتم بعد», «مسودة تمهيدية» read as done | Major | Negations and drafts checked first; done words matched as whole words | AK-01 (2 cases) |
| AK-02 impossible deadline crashed the report | Major | Note instead of traceback | AK-02 (2 cases) |
| AK-03 `--docx` traceback on a missing folder, a folder or a locked file | Major | Target checked before the analysis; save errors caught | AK-03 (2 cases) |
| AK-R9 stage-4 sentence invited uploading the raw data file | Major | «اشرح لي خطوات نزع الهوية من ملف Excel قبل التحليل» (لا ترفع الملف الأصلي); routing re-measured 3/3 | AK-R9 |
| Stage-1 name and stage-4 owner differed between guide and skills | Major | Guide aligned with the skills | — (documentation) |
| AK-04 `--docx` replaced a file silently | Minor | Notice before replacing | round 2 |
| AK-05 `--save` traceback when it cannot write | Minor | STOP, exit 2 | AK-05 |
| AK-06 past deadline gave a negative count | Minor | «مضى قبل N يوماً» | AK-06 |
| AK-07 «س1» came apart in Arabic statistics lines in Word | Minor | A left-to-right run never starts inside an Arabic word | AK-07 (unit checks) |
| AK-08 line break in a label split the Word paragraph | Minor | Flattened to one space in Word | AK-08 (unit check) |
| Evaluation wording outran RESULTS.md (la-04, limits, total without nx) | Minor | README, CHANGELOG and RESULTS.md corrected | round 2 |
| Guide details (descriptions' stage line, nested parentheses, «جديد» chips, `/phd-research-kit:` form, «ربع ساعة») | Minor | Corrected | — |

## Known and accepted (round 2, Low)

- «final draft approved», «finished» and «تم (بانتظار المشرف)» are read as not done. This errs on the safe side (an
  earlier stage, never a later one).
- Deadlines not in the YYYY-MM-DD form (`12/12/2027`, `2027-2-3`) are ignored without a note.
- A line break inside a group label stays in the text output (Word is flattened).
- `--docx` STOP cases exit with 1, like every other `apa_stats.py` STOP.

Not checked: real students; English-mode Word output visually; Excel `--sheet` input with `--docx`.
