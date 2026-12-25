# Fact-Check Protocol — بروتوكول التحقق من الادعاءات

## 1. What counts as a checkable claim
- Numbers: percentages, sample sizes, effect sizes, dates, rankings.
- Attributions: "Smith (2020) found / argued / defined…".
- Policy, legal and institutional facts (e.g. a ministry decision, a national strategy target).
- Definitions attributed to a source.
Not checkable (label as **interpretation — رأي الباحث**): the student's evaluations, predictions and arguments.

## 2. Order of sources
1. The cited source itself (full text > abstract > publisher page).
2. If not cited: primary/official source (ministry site, statistics centre — e.g. NCSI for Oman, UNESCO UIS, OECD).
3. Secondary sources only to locate the primary.

## 3. Common misrepresentations to test
| Pattern | Check |
|---|---|
| Overgeneralisation | Source studied a narrower population/context |
| Direction flip | "increased" vs "decreased"; significant vs non-significant |
| Causal inflation | Correlational source cited as showing an effect |
| Number drift | Rounded, outdated or from a different subgroup |
| Secondary citation | Claim taken from a citing paper, not the original — recommend "as cited in" or reading the original |
| Wrong year/edition | Year in text differs from source |
| Retracted source | Check publisher notice / Retraction Watch when suspicious |

## 4. Claim registry and sampling

Long texts have more claims than can be checked one by one in a session. Do not pick claims at random and do
not stop when the time feels used up. First build a **claim registry**: every checkable claim with an id, location,
type and cited source. When the student wants it kept, save it as `claim_ledger.csv` with
`scripts/claim_ledger.py` (SKILL.md § claim-ledger) and record each verdict there. Then check by risk:

| Tier | Which claims | How many to check |
|---|---|---|
| **High impact** | Every number; every causal or comparative claim ("X improves Y", "higher than"); claims in the abstract, the problem statement, the conclusions; claims the method depends on (instrument validity, sample size justification); claims a source might dispute | **All of them** |
| **Sentinel** | A random sample of the remaining claims | 10%, at least 3 and at most 10 |

Report the registry size, how many were checked in each tier, and how the sentinel was drawn (e.g. every 7th
claim of the remainder). If any sentinel claim fails, check the rest of its chapter too, because one failure in a
random sample means more failures are likely.

## 5. Verdicts

| Verdict | Meaning |
|---|---|
| **Supported — مدعوم** | The source says this, for this population, with this strength |
| **Minor distortion — تحريف طفيف** | Same direction and sense, but a detail is off: rounding, year, a broader population word, a softened or sharpened hedge |
| **Major distortion — تحريف جوهري** | The source says something different: different number, reversed direction, correlation reported as effect, a finding from another group |
| **Not in source — غير موجود في المصدر** | The source was read and does not contain the claim |
| **Source not accessible — تعذّر الوصول إلى المصدر** | The source exists but could not be read here (paywall, print only); state what was tried |
| **Source not found — لم يُعثر على المصدر** | The cited work itself could not be found (no DOI, no catalogue record); this is a reference problem first (R1) |

A claim marked *not in source* or *source not found* is never called "false" or "fabricated": say what was searched.
Also compare **claim strength** with the source: a source that says "associated with" cited as "leads to" is a major
distortion even when the topic matches (`../../../shared/claim-strength.md`).

## 6. Verdict table format

| # | Claim (location) | Cited source | Verdict | Evidence | Fix |
|---|---|---|---|---|---|
| 1 | "… 68% of teachers …" (Ch.1 ¶3) | Ali (2021) | Major distortion | Source reports 58% of a sample of 120 secondary teachers (p. 14) | Correct to 58% and specify sample |

Write evidence as a short paraphrase with a locator; quote only under 15 words and only from retrieved text.

## 7. Report summary
Lead with the registry size, the numbers checked per tier, and counts per verdict; then the table sorted by severity (Major distortion → Not in source → Source not found → Minor distortion → Source not accessible → Supported). End with what could not be accessed and how the student can check it (library access, interlibrary loan, author contact).

## 8. Between drafts

When the student sends a revised draft, re-check every claim whose wording changed, and run
`../../phd-language/scripts/text_lint.py compare old new`: it fails when stronger causal or over-claiming wording
was added, and warns when hedges were removed. A claim that was *supported* can become a distortion through
editing alone.

*The registry, risk tiers and verdict scale adapt ideas from Academic Research Skills (Cheng-I Wu, CC BY-NC 4.0),
rewritten for this kit; no text was copied. See `ATTRIBUTIONS.md`.*
