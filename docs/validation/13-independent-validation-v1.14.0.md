# Independent validation of 1.14.0 — the claim ledger, the revision gate and the contract checks (BF- to BK-xx findings)

Two validators (Opus), neither involved in building. The first ran round 1; the second, who had not seen round 1, ran
rounds 2 to 6. Each round used a clean unzip of the built `.plugin`, with the validator's own inputs, old probes re-run and,
from round 3, deliberate changes to the skill text and scripts to see whether the checks notice. This file condenses the
reports and adds the fix map; it is not the unedited reports.

| Round | Findings | Critical | Major | Minor |
|---|---|---|---|---|
| 1 | BF | 0 | 5 | 11 |
| 2 | BG | 0 | 4 | 7 |
| 3 | BH | 0 | 2 | 7 |
| 4 | BI | 0 | 0 | 8 |
| 5 | BJ | 0 | 2 (one borderline) | a few small regressions |
| 6 | BK | 0 | 0 | 4 narrow |

**Verdict after round 6: no major finding remains that the validator could reproduce.** The two majors of round 3 and the
two of round 5 were caused by the fixes of the round before, which is why the rounds went on. A realistic ledger of 25 Arabic
and English rows passed cleanly from round 4 on, with comma, semicolon and tab, and with Windows and Unix line endings.

## Resolution (builder's note, not part of the reports)

- **BF-M1, BG-M4, BH-M1, BJ-M1, BJ-M2** (placeholders and real values): `[missing]`, `p. ?` or `TBD` passed as a source or
  locator; the fixes then rejected real ones (a link with `?` in it, «ناقص، أحمد (2019)», `Section A`). Both sides are tested.
- **BF-M2, BG-M1, BG-M2, BI-m4** (broken CSV): an unclosed quote swallowed the next row, and an unquoted comma moved text into
  `student_confirmation`. These now stop the check or are reported; real multi-line cells are read.
- **BF-M3**: contradictory `source_status` and `verdict` pairs are errors.
- **BF-M4, BG-m3, BG-m4, BH-m5** (R9): e-mail addresses and phone-like numbers are looked for in every column; DOIs, ISBNs, years
  and statistics raise nothing.
- **BF-m3, BG-m2, BH-M2, BI-m2, BI-m3** (R11): refusals, tools' names and short words such as «خطأ» counted as the student's
  confirmation. The column now has a closed form: it counts only when it starts with yes / نعم / ✓ or a listed synonym.
- **BF-M5, BG-M3** (R9): `thesis_status.py` hid students' data files whose names start like the kit's own
  (`effects_survey_students.sav`), and with them the de-identification reminder. **This defect is also in 1.8.0 to 1.13.0.**
- **BF-m11 and the mutation runs**: `check_contracts.py` and `check_skill_text.py` compare more of the text. In rounds 4 and 5,
  34 of 35 deliberate changes were caught; the last one is a skill name written in capitals and misspelt.
- Every major finding, and every minor finding that was fixed in code, has a regression case named after it in
  `tests/run_all.py`.

## Not covered

- The builder's last fixes, after round 6, are covered by regression cases; no validator has seen them.
- **Known limit:** when `claim_id` is a bare number and the claim is very short, a row swallowed by an unclosed quote can be
  missed. The skill recommends ids such as C1 and C2, which are not affected.
- Placeholders and confirmations are recognised from word lists, so a wording outside them can be misjudged.
- Not tested: files saved by a real Excel, macOS, a real student's ledger, and whether Claude follows the skill text in live
  use. Linux is tested by GitHub Actions only.
- Suite at the end, on Windows: 663 passed, 0 failed, 1 skipped (CAMeL Tools is not installed). Where python-docx and lxml are
  not visible to an isolated Python either: 640 passed, 0 failed, 24 skipped.
