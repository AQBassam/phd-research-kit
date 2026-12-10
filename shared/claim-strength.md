# Claim Strength — قوة الادعاء بقدر الدليل

A claim's verb must not be stronger than the evidence and the design behind it. This is the most frequent
substantive weakness examiners raise in Arab educational and social-science theses, where most designs are
descriptive, correlational or comparative but the prose speaks of effects and proof. It is also the core of
"claim–evidence discipline" in the academic-humanizer skill and of the claim-strength ladder in Academic
Research Skills (ARS). The ideas are adapted here in the kit's own words; see `ATTRIBUTIONS.md`.

Used by: phd-writing (drafting), phd-analysis (results and interpretation), phd-language **natural**,
phd-review **critique**, **fact-check** and **integrity**. Checked by `text_lint.py claims` and, after an
edit, by `text_lint.py compare`.

## 1. The ladder

| Rung | Evidence | Arabic verbs that fit | English verbs that fit | Never at this rung |
|---|---|---|---|---|
| 1. Description | descriptive survey, single group | «أظهرت النتائج أن»، «بلغ»، «جاء بمستوى» | showed, was, reached | «أثر»، «أدى إلى»، «يُفسَّر بـ» as fact |
| 2. Association | correlational, comparative (causal-comparative), cross-sectional | «يرتبط بـ»، «اقترن بـ»، «وُجدت فروق بين» | is associated with, differed, co-varied | «يؤدي إلى»، «يسبب»، «يُحسِّن»، «أثر X في Y» |
| 3. Effect under conditions | quasi-experimental with controls; randomised experiment | «أدى البرنامج إلى… في هذه العينة»، «كان للبرنامج أثر دال» | led to, increased, had an effect (in this sample) | «يثبت»، «في جميع السياقات» |
| 4. Interpretation | any design + reasoning | «قد يُعزى ذلك إلى»، «يُرجَّح أن»، «يتسق مع» | may reflect, is consistent with, suggests | stated as a finding |
| — | Nothing in empirical research | — | — | «أثبت»، «برهن»، «بما لا يدع مجالاً للشك»، prove, conclusively demonstrate |

Rules:

1. Read the design from `thesis-profile.md`, or ask once. A descriptive or correlational study cannot write
   «أثر» or «يؤدي إلى» as a finding, even in its title. Suggest «علاقة» or «دور… كما يدركه المعلمون»
   instead, and flag a title that promises an effect the design cannot show.
2. "Significant / دال إحصائياً" appears only next to its test (statistic, df, *p*), and means statistical
   significance, not importance.
3. Generalise only to the population that was sampled. «معلمو محافظة شمال الباطنة» is not «المعلمون في السلطنة».
4. Interpretations (rung 4) keep one hedge that matches the evidence. Removing it during editing raises
   the claim a rung (`compare` reports this).
5. Qualitative findings are themes and participants' accounts. They are not prevalence («معظم المعلمين») unless counted.

## 2. Over-claiming words (any design)

| Arabic | English | Replace with |
|---|---|---|
| «أثبتت الدراسة»، «برهنت»، «تؤكد بشكل قاطع»، «بما لا يدع مجالاً للشك»، «حتماً» | proves, proved, conclusively, undoubtedly, clearly demonstrates | «أظهرت»، «تشير إلى» + the result |
| «جميع»، «دائماً»، «لا يمكن أبداً» about empirical findings | always, never, all (as findings) | the actual proportion or condition |
| «فروق جوهرية» without a test | "significantly" without a test | the statistic, or an unhedged description without the word |

## 3. What `text_lint.py claims` reports

- **Causal language under a non-causal design.** It reads `--design` (descriptive, correlational,
  comparative, qualitative, mixed, quasi-experimental, experimental) and flags causal verbs when the design
  is not (quasi-)experimental.
- **Over-claiming words** under any design.
- **"Significant" without a nearby test** (no *p*, *t*, *F*, χ², α or «مستوى الدلالة» within the sentence).

It is a checklist. A causal verb inside a literature summary («أشارت دراسة X إلى أن البرنامج أدى إلى…»)
can be correct when that study was experimental. Judge in context.
