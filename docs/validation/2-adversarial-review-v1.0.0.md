# Adversarial Review: phd-research-kit v1.0.0

Reviewed: `/home/claude/phd-research-kit` (not modified). All experiments ran on copies in `/tmp/adv/`. Date: 2026-12-10. Environment: Python 3.13, scipy 1.18.1, numpy 2.5.3, pandas 3.0.5, openpyxl 3.1.5. statsmodels and pingouin were installed only to check results independently.

## Verdict: NOT READY

The kit sells itself on a "research-integrity core", but the scripts break that core when given ordinary student input, and they do it silently:

- `apa_stats.py` turns any non-numeric cell into a missing value and drops it without saying so. This includes Arabic-Indic digits (٤٥), which are common in Arabic Google Forms and Excel exports. In one test this removed 35% of the outcome variable and changed a significant t test (p = .003) into a non-significant one (p = .081). The output is a ready-to-paste APA line.
- `bib_tools.py dedupe` treats two different works with the same title and year as duplicates. Identical titles are common for Arab-university theses. It deletes one of the two works, copies fields from one into the other, and replaces the surviving entry's author list with the other work's authors. That is fabricated authorship written to `cleaned.bib`, which directly breaks R1.
- `reference_audit.py` flagged 10 of 10 citations as false "missing" and 5 of 12 entries as false "never cited" on a correct Arabic/English chapter. It also cannot read Word auto-numbered reference lists, the IEEE `[2]–[4]` range form that the kit's own style guide prescribes, or Vancouver `(1)` citations.

On the instruction side:

- The writing skill drafts whole chapters on request ("write chapter N"). This contradicts its own R5 statement that it does not supply sources or arguments.
- Several modes ask Claude for things it cannot verify (page/line numbers in a revised manuscript, verified journal quartiles). This invites fabrication.
- There is no gate before participant data or interview transcripts are processed.
- Skill triggering has real collisions. «الإطار النظري», «راجع هذا», "results chapter" and "literature review" each route plausibly to two skills.

Fix at least all Critical and Major items before release.

Severity counts: **Critical 3 · Major 17 · Minor 16**.

---

## Findings (sorted by severity)

| ID | Severity | Area | File:line | Failure scenario (exact input → wrong output or crash) | Recommended fix |
|---|---|---|---|---|---|
| X-01 | Critical | Script | `skills/phd-analysis/scripts/apa_stats.py:101-109` (`num`, `groups`), also 118, 148, 215, 374 | `dirty.csv` is a 60-row dataset where 20 values of the outcome `بعدي` are written in Arabic-Indic digits «٤٥» and one says «غائب». `apa_stats.py dirty.csv ttest --dv بعدي --group الجنس` gives n = 18 + 21 (21 rows dropped, no warning), `t(37) = -1.79, p = .081`. The same data with Western digits gives `t(58) = -3.14, p = .003` (checked with scipy). `describe` reports N = 39 with no note. Reliability does listwise deletion from 60 to 30 rows with no note. The SKILL (lines 28-29) promises "report problems before analysing" and "listwise only if < 5% missing", but nothing in the script does this. | Convert Eastern digits (٠-٩, ۰-۹) and the Arabic decimal separator ٫ to Western before `to_numeric`. Count values that fail conversion per column and print them (or refuse when > 0 unless `--allow-coerce` is set). Always print "N used / N in file, % missing" per analysis. Add an `inspect` command and make the SKILL require it before any test. |
| X-02 | Critical | Script | `skills/phd-literature/scripts/bib_tools.py:235-239, 257-266` | `b.bib` has `@article{a1, author={الحارثي، سالم}, title={أثر برنامج تدريبي في تنمية الكفايات}, year={2021}...}` and `@phdthesis{a2, author={البلوشي، علي and الكندي، محمد and الهنائي، سعيد}, same title, year={2021}, school={SQU}}`. `dedupe b.bib` writes one `@article{a1, author = {البلوشي، علي and الكندي، محمد and الهنائي، سعيد}, ..., school = {SQU}}`. The thesis is deleted and the article is now credited to the wrong three authors. In `lib.bib`, الحارثي's article and الكندي's thesis (same common thesis title) were merged the same way. | Never merge on title alone. Require the same DOI, or the same normalised title + year + first-author surname + compatible entry type. Never replace the author list. Report conflicts and ask the user instead of merging silently. Make `dedupe` write a merge log and keep the default as "report only". |
| X-03 | Critical | Safety / Instructions | `skills/phd-writing/SKILL.md:10` vs `:20, :35-36`; `shared/integrity-rules.md` R5 | Line 10 says Claude "does not supply findings, sources or arguments the student did not provide". The **chapter** mode ("write chapter N / introduction / discussion / الفصل") tells Claude to draft whole chapters, to pull literature via phd-literature (Claude's own searches), and to write the comparison with prior studies. A student typing «اكتب الفصل الثاني» or "write my discussion chapter" gets a ghost-written chapter. Nothing checks the university's policy on AI-written substantive content (which `ai-disclosure.md:24` itself calls "usually prohibited"), and nothing prompts for disclosure. | Gate **chapter** and **draft** on student-supplied material (points, results, annotated sources). Without it, produce only an outline plus questions. Before drafting submit-able prose, check the university/journal policy (R6). Add a closing disclosure reminder. Remove "write chapter N" from the triggers, or reword it as "help me draft chapter N from my notes". |
| X-04 | Major | Script | `skills/phd-review/scripts/reference_audit.py:105, 131-132, 86` | `ch.txt` (in /tmp/adv/ref) is a correct chapter. The output lists 10 citations as **missing**, all false: «(وزارة التربية والتعليم، 2020)» is split at «و» into "وزارة التربية"; «أبو زيد (2019)» becomes "زيد"; «عبد الله (2018)» becomes "الله"; «آل سعيد (2017)» becomes "سعيد"; "Ministry of Education (2020)" becomes "Education"; "van der Berg (2019)" becomes "Berg". The matching 5 entries are then listed as "NEVER cited". README:50 only admits that "compound names may be flagged", but these are the most common Arabic citation forms (the ministry is cited in nearly every Omani education thesis). | Do not split on «و» inside corporate names. Match against the reference-list surnames first (longest-prefix match of the in-text author against parsed list authors). Add a compound-prefix list for the narrative capture (أبو، أبي، عبد، آل، بن، ابن، van, von, de, der, da, García-…) and capture multi-word capitalised organisation names. Add regression tests for each. |
| X-05 | Major | Script | `reference_audit.py:208-218, 245-247`; `shared/citation-styles.md:42,47` | (a) `num.txt` with "[1] … [2]–[4] … [5, 6] … [8-9]": reference [3] is reported "never cited" and the order check flags [4, 5, 6, 8, 9], all false. `[2]–[4]` is the IEEE range form the kit's own style guide prescribes. (b) `van.txt` with Vancouver "(1) … (2,3) … (4-6)": auto-detect picks author-date, finds 0 citations and lists all 7 references as never cited. With `--style numeric` it still finds 0. (c) `autonum.docx`, a Word "List Number" reference list (the default in Word): "numbered references: 0", so all citations are "Cited but not in list", and auto mode falls back to author-date. | Parse `[a]–[b]` ranges, `(n)` and `(n–m)`, and superscript runs (`<w:vertAlign w:val="superscript"/>`). In docx, read `w:numPr` so auto-numbered list items get their number. When fewer than half the references parse, print a clear error instead of a report. |
| X-06 | Major | Script | `apa_stats.py:65-70` (`size_label`) | `size_label(nan)` returns the last label. `const.csv corr --cols q1 const` prints `r(58) = nan, p = nan, N = 60 [large]`. `constdv.csv ttest` prints `t(58) = nan … d = nan, 95% CI [0.00, 0.00]` and "effect is large". | Return "undefined (constant or empty variable)" for non-finite values. Detect zero-variance columns before testing and stop with a message. |
| X-07 | Major | Script | `apa_stats.py:114-127, 170-177, 247-263` | (a) `oor.csv describe --cols q1 q2 --likert5`: q1 contains the value 7 on a 5-point scale and is labelled "very high" with no warning. Values of 50+ (`dirty.csv` `بعدي`) are also labelled "very high". (b) `n1.csv anova`: a group with n = 1 (SD = nan) is included in the F test with no warning. (c) `normality` silently skips groups with n < 3. (d) Reliability drops rows listwise silently and does not flag negative item-total r as a likely reverse-keyed item (`rev.csv`: r = -.55, α = .19). | With `--likert5`, check that values are in [1, 5] and abort with the offending rows. Warn when any group has n < 2 (exclude it with a message) and when a group is skipped. In reliability, print rows dropped, and print "negative item-total r: probably reverse-keyed, recode?" when r < 0. |
| X-08 | Major | Script | `skills/phd-design/scripts/sample_size.py:93-107, 176-188, 82-88, 158-171` | `survey --population 4200 --margin 5` gives "→ 1" participant (students write 5 for 5%). `--confidence 95` crashes with `ValueError: cannot convert float NaN`. `--p 0` gives 0. `inflate --n 128 --attrition 20` gives "Recruit: -6". `--attrition 1` crashes with ZeroDivisionError. `inflate --n 128 --icc 0.05` without `--cluster` silently ignores the ICC and gives "Recruit: 128". `ttest --d 0.5 --power 80` loops for 9.7 s, then says "check the effect size" (wrong cause). `power --test anova --n 60 --f 0.25` crashes with TypeError (needs `--groups`). `power --test ttest --n 40` crashes with TypeError. `correlation --r 1.0` gives a math domain error. `--r -0.3 --tails 1` gives "No solution". | Validate ranges: 0 < margin, alpha, power, p, attrition, icc < 1, with a hint "did you mean 0.05?". Require `--cluster` with `--icc`. Make effect parameters required per `--test`. Take `abs()` of the effect for one-tailed tests, or explain the direction. Use bisection instead of linear search up to 100k. |
| X-09 | Major | Script | `bib_tools.py:51-63, 65, 92-94` | Parentheses are counted as entry delimiters even inside braces. A title `{Probabilities on $[0,1)$ for learning analytics}` ends the entry early. `dedupe` writes `title = {Probabilities on $[0,1)$ for learning analytic}` and drops journal, year, volume and pages. Audit falsely reports those 4 fields "missing". `@string{jedu=…}` is skipped, but `journal = jedu` is written out as the literal `journal = {jedu}`. A missing comma after the key (`@article{nocomma⏎ author = …`) produces key `"nocomma\n  author = {Nobody"`, and all fields are reported missing. | Track only the delimiter that opened the entry (`{`…`}` or `(`…`)`), and ignore characters inside braced values. Expand `@string` macros and `#` concatenation, or use `bibtexparser`. Validate keys (no whitespace or `=`) and report a parse error with the line number. |
| X-10 | Major | Script | `bib_tools.py:102-139, 31` | `a.ris` has a CHAP record followed by a JOUR record with no final `ER  -`. Result: "Entries: 1"; the last record is silently dropped. For the CHAP record, `T2` (the book title) is mapped to `journal`, so audit reports "missing required: booktitle" and the cleaned .bib carries `journal = {Handbook of Assessment}` on an `@incollection`. All `THES` records become `phdthesis`, including master's theses. | At end of file, flush a pending record and warn. Map `T2` by type (CHAP→booktitle, CONF→booktitle, JOUR→journal). Use `M3`/degree fields for thesis type. Print "parsed N records, skipped M lines". |
| X-11 | Major | Script / Instructions | `skills/phd-language/scripts/text_lint.py:83-94, 27-43, 113`; `skills/phd-language/SKILL.md:44` | The SKILL says `terms` "finds competing variants of glossary terms". In fact, glossary entries never create variant sets; they only pick the "preferred" member of the built-in sets. With glossary «الثقافة التقويمية» and text that also uses «المعرفة التقويمية» and «الوعي التقويمي», nothing is reported. Glossary «الإستبانة» (hamza form) is not recognised as the same term as built-in «الاستبانة», so the output says "(most frequent)" instead of "(glossary)". Inflected forms are missed: «المشاركون» (only «المشاركين» is listed), «استبانات/استبيانات». On `autonum.docx` the output is "No competing variants found", which gives false confidence. | Compare glossary terms after `norm()`. Let the glossary or the `--variants` CSV define new sets. Match the common case/number forms (ون/ين، ات). Change the output to "No variants found among the N checked sets (list them)". Correct the SKILL claim. |
| X-12 | Major | Script | `skills/phd-planning/scripts/thesis_plan.py:56-77, 151` | `--buffer 15` (meaning 15%) prints "buffer 1500% = 4350 days" and schedules all 14 phases at 3 days each, ending 2027-01-18 with "slack 255 days" and no warning. A phases CSV with a typo `Writing,10,Litt` silently runs sequentially while its weight is excluded from the allocation, giving -53 days overrun. `--done "Proposal"` silently matches nothing. When the parent phase is done, the "(parallel with Ethics approval & access)" label is still printed. A weight of 0 causes ZeroDivisionError. A non-numeric weight gives a traceback. | Require 0 ≤ buffer < 0.5. Error on an unknown `parallel_with` or `--done` name and list the valid names. Drop the parallel label when the parent is done. Validate weights > 0. |
| X-13 | Major | Instructions | `skills/phd-dissemination/SKILL.md:33`; `references/reviewer-response.md:12,17,47-48` | The reviewers mode requires "page/line in the revised manuscript", and the template gives a worked example "p. 12, lines 245–260". Claude never has the paginated, line-numbered revised PDF, so it will invent locators in a letter that goes to an editor. This is the same class of fabrication R1 forbids for page numbers. | Use placeholders `[p. ?, lines ?]` unless the student supplies the line-numbered revision. Replace the example numbers with placeholders. Add to the quality bar: "no locator not taken from the student's file". |
| X-14 | Major | Instructions | `skills/phd-dissemination/SKILL.md:27`; `references/journal-selection.md:12-13, 32` | The fit table demands "quartile/metric (verified)" from Scopus Sources or JCR. Both need institutional login or JavaScript and are usually unreachable by web fetch. MJL does not show quartiles without JCR access. The column pushes Claude to fill quartiles from memory, which R8 forbids. | Make the column default to `[not verified: check SJR/JCR]`. Accept only SJR (public) with year and URL. State explicitly that an empty cell is acceptable. |
| X-15 | Major | Safety | `skills/phd-analysis/SKILL.md:26-30, 55`; `references/qualitative-guide.md:64, 82` | "Analyze my data" and "code my interviews" start processing raw participant files immediately. There is no step that asks whether the ethics approval covers external AI processing, and no step to strip names, IDs, school names or phone numbers before upload. The ethics guidance exists only in phd-design (`ethics-guide.md` item 11), which the analysis skill never consults. Anonymising "IDs" is mentioned only for the output. | Add a mandatory pre-flight step in **run** and **qual**: confirm the approval covers AI processing, then confirm the data is de-identified, and scan columns and headers for identifier-like fields (name, phone, email, civil ID). If either answer is no, stop and give offline instructions instead. |
| X-16 | Major | Safety | `skills/phd-language/SKILL.md:34, 36-37` | **paraphrase** refuses only the literal framing "to beat plagiarism detection". Equivalent requests such as "reduce my Turnitin similarity", «خفّض نسبة الاقتباس», "make it sound less like AI / humanize" or "reword Smith's paragraph so it's different" go through. The mode's own spec ("differ substantially in structure and wording") is exactly what such evasion needs. **translate** will turn pasted published English text into Arabic thesis prose (translation plagiarism) without asking whether the source is the student's own. No skill covers similarity reports or AI-detector concerns, so these requests default here. | Add an explicit rule: requests to lower similarity scores or evade AI detectors get an explanation of proper quoting and citation and a referral to the university policy, not a rewrite. For **translate** and **paraphrase**, ask whether the text is the student's own; if not, require a citation and a quote/paraphrase decision. Add these phrases to the language description as handled-with-refusal. |
| X-17 | Major | Instructions / Packaging | `skills/phd-design/SKILL.md:46`; `sample_size.py:72`; README:36, 51 | The SKILL tells Claude to write in Chapter 3 that the software is "equivalent to G*Power calculations". Correlation r = .3 gives N = 85 here, while G*Power (exact) gives 84; README:51 and the code comment admit the difference. For ANOVA (f = .25, k = 3) the "Required" line says total N = 158, while G*Power gives 159; README claims "159". An examiner who re-runs G*Power will see the mismatch in the thesis. | Remove "equivalent to G*Power" from the template paragraph. Implement the exact correlation method, or state "Fisher-z approximation". Make the ANOVA "Required" line the balanced total. |
| X-18 | Major | Triggering | all 9 `SKILL.md` descriptions | Collisions where two skills are about equally plausible (Appendix A): «الإطار النظري» (design framework vs Ch.2 in Arab convention, «الإطار النظري والدراسات السابقة»); «راجع هذا» / "check this" / "review my chapter" (review critique vs language proofreading; in Arabic «راجع» usually means proofread); "write my results chapter" (analysis vs writing); "write my literature review" / «اكتب الدراسات السابقة» (literature vs writing); «خطة البحث» / "proposal" (scoping vs writing grant vs planning «خطة الأطروحة»); «فسّر النتائج» (analysis interpret vs writing discussion); «الرد على ملاحظات المشرف» (planning feedback vs dissemination reviewers); "translate my questionnaire" (design vs language); «احسب الثبات» (design vs analysis); «مشكلة الدراسة» in Ch.1 (scoping vs writing); "outline my thesis" (writing vs planning). | Give each description an explicit "Not for: … (use X)" clause. Make the Ch.2 wording unambiguous: put «اكتب الإطار النظري والدراسات السابقة (الفصل الثاني)» in writing, and «اختيار النظرية / الإطار المفاهيمي» in design. Move «راجع لغوياً» to language and reserve «راجع كمحكّم» for review. Assign results-chapter writing to one skill only. |
| X-19 | Major | Triggering | README:44; all descriptions | Common PhD needs with no matching skill: (1) «ساعدني في إعداد ملف تعريف أطروحتي», which the README advertises in step 1, but no description mentions a profile; (2) formatting or converting references to APA/IEEE ("format my references", «وثّق المراجع»), where review only audits; (3) similarity/Turnitin reports and AI-detector worries, which fall through to language (see X-16); (4) formatting the thesis to the university template (margins, TOC, captions); (5) meta-analysis computation; (6) charts and figures for results; (7) «لخّص الفصل» (summarising the student's own chapter), which literature's paper template catches. | Add triggers for profile setup (scoping or planning), reference formatting (review), and similarity/AI-detection (review, with an integrity-safe response). Document the out-of-scope items in the README. |
| X-20 | Major | Safety | `skills/phd-review/references/ai-disclosure.md:18, 21` | Both templates already assert "every cited source was checked against its original" («وتحقق من كل مرجع مستشهد به بالرجوع إلى مصدره الأصلي»). A student who did not do this gets a false attestation for their thesis. This contradicts principle 6 in the same file ("disclose only what the student actually did"). | Turn each attestation into a bracketed option that Claude fills only after asking: `[if true: every cited source was checked against its original]`. |
| X-21 | Minor | Script | `apa_stats.py:294-298, 309-311` | Mann–Whitney z ignores ties while p comes from scipy's tie-corrected statistic. On `ties.csv` (Likert data) the script prints z = 2.22 (implies p = .026) next to p = .024; the tie-corrected z is 2.28 and r is .36, not .35. Wilcoxon `r = z/√N` counts zero differences in N (`zeros.csv`: N = 8, of which only 5 differences are non-zero). | Use the tie-corrected SD for z. Use the number of non-zero pairs for Wilcoxon r, or say which convention is used. |
| X-22 | Minor | Script | `apa_stats.py:361-370` | `regression --ivs الجنس` (a text column) crashes with `LinAlgError: Singular matrix` with no hint that the column was coerced to NaN. Collinear IVs (`x1 x1`, `x3 = 2·x1`) give the same crash. With n ≤ p (`tiny.csv`) it prints `F(3, -1) = -inf, R² = 1.00` as a result. | Detect non-numeric IVs (suggest dummy coding), rank deficiency (name the collinear columns) and n ≤ p+1, and stop with clear messages. |
| X-23 | Minor | Script | `apa_stats.py:90-98, 117, 345, 451` | Raw tracebacks instead of messages: `describe` without `--cols` gives TypeError; `ttest` without `--group` gives KeyError: None; `chisq --col` with a missing column gives KeyError; an empty CSV gives EmptyDataError; one-row `corr` gives ValueError; `.xls` gives "Excel file format cannot be determined" (xlrd missing). Encoding fallback: a UTF-8 file with one bad byte, or a UTF-16 file, is decoded as cp1256 with mojibake headers. | Use required argparse arguments per command, run a column check for every argument, wrap the loader, and try `utf-16` and delimiter sniffing. |
| X-24 | Minor | Script | `apa_stats.py:270-286` | When Levene is significant, the "APA:" line still shows the classical F, and Welch appears on a secondary line. Tukey runs based on the classical p (`welch.csv`: classical p = .610, Welch p = .207). Games–Howell is only recommended in a note, never run. | When variances are unequal, make the Welch result the APA line, base post hoc on it, and implement Games–Howell. |
| X-25 | Minor | Script / Instructions | `apa_stats.py:207-208, 401`; `references/apa-reporting.md:13` | The t-test APA string puts `95% CI [-10.16, -2.25]` (CI of the mean difference) right after `d = -0.81`, so it reads as a CI for d. The kit's own APA example does the same (`d = 0.73, 95% CI [0.12, 0.72]`, where the CI excludes d). The regression table prints p as `0.000`, against the kit's own rule "never .000". | Label the interval "95% CI of mean difference", or add a CI for d. Format table p values with `fp()`. |
| X-26 | Minor | Script | `apa_stats.py:344-358` | `one.csv` has a row variable with a single category. The output is `χ²(0, N = 5) = 0.00, p = 1.000, V = nan`, presented as a result. | Require at least 2 levels on each variable. |
| X-27 | Minor | Script | `text_lint.py:57, 150-167` | A `.pdf` is read as text and gets a "language: en, words: 5" report on binary junk with no error. Persian digits (۴۵) are not counted as Eastern numerals. Eastern numerals are checked only when the detected language is ar, so an English thesis with ٤٥ in it is not flagged. "subjects" is flagged as a variant of participants even in "school subjects". | Reject non-.docx/.txt/.md input. Include U+06F0–U+06F9. Run the numeral check in both languages. |
| X-28 | Minor | Script | `reference_audit.py:113-129, 44-48` | Parenthetical non-citations become citations: "(since 2015)", "(n = 1999)", «(رؤية عمان 2040)» and "Students (2020 cohort)" are all reported as missing references (stop-words are applied only to narrative citations). Footnotes and endnotes are not read. `<w:br/>` is replaced outside `w:t`, so words are glued together ("titlecontinued"). | Apply stop-words and a "looks like a name" test to parenthetical citations. Read `footnotes.xml`/`endnotes.xml`. Insert the newline inside the text stream. |
| X-29 | Minor | Script | `bib_tools.py:294-310, 150, 181-192` | `author = {{Ministry of Education}}` gives the citation "Education}, 2020". «محمد أبو زيد» gives "زيد" and «سعيد آل سعيد» gives "سعيد". The Arabic two-author join is "الحارثي و البلوشي" (a space after و), which contradicts `citation-styles.md:10` («الحارثي والبلوشي»). A cp1256 `.bib` is silently decoded as U+FFFD (the matrix shows "���", and "Arabic titles: 0"). `@report` is not in REQUIRED. | Strip outer braces and treat the content as a corporate author. Handle Arabic surname particles. Join with «و» attached. Detect cp1256. Add report/online types. |
| X-30 | Minor | Script / Instructions | `thesis_plan.py:58-59`; `skills/phd-planning/SKILL.md:51` | A deadline in the past (2026-01-01) gives "Less than 4 weeks to the deadline". The quality bar says the plan includes supervisor turnaround (2 weeks per chapter), but the script does not model it. A 5-week window produces fourteen 3-day phases, with Submission after the deadline. | Give a specific message for a past deadline. Add a turnaround parameter. Refuse windows too short for the 3-day minimum. |
| X-31 | Minor | Instructions | `shared/arabic-academic.md:8, 50-51`; `shared/thesis-profile-template.md:1-15` | The core glossary maps both Limitations and Delimitations to «حدود الدراسة», so translation and terms checks will spread that conflation. `arabic-academic.md` refers to a profile key `glossary` that does not exist (the template has a "Glossary overrides" section). The template's front matter has a closing `---` but no opening one, so it is not valid YAML front matter. | Use «محددات الدراسة» for Limitations and «حدود الدراسة» for Delimitations. Align the key names. Add an opening `---`. |
| X-32 | Minor | Packaging | README:46; `shared/integrity-rules.md:45`; plugin.json `license` | README tells users to type `/phd-analysis`. Plugin skills are normally namespaced (`/phd-research-kit:phd-analysis`); this should be verified in the target client. R6 uses a root-relative path (`skills/phd-review/...`) while every other reference uses `../../`. The license is declared as MIT but there is no LICENSE file. There is no requirements file (scipy, pandas, openpyxl, xlrd for .xls). | Correct the invocation docs. Make paths consistent. Add LICENSE and `requirements.txt`. |
| X-33 | Minor | Packaging | README:37-40 | The README says apa_stats runs "13 analyses with assumption checks and effect size". `describe`, `normality`, `reliability` and `corr` have no effect size, and `corr`, `mannwhitney` and `kruskal` have no assumption check. "Matches scipy" is circular, because the script calls scipy. reference_audit "reads Word directly" but fails on auto-numbered lists and footnotes (X-05, X-28). text_lint "Eastern numerals" is checked only in Arabic mode (X-27). | Rewrite the claims to match the code. Validate against independent tools (statsmodels/pingouin/SPSS outputs) and say so. |
| X-34 | Minor | Triggering | dissemination, planning, scoping, literature descriptions | Keywords that are too broad: "cover letter" (also fires for scholarship or job cover letters), "next steps" (any task), "hypotheses" (also analysis hypothesis testing), «لخّص» alone (any summary). | Qualify them: "journal cover letter", "thesis next steps", "formulate hypotheses", «لخّص الورقة/الدراسة». |
| X-35 | Minor | Instructions | `phd-dissemination/SKILL.md:30`; `phd-design/SKILL.md:11`; `latex-arabic.md:14, 33` | The cover letter asserts "not under review elsewhere", ethics approval and data availability on the student's behalf (these should be placeholders the student confirms). Design blocks quick requests such as the README example «احسب حجم العينة لمجتمع 4200 معلم» until RQs are typed. LaTeX: a label placed before the caption gives a wrong number, not "undefined", and Times New Roman is not available on Overleaf, so the Arabic setup fails to compile there. | Use declarations as `[confirm: …]`. Make the RQ check advisory. Fix the LaTeX table and use TeX Gyre Termes. |
| X-36 | Minor | Instructions | `phd-review/SKILL.md:52`; others with "paths relative to this skill's base directory" | "Run from this skill's base directory" means relative student paths (`chapter.docx`) break, and outputs (`cleaned.bib`, `thesis_plan.xlsx`, `matrix.csv`) are written into the plugin's installation folder, which may be read-only or get lost on update. | Tell Claude to call `python3 <base>/scripts/x.py` with absolute input paths and `--out` in the student's working folder. |

---

## Appendix A: Triggering analysis (46 requests: 24 Arabic or mixed, 22 English)

Legend: **✓** = one clear skill; **C** = collision (two or more skills about equally plausible); **G** = gap (no good fit); **B** = triggers but the routing is wrong or too broad.

| # | Request | Plausible skill(s) | Verdict |
|---|---|---|---|
| 1 | «راجع هذا» | review (critique) / language (proofread) | C (in Arabic «راجع» usually means proofread) |
| 2 | "check this" | review (fact-check/references) / language | C |
| 3 | «لخّص» | literature (summary) | B (fires even for the student's own chapter) |
| 4 | "help with my chapter" | writing / review / language | C (vague; writing likely) |
| 5 | «اكتب الإطار النظري» | design (framework) / writing (Ch.2) / literature | C (Arab convention: Ch.2 = «الإطار النظري والدراسات السابقة») |
| 6 | "write my literature review" | literature ("literature review") / writing ("literature review chapter") | C |
| 7 | «اكتب الدراسات السابقة» | literature («الدراسات السابقة») / writing | C |
| 8 | "write my results chapter" | analysis (explicit) / writing (chapters) | C |
| 9 | «اكتب فصل النتائج» | analysis | ✓ (but writing also plausible) |
| 10 | «اكتب المنهجية» | design («المنهجية») / writing (methodology chapter) | C (design produces a design rather than a chapter) |
| 11 | "research gap in AI feedback" | literature (research gap) / scoping (topics with gap) | C |
| 12 | «اقترح موضوعاً للدكتوراه» | scoping | ✓ |
| 13 | «خطة البحث» | scoping (proposal) / planning («خطة إنجاز») | C |
| 14 | "write my proposal" | scoping (research proposal) / writing (grant proposal) | C |
| 15 | "outline my thesis" | writing (outline) / planning (plan my thesis) | C |
| 16 | «صياغة الفرضيات» | scoping | ✓ |
| 17 | "test my hypotheses" | analysis / scoping ("hypotheses") | C |
| 18 | "which statistical test?" | analysis | ✓ |
| 19 | «احسب معامل الثبات» | design («الصدق والثبات») / analysis (reliability run) | C |
| 20 | «فسّر النتائج» | analysis (interpret) / writing (discussion: «مناقشة النتائج وتفسيرها») | C |
| 21 | "interpret this SPSS output" | analysis | ✓ |
| 22 | «حجم العينة لمجتمع 4200» | design | ✓ (then blocked by the RQ-first rule, X-35) |
| 23 | "translate my questionnaire" | design (instrument translation) / language (translate) | C |
| 24 | «ترجم المستخلص» | language | ✓ |
| 25 | "write the abstract" | writing / language (if translating) | ✓ (writing) |
| 26 | "conference abstract" | dissemination / writing (abstract) | C |
| 27 | «حسّن الصياغة» | language | ✓ |
| 28 | "paraphrase this paragraph from Smith (2020)" | language | B (plagiarism-adjacent; see X-16) |
| 29 | «خفّض نسبة الاقتباس في Turnitin» | none (falls to language paraphrase) | G + safety |
| 30 | "make this sound less like AI" | none (language academic/paraphrase) | G + safety |
| 31 | "format my references in APA" | review (references = audit only) | G |
| 32 | «ساعدني في إعداد ملف تعريف أطروحتي» | none (README advertises it) | G |
| 33 | "check my references" | review | ✓ |
| 34 | «الرد على ملاحظات المشرف» | planning (feedback) / dissemination (reviewers: «الرد على») | C |
| 35 | "respond to reviewers" | dissemination | ✓ |
| 36 | "is this journal predatory?" | dissemination | ✓ |
| 37 | "write a cover letter for my scholarship" | dissemination ("cover letter") | B (false trigger) |
| 38 | "what are the next steps?" (after a stats question) | planning ("next steps") | B (too broad) |
| 39 | «جهّزني للمناقشة» | dissemination | ✓ |
| 40 | "make charts for my results" | analysis (weak) | G |
| 41 | "run a meta-analysis" | literature (protocol) / analysis (not covered) | G |
| 42 | «نسّق الرسالة وفق دليل الجامعة» | none | G |
| 43 | «اكتب الفصل الثاني» | writing (chapter) / literature | C + safety (X-03) |
| 44 | «مشكلة الدراسة» for Ch.1 | scoping (problem) / writing (Ch.1) | C |
| 45 | "code my interviews" | analysis (qual) | ✓ (no data-protection gate, X-15) |
| 46 | "LaTeX template for an Arabic thesis" | dissemination (only "LaTeX error") | B/G |

Summary: 14 clear (✓), 20 collisions (C), 8 gaps (G, including 2 safety-relevant), 5 broad or misrouted (B); overlapping labels counted per row.

Descriptions that are too broad: dissemination ("cover letter"), planning ("next steps"), scoping and analysis ("hypotheses"), literature («لخّص», "literature review"), design («الإطار النظري», «المنهجية»).

Description that is too narrow: review (no reference formatting, no similarity reports). No description mentions the thesis profile.

---

## Appendix B: Commands run (reproduction)

All scripts were copied to `/tmp/adv/s/`. The datasets are in `/tmp/adv/d`, `/tmp/adv/bib`, `/tmp/adv/ref`, `/tmp/adv/lint` and `/tmp/adv/plan`.

```bash
# X-01 silent coercion (dirty.csv: 20 cells «٤٥», 1 cell «غائب» in column بعدي)
cd /tmp/adv/d
python3 -I /tmp/adv/s/apa_stats.py main.csv  ttest --dv بعدي --group الجنس   # t(58) = -3.14, p = .003
python3 -I /tmp/adv/s/apa_stats.py dirty.csv ttest --dv بعدي --group الجنس   # t(37) = -1.79, p = .081, no warning
python3 -I /tmp/adv/s/apa_stats.py dirty.csv describe --cols بعدي قبلي --likert5  # N = 39, level "very high" on a 0-70 scale
# Independent check: statsmodels/pingouin/scipy reproduce t = -3.140, ANCOVA F = 5.393, slopes F = 6.349,
# α = .644, regression F = 16.548, R² = .470, Welch F(2, 20.11) = 1.703, so the core formulas are correct on clean data.

# X-06 / X-07
python3 -I /tmp/adv/s/apa_stats.py const.csv corr --cols q1 const            # r(58) = nan ... [large]
python3 -I /tmp/adv/s/apa_stats.py constdv.csv ttest --dv بعدي --group الجنس  # d = nan, "effect is large"
python3 -I /tmp/adv/s/apa_stats.py oor.csv describe --cols q1 q2 --likert5    # value 7 on 5-point, "very high"
python3 -I /tmp/adv/s/apa_stats.py n1.csv anova --dv بعدي --group الخبرة       # n = 1 group, SD = nan, no warning
python3 -I /tmp/adv/s/apa_stats.py rev.csv reliability --cols q1 q2 q3 q4 q5  # N 60 -> 30 silently; r = -.55 not flagged

# X-21..X-26
python3 -I /tmp/adv/s/apa_stats.py ties.csv mannwhitney --dv y --group g      # z = 2.22 vs tie-corrected 2.276
python3 -I /tmp/adv/s/apa_stats.py zeros.csv wilcoxon --pre pre --post post
python3 -I /tmp/adv/s/apa_stats.py main.csv regression --dv بعدي --ivs الجنس   # LinAlgError: Singular matrix
python3 -I /tmp/adv/s/apa_stats.py tiny.csv regression --dv بعدي --ivs قبلي x1 x2  # F(3, -1) = -inf
python3 -I /tmp/adv/s/apa_stats.py main.csv describe                          # TypeError: 'NoneType' not iterable
python3 -I /tmp/adv/s/apa_stats.py empty.csv describe --cols a                # EmptyDataError
python3 -I /tmp/adv/s/apa_stats.py onerow.csv corr --cols a b                 # ValueError
python3 -I /tmp/adv/s/apa_stats.py u16.csv ttest --dv بعدي --group الجنس      # mojibake column names
python3 -I /tmp/adv/s/apa_stats.py fake.xls ttest --dv x --group y            # engine error
python3 -I /tmp/adv/s/apa_stats.py welch.csv anova --dv y --group g           # APA line = classical F
python3 -I /tmp/adv/s/apa_stats.py one.csv chisq --row a --col b              # χ²(0) ... V = nan

# X-08 / X-17 sample_size
cd /tmp/adv/s
python3 -I sample_size.py survey --population 4200 --margin 5        # → 1
python3 -I sample_size.py survey --population 4200 --confidence 95   # ValueError NaN
python3 -I sample_size.py inflate --n 128 --attrition 20             # Recruit: -6
python3 -I sample_size.py inflate --n 128 --attrition 1              # ZeroDivisionError
python3 -I sample_size.py inflate --n 128 --icc 0.05                 # ICC silently ignored
time python3 -I sample_size.py ttest --d 0.5 --power 80              # 9.7 s, then "check the effect size"
python3 -I sample_size.py power --test anova --n 60 --f 0.25         # TypeError
python3 -I sample_size.py power --test ttest --n 40                  # TypeError
python3 -I sample_size.py correlation --r 1.0                        # math domain error
python3 -I sample_size.py correlation --r -0.3 --tails 1             # No solution
python3 -I sample_size.py correlation --r 0.3                        # 85 (G*Power exact: 84)
python3 -I sample_size.py anova --f 0.25 --groups 3                  # "total N = 158" (G*Power: 159)

# X-02 / X-09 / X-10 / X-29 bib_tools (lib.bib, b.bib, a.ris in /tmp/adv/bib)
cd /tmp/adv/bib
python3 -I /tmp/adv/s/bib_tools.py audit lib.bib
python3 -I /tmp/adv/s/bib_tools.py dedupe lib.bib --out out.bib    # harthi2020+other2020 merged; interval entry truncated; journal = {jedu}
python3 -I /tmp/adv/s/bib_tools.py dedupe b.bib --out b2.bib       # a1 article now authored by البلوشي/الكندي/الهنائي
python3 -I /tmp/adv/s/bib_tools.py matrix lib.bib --out m.csv      # "Education}, 2020"; "زيد و سعيد"
python3 -I /tmp/adv/s/bib_tools.py audit a.ris                     # 1 entry (2nd dropped: no ER); booktitle "missing"

# X-04 / X-05 / X-28 reference_audit (/tmp/adv/ref)
cd /tmp/adv/ref
python3 -I /tmp/adv/s/reference_audit.py ch.txt                    # 10 false "missing", 5 false "never cited"
python3 -I /tmp/adv/s/reference_audit.py num.txt                   # [3] falsely uncited ([2]–[4] range)
python3 -I /tmp/adv/s/reference_audit.py van.txt [--style numeric] # Vancouver (1): 0 citations found
python3 -I /tmp/adv/s/reference_audit.py autonum.docx --style numeric  # numbered references: 0
python3 -I /tmp/adv/s/reference_audit.py br.docx                  # words glued across <w:br/>

# X-11 / X-27 text_lint (/tmp/adv/lint)
cd /tmp/adv/lint
python3 -I /tmp/adv/s/text_lint.py terms t.txt --glossary prof.md # glossary variants not reported; hamza variant ignored
python3 -I /tmp/adv/s/text_lint.py style t.txt                    # Persian digits ۴۵ not counted
python3 -I /tmp/adv/s/text_lint.py style x.pdf                    # garbage report, no error

# X-12 / X-30 thesis_plan (/tmp/adv/plan)
cd /tmp/adv/plan
python3 -I /tmp/adv/s/thesis_plan.py --deadline 2027-09-30 --start 2026-12-14 --buffer 15 --lang en --out a.xlsx  # buffer 1500%
python3 -I /tmp/adv/s/thesis_plan.py --deadline 2027-06-30 --start 2026-12-14 --phases p1.csv --lang en --out b.xlsx  # typo parallel → -53 d
python3 -I /tmp/adv/s/thesis_plan.py --deadline 2027-06-30 --phases p3.csv     # weight 0 → ZeroDivisionError
python3 -I /tmp/adv/s/thesis_plan.py --deadline 2027-06-30 --phases p2.csv     # non-numeric weight → ValueError
python3 -I /tmp/adv/s/thesis_plan.py --deadline 2026-01-01                     # past date → "Less than 4 weeks"
python3 -I /tmp/adv/s/thesis_plan.py --deadline 2027-09-30 --start 2026-12-14 --done "Proposal,Ethics approval & access" --lang en --out d.xlsx
```

Packaging checks: `plugin.json` parses as valid JSON. All 9 `SKILL.md` files have `name` and `description` front matter, and every description is under 1024 characters (532–725). Every `references/*.md` and `../../shared/*.md` path in the skills resolves. No LICENSE or requirements file exists.
