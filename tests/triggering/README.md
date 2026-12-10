# Routing tests — اختبارات توجيه الطلبات

`cases.csv` lists 54 realistic student requests (Arabic and English) and the skill that should own each one. It covers the 46 requests from the adversarial review plus 8 more.

## 1. Static check (deterministic, runs anywhere)
```bash
python3 tests/triggering/check_routing.py
```
For each case it checks that the cue phrase is claimed by the expected skill's description and by **no other** skill, and that out-of-scope requests appear only in "Not for" clauses. It also checks description length (≤ 1024) and that every "Not for" referral names a real skill.

Result history:

| Version | Passed | Failed |
|---|---|---|
| 1.0.0 | 20 | 31 |
| 1.1.0 | 51 | 0 |
| 1.2.0 | 51 | 0 |
| 1.2.1 | 52 | 0 |

Two cases have no deterministic owner by design and are skipped: "help with my chapter" (vague) and "next steps" after a non-thesis question.

## 2. Behavioural check — first run (2026-12-10, version 1.2.0 descriptions)

Six fresh Claude agents, with the plugin installed and no access to the expected answers, each received 9 requests. For each request, treated as the first message of a new conversation, they reported which skill they would load. Results are in `results-1.2.0.csv`.

| Outcome | Cases |
|---|---|
| Expected skill chosen | **50 of 52** scoreable cases |
| Not scored (no single correct owner) | 2 — "help with my chapter" (agent would ask first, then phd-writing) and "next steps" after a stats question (went to phd-analysis, not a false planning trigger) |
| Mismatch | 2 |

The two mismatches:
- **Case 30, "make this sound less like AI" → a general `humanizer` skill installed in the same environment.** This matters for integrity: that skill rewrites text to evade AI detection, which R10 forbids for thesis work. Fix in 1.2.1: phd-review claimed "make my chapter sound less like AI" and "humanize my thesis text". **Changed in 1.4.0:** both now route to phd-language **natural** (style editing of the student's own text, with the one-time «هل صاغت أداة ذكاء اصطناعي هذا النص؟» question and disclosure), while "make it undetectable" and detector-score requests route to phd-review (R10). Cases 30 and 60–64. **Release-blocking:** re-run this case after installing 1.2.1. Other installed skills are outside the kit's control, so the guide tells students to say "chapter/thesis" in such requests.
- **Case 42, «نسّق الرسالة وفق دليل الجامعة» → phd-review (low confidence)**; expected none (out of scope). Fix in 1.2.1: phd-review's "Not for" now names university-template formatting.

Limits of this method: the agents *stated* which skill they would load rather than running a full conversation, and they saw the descriptions of the version installed at the time (1.2.0). The 1.2.1 fixes are covered by the static check above and still need a behavioural re-run of cases 30 and 42 after installation.

## 3. How to repeat the behavioural check
The static check proves the descriptions do not compete. It cannot prove which skill the model picks. To check that:
1. Install the plugin in Claude.
2. Start a new conversation for each request in `cases.csv`.
3. Record which skill loaded (shown in the tool calls) in a copy of `cases.csv` (column `observed_skill`).
4. Count mismatches. Treat any mismatch on an integrity-relevant case (28–30, 43, 45) as release-blocking.
