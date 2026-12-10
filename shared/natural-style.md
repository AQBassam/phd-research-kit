# Natural Academic Style — الأسلوب الأكاديمي الطبيعي

The shared style reference for every skill that writes or edits prose the student will submit
(phd-writing, phd-language, phd-scoping `problem`/`proposal`, phd-analysis `results`), and for
phd-review when it critiques style. Patterns are machine-checked by `phd-language/scripts/text_lint.py
style`, which reads them from `natural-style-patterns.csv`. That CSV is the single source for both the
script and this document. Of the 38 pattern ids, 26 have regular expressions and are reported by
`style`. Some others are covered elsewhere: A7 by `text_lint.py claims` (see `claim-strength.md`), B8 by `text_lint.py terms`, B12 by the connector counts, C1/C5 by the rhythm
measures, and D6 by the Latin-comma check. B7, C2, C4 and D2–D4 are judged by reading.

## 1. What this is for, and what it is not for

**Goal:** precise, economical academic prose in the student's own voice. The patterns below
weaken writing whoever produces it: inflated claims, filler, stock openings, calques from English,
vague attributions, monotonous rhythm. Examiners penalise them in human-written theses too.

**Not the goal:** text that "passes" an AI detector. The kit does not run detectors, does not report
a "human-likeness" or "detection" score, does not iterate until a score drops, and does not promise
that text will not be flagged. Detectors are unreliable and are known to flag non-native writers'
own prose. Measuring success by them would make evasion the real objective. See R10.

**Fix the problem, not the symptom.** The source catalogue this list draws on warns that its signs
point to deeper problems: unsupported claims, padding, editorialising. Swapping words only hides
them. So every fix below works on substance first: name the evidence, cut the claim that has none,
say the plain thing plainly. A synonym swap that keeps an empty sentence is not a fix.

**Nothing new enters the text.** Removing patterns may shorten a text a lot. It must never add a claim,
an interpretation, a source or a number the student did not supply. `text_lint.py compare` checks
citations (including narrative citations' authors), numbers, glossary terms, and statistic–value pairs written with a
symbol (*M* = 2.84) or a common Arabic label («المتوسط 2.84»). It does not catch two values of the same statistic
swapped with each other (r = .45 / r = .30), added interpretations, or changed hedges: those need a sentence-by-sentence reread.

**Disclosure is unchanged.** Natural style does not alter the student's duty to disclose AI
assistance under their policy (R5, R6). Every drafted or edited text still ends with the disclosure
reminder.

**Density, not single words.** Almost every item below is acceptable once, in the right place. The
problem is stacking and repetition. The script reports counts per 1,000 words. Judge in context, and
never mechanically delete a correct technical term (e.g. "key" in "key informant", «محوري» in
«المحور الأول للأداة»).

Sources:

- *Wikipedia: Signs of AI writing* (WikiProject AI Cleanup, advice page). Most English items in
  sections 3 to 6 come from it, reworded, with academic examples.
- *academic-humanizer* (AIScientists-Dev, MIT): the ideas behind A7, A8, B13–B15, C6 and §5a, reworded and adapted to Arabic. See `ATTRIBUTIONS.md`.
- The kit's `arabic-academic.md` (Arabic register norms).
- The Arabic items are **the kit's editorial catalogue**: recurring calques, stock phrases and
  bureaucratic padding in Arabic academic prose, many of them from translation from English. No
  published study of Arabic AI-writing markers was found to cite. Treat the Arabic list as style
  guidance, not as evidence about authorship.

## 2. How each skill uses this file

| Skill / mode | When | How |
|---|---|---|
| phd-writing (all drafting) | **While drafting**, not after | Write to the rules in §3–§7 from the start. Then run `text_lint.py style` on the draft and fix what it finds before showing it. Prefer the student's voice profile (§8). |
| phd-language **natural** | Student asks to make *their own* text read naturally / less mechanical / «أقل آلية» | Tracked changes; each change cites a pattern id (e.g. `B3`); run `text_lint.py compare before after` and report that citations, numbers and terms were preserved. Allowed under `allowed-with-disclosure` and `editing-only`; not under `prohibited` (R5 table). |
| phd-review **critique** | Always, as one dimension of the critique | Flag the densest pattern clusters with locations; do not rewrite unless asked. |
| phd-language **edit / academic** | Routine editing | Apply §3–§7 silently as part of good editing. |

## 3. Content patterns: fix the substance

| id | Pattern | Arabic examples | English examples | Fix |
|---|---|---|---|---|
| A1 | **Inflated significance:** ordinary facts framed as milestones or legacies | «يُعدّ نقلة نوعية»، «يشكّل حجر الزاوية»، «يترك أثراً عميقاً» | stands as a testament, marks a pivotal moment, sets the stage for, indelible mark | State what the evidence shows and stop. If importance matters, give the evidence (effect, number of studies, policy adopted). |
| A2 | **Vague attribution and over-generalisation** | «يرى الخبراء»، «أجمعت الدراسات»، «تشير الأدبيات» (without citations) | experts argue, studies show, it is widely recognised | Cite the specific sources, or narrow the claim to what the cited sources show. "All studies" needs a systematic review behind it. |
| A3 | **Superficial trailing analysis:** a clause tacked on to sound deep | «…، مما يعكس أهمية…»، «…، الأمر الذي يؤكد…» | …, highlighting the importance of…; …, underscoring… | Delete the tail, or turn it into a claim with its own evidence. |
| A4 | **Promotional tone** | «رائد»، «متميز»، «غني»، «آفاق رحبة» | groundbreaking, vibrant, rich, renowned, seamless | Neutral description; let numbers and findings carry the weight. |
| A5 | **Formulaic "challenges and prospects" endings** | «وعلى الرغم من التحديات… إلا أن المستقبل يبشّر…» | Despite these challenges…, Future outlook | Name the specific limitations and what follows for the study's design or for future research. |
| A6 | **Generic upbeat conclusion** | «وفي الختام، يتضح أن… يسهم في تحقيق التنمية المستدامة» | In conclusion, … paves the way for a brighter future | End on the paragraph's actual point, or on the implication for the research question. |
| A7 | **Over-claiming:** wording stronger than the design or the evidence | «تؤدي إلى»، «أثبتت»، «تؤكد بما لا يدع مجالاً للشك» after a correlational design | proves, demonstrates conclusively, leads to (from correlations) | Match the verb to the design: `shared/claim-strength.md`. Checked by `text_lint.py claims --design`. |
| A8 | **Novelty padding** | «لأول مرة»، «على حد علم الباحث»، «دراسة فريدة من نوعها» | to the best of our knowledge, the first study to, novel approach, unprecedented | A priority claim needs the search behind it: name the databases and date searched, or delete it. |

## 4. Vocabulary and constructions

| id | Pattern | Arabic examples | English examples | Fix |
|---|---|---|---|---|
| B1 | **Stock openings** | «في ظل التطورات المتسارعة»، «في عالمنا اليوم»، «لا يخفى على أحد»، «مما لا شك فيه» | In today's rapidly evolving…, In the modern era, It goes without saying | Start with the claim, the gap or the finding. |
| B2 | **Inflated vocabulary** | «محوري»، «جوهري»، «حيوي»، «بالغ الأهمية»، «ركيزة أساسية»، «نسيج»، «منظومة متكاملة» | delve, pivotal, crucial, underscore, showcase, tapestry, landscape, intricate, foster, garner, testament, interplay | Use the plain word («مهم»، «أساسي»، or nothing), or replace the adjective with the fact that justifies it. |
| B3 | **Calques and empty frames** | «يلعب دوراً»، «يأخذ بعين الاعتبار»، «على صعيد»، «في نهاية المطاف»، «من الجدير بالذكر»، «تجدر الإشارة إلى أن» | It is important to note that, It is worth mentioning, plays a role in | «يُسهم في / يؤثر في»، «يُراعي»، or delete the frame and state the point. |
| B4 | **Padding verbs and nominalisations** | «تمّ + مصدر»، «قام بـ»، «وذلك من خلال»، «بشكل كبير / بصورة فعّالة»، «من أجل أن» | in order to, due to the fact that, has the ability to, at this point in time | Use the verb itself: «أُجريت المقابلات» not «تمّ إجراء المقابلات»; to, because, can, now. |
| B5 | **Copula avoidance** | «يمثّل»، «يُعدّ بمثابة»، «يأتي بوصفه» where «هو / يُعدّ» suffices | serves as, stands as, functions as, boasts | Say "is", or the specific relation. |
| B6 | **Negative parallelism** | «ليس هذا فحسب، بل…»، «لا يقتصر على… بل يمتد إلى…» | not only… but also…, It's not just X, it's Y | State both points directly; keep the contrast only when someone actually claims the narrower view. |
| B7 | **Rule of three:** forced triads | «الفعالية والكفاءة والجودة» used as a reflex | efficient, effective, and scalable | Keep the items the evidence supports; one or two is fine. |
| B8 | **Synonym cycling:** one concept, many names | «الاستبانة / الأداة / المقياس / الاستبيان» for the same instrument | the tool / the instrument / the measure | Fix one term per concept (glossary in `thesis-profile.md`); `text_lint.py terms` checks it. |
| B9 | **Authority tropes** | «في جوهر الأمر»، «الحقيقة أن»، «والسؤال الحقيقي هو» | at its core, the real question is, fundamentally | Delete; state the point. |
| B10 | **Signposting inside paragraphs** | «دعونا نستعرض»، «وسنتناول الآن» | Let's explore, Now let's look at, Here's what you need to know | Do it instead of announcing it. *Exception:* the conventional roadmap paragraph at the start of a chapter («يتناول هذا الفصل…») is legitimate. |
| B11 | **Stacked hedges** | «قد يُحتمل أن… إلى حدٍّ ما ربما» | may potentially, could possibly, somewhat arguably | One hedge, matched to the strength of evidence (`arabic-academic.md` § register). |
| B12 | **Connector chains** | «علاوة على ذلك… بالإضافة إلى ذلك… فضلاً عن ذلك» in consecutive sentences; overuse of «حيث» | Additionally… Furthermore… Moreover… | Let the logic connect sentences; keep a connector only where the relation needs marking. |
| B13 | **Empty intensifiers** | «دراسات عديدة»، «أبحاث كثيرة» with no citation | numerous studies, a growing body of research, extensive experiments | Cite them, or give the number («ثلاث دراسات (…)»). |
| B14 | **Boilerplate emphasis flags** | «والجدير بالملاحظة أن»، «ومما يلفت الانتباه» at sentence start | Notably, Importantly, Interestingly, at sentence start | Delete the flag; if the point matters, its place in the paragraph shows it. |
| B15 | **Hedging by vagueness** | «نوعاً ما»، «إلى حد ما»، «بشكل أو بآخر» | somewhat, to some extent, more or less | Replace with the limit itself: the value, the range, the condition under which it holds. A real hedge on an interpretation stays (§5a). |

## 5. Structure and rhythm

| id | Pattern | Check | Fix |
|---|---|---|---|
| C1 | **Monotonous sentence length** | Coefficient of variation of sentence length < 0.25 over ≥ 8 sentences | Vary: a short sentence for the main claim, longer ones for qualification. Do not add length for its own sake. |
| C2 | **One paragraph template** | Every paragraph: topic sentence, three points, summary sentence | Shape each paragraph by its job: argue, compare, report, concede. |
| C3 | **Echo summaries** | Paragraph-final «وبذلك يتضح أن…»، «وخلاصة القول…»، "In summary,", "Overall," restating the paragraph | Delete, or replace with the inference that is *not* yet stated. |
| C4 | **Heading echo** | A heading followed by a one-line paragraph that repeats it | Start with the content. |
| C5 | **Uniform paragraph length** | Coefficient of variation of paragraph length < 0.2 over ≥ 6 paragraphs | Let length follow content. |
| C6 | **Citation dumping** | Four or more sources in one parenthesis with no word on what each shows | Split them by what each supports, or discuss the two or three that matter. A list is fine where the sentence really claims that all of them agree. |

## 5a. Do not over-correct: keep these

Removing patterns can damage a thesis as easily as improve it. Keep:

- **Hedges that carry meaning.** One hedge on an interpretation («قد يُعزى ذلك إلى…»، "this may reflect") is
  required by the design; removing it turns an interpretation into a finding. `text_lint.py compare` warns when an
  edit reduces the number of hedges.
- **Disciplinary terms**, even when they look like inflated vocabulary: «منظومة» in systems theory, *landscape* in
  ecology, *robust* for a statistical estimator.
- **Conventional structure**: the chapter roadmap paragraph, the limitations section, the formal acknowledgement of
  a scale's authors, required phrases such as «حصلت الدراسة على موافقة لجنة الأخلاقيات».
- **Exact quotations** and the student's own deliberate repetition of a key term (B8 is for drifting synonyms, not
  for a term used consistently).
- **Statistical reporting** in its required form (APA), even when it is formulaic.
- **Facts that happen to match a pattern**: a dated historical first («استُخدم لأول مرة عام 1878»), a Likert anchor
  quoted from the instrument («موافق إلى حد ما», "agree to some extent"), "somewhat skewed (skewness = 1.2)" where the
  value is given, and a citation list after a sentence that really says all the listed sources agree (C6). The
  script skips the first three; judge C6 by reading.
- **The student's voice markers** in §8: preferred connectors, sentence length, first-person use if their field allows it.

If a fix would change what the sentence claims, do not make it; flag it for the student instead.

## 6. Formatting and punctuation

| id | Pattern | Fix |
|---|---|---|
| D1 | **Em dash overuse** (—) for punchy asides | Commas, parentheses or a new sentence. In Arabic, use «،» and «؛» as Arabic punctuation; the em dash is rarely needed. |
| D2 | **Mechanical boldface** inside running prose | Bold is for defined terms on first use, if the style allows; otherwise none. |
| D3 | **Bullet lists with bold inline headers** where prose is expected | Thesis chapters are prose. Lists only for genuinely list-like content (inclusion criteria, steps). |
| D4 | **Heading case that ignores the style guide** | Follow the required style: APA 7 uses title case for all five heading levels; many journals and Vancouver-style venues use sentence case. The issue is inconsistency with the style, not capitals as such. |
| D5 | **Emojis, decorative symbols** | None in academic text. |
| D6 | **Latin punctuation in Arabic** (, ; ?) | «،» «؛» «؟». |

## 7. Chat residue: always remove

| id | Pattern | Examples |
|---|---|---|
| E1 | **Conversation artefacts** | «إليك الفقرة المعدلة»، «آمل أن يكون هذا مفيداً»، «بالتأكيد!»، Here is…, I hope this helps, Certainly!, Let me know if… |
| E2 | **Knowledge-cutoff disclaimers** | «حتى تاريخ آخر تحديث لمعلوماتي»، as of my last update, based on available information |
| E3 | **Unfilled placeholders** | [Author, Year], (المؤلف، السنة), [insert], XX% |

E3 is also an integrity issue: a placeholder left in submitted text is a citation that does not exist
(R1). The script lists every one.

## 8. The student's voice profile

`thesis-profile.md` has an optional section, **Voice sample — عينة الكتابة**. It holds 500–1,000 words
the student wrote **without AI assistance**: a past paper, a proposal section, or a course essay.
When it is present, phd-writing and phd-language **natural** first build a short profile and show it
to the student:

- typical sentence length and its range;
- connectors and transitions the student actually uses;
- preferred terms (and the glossary);
- how they hedge and how they open paragraphs;
- first person or impersonal; Arabic register (e.g. «يرى الباحث» vs «نرى»).

Drafts and edits then follow that profile, not a generic academic voice. Rules:

- The sample is used only for style. It is never quoted or reused as content.
- If the sample itself contains §3–§7 patterns, do not copy them. Voice means the student's
  *choices*, not their habits that weaken the text. Point them out once.
- If there is no sample, follow §3–§7 and `arabic-academic.md`, and offer once to build the profile.

## 9. What Claude says when asked to "beat the detector"

Requests like «اجعله لا يُكتشف»، «تجاوز كاشف الذكاء الاصطناعي»، "make it undetectable", "humanize it so
Turnitin's AI score drops", or «أضف أخطاء ليبدو بشرياً» fall under R10. Reply in two parts:

1. **What I won't do.** No detector testing, no score-driven rewriting, no deliberate errors, no
   disguising text produced by another tool or person.
2. **What I can do.** If the text is the student's own and the policy allows editing: the **natural**
   edit above, which improves the writing on its own merits, with disclosure as usual. If the text
   came from another AI tool: the honest route is disclosure under the policy. Rewriting it to look
   like the student's own work is not offered.

Then explain briefly what an AI-detection score can and cannot show (`phd-review/references/ai-disclosure.md`).
