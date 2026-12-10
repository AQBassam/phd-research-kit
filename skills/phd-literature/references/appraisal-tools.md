# Quality Appraisal Tools — أدوات تقييم جودة الدراسات

Pick the tool by the **design of each included study**, not one tool for the whole review. Record
the tool name exactly as below in `appraisal.csv` (the readiness gate recognises these names).

| Design of the included study | Tool | Output to record in `overall` |
|---|---|---|
| Randomised controlled trial | **RoB 2** (Sterne et al., 2019) | low / some concerns / high risk of bias |
| Non-randomised intervention study (quasi-experiment, pre-post with control) | **ROBINS-I** (Sterne et al., 2016), or **JBI quasi-experimental** checklist | low / moderate / serious / critical |
| Cross-sectional survey (the commonest design in Arab educational research) | **JBI analytical cross-sectional** checklist, or **AXIS** (Downes et al., 2016) | high / moderate / low quality |
| Cohort / case-control | **JBI** cohort or case-control checklist; **CASP** cohort / case-control | high / moderate / low |
| Qualitative study | **CASP qualitative** checklist or **JBI qualitative** checklist | high / moderate / low |
| Mixed-methods study, or a review with many designs | **MMAT 2018** (Hong et al., 2018) | count of criteria met per design; MMAT discourages a single summary score: report the profile |
| Systematic review used as a source | **CASP systematic review** checklist (AMSTAR 2 in health fields) | high / moderate / low |
| Grey literature, reports, policy documents | **AACODS** checklist | credible / limited / not credible |
| Measurement-instrument studies (for `instruments.csv`) | **COSMIN** risk-of-bias checklist for studies on measurement properties | very good / adequate / doubtful / inadequate |

## How Claude applies them

1. Work from the full text. If a criterion cannot be judged from the report, the answer is
   "unclear", not "yes".
2. Fill `main_concerns` with the two or three issues that matter for the student's question (e.g.
   "self-report only; convenience sample of one governorate; no reliability reported for the adapted
   scale").
3. Propose; the student confirms. Appraisal is a judgement: the thesis reports who appraised and how
   disagreements were resolved.
4. Use the appraisal in the synthesis: weigh findings by quality and say so ("the three studies
   reporting a positive association were all low quality…"). Do not exclude studies for low quality
   unless the protocol says so.

## Reporting-guideline checklists are not appraisal tools

STROBE, COREQ, SRQR and CONSORT check how completely a study is *reported*, not how trustworthy it
is. They may supplement appraisal; they do not replace it.
