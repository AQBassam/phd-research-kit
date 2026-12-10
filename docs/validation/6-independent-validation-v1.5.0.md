# Independent validation — 1.5.0 (Y-xx findings)

**Reviewer:** a separate AI agent that played no part in building 1.5.0. It worked only on a clean unzip of the
release candidate, wrote its own adversarial inputs, and recomputed κ and PABAK independently (sklearn).
**Version reviewed:** 1.5.0 release candidate. **Verdict:** Accept with conditions. Y-01 to Y-07 had to be
fixed, with regression tests, before release.

This file condenses the report and adds the fix map. The reviewer's inputs that matter are in
`tests/fixtures/v150/`, and each finding has at least one regression case in `tests/run_all.py`. Each case is
named after its finding (`Y-01 …`).

## What passed on first review

- All three test suites, and the counts documented in README, CHANGELOG and natural-style.md.
- `agreement` arithmetic: the 2×2 table, observed agreement, κ (matching `sklearn.cohen_kappa_score`) and PABAK.
  Perfect agreement, a BOM, and records present in only one file were all handled.
- `blind_check --clean`: produces a valid zip, changes only the properties, and refuses to overwrite the original,
  even through a symlink or a `../` path.
- Descriptions are ≤ 1024 characters and every referenced file exists. R10 is intact: no wording promises
  undetectability. ATTRIBUTIONS claims ideas only from the CC BY-NC project.

## Findings and fixes

| ID | Severity | Finding | Fix |
|---|---|---|---|
| Y-01 | Major | `claims --design` accepted any value; an unknown or Arabic design name silently disabled the causal check | Designs are validated. Arabic names («وصفي ارتباطي»، «سببي مقارن»، «شبه تجريبي»…) and variants are mapped. causal-comparative and cross-sectional are added as non-causal designs. An unknown name STOPs and lists the accepted names |
| Y-02 | Major | Non-causal sentences were flagged: "results in Table 2", "Due to missing data", "increased from 2019 to 2021", «تؤدي إلى المدرسة», «نتيجة لذلك», «على إثر» | Patterns narrowed: `results in` before table/figure/chapter, `due to` before missing/attrition, and `increased from <year>` are excluded. «إلى» followed by a place is excluded. «نتيجة لذلك» is excluded. «إثر» is told apart from «أثر» in the original text. Arabic patterns are word-anchored |
| Y-03 | Major | `xref` did not read plural or dual citations | Reads "Tables 1 and 2", "Figures 1–3", "Tables 2-2 to 2-3", «الجدولان (1) و(2)», «الجداول»، «الأشكال» |
| Y-04 | Major | A paragraph opening "Table 1 presents…" or «الجدول (3) يبين…» was taken as a caption | A verb or conjunction right after the number makes it a citation. English captions need the number alone on its line, followed by `:` `.` `–`, or by a capitalised title (Z-03) |
| Y-05 | Major | `compare` netted added causal wording against removed causal wording | Counted per phrase. Each added phrase is reported («causes» +1). "owing to" ↔ "due to" are treated as equivalent |
| Y-06 | Major | `blind_check` missed the title, description, custom properties, footnotes, endnotes and `moveTo` authors. `--names` was not searched in metadata. `--clean` left the title and description | Reads the body, footnotes, endnotes, comments, headers, footers, core/app/custom properties, and every tracked-change type. Names are searched everywhere, with Arabic normalisation (shadda, hamza). `--clean` blanks all core, app and custom property values |
| Y-07 | Major | `agreement` let the last row win when one reviewer gave two decisions for a record; `not_retrieved` was counted as exclude | Conflicting decisions within one file now STOP. `not_retrieved` is left out of the table and reported separately |
| Y-08 | Minor | The significance test check was too loose (`= digit`) and too strict (`≥`, «عند مستوى») | Named statistics only (p, t, F, χ², r, z, U, H, β, and «ت»، «ف»، «ر»، «كا» including Eastern digits). `≥` and «عند مستوى» are added |
| Y-09 | Minor | `xref` misread «٣٫١» and ignored "Table S1" | The Arabic decimal separator is converted. Supplementary numbers are read and noted, not counted as missing captions |
| Y-10 | Minor | `blind_check` flagged ordinary sentences about funding; missed «كما اوضحنا», "The authors' earlier work", "We previously reported"; missed «بسّام» vs «بسام» | Heading words count only as short heading lines. Approval and grant numbers need a digit. Patterns and names are normalised. Self-reference phrases are added |
| Y-11 | Minor | `agreement` printed κ = nan with a misleading note, used the wrong prevalence definition, gave an unclear missing-file message, and did not handle zero-width or Eastern-digit ids | κ prints "undefined (one category only)" with no note. Prevalence is the mean share advanced. A missing file reports "file not found". Ids are normalised |
| Y-12 | Minor | Catalogue false positives: dated historical "first", Likert anchors, a hedge with its value given, «متعددة الأبعاد» | Patterns are narrowed for these cases. §5a lists them and states that C6 is judged by reading |
| Y-13 | Minor | "May 2021" was counted as a hedge; `claims` always exited 0; a lowercase typo in phd-language | Fixed. `claims` exits 1 when it finds something, so G6 can use it as a gate |

## Re-validation (Z-xx findings)

The same reviewer re-ran every repro on a fresh unzip of the fixed candidate. It found 12 of the 13 Y findings
fixed and Y-12 partly fixed (C6 still flags a legitimate list, which §5a now documents as a case to keep). It also
tried new adversarial inputs, which found three Major regressions introduced by the fixes. Verdict: Accept with
conditions (Z-01 to Z-03).

| ID | Severity | Finding | Fix |
|---|---|---|---|
| Z-01 | Major | The narrowed Arabic patterns missed «سيؤدي … إلى», «وتأثير … في», «لأثر … على» | Prefixes `[وفل]?س?` before the verbs; `و/ف/ب/ل/لل/ال` before أثر/تأثير |
| Z-02 | Major | `xref` read ordinary numbers after a table reference as tables ("In Table 1, 120 teachers"; «الجدول (1) إلى 12 حالة») | Lists and ranges continue only after a plural label or between bracketed numbers |
| Z-03 | Major | The one-line English caption "Table 1 Descriptive Statistics" was no longer recognised | A capitalised title after the number makes it a caption; a verb makes it a citation |
| Z-04 | Minor | `blind_check` flagged "supported by Smith (2020)", "funded by the ministry in 2015", «يشكر المعلمون» | Funding needs "this work/study … was supported/funded" or a grant number; thanks need «نشكر»/«يتقدم الباحث بالشكر» or "we thank" |
| Z-05 | Minor | `agreement` skipped only "consensus" rows, not "final", «توافق», «نهائي» | Uses the same final-reviewer rule as `lit_search.py` |
| Z-06 | Minor | `compare` counted leads→led as stronger wording, and missed "has an effect on" | Verb forms are counted as one phrase; "has/had an … effect/impact on" added |
| Z-07 | Minor | "Due to time on task" and "These results in" were no longer caught | Exclusion narrowed to "time constraints/limits"; "These results in" flagged |
| Z-08 | Minor | Test counts in README/CHANGELOG were not updated | Updated |

After both rounds: `run_all.py` 177 passed, 0 failed (30 regression cases from the two rounds).
`check_routing.py` 68 passed. `check_catalog.py` OK.
