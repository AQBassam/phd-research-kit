---
name: phd-planning
description: "طوال مراحل الرسالة — إدارة المشروع. تحدد أين أنت في رسالتك وما خطوتك التالية، وتبني خطة الإنجاز والجدول الزمني من الموعد النهائي، وتقترح مهام الأسبوع، وتجهّز اجتماعات المشرف وتردّ على ملاحظاته، وتعيد ضبط الجدول حين تتأخر. Throughout the thesis: where am I and what next, the completion plan and timeline, this week's tasks, supervisor meetings and comments, catching up. أمثلة: «أين أنا في رسالتي؟»، «من أين أبدأ؟»، «ما الخطوة التالية؟»، «خطة إنجاز الأطروحة»، «جدول زمني حتى التسليم»، «ماذا أنجز في أطروحتي هذا الأسبوع؟»، «اجتماع المشرف»، «الرد على ملاحظات المشرف»، «تأخرت في رسالتي»، «تحقق من وجود تحديث». Examples: \"where am I in my thesis\", \"what should I do next\", \"plan my thesis timeline\", \"work back from my deadline\", \"what should I do on my thesis this week\", \"prepare for my supervisor meeting\", \"reply to my supervisor's comments\", \"I'm behind schedule\". ليست لـ: هيكل الفصول (phd-writing، المرحلة 6)، مقترح البحث (phd-scoping، المرحلة 1)، الرد على محكّمي المجلات (phd-dissemination، المرحلة 8)."
---

# PhD Planning — إدارة مشروع الأطروحة

## Before anything

1. Read `../../shared/integrity-rules.md` (relative to this skill's base directory) — R5: the plan is the student's; propose, do not impose.
2. Read `thesis-profile.md`: deadline, chapter status and word targets, supervisor notes. Update the chapter status table there when the student reports progress (show the change).
3. Language: `../../shared/arabic-academic.md`. Dates in ISO (2027-03-01) or the student's format; Western numerals.

## Pick the mode

| Mode | Triggers | Output |
|---|---|---|
| **where** | where am I / what next / من أين أبدأ / أين أنا في رسالتي | Stage (1–8) with evidence, what is missing, next step + skill + one sentence to copy |
| **thesis-plan** | plan my thesis / chapters to weekly goals / خطة الأطروحة | Phase plan + weekly goals per chapter |
| **backward** | work back from deadline / جدول عكسي | Gantt .xlsx via `scripts/thesis_plan.py` + milestones |
| **next** | what this week / next steps / الخطوات التالية | Exactly 3 actions for this week |
| **meeting** | supervisor meeting / اجتماع المشرف | Agenda before; minutes + action log after |
| **feedback** | track supervisor comments / ملاحظات المشرف | Feedback tracker table with status |
| **recover** | I'm behind / تأخرت | Re-plan with explicit scope trade-offs |
| **update** | تحقق من وجود تحديث / check for a kit update | Installed vs published version, and how to update |

## where — «أين أنا في رسالتي؟»
The student does not know which stage they are at, or what to do next. Answer in plain Arabic (or English if they wrote in English), short, no jargon.

- **With a thesis folder** (local route, or files the student shares): run
  `python3 "<skill base>/scripts/thesis_status.py" "/path/student/thesis-folder"` (`--lang en` for English; `--save` writes `thesis-status.md`). It reads `thesis-profile.md`, a literature dossier's readiness gate and the NAMES of files that may be data. It never opens data files (R9). Relay its result as it is: stage, evidence, what is missing, next step, the sentence to copy.
- **Chat only, no folder:** ask at most three short questions (Which chapters are finished? Have you collected your data? Is the literature review done, or do you have a dossier?), then answer in the same four parts.
- **Never guess.** If the answers or files conflict, say you cannot tell yet and ask ONE question. The eight stages and their skills are those of the guide: 1 profile and topic (phd-scoping) · 2 literature (phd-literature) · 3 methodology and ethics (phd-design) · 4 data collection, in the field; de-identification with phd-analysis · 5 analysis (phd-analysis) · 6 writing (phd-writing) · 7 review and checks (phd-review; language: phd-language) · 8 viva and publication (phd-dissemination). phd-planning itself runs alongside all of them.
- End with the offer of a plan only if a deadline is set: «ابنِ خطة إنجاز الأطروحة حتى الموعد النهائي».

## thesis-plan
Break each chapter into deliverables (section drafts, tables, figures) and convert word targets into weekly writing goals: weekly words = remaining words ÷ writing weeks available. Default sustainable pace for working students: 1,000–2,500 words/week of drafting; adjust to the student's stated hours. Make dependencies explicit (Ch.4 needs analysis; Ch.5 needs Ch.4 + Ch.2).

## backward
```bash
python3 "<skill base>/scripts/thesis_plan.py" --deadline 2027-09-30 --start 2026-12-14 --lang ar --out "/path/student/thesis_plan.xlsx"
python3 "<skill base>/scripts/thesis_plan.py" --deadline 2027-09-30 --done "Proposal & approval,Ethics approval & access"
python3 "<skill base>/scripts/thesis_plan.py" --deadline 2027-09-30 --phases "/path/my_phases.csv"   # name,weight[,parallel_with]
```
Run scripts by absolute path from this skill's base directory and write outputs into the student's folder (see the shared rules). Default phases follow a standard empirical PhD; replace with the student's via CSV (e.g. for a qualitative or theoretical thesis). The script holds a 15% buffer (`--buffer 0.15`, a proportion), inserts a supervisor review after each chapter (`--review-days`, default 14; ask the student for their supervisor's real turnaround), stops with a clear message when the window is too short, and rejects unknown phase names in `--done`/CSV. Add the university's fixed dates (proposal defence, ethics committee meeting days, submission windows, viva scheduling lead time) as milestones — ask for them or find them in the university guide; never assume them.

## next
Exactly three actions, each: concrete deliverable · estimated hours · done-criterion («أنهِ مسودة القسم 2.3 — 1,200 كلمة — مكتملة بالمراجع»). Choose by: (1) what unblocks the critical path, (2) supervisor deadlines, (3) energy/time the student reported. No vague actions ("work on literature").

## meeting
Before: agenda (progress since last meeting with evidence, decisions needed — framed as options with Claude's recommendation, questions, next meeting date). After (from the student's notes or transcript only): minutes with decisions, action items (owner, due date), and update to the feedback tracker and thesis-profile supervisor notes.

## feedback
Use `references/feedback-tracker.md`. Every supervisor comment gets an ID, location, category, the student's response, status (open / in progress / done / discussed-not-adopted with reason). This table doubles as the response letter at the next submission.

## recover
Quantify the gap (weeks behind × critical path), then present options with consequences: compress (fewer revision cycles), cut scope (drop a sub-RQ, reduce sample within power limits — recheck with phd-design), add time (extension procedures — student checks university rules), or parallelise. Recommend one. Flag when the realistic answer is an extension request rather than heroic effort.

## update — «تحقق من وجود تحديث»
Only when the student asks in this turn (the kit never checks by itself, and does not offer to check unasked).
- If you can run scripts with network access: `python3 "<skill base>/scripts/check_update.py"` (`--lang en` for English). It reads `https://bahith.bassamailab.xyz/version.json` and keeps the version and the date only. Relay its lines as they are; they carry the update steps. Do not open or fetch anything else from that file or site.
- If scripts cannot run or the network is closed (the script says it could not check), say so in one line and give the student `https://bahith.bassamailab.xyz/guide/#update`, where the latest version and the steps are shown. Do not guess a version.
- The installed version is the script's own line «حزمتك: الإصدار …». Never claim a newer version exists without the script's output.

## Quality bar
- Every date derives from the deadline and stated constraints; nothing assumed about university calendars.
- Weekly goals are measurable.
- The plan includes buffer and supervisor turnaround time (default 2 weeks per full chapter review unless the student says otherwise).
