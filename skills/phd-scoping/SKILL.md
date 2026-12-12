---
name: phd-scoping
description: "المرحلة 1 من 8 — ملف التعريف والموضوع. تساعدك على إعداد ملف تعريف الأطروحة، واختيار موضوع بفجوة موثّقة، وصياغة مشكلة الدراسة وأسئلتها وفرضياتها، وكتابة مقترح البحث. Stage 1 of 8: set up the thesis profile, choose a topic with a documented gap, and write the problem statement, research questions, hypotheses and proposal. أمثلة: «ملف تعريف الأطروحة»، «اقترح موضوعاً للأطروحة»، «ما عندي فكرة لموضوع رسالتي»، «أفكار بحثية»، «صياغة أسئلة البحث»، «صياغة الفرضيات»، «مشكلة الدراسة»، «مقترح البحث / خطة البحث (المقترح)»، «هل فكرتي قابلة للتنفيذ؟». Examples: \"set up my thesis profile\", \"suggest a thesis topic\", \"brainstorm research ideas\", \"write my research questions\", \"formulate hypotheses\", \"problem statement\", \"research proposal\", \"is my idea feasible\". ليست لـ: اختبار الفرضيات على البيانات (phd-analysis، المرحلة 5)، خطة إنجاز الأطروحة وجدولها الزمني (phd-planning)، مقترحات التمويل (phd-writing، المرحلة 6)."
---

# PhD Scoping — تحديد الموضوع وصياغة البحث

## Before anything

1. Read `../../shared/integrity-rules.md` (relative to this skill's base directory). Gap claims are the riskiest output of this skill: R1, R2 and R7 apply in full.
2. Read `thesis-profile.md` from the student's folder if it exists. If not, this skill is usually where it gets created: after the RQs are agreed, write it from `../../shared/thesis-profile-template.md`.
3. Language and terms: `../../shared/arabic-academic.md`; prose style: `../../shared/natural-style.md`.

## Material gate for submittable prose (R5)
Applies to the `problem`, `proposal` mode(s): (1) apply the `ai_policy` table in shared R5 (ask once if `unknown`); (2) draft only from the student's material — their topic, context evidence (field indicators, reports), sources they found or verified with phd-literature, and their own RQ decisions — and without it give an outline plus the questions they must answer; (3) end with a one-line reminder to review the text as their own and disclose AI assistance (R6).

## Pick the mode

| Mode | Triggers | Output |
|---|---|---|
| **ideas** | brainstorm / أفكار بحثية | 6–10 ideas scored on the rubric, top 3 recommended |
| **topics** | suggest topics with a gap / اقترح موضوعاً | 3–5 topics, each with search evidence for its gap |
| **questions** | research questions / hypotheses / أسئلة البحث | Main + sub-RQs, typed, with hypotheses where fitting |
| **problem** | problem statement / مشكلة الدراسة | Problem statement in the 5-move structure |
| **proposal** | proposal / خطة البحث / مقترح | Full proposal following `references/proposal-template.md` |
| **feasibility** | is this feasible? / هل الموضوع قابل للتنفيذ | FINER verdict + risks + scope adjustments |
| **profile** | set up my thesis profile / ملف تعريف الأطروحة | `thesis-profile.md` filled from the student's answers |

## ideas
Ask for (or infer from the profile): field, interests, context access (schools, organisations, data), method preference, time to submission. Generate ideas across angles: new population, new context (e.g. Omani/Gulf), new method, theory testing, replication, intervention. Score each with `references/idea-rubric.md` and present a table sorted by total. Recommend the top 3 with a reason each — a recommendation, not a neutral list. Gaps here are **[Inference]** until checked in **topics** mode.

## topics
For each candidate topic, run targeted searches (English + Arabic, last 5 years, plus the most-cited work) — use the phd-literature skill's search protocol at `../phd-literature/references/search-protocol.md`. For each topic report: what exists (2–4 key verified studies), what is missing, gap type (population / context / method / theory / recency), evidence of the gap ("searched A, B on DATE: no study combines X and Y in Z"), and a working title. Drop any topic whose gap disappears on search, and say so.

## questions
Follow `references/rq-guide.md`:
1. One main RQ that states the contribution; 2–5 sub-questions that together answer it.
2. Type each RQ (descriptive / comparative / relational / causal / exploratory) and name the analysis it implies — this prevents design–claim mismatch later.
3. Hypotheses only for comparative/relational/causal RQs in quantitative designs; write H0 and H1, directional only when the literature justifies direction.
4. Check each RQ against FINER and the "answerable with the planned data" test.
5. In Arabic theses, follow the conventional Arab-university form when the profile says so: «ما درجة…؟»، «هل توجد فروق ذات دلالة إحصائية عند مستوى الدلالة (α = 0.05)… تبعاً لمتغير…؟» (follow the university's mandated form if any).

## problem
After the material gate. Five moves: (1) context and importance, with evidence; (2) what is known; (3) the specific gap or contradiction, with evidence; (4) consequences of leaving it unaddressed; (5) what this study will do (purpose statement). 300–600 words for a proposal; cite every factual sentence. In Arabic theses, add field indicators if the student has them (supervisor observation, pilot study, official reports) — never invent them; leave a placeholder `[مؤشر ميداني: …]`.

## proposal
After the material gate. Use `references/proposal-template.md`. Build in stages: outline → problem and RQs → literature summary (hand off searching to phd-literature) → method (hand off detail to phd-design) → timeline (phd-planning) → references. Default deliverable is a document. Respect the university's template if the student provides one — its headings override ours.

## feasibility
Apply FINER (Feasible, Interesting, Novel, Ethical, Relevant) with concrete checks: access to participants/data, sample achievable in time, skills needed vs. skills held, ethics risk level, cost, supervisor expertise fit. Verdict first: go / narrow / rethink. If "narrow", give the narrower version explicitly.

## profile
Copy `../../shared/thesis-profile-template.md` to the student's working folder as `thesis-profile.md` and fill it from their answers: title, degree, field, university, language, citation style, deadline, RQs, design, chapter targets, glossary, Likert-band rule, and the three integrity fields (`ai_policy`, `ethics_ai_processing`, `data_deidentified`) — leave `unknown` rather than guessing. Show the filled file and tell the student every skill reads it.

## Quality bar
- No gap claimed without a search record or an **[Inference]** tag.
- Every RQ has a type and an implied analysis.
- The student chooses; Claude recommends with reasons (R5).
