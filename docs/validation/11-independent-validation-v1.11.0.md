# Independent validation of 1.11.0 — `thesis_format.py` and the SQU profile (BA-, BB-, BC-xx findings)

Three rounds by a fresh validator (Opus) working from a clean unzip with Word-style files. Round 1 verdict: **not ready**
(3 Critical, 10 Major, 10 Minor). Round 2: not ready, close (14 new). Round 3: **accept with conditions** (BC-01 to BC-03).

## Resolution (builder's note, not part of the reports)

- **BA-01 … BA-23** (round 1): fixed in the rewrite of `thesis_format.py`, each with a `BA-xx` regression case in `tests/run_all.py`.
  BA-23 (labels and a document reference) is closed by this file and by renaming the labels to 1.11.0.
- **BB-01 … BB-13** (round 2): fixed; regression cases `BB-01 … BB-12`. BB-09 and BB-12 were re-checked in round 3 as partly
  fixed: a Heading 2 followed by nine short lines can still give REVIEW, and «مشكلة الدراسة وأهميتها» has no chapter role in the
  SQU profile (declared limit: the report says the wording may differ). BB-14 is this file.
- **BC-01 … BC-04, BC-06** (round 3): fixed after the verdict; regression cases `BC-01 … BC-06`. The chapter search now stops at the
  last references heading or the first appendix; a heading keeps two roles only when a conjunction stands between their words.
  **BC-05** (chapter titles typed in bold Normal text and ending with a period are rejected) is left as a declared limit: the
  report says «لم أجد عنوان فصل» and asks for Word heading styles.
- The fixes after round 3 were verified by the builder's regression cases and by the full suite, not by a fourth independent round
  (the validator said re-checking the three repros was enough).

---

# Round 1 report (unedited)

# Independent validation — thesis-format (thesis_format.py 1.11.0)

Validator: fresh subagent, did not build the feature. Target: clean unzip at `...\scratchpad\val\kit`.
All inputs and builders are in `C:\Users\Bassam Abu Qusaidah\AppData\Local\Temp\claude\s\468966728667\scratchpad\val\work\`.
- `build.py`: builds a realistic Arabic thesis from **python-docx 1.2.0's default template**: real styles, theme fonts in docDefaults,
  Heading 1 / Title / TOC Heading, two sections (arabicAbjad then decimal), PAGE field in footers, a real TOC field (`TOC \o "1-3" \h \z \u`)
  with hyperlinks + PAGEREF in `toc 1` style, A4 with margins 2.5/3.75/right 4/left 2.5, and Normal style set to Simplified Arabic 14, 1.5 lines.
- `run.sh FILE ARGS…` runs `python -I thesis_format.py`, then prints the exit code and whether the input's SHA-256 is unchanged.
- Each `b_*.py` builds one group of inputs (run with `python -W ignore b_x.py` inside `work\`).

**Verdict: NOT READY.** 3 Critical, 10 Major, 10 Minor.

The worst problem: on a file made the way Word makes it, the body font and line spacing are read from the wrong place, so the result can be a false PASS.
Word never writes `<w:pStyle w:val="Normal"/>` on Normal paragraphs, and the script then skips the Normal style entirely (BA-01).
The kit's own 28 tests use hand-written XML and never exercise this, which matches the "synthetic files only" limit declared in the CHANGELOG.

---

## Critical

### BA-01: The default paragraph style (Normal) is ignored for paragraphs without `w:pStyle`. Font and spacing get a false PASS, or a false FAIL/REVIEW on every realistic file.
`Doc._para` builds the style chain only from an explicit `pStyle` (`chain = self._style_chain(sid)`, where sid is None → `[]`). Word omits pStyle for Normal paragraphs, and python-docx removes it as well. So `_rpr` and `_spacing` jump straight from the run to `docDefaults`.
- **Baseline realistic file** (`good.docx`, Normal = Simplified Arabic 14, line 360 auto):
  `./run.sh good.docx --profile squ --degree masters --lang ar` → `FAIL [line spacing] التباعد الغالب 1.15` and `REVIEW [body font] theme:minorBidi حجم 11.0`.
  Expected PASS/PASS. The values come from docDefaults (276 / minorBidi / sz 22).
- **False PASS** (`b_falsepass.py` → `falsepass_normal.docx`): docDefaults hold Simplified Arabic 14 with line 360, while the Normal style (what Word actually displays) holds Arial 12 single-spaced:
  ```python
  # docDefaults rFonts ascii/hAnsi/cs = "Simplified Arabic", sz/szCs = 28, spacing line = 360
  # Normal style: rFonts ascii/hAnsi/cs = "Arial", sz/szCs = 24, spacing line = 240 lineRule auto
  ```
  Output: `PASS [body font] Simplified Arabic حجم 14.0 (100%)` and `PASS [line spacing] 1.5`. Expected FAIL on both.
- Control: when I inserted `<w:pStyle w:val="Normal"/>` explicitly (`b_font2.py` → `f2_ctl.docx`), both rules PASS correctly. This confirms the cause.
- Fix hint: when sid is None, use the style that has `w:default="1"` and `w:type="paragraph"`. Character styles have the same gap: the default character style is also ignored.

### BA-02: A typed TOC (dot leaders, no tab) or a TOC field without `toc N` styles is read as real pages and chapters. Result: false PASS on required pages and chapters, and the word count collapses.
The TOC detector needs a `toc N` style, a `PAGEREF`, or "tab + ≤6 characters" at the end of the line. A TOC typed as `الإقرار ........................ 5` has none of these. So does a TOC field with `\n` whose lines are in Normal style.
- Build: `b_toc2.py` (the declaration heading is removed from the body but still listed in the TOC) and `b_toc3.py` (the discussion-chapter heading is removed from the body but still in the TOC).
  ```python
  build.build(p, toc="dots")   # TOC lines typed as f"{entry} ........................ {page}"
  # then delete the body heading «الإقرار» (or «الفصل الخامس: …») with python-docx
  ```
- `./run.sh toc2_dots.docx --profile squ --degree masters --lang ar` → `PASS [front: declaration] موجودة: الإقرار`, although the page is missing. Same result for `toc2_nopages.docx`.
- `./run.sh toc3_dots.docx …` → `PASS [chapter: discussion] فصل موجود`, although the chapter is missing. Also `FAIL [word count] 35 كلمة في المتن`, because counting starts at the TOC line «الفصل الأول…» and stops at the TOC line «المراجع». The real body holds about 30,900 words.
- The CHANGELOG says "table-of-contents lines never counted as chapters". That is false for these TOCs. Hand-typed TOCs with dot leaders are common in Arabic theses.

### BA-03: A theme font set on the run is masked by an explicit font in a style. Result: false PASS on the body font.
`_rpr.first("rFonts","cs")` searches every layer for `w:cs` **before** it considers `w:cstheme`. In Word, a run's `w:cstheme` overrides an inherited `w:cs`, and a theme attribute beats an explicit font in the same element.
- Build `b_font2.py` → `f2_runtheme.docx`: body paragraphs in Normal style (cs = Simplified Arabic 14), with each run carrying `<w:rFonts w:cstheme="minorBidi"/>`. Word writes this after pasted text or after the user picks "Body (Complex Script)".
- `./run.sh f2_runtheme.docx --profile squ --degree masters --lang ar` → `PASS [body font] Simplified Arabic حجم 14.0 (98%)`.
  Expected REVIEW ("theme font") or FAIL, because Word displays the theme font. `f2_both.docx` (run has both `cstheme` and `cs`) gives the same false PASS.

## Major

### BA-04: Common Arabic and English chapter titles get the wrong role, or no role (profile patterns + CHAPTER_PRIORITY). Result: false FAILs.
Build `b_chapters.py` → `ch_common.docx` with chapters «الفصل الأول: مقدمة الدراسة وخلفيتها», «الفصل الثاني: الإطار النظري والدراسات السابقة», «الفصل الثالث: الطريقة والإجراءات», «الفصل الرابع: عرض النتائج ومناقشتها» and «الفصل الخامس: الخلاصة والتوصيات».
Output: `FAIL chapter: literature`, `FAIL chapter: method`, `FAIL chapter: discussion`, and `PASS chapter: framework` (optional).
Role assignment checked directly with the script's own `norm` and patterns:

| Heading | Assigned | Problem |
|---|---|---|
| الفصل الرابع: الإطار النظري والدراسات السابقة | framework | priority puts optional framework before required literature → literature FAIL |
| الفصل الثالث: الطريقة والإجراءات / منهج الدراسة وإجراءاتها / إجراءات الدراسة | none | method patterns only `منهجيه|methodolog|research method` |
| Chapter 3: Method / Research Design and Methods | none | same |
| الفصل الخامس: عرض النتائج ومناقشتها / نتائج الدراسة ومناقشتها | results | «مناقشتها» ≠ «مناقشه» → discussion FAIL |
| Chapter 4: Findings and Discussion | discussion | → results FAIL (`ch_en.docx`) |
| الفصل الثاني: خلفية نظرية | intro | «خلفيه» is an intro pattern |
| الفصل السادس: ملخص النتائج والاستنتاجات | results | «استنتاجات» not a conclusion pattern |
| Chapter 6: Summary and Implications | none | |

A merged "results and discussion" chapter and a merged "framework and previous studies" chapter are very common layouts. Each heading gets one role only. As a result, one of two required chapters always FAILs.

### BA-05: Any short paragraph that starts with «الفصل» hijacks chapter detection, for example «الفصل الدراسي…»
In the strict pass, every non-table paragraph of 150 characters or fewer that begins with «الفصل» is a candidate. As soon as one matches, the style-based fallback is skipped.
Build `ch_semester.docx`: auto-numbered chapter headings (no «الفصل» in the text, number kept in numbering.xml), plus one body line in chapter 3: «الفصل الدراسي الثاني 2023/2024: نتائج الاختبار القبلي للمجموعتين».
Output: 5 chapters FAIL (intro, literature, method, discussion, conclusion); results "found" at that line; `FAIL word count 20,609` (real ≈ 30,900).
Without that line (`ch_autonum.docx`), everything PASSes. «الفصل الدراسي» is everyday wording in education theses.

### BA-06: The references pattern also matches «مراجعة…» (review)
`^(ال)?(قائمه )?(ال)?(مصادر|مراجع)` matches «مراجعه».
- `w_recommend.docx` (`b_words.py`) puts a recommendation bullet in the last chapter: «مراجعة مناهج العلوم في ضوء نتائج الدراسة.»
  The word count stops there: `FAIL 25,770` instead of 30,917, so the whole last chapter is dropped.
- `ch_adabiyat.docx`: the auto-numbered chapter «مراجعة الأدبيات» is excluded as a "references" heading in the fallback → `FAIL chapter: literature`.

### BA-07: In the fallback, sub-headings (Heading 2/3) take chapter roles
Build `ch_sub.docx`: auto-numbered chapter headings, with Heading 2 sections «منهجية الدراسة» and «نتائج الدراسات الاستطلاعية» inside chapter 1. Both are common.
Output: `FAIL chapter order … intro ← method ← results ← literature …`. The real order is correct. The fallback accepts any heading level. It should use outline level 0, or at least the top heading level in use.

### BA-08: Traceback on a Strict Open XML document, or on a document.xml with no body
`r_strict.docx` is good.docx with the namespace changed to `http://purl.oclc.org/ooxml/wordprocessingml/main`, which Word produces with "Save as Strict Open XML Document". `r_nobody.docx` has `<w:document/>`.
`./run.sh r_strict.docx --profile squ --degree masters` → `TypeError: 'NoneType' object is not iterable` (exit 1). Expected a clean `ERROR …` with exit 2, or Strict support.

### BA-09: Malformed or null profile fields crash the script, although the template promises NOT CHECKED
`_template.json._how_to_use` says that any field that is null, or a list that is empty, is reported as NOT CHECKED. Profiles built from squ.json (file names are in `work\`):

| profile change | result |
|---|---|
| `"chapters": null` or `"chapter_order": null` (pn_chapters/pn_chapter_order.json) | TypeError traceback |
| whole profile `null` / `[]` | AttributeError |
| every key null (pr_allnull) | TypeError |
| front_matter item without `patterns` | KeyError |
| pattern `"(unclosed"` | re.error traceback |
| `min_words.masters: "30000"`, margin `"2.5"`, `similarity_max_percent: "20"` | TypeError |
| `page_numbering.ar` without `front` | KeyError |

Non-UTF-8 profiles are handled cleanly (exit 2), and extra keys are ignored. `--list-profiles` would also crash on any profile without `id`/`name_ar`/`name_en` (`d['id']`); I found this by reading the code and did not run it, because that would mean adding a file to the kit folder. Students are invited to write their own profiles, so the script should validate the schema and report errors cleanly.

### BA-10: A logo, a text box or a layout table makes the lists of figures or tables "required"
`has_figures` is true for any `w:drawing`/`w:pict`, and `has_tables` for any `w:tbl`.
`p_logo.docx` (`b_page.py`) puts a 1×1 picture on the cover as a university logo; the thesis has no figures. Output: `FAIL [front: list_figures] لم أجد: فهرس الأشكال والملف فيه أشكال`.
The same happens with text boxes (`w_tb.docx`). Committee/signature pages laid out as tables trigger the list-of-tables rule in the same way (found by reading the code).

### BA-11: Text boxes are counted twice, because Word writes them as `mc:AlternateContent` (wps Choice + VML Fallback)
`p.iter(W+"t")` reads both copies.
Build `b_words2.py`: thirty 132-word text boxes added to `w_tb_base.docx` (24,581 words). The real total is 28,541 (< 30,000).
Output: `PASS [word count] 32,441`. This is a false PASS on a hard rule. I graded it Major rather than Critical only because it needs a lot of text-box text. Text-box text also lands in the anchoring paragraph's text, which can break heading matching.

### BA-12: False PASSes in page setup
- `p_nosect.docx` (all `sectPr` removed): `PASS page setup … مطابقة في 0 قسم`. Nothing was checked, and Word falls back to its own default page.
- `p_nopgsz.docx` (no `pgSz`): `PASS المقاس والهوامش مطابقة`. The size was never checked; Word's default is usually Letter.
- `p_guttertop.docx`: left 2.5, right 2.5, gutter 1.5 cm, with `w:gutterAtTop` in settings. The code adds the gutter to the **right** side (line 323), so the result is PASS. In Word the gutter is at the top: the top margin is 4.0 (should FAIL) and both sides are 2.5 (no binding margin, should FAIL).

### BA-13: Some invisible directional marks are not stripped
`HIDDEN` strips LRM/RLM/LRE…RLO/ZW*, but not U+061C ARABIC LETTER MARK or U+2066–U+2069 (LRI/RLI/FSI/PDI).
Build `ch_marks.docx` with headings «\u061cالفصل الثاني: الدراسات السابقة» and «\u2067الفصل الخامس: مناقشة النتائج\u2069».
Output: `FAIL chapter: literature` and `FAIL chapter: discussion`. In the same file, tatweel, diacritics, a leading RLM, NBSP and «الفصل ٤» were all handled correctly.

## Minor

- **BA-14** `pgMar w:top="2.5cm"` (universal measure, allowed in transitional OOXML) → `ValueError` traceback (`p_univ.docx`). A negative top (`-1418`, which Word reads as an "exact" 2.5 cm) → false FAIL «أعلى -2.5 سم» (`p_negtop.docx`).
- **BA-15** Page numbering: the order is never checked. `p_numinv.docx` (front section decimal, main section arabicAbjad) → PASS. A footer with only `NUMPAGES` → PASS "PAGE field" (`p_numpages.docx`), because the test is `"PAGE" in xml`. The same substring test passes on PAGEREF, or on the word "PAGE" in footer text. Footers that no section references are also counted.
- **BA-16** Abstract checks (`b_abs2.py` → `a_cite.docx`): «(العبري، 2020م)» and «الجدول رقم 3» are not detected → `PASS لا استشهادات ولا إشارات إلى جداول`. "(Paul & Elder, 2019, p. 4)" and "Table (3)" are not detected in English either. «العام الدراسي (2023/2024)» is flagged as a citation, which is a false REVIEW. Parity gives false REVIEWs for «٣٫٥» (Arabic decimal separator, split into 3 and 5) and for «1,200» against «1200».
- **BA-17** `--similarity -5` → `PASS` («-5.0%»). `nan`/`inf` are accepted (FAIL «nan%»). Values outside 0–100 should be rejected.
- **BA-18** Tracked moves: text in `w:moveFrom` is counted, so moved text is counted twice (once in moveFrom, once in moveTo). Tracked deletions (`w:delText`) are correctly not counted (`w_del.docx`: −5,280).
- **BA-19** A chapter heading typed with a tab, such as «الفصل الأول\tمقدمة», looks like a TOC line (tab + ≤6 letters) and is skipped → 5 chapters FAIL (`tabhead.docx`).
- **BA-20** `--skip-chapters` also turns off the word count, with the reason «لم أحدد بداية الفصول». The exempt programmes are exempt from the chapter structure, not from the word minimum.
- **BA-21** An empty document gives `PASS [text colour] الخط أسود في كل المتن` (`r_empty.docx`). A PASS on zero characters should be NOT CHECKED.
- **BA-22** `norm()` lower-cases whole regex patterns. In a profile, `\S \D \W \B` silently become `\s \d \w \b`, which changes their meaning. `--profile squ.json` fails while `--profile squ` works.
- **BA-23** Docs vs reality:
  - The CHANGELOG says "table-of-contents lines never counted as chapters". This is false (BA-02).
  - The CHANGELOG and README limits say that "unusual heading styles and table-of-contents fields are reported as REVIEW, not judged". This is false: unusual headings give FAIL (BA-04/05/07/19), and TOC fields are silently skipped (or counted, BA-02).
  - The README row's claims "يقرأ ولا يعدّل" and "28 حالة" are true: 28 `format` cases in `tests/run_all.py`.
  - `tests/run_all.py` labels the feature "1.9.0" (lines 53, 135, 1235), while the release is 1.11.0.
  - SKILL.md shows `python3 scripts/thesis_format.py …` with a relative path. `shared/integrity-rules.md` ("Running the kit's scripts") requires absolute paths.
  - SKILL.md says "Offer only the blank wording the profile's guide describes". The profile holds no wording, and the CHANGELOG says no guide text is reproduced, so this instruction points at nothing. Suggestion: state that Claude gives no wording at all for these pages, or only a bracketed placeholder.
  - The flags named in SKILL.md exist and behave as described.

## What held up (tried and could not break)
- **Read-only:** the input SHA-256 was identical after every run (about 80 runs). The code never opens a file for writing.
- **R10:** the similarity value is only echoed, never computed, and nothing talks to a detector.
- **R11:** no declaration or signature text is produced.
- **R9:** neither the profile nor `tests/make_format_docx.py` contains identifying data.
- Corrupt zip, PDF or OLE (.doc / encrypted docx) renamed to .docx, zip without document.xml, and a billion-laughs document.xml: all give a clean `ERROR` with exit 2. BZIP2-compressed members are read.
- A path with Arabic characters and spaces, a read-only file and an upper-case `.DOCX` all work.
- 50,000 extra paragraphs (4.4 MB document.xml): 2.6 s.
- The real TOC field (`toc 1` style, hyperlinks, PAGEREF) is excluded correctly, as are two-paragraph chapter headings («الفصل الأول» / title) and auto-numbered headings with no «الفصل».
- Diacritics, tatweel, NBSP, leading RLM and Arabic-Indic digits in headings are handled.
- Mirror margins, landscape pages and Letter size are detected. Similarity at exactly 20.0 gives PASS and 20.01 gives FAIL. An invalid `--degree` and missing arguments give argparse errors with no traceback.

## Profile consistency notes (squ.json, not judging correctness against the guide)
- The chapter patterns are too narrow for common titles (BA-04), and the references pattern is too broad («مراجعة», BA-06).
- The intro pattern «خلفيه» captures «خلفية نظرية» (a literature chapter). The conclusion pattern misses «استنتاجات» and «الخلاصة» when «التوصيات» is absent.
- The discussion pattern «مناقشه» misses «مناقشتها». No front-matter pattern matched ordinary body text in my tests (front-matter matching is limited to text before the first chapter).


---

# Round 2 report (unedited)

# Re-validation, round 2: thesis_format.py 1.11.0 (rebuilt kit at `...\scratchpad\val2\kit`)

**Verdict: NOT READY, but close.** 22 of the 23 round-1 findings are fixed and 1 is partly fixed. The new findings are 2 Critical, 5 Major and 7 Minor. All are narrower than in round 1, and each has a targeted fix.

Input files and builders are in `C:\Users\Bassam Abu Qusaidah\AppData\Local\Temp\claude\s\468966728667\scratchpad\val\work\`.
`run2.sh FILE ARGS` runs `python -I val2\kit\...\thesis_format.py` and reports the exit code and whether the input's SHA-256 is unchanged.
The hash was identical after every run (about 90 runs). Status prefixes below come from the report section each line appears in.
`A` means `--profile squ --degree masters --lang ar`.

## Part 1: round-1 findings

| ID | Status | Evidence (`./run2.sh FILE A`) |
|---|---|---|
| BA-01 | FIXED | `good.docx`: body font Simplified Arabic 14 (100%) and spacing 1.5, Summary 29 PASS / 0 FAIL. `falsepass_normal.docx`: FAIL "Arial حجم 12.0 … المطلوب Simplified Arabic 14" and FAIL "1.0 أسطر" |
| BA-02 | FIXED | `toc2_dots` and `toc2_nopages`: FAIL "لم أجد: الإقرار"; word count 30,917. `toc3_dots` and `toc3_nopages`: FAIL chapter: discussion; word count 30,912 |
| BA-03 | FIXED | `f2_runtheme` and `f2_both`: REVIEW "theme:minorBidi حجم 14.0" |
| BA-04 | FIXED for the reported titles (see BB-02, BB-03 and BB-12 for what remains) | `ch_common`: all 7 roles PASS. `ch_en`: results and discussion both PASS. Role table: «الطريقة والإجراءات» → method; «عرض النتائج ومناقشتها» → discussion + results; «الإطار النظري والدراسات السابقة» → framework + literature |
| BA-05 | FIXED | `ch_semester`: all chapters PASS, word count 30,913 |
| BA-06 | FIXED | `w_recommend`: 30,925. `ch_adabiyat`: literature PASS |
| BA-07 | FIXED for this layout (BB-04 is a variant) | `ch_sub`: no chapter-order FAIL |
| BA-08 | FIXED | `r_strict` and `r_nobody`: `ERROR: … no w:body … (Strict Open XML? …)`, exit 2 |
| BA-09 | FIXED | Bad regex, null profile, list profile, string numbers: clean `ERROR`, exit 2. `chapters: null`, `chapter_order: null` and all-null profiles run (NOT CHECKED). Small residue in BB-13 |
| BA-10 | FIXED | `p_logo` and `w_tb`: REVIEW "أشكال بلا عناوين مرقمة" instead of FAIL. A thesis with captions gives FAIL/PASS correctly (`t_compliant_tables`) |
| BA-11 | FIXED | `w_tb30`: 24,581 (text-box text is no longer counted) |
| BA-12 | FIXED | `p_nosect`: REVIEW "لا إعدادات صفحة". `p_nopgsz`: REVIEW "لم يُكتب المقاس". `p_guttertop`: FAIL "أعلى 4.0 … الجانبان 2.5 و2.5" |
| BA-13 | FIXED | `ch_marks`: all chapters PASS |
| BA-14 | FIXED | `p_univ` (2.5cm): PASS, no traceback. `p_negtop`: PASS |
| BA-15 | FIXED | `p_numinv`: REVIEW "ترتيب الأقسام معكوس". `p_numpages`: REVIEW "لا حقل PAGE" |
| BA-16 | FIXED | `a_cite`: both abstracts give REVIEW "استشهاد … وإشارة إلى جدول". `a_tricky`: year range no longer flagged; «٣٫٥» and «1,200» now agree (remaining differences are real) |
| BA-17 | FIXED | `-5`, `nan`, `inf` and `100.5` are refused by argparse. 20 gives PASS; 20.01 gives FAIL |
| BA-18 | FIXED | `w_move`: 25,637 (moveFrom text excluded) |
| BA-19 | FIXED | `tabhead`: all chapters PASS |
| BA-20 | FIXED | `good --skip-chapters`: REVIEW "30,917 … (تقدير؛ لا فصول محددة)" |
| BA-21 | FIXED | `r_empty`: NOT CHECKED text colour "لا نص في الملف" |
| BA-22 | FIXED | Patterns are no longer lower-cased. `--profile squ.json` works (28 PASS) |
| BA-23 | PARTIAL | Fixed: SKILL.md now gives an absolute-path command, the R11 wording, and a list of REVIEW causes; the CHANGELOG/README limits match behaviour; README "64 حالة … 36 منها" is true (64 `format` cases, 36 named BA-xx). Not fixed: `tests/run_all.py` still labels the feature "1.9.0" (lines 53 and 135). The CHANGELOG cites `docs/validation/11-independent-validation-v1.11.0.md`, which does not exist in this build |

## Part 2: new findings

The control file (`good.docx`, compliant Arabic thesis from the default template) gives 29/29 PASS.
`n_en_ok.docx` (compliant English thesis) gives all PASS except similarity NOT CHECKED (not supplied).
`t_compliant_tables.docx` (SEQ captions, lists of tables and figures as `TOC \c` fields) passes the list checks. Its only REVIEW is a front-matter order that my builder really did put out of order.

### BB-01 (Critical): an appendix heading can satisfy a missing required chapter, and the word count then runs through the references
In the style-based fallback, chapter candidates are searched across the whole document, so headings after the reference list are included.
Build (`b_r2d.py`): an auto-numbered thesis without a discussion chapter. After «المراجع», add a Heading 1 «ملحق (3): مناقشة المحكمين لأداة الدراسة» followed by body text.
```python
build.build("d_appendix.docx", chapters=["مقدمة الدراسة وخلفيتها","الدراسات السابقة","منهجية الدراسة وإجراءاتها","عرض نتائج الدراسة","الخاتمة والتوصيات والمقترحات"], after=appx)
```
Output:
- `PASS [chapter: discussion] فصل موجود`. This is a false PASS on a required chapter. A chapter-order FAIL does appear.
- `word count … ولم أجد قائمة المصادر فعدّدتُ حتى نهاية الملف`. The reference search starts after the last "chapter" (the appendix), so the references and appendices are counted.

Fix: stop the chapter search at the first references heading.

### BB-02 (Critical, lower likelihood): a secondary role of an earlier chapter satisfies a missing chapter
`found[r]` is the first heading with body text that carries role r, even when that heading's main role is another chapter.
`n_en_methods_missing.docx` has «Chapter 2: Literature on Teaching Methods» (`\bmethods?\b` matches) and **no methodology chapter**.
Output: `PASS chapter: method`, with no chapter-order FAIL (literature and method share the same index).

### BB-03 (Major): the same cause gives false chapter-order FAILs on compliant theses
- `n_en_summary.docx` («Chapter 2: Summary of Related Literature» → literature + conclusion, through `summary`): `FAIL [chapter order] … literature ← conclusion ← method …`
- `n_ar_munaqasha.docx` («الفصل الثاني: الأدب النظري ومناقشة الدراسات السابقة» → literature + discussion, through `مناقش`; results and discussion merged in chapter 4): `FAIL [chapter order] … literature ← discussion ← method …`

Suggested fix for BB-02 and BB-03: when a role occurs both as the only role of one heading and as a secondary role of another, prefer the heading where it is the only role. Alternatively, assign one role per heading unless the heading is a known merged form.

### BB-04 (Major): a chapter label in Heading 1 with the title in a normal paragraph
Layout: «الفصل الأول» in Heading 1, then «مقدمة الدراسة وخلفيتها» as a bold Normal paragraph, then Heading 2 sections. Students often lay out chapters this way.
In the strict pass the label has no role. The fallback then keeps only headings that carry roles, and those are the Heading 2 sections.
Build `d_label_normal.docx` (`b_r2d.py`). Output: `FAIL chapter: intro` and `FAIL chapter order … method ← framework ← literature …`.
Fix: when a strict label has no role, read the roles from the next non-empty paragraph.

### BB-05 (Major): a TOC field whose `end` sits in the first chapter heading paragraph
Word writes this when no empty paragraph separates the TOC from the next heading. `_track_fields` returns `inside=True` for the whole paragraph, so the heading is treated as a contents line.
Build (`b_r2b.py` t3): move the TOC's closing `<w:r><w:fldChar w:fldCharType="end"/></w:r>` to the start of «الفصل الأول: …».
`./run2.sh t_end_in_heading.docx A` → `FAIL chapter: intro` and `FAIL word count 25,764`. The control file gives 30,917.
Fix: a paragraph is a contents line only if text appears before the field closes.

### BB-06 (Major): an unrecognised references heading counts to the end of the file and still returns PASS
The references pattern accepts one qualifier only, so «المراجع العربية والأجنبية» is not recognised.
- `e_refs_ok3.docx`: `FAIL word count 29,432`.
- `e_refs_ar_en3.docx` (same body, heading «المراجع العربية والأجنبية»): `PASS word count 30,095 … ولم أجد قائمة المصادر فعدّدتُ حتى نهاية الملف`.

That is a PASS that exists only because the references were counted. When the reference list is not found, the status should be REVIEW. The pattern could also accept «(ال)?عربيه (و)?(ال)?اجنبيه».

### BB-07 (Major, lower likelihood): a body line that begins «الفصل الأول …» is taken as a chapter
Build (`b_r2d.py`): a strict thesis **without** a discussion chapter, plus this line in chapter 3, followed by text: «الفصل الأول من العام الدراسي 2023/2024: مناقشة الخطة مع المعلمين».
`d_semester_strict.docx` → `PASS chapter: discussion`. A chapter-order FAIL appears as a side effect.
Fix: a strict candidate should be a heading, or at least a short paragraph without a following «من العام/الدراسي».

### Minor
- **BB-08:** An unclosed TOC field (`t_unclosed.docx`), or an unclosed PAGEREF inside the TOC (`t_nested_unclosed.docx`), makes every later paragraph a "contents line". Result: 6 chapter FAILs; font and spacing NOT CHECKED. The word-count reason says «لا فصول ولا صفحات تمهيدية», although front pages were found. Suggestion: if a TOC never closes, or swallows more than about 300 paragraphs, drop it and print a REVIEW.
- **BB-09:** The 8-paragraph look-ahead in `has_body` counts table-cell paragraphs against the window. A results chapter that opens with a short sentence, a caption and a 4×4 table gives `REVIEW [chapter: results] … دون نص بعده؛ قد يكون سطر فهرس` (`n_tablefirst.docx`). `n_h2_first.docx` shows the same for chapters opening with a Heading 2 and nine short lines. Suggestion: skip `in_table` paragraphs without spending the window, or search up to the next top-level heading.
- **BB-10:** The strict ordinal pattern misses «الفصل (3)» and «الفصل الحادي عشر». In `n_ordinals.docx` the method chapter FAILs while the others are found strictly. «الفصل 1», «الفصل ٢» and «الفصل الثاني عشر» work.
- **BB-11:** `TOC_LEADER` marks ordinary body paragraphs that end «... إلخ» (no final period) as contents lines. In `e_etc.docx` six such paragraphs (about 820 words) vanish from the word count (30,917, same as without them) and from font and spacing sampling. Suggestion: require a short paragraph (for example ≤ 120 characters) for leader detection.
- **BB-12:** Some common titles still match no pattern: «الفصل الأول: الإطار العام للدراسة», «مشكلة الدراسة وأهميتها», «طريقة الدراسة وإجراءاتها» (the `طريقه (و)?(ال)?اجراءات` pattern needs the words to be adjacent). This is now a declared limit with an advisory message, but «الإطار العام للدراسة» is a very common chapter 1 title and is worth adding.
- **BB-13:** Wording and profile residue:
  - The figures REVIEW message shows the example «(جدول 1…)»; it should say «شكل 1».
  - «فلا أعرف إن كانت الفهرس لازماً» has a gender agreement error.
  - A front-matter item with no `patterns` is accepted silently, and the required page then FAILs (`pr_nopat.json`). An item with empty patterns should be a profile error or NOT CHECKED.
- **BB-14:** Docs: the CHANGELOG points to `docs/validation/11-independent-validation-v1.11.0.md`, which does not exist in this build (write it, or remove the reference). The test labels still say 1.9.0 (see BA-23).

### Performance and robustness (no finding)
- 50,000 extra short paragraphs: 2.1 s.
- 50,000 long paragraphs, each holding a closed citation field (52 MB of document.xml, 6.6 M words): 63 s. Far beyond any real thesis.
- No tracebacks on any input in either round. All error paths exit 2.


---

# Round 3 report (unedited)

# Re-validation, round 3: thesis_format.py 1.11.0 (`...\scratchpad\val3\kit`)

**Verdict: accept with conditions.** Fix BC-01 to BC-03 and add a regression test for each. No full re-validation is needed: a check of those three repros is enough.

Round-2 findings: 11 fixed, 2 partly fixed, BB-14 out of scope. New findings: 1 Critical, 2 Major, 3 Minor.

Runner: `...\val\work\run3.sh FILE ARGS` (python -I on the val3 script, with a hash check).

## Checks that hold
- **Compliant files pass:** `good.docx` (Arabic) and `n_en_ok.docx` (English) give all PASS. `t_compliant_tables.docx` gives one REVIEW only, for a front-matter order my builder really did put out of order.
- **Input never changed:** the SHA-256 was the same after every run.
- **No tracebacks:** Strict OOXML and corrupt-zip inputs exit 2 with a clean ERROR.
- **Performance:** 50,000 extra paragraphs take 2.8 s.

## Round-2 findings (A = `--profile squ --degree masters --lang ar`)

| ID | Status | Evidence |
|---|---|---|
| BB-01 | FIXED | `d_appendix A`: FAIL chapter: discussion; the reference list is found. The word count of 25,754 is genuine (the file has 5 chapters) |
| BB-02 | FIXED for the repro (see BC-01) | `n_en_methods_missing`: FAIL chapter: method |
| BB-03 | FIXED | `n_en_summary` and `n_ar_munaqasha`: no chapter-order FAIL |
| BB-04 | FIXED | `d_label_normal`: no FAIL and no REVIEW |
| BB-05 | FIXED | `t_end_in_heading`: word count PASS at 30,917; intro found |
| BB-06 | FIXED | `e_refs_ar_en3`: FAIL at 29,432, because the references heading is now recognised. `m_norefs`: REVIEW "… لم أجد قائمة المصادر … فتحقق" |
| BB-07 | FIXED | `d_semester_strict`: FAIL chapter: discussion |
| BB-08 | FIXED | `t_unclosed` and `t_nested_unclosed`: all PASS |
| BB-09 | PARTIAL | `n_tablefirst`: results PASS. `n_h2_first` (Heading 2 plus nine short lines, a contrived layout) still gives 6 REVIEWs. Acceptable |
| BB-10 | FIXED | `n_ordinals`: no FAIL |
| BB-11 | FIXED | `e_etc`: 31,739 (the paragraphs ending «... إلخ» are now counted) |
| BB-12 | PARTIAL | «الإطار العام للدراسة» → intro and «طريقة الدراسة وإجراءاتها» → method now work. «مشكلة الدراسة وأهميتها» still gets no role (a declared limit) |
| BB-13 | FIXED | Figures message now reads «(«جدول 1»، «شكل 1») … إن كان الفهرس لازماً». A front item with no patterns gives NOT CHECKED |
| BB-14 | ignored, as instructed | |

Genuine merged chapters now pass:
- English: «Literature Review and Theoretical Framework», «Methodology and Procedures», «Results and Discussion» (`m_en_merged`).
- Arabic: «الدراسات السابقة والإطار النظري», «الطريقة والإجراءات», «النتائج ومناقشتها» (`m_ar_merged`).

Two edge cases also behave correctly:
- An appendix placed *before* the references does not satisfy a missing discussion chapter (`m_appx_before`).
- A thesis with no references heading gets REVIEW on the word count (`m_norefs`).

## New findings

### BC-01 (Major): thesis by publication. A «References» heading inside the body cuts off the chapter search
`refs_idx` is the first references-like paragraph after the first heading, at any heading level. In article-based theses every chapter ends with its own «References».
Build (`b_r3.py`): an English thesis with chapters «Chapter 1: Introduction» … «Chapter 6: Conclusion and Recommendations». Before each chapter from 2 onwards, insert a Heading 2 «References» followed by one reference line.
`./run3.sh m_en_perchapter_refs.docx --profile squ --degree masters` gives:
- FAIL for literature, method, results, discussion and conclusion;
- FAIL word count 5,171.

Fix: use the **last** references heading at the top heading level, or the last one that is followed by no further chapter heading.

### BC-02 (Major): the narrowed discussion patterns now miss common discussion titles
The discussion patterns are `مناقشه (ال)?(نتائج|بيانات)`, `(?<=\s)و ?مناقشتها`, `و مناقشه (ال)?نتائج`, `مناقشه$`, `(and|&) discussion` and `^(chapter \w+[:.\- ]+)?discussion`.
`roles_of` results:

| Heading | Roles |
|---|---|
| «الفصل الخامس: مناقشة وتفسير النتائج» | results only |
| «الفصل الخامس: مناقشة الفرضيات» | none |
| «5. Discussion» | none |
| «5. Discussion of the Results» | results |
| «V. DISCUSSION» | none |

File evidence: `m_numbered.docx` is an English thesis with numbered Heading 1 chapters («1. Introduction» … «5. Discussion» …). Output: `FAIL [chapter: discussion]`.
In round 2, the broad «مناقش» pattern matched all of these. Fix: also allow a heading that begins with a number or roman numeral followed by «discussion», and treat «مناقشه» at the start of the title as discussion.

### BC-03 (Critical by definition, moderate likelihood): an English «and» brings back BB-02
The `JOINED` test fires on any «and», so «Chapter 2: Literature on Teaching Methods and Strategies» keeps both literature and method.
`m_en_and.docx` has **no methodology chapter**, yet gives `PASS [chapter: method]`. This is a false PASS on a required chapter.
The Arabic test (`(?:^|\s)و\S`) has the same weakness: any word that starts with «و» counts as a conjunction, such as «وسائل», «واقع» or «وزارة».
Suggested fix: keep several roles only when each joined part carries its own role. For example, split on «and» or «و» and assign one role per part.

### Minor
- **BC-04:** «الفصل الرابع: النتائج والتوصيات» (results and recommendations in one chapter) → conclusion only, so results FAILs (`m_ar_res_rec.docx`). The "conclusion beats results" rule ignores the conjunction. Arguably ambiguous, and the FAIL message mentions merged chapters.
- **BC-05:** Chapter lines typed in bold Normal (no heading style) that end with a period are all rejected (`m_period.docx`: 6 chapter FAILs). The word count then says «لا فصول ولا صفحات تمهيدية», although front pages were found (this misleading reason was already noted in round 2).
- **BC-06:** The «Chapter 4: Results, Discussion» form (comma, no conjunction) → results only. Uncommon.

