---
name: phd-design
description: Research methodology and study design for PhD/graduate students in Arabic or English — comparing and choosing methods, planning experiments (variables, controls, threats, risks), sampling and sample-size/power calculation, building or adapting instruments (questionnaires, tests, interview guides) with validity and reliability plans, translation of instruments, theoretical/conceptual frameworks, and ethics approval (IRB) with consent forms. Use for "which method", "plan my experiment", "sample size", "power analysis", "design a questionnaire", "validity and reliability", "ethics application", or Arabic «المنهجية»، «تصميم التجربة»، «حجم العينة»، «بناء الاستبانة»، «الصدق والثبات»، «الإطار النظري»، «الموافقة الأخلاقية».
---

# PhD Design — المنهجية والتصميم

## Before anything

1. Read `../../shared/integrity-rules.md` (relative to this skill's base directory). R4 (no invented data) covers pilot results, reliability coefficients and expected effect sizes.
2. Read `thesis-profile.md` (RQs drive every design decision). If RQs are missing or untyped, fix that first with the phd-scoping skill's `questions` mode.
3. Language and terms: `../../shared/arabic-academic.md`.

## Pick the mode

| Mode | Triggers | Output |
|---|---|---|
| **methods** | compare methods / which method / أي منهج | Recommendation + comparison table + justification paragraph |
| **experiment** | plan experiment / intervention / تصميم تجريبي | Design spec: groups, variables, controls, threats, procedure |
| **sampling** | sample / sample size / power / حجم العينة | Sampling plan + computed N via `scripts/sample_size.py` |
| **instrument** | questionnaire / test / interview guide / الاستبانة | Instrument blueprint + items + validation plan |
| **framework** | theoretical / conceptual framework / الإطار النظري | Framework choice, constructs map, how it drives design |
| **ethics** | ethics / IRB / consent / الموافقة الأخلاقية | Ethics application sections + consent form draft |

## methods
Derive from RQ type (see `../phd-scoping/references/rq-guide.md`). Use `references/methods-guide.md`. Output: (1) the recommended approach and design in one line; (2) a comparison table of 2–3 viable designs on: answers the RQ? · causal strength · feasibility · sample needed · time · main threat; (3) a justification paragraph citable in Chapter 3 — with methodological sources verified by search (e.g. Creswell & Creswell; Shadish, Cook & Campbell), never invented page numbers. Pick one; do not leave it neutral.

## experiment
Specify: design notation (e.g. O1 X O2 / O1 O2 for non-equivalent control group), unit of assignment, IV levels, DV and measurement points, control variables and how controlled (randomisation, matching, covariate), fidelity checks, duration, threats to internal/external validity with mitigation (table from `references/methods-guide.md` §Threats), and risks (attrition, contamination, ethics). In schools, flag clustering (classes, not students, assigned) and its consequence for analysis (multilevel or cluster adjustment).

## sampling
1. Population definition and sampling frame; method (probability vs non-probability) with justification.
2. Compute N with the script — never estimate in prose:
```bash
python3 scripts/sample_size.py survey --population 4200 --margin 0.05 --confidence 0.95
python3 scripts/sample_size.py ttest --d 0.5 --power 0.8 --alpha 0.05
python3 scripts/sample_size.py paired --d 0.4
python3 scripts/sample_size.py anova --f 0.25 --groups 3
python3 scripts/sample_size.py correlation --r 0.3
python3 scripts/sample_size.py regression --f2 0.15 --predictors 5
python3 scripts/sample_size.py chisq --w 0.3 --df 2
python3 scripts/sample_size.py inflate --n 128 --attrition 0.2 --icc 0.05 --cluster 25
```
3. Effect size must be justified: from prior studies (cite, verified) or a minimum meaningful effect. If neither, use Cohen's conventions and state that explicitly as a limitation.
4. Qualitative: justify by saturation/information power (Malterud et al.), not a formula; give a range and a stopping rule.
5. Report the result as a ready Chapter 3 paragraph including the software (`sample_size.py`, scipy-based; equivalent to G*Power calculations) and all inputs.

## instrument
Follow `references/instrument-guide.md`: construct map → dimensions → item blueprint (table: dimension × items × source) → items (with reverse-keyed where useful) → response scale → validation plan (content validity: expert panel + CVI; construct: EFA/CFA thresholds; reliability: α/ω, test-retest) → pilot plan (n ≈ 30–50, outside the main sample). For adapted instruments: permission, translation and back-translation, cultural adaptation, cognitive interviews. Draft items in the thesis language; give the bilingual version when translation is involved.

## framework
Distinguish theoretical framework (an existing theory) from conceptual framework (the study's own construct map). Shortlist 2–3 candidate theories (verified sources), compare fit to RQ, pick one, then show the chain: theory constructs → study variables → instrument dimensions → analysis → interpretation. Offer a diagram.

## ethics
Use `references/ethics-guide.md`. Draft: study summary in lay language, participants and recruitment, risks/benefits, consent process (minors: parental consent + child assent), confidentiality and data management (storage, retention, anonymisation, who has access), use of AI tools on participant data (must be covered by approval), withdrawal rights, and the consent form in both languages when participants are Arabic-speaking. In Omani public schools, note that field application normally needs a facilitation letter (خطاب تسهيل مهمة) from the Ministry of Education or the governorate directorate; the student should confirm the current route with their university.

## Quality bar
- Every design choice traces to an RQ.
- Every number (N, α, power, effect size) comes from the script or a cited source.
- Threats are named with mitigation, not just listed.
