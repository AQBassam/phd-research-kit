# Pre-Submission Integrity Gate — فحص النزاهة قبل التسليم

Run before the student submits a chapter to the supervisor, the full thesis to the examiners, or a paper to a
journal. Its purpose is to catch the failures that are expensive late and cheap early. It is a checklist, not a
grade: report each item as **Pass — اجتاز**, **Fix — يحتاج إصلاحاً** (with locations) or **Not checked — لم يُفحص**
(with the reason). Never report Pass for an item that was not actually checked.

## The gate

| # | Item | How to check | Tool |
|---|---|---|---|
| G1 | **Every number traces to an output.** Each statistic in the text matches the analysis output (SPSS/JASP/R file, the kit's analysis log) | Ask for the outputs; compare value, df, sample size, decimals. A number with no output behind it is a Fix | `phd-analysis` log, reading |
| G2 | **The method describes what was done.** Sample size, instrument version, procedure dates, exclusions and analysis match the data and the approved protocol; deviations are reported | Compare Chapter 3 with the data file, the ethics approval and the profile | reading, `thesis-profile.md` |
| G3 | **Surprising results were double-checked.** Very large effects, perfect reliability, results that reverse the literature: data entry, reverse-coded items, coding of groups, missing values | Rerun the key analysis or inspect the data | `phd-analysis` `inspect` |
| G4 | **Every cited work exists.** No placeholders, no references that cannot be found | Reference audit, then the existence check: every entry looked up by DOI, then title (Crossref, OpenAlex, Semantic Scholar). Pass = every entry VERIFIED, or METADATA_MISMATCH corrected from the source, or UNCONFIRMED / NOT_FOUND confirmed by the student with a locator (library record, journal page). UNREACHABLE = Not checked | `reference_audit.py`, `ref_exists.py`, web search |
| G5 | **Claims match their sources.** Risk-stratified fact-check of high-impact claims plus a sentinel sample | `fact-check-protocol.md` §4 | fact-check mode |
| G6 | **Claim strength matches the design.** No causal wording from a correlational or descriptive design, no "proves", «دال» only next to a reported test | `text_lint.py claims --design <design>` and reading | `text_lint.py claims` |
| G7 | **Tables and figures are numbered and cited correctly.** No gaps or duplicates, every table/figure is mentioned in the text, every mention has a caption | `text_lint.py xref` | `text_lint.py xref` |
| G8 | **Terms are consistent.** One term per concept across chapters | `text_lint.py terms --glossary` | `text_lint.py terms` |
| G9 | **Participant data is protected.** No names, schools or identifying combinations in quotations, tables or appendices (R3) | Search quotations and appendices | reading |
| G10 | **AI use is disclosed as the policy requires**, and the statement matches the AI-use log | Compare the statement with `ai-use-log.md` | disclosure mode |
| G11 | **Blind version is blind** (journal submissions with double-blind review) | `blind_check.py` | phd-dissemination |

## Frame-lock question

After the list, ask the student one question, and record the answer in the report:

> «ما النتيجة التي لو ظهرت لغيّرت استنتاجك الرئيس؟ وهل بحثت عنها؟»
> "What result would have changed your main conclusion, and did you look for it?"

A study can pass every item above and still be locked into its first framing: alternative explanations never
tested, a subgroup that reverses the pattern, a disconfirming study left out of the review. The question does not
have a pass mark; its purpose is to make the student look.

## Report

Lead with the count: "Integrity gate: 8 pass, 2 fix, 1 not checked." Then the Fix items, most serious first
(G1–G5 before G6–G11), each with location and the concrete fix. Then the Not checked items and what the student
must supply to check them. Do not soften a G1, G4 or G5 failure: these are the failures examiners and journals treat
as integrity problems.

*The gate adapts ideas from the integrity checks in Academic Research Skills (Cheng-I Wu, CC BY-NC 4.0) and from
aipoch medical-research-skills (MIT), rewritten for theses; no text was copied. See `ATTRIBUTIONS.md`.*
