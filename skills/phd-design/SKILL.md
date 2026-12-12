---
name: phd-design
description: "المرحلة 3 من 8 — المنهجية والأخلاقيات. تساعدك على اختيار المنهج والتصميم، وحساب حجم العينة، وبناء الاستبانة أو الاختبار أو دليل المقابلة وتقنينها وترجمتها، واختيار النظرية أو الإطار المفاهيمي، وطلب الموافقة الأخلاقية ونموذج الموافقة. Stage 3 of 8: choose methods and design, sample size and power, build, validate or translate instruments, pick a framework, and prepare ethics approval and consent forms. أمثلة: «أي منهج أستخدم؟»، «تصميم التجربة»، «حجم العينة»، «كم عدد العينة؟»، «بناء الاستبانة»، «تقنين الأداة»، «خطة الصدق والثبات للأداة»، «ترجمة الاستبانة»، «اختيار النظرية»، «الموافقة الأخلاقية». Examples: \"which method\", \"experimental or quasi-experimental\", \"sample size\", \"power analysis\", \"design a questionnaire\", \"translate my questionnaire\", \"validity and reliability plan\", \"which theory should frame my study\", \"ethics application\", \"consent form\". ليست لـ: حساب الثبات على بيانات جمعتها (phd-analysis، المرحلة 5)، كتابة فصل المنهجية نثراً (phd-writing، المرحلة 6)."
---

# PhD Design — المنهجية والتصميم

## Before anything

1. Read `../../shared/integrity-rules.md` (relative to this skill's base directory). R4 (no invented data) covers pilot results, reliability coefficients and expected effect sizes.
2. Read `thesis-profile.md` (RQs drive design decisions). If RQs are missing or untyped, say so and recommend the phd-scoping `questions` mode — but do not block quick, self-contained requests (e.g. a sample size for a stated population); answer them and note the assumption.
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
S="<skill base>/scripts/sample_size.py"   # proportions: 0.05, not 5
python3 "$S" survey --population 4200 --margin 0.05 --confidence 0.95 --response-rate 0.7
python3 "$S" ttest --d 0.5 --power 0.8 --alpha 0.05
python3 "$S" paired --d 0.4
python3 "$S" anova --f 0.25 --groups 3
python3 "$S" correlation --r 0.3
python3 "$S" regression --f2 0.15 --predictors 5
python3 "$S" chisq --w 0.3 --df 2
python3 "$S" inflate --n 128 --attrition 0.2 --icc 0.05 --cluster 25
```
3. Effect size must be justified: from prior studies (cite, verified) or a minimum meaningful effect. If the student has a literature dossier (phd-literature **dossier** mode), read its `effects.csv` and run `effect_sizes.py summary --in effects.csv --outcome NAME` (in phd-literature/scripts): use the planning value it prints and cite the studies behind it. If neither, use Cohen's conventions and state that explicitly as a limitation.
4. Qualitative: justify by information power (Malterud, Siersma & Guassora, 2016) — or, for grounded theory and codebook approaches, by saturation (define its type); avoid saturation claims for reflexive thematic analysis. Give a range and a stopping rule.
5. Report the result as a ready Chapter 3 paragraph with all inputs and the method ("power computed with exact noncentral t/F/χ² distributions and, for correlations, the exact distribution of r"). Do not name G*Power as the software unless the student re-runs it there.
6. Survey formulas (Cochran, Krejcie & Morgan) assume simple random sampling and estimate a proportion: add `--response-rate` for expected non-response, apply a design effect for cluster sampling (`inflate`), allocate across strata for stratified samples, and when the study also tests differences or relationships run the power command and use the larger N.

## instrument
If a literature dossier exists, start from its `instruments.csv` (existing instruments, Arabic versions, reported reliability, permission) and `handoff.csv` → instruments: adopt or adapt an existing instrument before building one, and say why. Build from scratch only when the inventory shows none fits.
Follow `references/instrument-guide.md`: construct map → dimensions → item blueprint (table: dimension × items × source) → items (with reverse-keyed where useful) → response scale → validation plan (content validity: expert panel + CVI; internal structure: EFA/CFA on a calibration sample — not the pilot; measurement invariance when groups will be compared; reliability per dimension: α/ω, test–retest) → pilot plan (n ≈ 30–50, outside the main sample). For adapted instruments follow `references/instrument-guide.md` §6: permission, two forward translations, at least two back-translations, expert committee, pretest, measurement invariance. Draft items in the thesis language; give the bilingual version when translation is involved.

## framework
Distinguish theoretical framework (an existing theory) from conceptual framework (the study's own construct map). Shortlist 2–3 candidate theories (verified sources; if a literature dossier exists, start from `handoff.csv` → theory_framework and the theories in `matrix.csv`), compare fit to RQ, pick one, then show the chain: theory constructs → study variables → instrument dimensions → analysis → interpretation. Offer a diagram.

## ethics
Use `references/ethics-guide.md`. Draft: study summary in lay language, participants and recruitment, risks/benefits, consent process (minors: parental consent + child assent), confidentiality and data management (storage, retention, anonymisation, who has access), use of AI tools on participant data (must be covered by approval), withdrawal rights, and the consent form in both languages when participants are Arabic-speaking. In Omani public schools, note that field application normally needs a facilitation letter (خطاب تسهيل مهمة) from the Ministry of Education or the governorate directorate; the student should confirm the current route with their university.

## Quality bar
- Every design choice traces to an RQ.
- Every number (N, α, power, effect size) comes from the script or a cited source.
- Threats are named with mitigation, not just listed.
