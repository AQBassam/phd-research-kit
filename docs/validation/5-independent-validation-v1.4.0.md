# Independent validation of 1.4.0 (natural academic style)

Reviewer: an independent Claude agent that did not build the release. It worked on a clean unzip of
the package. Date: 2026-12-10. This file is a faithful condensation of its report, with the fix for each finding.

## Blind rating (done before the reviewer opened the package)

Two Arabic versions of the same paragraph, unlabelled:

| Version | Precision | Concision | Naturalness | Faithfulness |
|---|---|---|---|---|
| A (the kit's **natural** edit) | 5 | 5 | 4 | 5 |
| B (the student's original) | 2 | 1 | 2 | 2 |

**Reviewer's note:** the edit removed claims rather than adding any, which is correct under §1. It also resolved the
ambiguous «فقط بشكل كبير» as "only". Tracked changes let the student catch choices of this kind.

## Verdict: accept with conditions (W-01, W-02, W-03); all findings fixed

| ID | Severity | Finding | Fix | Test |
|---|---|---|---|---|
| W-01 | major | `compare` reduced «الهنائي (2021)» to the key "2021", so swapping or removing the author of a narrative citation passed | narrative citations are keyed with their author (one to two names, et al./وآخرون) | `compare: swapped authors of narrative citations…` |
| W-02 | major | numbers were compared as a set (M/SD swap passed); citations without a year ("in press", «قيد النشر») were invisible | statistic–value pairs compared; in press / forthcoming / n.d. / قيد النشر / د.ت recognised; the tool and SKILL state what it does not check | `compare: swapped statistic values…` |
| W-03 | major (regression) | "humanize my thesis text" was no longer claimed by any skill, which left it to a general `humanizer` skill | phd-language claims "humanize my own thesis text"; one-time provenance question «هل صاغت أداة ذكاء اصطناعي هذا النص؟»; routing case 64; triggering README updated | routing case 64 |
| W-04 | minor | the diacritic range in `unify()`/`norm()` also deleted Eastern Arabic digits | ranges corrected (U+064B–065F, U+0670, U+0640); digits converted before comparison | `compare: Eastern digits in a citation…` |
| W-05 | minor | the «تم/يتم» counter missed «تمّ» with shadda | counted on text without diacritics | `natural: «تمّ/تمّت/سيتم/تتم»…` |
| W-06 | minor | B4 missed «سيتم/تتم/تمّت» | variants added | same |
| W-07 | minor | false alarms: A2 with a citation at the sentence end; "Overall satisfaction"; "Based on the available information"; "XX century"; "functions as"; role-play «تلعب… دور المعلم» | A2 skips sentences that carry a citation; C3 requires a comma; E2 narrowed to cutoff wording; E3 to XX%/[X]; B5 drops "functions as"; B3 requires «دوراً» | 2 `natural:` false-positive cases |
| W-08 | minor | mixed Arabic/English text was checked with one language's patterns only | language detected per paragraph; English labels for language-neutral rows | `natural: mixed Arabic/English text…` |
| W-09 | minor | a damaged .docx gave a traceback | clear STOP message | `natural: damaged .docx…` |
| W-10 | minor | the request "sound less like AI" is itself a provenance signal; disclosure was not restated in every wording-changing mode | one-time provenance question before natural editing; disclosure line required in edit, revise, academic, natural, paraphrase and translate | SKILL.md review |
| W-11 | minor | "patterns are machine-checked" overstated: 21 of 32 ids have regexes | natural-style.md states which ids are machine-checked, which are covered by other checks, and which are judged by reading | — |

The reviewer judged the ownership loophole an unavoidable limit: Claude cannot verify that a text is the
student's own. It found the mitigations reasonable: the provenance question, the disclosure reminder, no
score, and no deliberate errors.

**Not verified by the reviewer:** the Wikipedia *Signs of AI writing* page could not be fetched in its
environment. Search results confirm that the page exists and that it belongs to WikiProject AI Cleanup.

## Re-validation

The same reviewer re-ran its reproductions on a clean unzip. **Final verdict: accept.** W-01 and W-03 to W-11
are fixed. W-02 was partly fixed: values swapped behind Arabic prose labels («المتوسط 2.84 والانحراف 0.51») still
passed. That case is now caught as well; see the test `compare: swapped values behind Arabic statistic labels…`.
Two values of the same statistic swapped with each other (r = .45 / r = .30) remain a documented limit.
The reviewer's minor conditions were also closed:

- A2 suppression now stops at the clause boundary (`;`/`؛`).
- natural-style.md states exactly what `compare` checks.
- phd-language reconciles the provenance rule with the policy table.

**Final:** `run_all.py` 130/130, `check_routing.py` 62/62.
