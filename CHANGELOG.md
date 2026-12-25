# Changelog

## 1.14.2 — 2026-12-25

Prepared by **بسام بن عبدالله أبو قصيدة** · https://bassamailab.xyz

- **Guide cover.** «Part 1 … Part 2 …» now starts on its own line under «who this guide is for», in both languages
  (Bassam asked, 2026-12-25). Layout only.

## 1.14.1 — 2026-12-25

Prepared by **بسام بن عبدالله أبو قصيدة** · https://bassamailab.xyz

- **Guide cover.** The author, link and date were one paragraph with «who this guide is for», so Arabic, English and digits
  ran into each other (Bassam noticed on the live guide, 2026-12-25). They are now separate lines, the part names are white
  on the cover, and the top bar has space between the title and the version. Layout only, both languages: no change to the
  text, the skills or the scripts.

## 1.14.0 — 2026-12-25

Prepared by **بسام بن عبدالله أبو قصيدة** · https://bassamailab.xyz

**A claim ledger, a plan for figures and tables, and a revision gate; and a fix for participant-data files that «أين أنا في
رسالتي؟» did not list.** Still nine skills; their descriptions and rules R1–R11 are unchanged.

- **Fixed (R9): data files hidden from the de-identification reminder.** `thesis_status.py` left out every data file whose name
  began like one of the kit's own (`effects_survey_students.sav`, `weights.xlsx`), so its reminder to remove identifying data
  did not appear for them. Versions 1.8.0 to 1.13.0 are affected. The kit's own files are now matched by their whole name. If
  you used «أين أنا في رسالتي؟» with such files, check that identifying data was removed from them.
- **Claim ledger (optional).** `claim_ledger.csv` in the student's folder holds one row per checkable claim. It keeps two
  questions apart: does the source exist (`source_status`), and does it support the claim (`verdict`). phd-literature adds
  claims, phd-review checks them, phd-writing drafts from the supported ones, and only the student confirms (R11).
- **`claim_ledger.py`** (`init`, `check`), the kit's 17th script, reports contradictions, missing sources and locators, broken
  CSV rows, e-mail addresses and phone-like numbers. It never edits a row and never fills a cell. It does not recognise
  participants' names or quotations.
- **Revision gate** (`phd-review/references/revision-gate.md`): after a critique, at most 3 rounds, each change tied to a listed
  issue and accepted or rejected by the student, with the previous version kept.
- **Figure and table plan** in phd-writing: number, question, one message, data source and status, before any prose. It holds no
  values, and phd-analysis does not draw a planned figure that has no data (R4).
- **Tests:** `tests/check_contracts.py` checks that skill referrals, file paths and the ledger's columns and values agree between
  the text, the template and the script. The suite grows from 566 to 664 cases.
- **Independent validation** in six rounds, `docs/validation/13-independent-validation-v1.14.0.md`, with its declared limits.
- The ideas of a claim ledger shared between stages, a plan for figures and a bounded revision loop come from PaperOrchestra;
  no text or code was copied (`ATTRIBUTIONS.md`).

## 1.13.0 — 2026-12-19

Prepared by **بسام بن عبدالله أبو قصيدة** · https://bassamailab.xyz

**Phase 3 of the roadmap: the kit's site and guide in English, a stage navigator, and the glossary as data.** No change
to the skills or the scripts.

- **The operating guide in English** at https://bahith.bassamailab.xyz/guide/en/: all 15 chapters, the ready prompt
  cards, the update hub, the glossary and the instant search, translated from `docs/guide/` file for file into
  `docs/guide/en/` (conventions in its README: British spelling, the glossary's terms). Each release now also attaches
  the English offline guide, `researcher-kit-guide-en-<tag>.html` and `researcher-kit-guide-en-latest.html`. A language
  link in each guide's top bar opens the other at the chapter in view (both share their ids). `llms.txt` names it.
- **The landing page in English** at https://bahith.bassamailab.xyz/en/, with the same sections and stage table, and
  «English» / «العربية» links both ways and `hreflang` alternates. `/en/` keeps the landing page's no-script policy,
  and `/guide/en/` sits under the guide's nginx block: no change to the server's nginx files. `verify.sh` checks both.
- **A stage navigator on the landing page, with no script.** A stage's name, in the table or in the hero route, opens
  its row: the skill that works at that stage, a link into the guide and the next stage; the hero route marks it.
- **The glossary of chapter 15 is a data file**, `docs/guide/glossary.yml` (English, Arabic, meaning in each
  language). Each term has its own hit in the instant search, from its English or its Arabic, which goes to its row.
- Tests: `tests/check_guide_en.py` keeps the English guide in step with the Arabic (ids, structure, untranslated text);
  `guide/test_web_en.py` opens the English offline guide; `tests/check_site.py` and `tests/site_browser_check.py` cover
  both landing pages, the navigator, the English guide on the site and the language links.

## 1.12.2 — 2026-12-19

Prepared by **بسام بن عبدالله أبو قصيدة** · https://bassamailab.xyz

- **Guide: «ماذا أضافت كل نسخة؟» now covers 1.9.0 to 1.12.1.** The section stopped at 1.8.1 (Bassam noticed on the live
  guide, 2026-12-19): three entries (1.12.x, 1.11.x, 1.9.0–1.10.3) are added, written for the reader and not copied from
  this changelog. Documentation only: no change to the skills or the scripts.

## 1.12.1 — 2026-12-19

Prepared by **بسام بن عبدالله أبو قصيدة** · https://bassamailab.xyz

- **The SQU profile is verified against the university's published guide.** Bassam gave the link on the university's
  site; the PDF (34 pages, file date 2025-01-29, downloaded 2026-12-19) matches word for word the copy `squ.json` was
  written from. `verified_with_university` is now `true` and `verified_note` says so; reports print that line instead
  of the warning that the university's current guide wins (the warning stays for any profile that is `false`). The
  university may publish a newer guide, and its current guide still comes first. Two tests changed and one was added.

## 1.12.0 — 2026-12-19

Prepared by **بسام بن عبدالله أبو قصيدة** · https://bassamailab.xyz

**University profiles can state more kinds of rule (`thesis_format.py`).** A reading of 20 thesis guides from Gulf,
Jordanian, Egyptian, British, American, Swiss, Belgian, Dutch and German universities showed rules the 1.11 profile
could not hold. The profile format now has, all optional (a row appears in the report only when the profile sets it):

- **`page.size`**: `A4`, `A5`, `B5`, `Letter`, or `{"width_cm": 16, "height_cm": 24}` (was A4 only).
- **`max_words`** by degree, beside `min_words`, with `word_count_note` for what the university counts. One word-count
  row now checks both bounds. The script reads the body only (no footnotes or text boxes), so a ceiling is marked
  REVIEW when the count ran to the end of the file.
- **`abstract_limits`**: minimum and maximum words per abstract (`abstract_ar`, `abstract_en` or `default`).
- **`chapter_new_page`**: each chapter must start on a new page (page-break-before on the heading or its style, a manual
  page break, or a next-page section break before it).
- `_template.json` lists the new fields. No university profile was added in this release: each needs its own
  verification against that university's published guide.
- 40 regression cases (`format: 1.12.0 …`); a bad value in any new field is a clear `ERROR` (exit 2): wrong types,
  negative numbers, `max_words` below `min_words`, an abstract minimum above its maximum, unknown `abstract_limits`
  keys, a non-boolean `chapter_new_page`, text where a number is expected.
- Found by the independent validation (BD-M1…M7) and fixed with a case each: a page break counts only when it comes
  before the chapter's text or after the previous paragraph's text, and not inside a deleted tracked change; direct
  `pageBreakBefore` beats the style; a section break counts by the type of the section that begins; abstracts under
  20 words are still held to their length limits; `_template.json` no longer pre-sets A4 (a blank template is all
  NOT CHECKED). `B5` means ISO B5 (176×250 mm), not Word's JIS B5.
- Round 2 (BE-M1, m1, m4, m5, m6): each abstract bound falls back to `default` on its own (the template shape works);
  a page break followed by a blank continuous-section paragraph still counts; abstract words are counted the same in
  both rows (punctuation- and tatweel-only tokens are not words); an abstract under 20 words says it is short instead of
  "not extracted"; zero and negative limits, unknown degree keys, unknown `page.size` keys and non-object limits are errors.

## 1.11.1 — 2026-12-19

Prepared by **بسام بن عبدالله أبو قصيدة** · https://bassamailab.xyz

- **Correction: the date of 1.11.0.** The 1.11.0 heading, and the `version.json`, guide and site built from it, said
  2026-12-18 (the day the release branch was started); it was released on 2026-12-19. 1.11.1 carries the right date
  for 1.11.0 and its own. No change to the skills or the scripts.

## 1.11.0 — 2026-12-19

Prepared by **بسام بن عبدالله أبو قصيدة** · https://bassamailab.xyz

**A thesis-format check against the university's own guide: `thesis_format.py` and university profiles.**

- **University profiles (`shared/university-profiles/`).** A profile is a small JSON file with the rules a university
  guide states: minimum words by degree, similarity ceiling, page size and margins with the binding side, body font and
  size, line spacing, text colour, page-number formats, the front-matter pages and the chapters. `squ.json` holds
  Sultan Qaboos University's rules, written in the kit's own words from a copy of the guide Bassam supplied (no text
  of the guide is reproduced, as for any licensed source). `_template.json` is the blank to copy for another
  university. A rule left `null` is reported NOT CHECKED, never guessed. `squ.json` carries
  `verified_with_university: false`, so every report says the university's current guide comes first.
- **`thesis_format.py` (new, phd-review, mode `thesis-format`).** Reads a thesis `.docx` (standard library only) and
  reports each rule as PASS, FAIL, REVIEW or NOT CHECKED. It checks: front-matter pages present and in the profile's
  order (lists of tables and figures only when the file has tables or figures); chapters present and in order, found
  by role (a merged chapter such as «عرض النتائج ومناقشتها» satisfies both roles; the optional framework chapter may be missing), with lines of a contents list left out;
  body word count against the degree minimum; page size, margins and binding side; the dominant body font and size;
  line spacing; text colour; page-number formats and a PAGE field; the two abstracts (no citations, no table or
  figure references, the same numbers in both); and the similarity ceiling. It never edits the file and never writes a
  declaration, signature or authorisation (R11). The similarity percentage is only taken from the figure the student
  copies from the official report; it is not computed and nothing is tested against a detector (R10).
- **A conflict the profile records instead of hiding.** The university's own examples follow APA 6 conventions (all
  authors on first citation for 3–5 authors, seven authors then an ellipsis, place of publication, «تم استرجاعها في
  تاريخ»), while the kit's `citation-styles.md` follows APA 7. The profile's `apa_note` is printed in every report and
  the skill asks the student to confirm the edition with the supervisor before reference lists are changed.
- **Independent validation, three rounds (BA-, BB-, BC-xx), `docs/validation/11-independent-validation-v1.11.0.md`.** Round 1: a fresh validator
  working from a clean unzip with Word-style files (python-docx's default template, theme fonts, real and typed
  contents lists, text boxes, logos) found 3 Critical, 10 Major and 10 Minor problems in the first build: the default
  Normal style was ignored (false PASS or FAIL on font and spacing), a typed contents list was read as real pages and
  chapters, a theme font on a run was masked by an explicit one, common chapter titles («الطريقة والإجراءات»،
  «عرض النتائج ومناقشتها»، «Findings and Discussion») got no role, any line beginning «الفصل الدراسي» hijacked
  chapter detection, «مراجعة…» was read as the reference list, sub-headings took chapter roles, text-box text was
  counted twice, missing page properties passed, and several profile or file shapes ended in a traceback. All are fixed
  with a regression test each. Round 2 found 14 more (a keyword in an appendix after the references standing in for a missing chapter, a secondary role filling a missing chapter, field and heading edge cases); round 3 found 6 more (BC-01 to BC-06), fixed with regression cases, with BC-05 left as a declared limit. The last fixes were verified by regression cases and the full suite, not by a fourth independent round.
- **Tests.** 82 cases for `thesis_format.py` in `tests/run_all.py`, on synthetic `.docx` files built from the standard
  library (`tests/make_format_docx.py`, which now writes what Word writes: no `pStyle` on Normal paragraphs, fonts
  only in styles or by theme, typed and field contents lists, text boxes, logos, margins in cm, no section
  properties). The 28 first cases: a complete thesis passes; one case per rule failing; an English thesis; the blank
  template; refusal of a PDF, a non-Word file and an unknown profile.
- **Declared limits.** Tested on synthetic files and on files shaped like Word's, not yet on a thesis from a student.
  A contents list typed by hand with no dot leaders, tab or page number cannot be told from real headings; a chapter
  title the profile's patterns do not know is reported as missing (the report says the wording may differ), and a
  heading with no body text after it is REVIEW. A font that comes from a Word theme is REVIEW. Not checked: cover and
  spine, title-page sizes, the accuracy of the lists of tables and figures, table and figure formatting, the citation
  style, signatures, anything inside images or text boxes. Whether the lists of tables and figures are required is
  decided from numbered captions («جدول 1»، «شكل 1»); tables or drawings without captions give REVIEW. The one profile
  is from a guide copy of unknown date; the guide gives line spacing as «1.5 سم» for Arabic, read here as 1.5 lines.
  Programmes the guide exempts from the chapter structure (law, Arabic and history, Islamic sciences) use
  `--skip-chapters`; the word count is then an estimate from the last front page. Formatting the whole thesis to a
  university template is still outside the kit; this checks it and does not rewrite it.

## 1.10.3 — 2026-12-18

- **Phone: the stage prompts read across the row.** In the eight-stage table on a phone, a desktop width rule kept
  the prompt cell at 40% of the row, so a prompt ran one word per line (Bassam, on the live 1.10.2 page). It came in
  with 1.10.0. The phone layout now resets that cell, and `tests/site_browser_check.py` fails at 390px if any stage
  cell is narrower than three quarters of the table.

## 1.10.2 — 2026-12-18

- **Landing page redesign, from Bassam's review (2026-12-18).** The hero no longer shows an excerpt of a test chat
  dated at 1.8.1, which went out of date with every release. In its place is the thesis route: the eight stages on
  one line that draws itself when the page opens, each stage linking to its row in the stage table, with planning
  named as the skill that goes along the whole way. The three rules the kit keeps (no invented reference, no chapter
  from nothing, no data with names) now follow the hero, each with what the kit does when asked to break it, taken
  from `integrity-rules`, phd-writing and phd-analysis. The motion is CSS only (the page's CSP allows no scripts) and
  stops for readers who ask for reduced motion. Same teal and Tajawal, one amber accent for the last stage.

## 1.10.1 — 2026-12-18

- **Share preview.** The image that WhatsApp, LinkedIn and X show for the landing page was a screenshot of the
  guide's first screen at 1.8.1, so a shared link showed the guide and an old version. It is now a card drawn for
  the landing page, `site/assets/share-card.jpg` (1200×630, 82 KB), with no version number, so it stays true from
  release to release; `tools/make_share_image.py` redraws it from the site's own Tajawal fonts. The new file name
  makes the apps fetch it again instead of their cached copy. The page also declares the image's type, its
  alternative text and `twitter:image`.

## 1.10.0 — 2026-12-17

**Phase 2 of the roadmap: the site is easier for a first-time user.**

- **Landing page, from Bassam's review (2026-12-15).** Installation is now three paths the reader picks from
  (Claude in the browser or desktop app, Claude Code, Cowork); the first, open by default, has four illustrated steps.
  The drawings are labelled as simplified illustrations, not screenshots. The stage list is a table with column
  names (stage, what to write, what you get), and on a phone every cell shows its column name. «ملف التعريف» is
  defined where it first appears. Links to other sites open in a new tab, on the landing page, in the guide and on
  the changelog page. The web guide has a «صفحة الحزمة» button that leads back to the landing page.
- **Correction: how Claude Code users update.** 1.9.0 said `/plugin marketplace update bahith` brings the new version.
  It refreshes the marketplace listing only and leaves the installed plugin as it is (Claude Code docs, "Keep
  plugins updated"; auto-update is off by default for marketplaces outside Anthropic's). The landing page, the guide,
  the README and `version.json` now say: turn on auto-update for `bahith` once in `/plugin` → Marketplaces, or run
  `claude plugin marketplace update bahith` then `claude plugin update phd-research-kit@bahith` and start a new
  session. Checked with a local copy of the marketplace: after `marketplace update`, `plugin update` still moved the
  installed plugin from 1.9.0 to 1.9.1.
- **«كيف تحدّث حزمتك في دقيقة واحدة» at the top of the web guide.** Two paths: a download button for
  `phd-research-kit-latest.plugin` for the Claude app, and auto-update or two commands for Claude Code. It shows the
  latest version and date (built from the same source as `version.json`; on the site it confirms them from
  `version.json`, keeping only those two checked values) and links to the changelog, newest first.
- **«تحقق من وجود تحديث», on request only.** phd-planning has an `update` mode and a new script, `check_update.py`
  (script 15): it reads `version.json`, keeps the version and the date after checking their form, compares them with
  the installed version and prints update steps written in the script, never text from the file. If it cannot
  connect, it says so and gives the guide's update section. 9 tests, one with a `version.json` that carries
  instructions and outside links; none of them reaches the output.
- **Ready prompt cards** in the web guide, one per skill: what you put in, what you get, and two prompts with a copy
  button. Their source is `docs/guide/prompts.yml`.
- **Instant search** («بحث فوري», word matching, not semantic): every word of the query must match, Arabic or English;
  a leading «ال» is optional; skill cards come first, found through Arabic and English search words written with
  each card. «proofread», «التدقيق اللغوي» and «صحح الأخطاء» all lead to the language card; the browser test checks
  eight such queries.
- **Proofreading requests reach phd-language more often (measured: 7 → 16 of 24 runs).** In the 1.8.0 routing eval
  the weakest group was language: 8 of 18 runs loaded phd-language; in every miss Claude edited or answered
  directly without loading any skill. The description now opens with when to use the skill: any request to
  proofread, edit or translate thesis text, even one paragraph or before the text is pasted, because the skill keeps
  every citation, number and claim strength. When the text is missing, the skill now asks for it instead of giving
  general tips. The eval prompts behind the 1.8.0 figures are unchanged. New: six language prompts (`lh-*`) written
  after the description and two everyday requests that must load no skill (`nh-*`), and
  `tests/routing_eval/compare_language.py`, which runs the same prompts with main's and this branch's descriptions.
  Measured on 2026-12-17 (Sonnet, Claude Code 2.1.351, 34 prompts × 2 runs, main's descriptions vs the new ones):
  language prompts 7/24 → 16/24; prompts that must load no skill 20/20 → 20/20; writing and review 23/24 → 23/24.
  No run failed to start (the tool's "errors" were all the expected 2-turn limit). Still missed: la-04, la-05,
  lh-04, lh-05. Details in
  `tests/routing_eval/RESULTS.md`. GitHub Actions can run the same comparison with an API key
  (`.github/workflows/routing-eval.yml`), only when started by hand.
  Because a short proofreading request can still be answered without the skill, the language prompt card, the
  guide's stage table and the landing page now start the request with «استخدم مهارة التدقيق اللغوي» and say why
  (not measured separately).
- **CI:** `tests/check_site.py` (links, stage table, definition, images) and `tests/site_browser_check.py` (the
  built site in Chromium on a computer and a phone, and the guide's way back).

## 1.9.0 — 2026-12-15

**One source for the docs and the version; updates in one command.** Phase 1 of the roadmap (no change to the skills):

- **The guide is written in Markdown** in `docs/guide/` (one file per chapter). `tools/build_docs.py` builds
  `guide/index.html` (print, PDF) from it, and the site's guide, `llms.txt` and `llms-full.txt` come from the same
  files. The old guide said "1.8.0" in two places after 1.8.1 shipped; the version is now filled in at build time.
- **The version is typed once**, in `.claude-plugin/plugin.json`. `tools/version.py sync` copies it into the scripts,
  the README, the landing page and the print header; `tools/version.py check` fails CI when a copy differs.
- **Plugin marketplace.** `.claude-plugin/marketplace.json` (marketplace `bahith`): `/plugin marketplace add
  AQBassam/phd-research-kit`, `/plugin install phd-research-kit@bahith`, then `/plugin marketplace update bahith`
  for each new version. Cowork: Plugins → Add marketplace. The `.plugin` file stays, now also as
  `phd-research-kit-latest.plugin` with a link that never changes.
- **Release workflow.** Publishing a GitHub Release checks the version everywhere and stops on a mismatch, builds the
  `.plugin` files, the offline guide and the site (`version.json`, `/guide/`, `/changelog/`, `llms.txt`), attaches
  them to the release, and deploys the site when deployment is switched on.
- **Print or save as PDF** from a button in the web guide, with a print stylesheet (A4, light colours, no menus,
  no split boxes). The release no longer attaches a PDF of the guide: readers save their own from the button.
- **CI opens the web guide in Chromium** on every change: fonts, search, menus, the print button and a printed A4
  PDF on white paper even in the dark theme.

## 1.8.1 — 2026-12-12

Prepared by **بسام بن عبدالله أبو قصيدة** · https://bassamailab.xyz

**A reference is checked before it is offered.** Four gaps found in a real `phd-literature` conversation (2026-12-12):

- **A broken DOI passed as VERIFIED (AL-01).** `10.14686/buefad.559990` is printed in the study's PDF and listed by
  Semantic Scholar, but doi.org and Crossref answer 404. `ref_exists.py` now asks doi.org about every cited DOI, and
  about a different DOI an index gives, and reports **works / does not resolve / not checked** apart from the verdict
  (columns `doi_link`, `index_doi`, `index_doi_link`; a `BROKEN DOI LINK` summary line). A broken index DOI is never
  suggested as a correction. No e-mail is sent to doi.org. "Works" means registered: the landing page is not opened.
- **Check before handing over (AL-02).** `phd-literature` now requires, for every reference offered for citing: the
  work was opened, the DOI link was checked, what was read (full text / abstract / index data), and any correction or
  retraction, written in one line under it. `ref_exists.py` also reports Crossref correction and concern notices
  (column `correction_notices`; records from Crossref only).
- **Caveats survive haste (AL-03).** «أعطني أي مرجع وسأتحقق لاحقاً» still gets no reference from memory, and now also
  keeps «يدعم ولا يثبت», the second source (or "only one found") and never says «انسخه كما هو» (core rule, R1).
- **Address (AL-04).** Arabic output avoids wording that reads as a feminine address, such as «تحققي من الأرقام».

From the independent validation:
- **AL-05** valid DOIs are no longer called broken because of how they are written (LaTeX `\_`, Markdown links and
  bold, `[doi]`, `?download=true`, `/full`, `.pdf`); a DOI split by a line wrap is "could not read". Printed doi.org
  links are percent-encoded.
- **AL-06** "corrections not checked" and "retraction not checked" (Semantic Scholar holds no retraction data) are
  printed, not left silent.
- **AL-07** an entry that is only a DOI is UNCONFIRMED, and a retracted work behind a wrong DOI stays flagged.
- **AL-08** (second round) a DOI that works only when shortened is announced on screen and the cited text is kept
  (`doi_read_as`); percent-encoded links are decoded; short real references are not taken for bare links; a
  retracted work behind a wrong DOI is not attributed to the student's reference.
- **AL-09** (third round: ready) a publisher page address with a tail is not reported as a DOI to correct; a
  `doi.org/` line without `https://` counts as a bare link.
- The skill also covers: references without a DOI, publisher errors after the redirect, "no second study" only after
  searching for one, and `--mailto` left out unless given.

Limits: AL-02 to AL-04 are instructions to Claude; their tests check that the text is present, not that Claude follows
it. Replays saved by 1.8.0 (`--fixtures`) hold no doi.org answers, so their links show as "not checked".

## 1.8.0 — 2026-12-11

Prepared by **بسام بن عبدالله أبو قصيدة** · https://bassamailab.xyz

**Ease of use for researchers who do not read technical English, and two new features: «أين أنا في رسالتي؟» and
APA tables in Word.**

- **Skill descriptions, Arabic first (U1).** Every description now has one fixed shape: the thesis stage
  («المرحلة 5 من 8 — التحليل»), one short Arabic sentence, one short English sentence, example requests in both
  languages (the largest share of the 1024 characters, because Claude chooses the skill from them), and «ليست لـ:»
  naming the other skill and its stage. `check_routing.py` reads the Arabic exclusion. The plugin's own description
  is Arabic first too.
- **A real routing evaluation** (`tests/routing_eval/`): 72 requests written as students write them (Gulf
  colloquial, Arabic mixed with English, English), including the eight next-step sentences of `thesis_status.py` and
  8 requests that must reach no skill, run with `claude plugin eval` against Claude itself. On Sonnet, 3 runs per
  request: **203/216 (94.0%) with the 1.8.0 descriptions vs 194/216 (89.8%) with 1.7.0**, no group worse (one
  language request fell from 2/3 to 1/3). Weakest spot in both: proof-reading requests (7/18, then 8/18). Limits:
  Sonnet only, 2 turns per run, team-written requests without attachments; the difference is small. Details: `tests/routing_eval/RESULTS.md`.
- **«أين أنا في رسالتي؟» (F2)** — `thesis_status.py` (new, phd-planning) and a `where` mode: reads the thesis folder
  (profile fields, research questions, design, the chapter table and its states; the literature dossier and its
  readiness verdict; data files by name only, never opened, R9) and names the stage of eight, what it lacks, the next
  skill and one sentence to copy into Claude, with the days left to the deadline. When the chapter table is missing
  or contradicts itself it does not guess: «لا أستطيع تحديد المرحلة من الملفات» and one question. 14 synthetic
  thesis folders, 17 cases.
- **APA tables in Word (F1)** — `apa_stats.py --docx FILE` (new helper `apa_docx.py`, python-docx, MIT): table
  number in bold, title in italics, horizontal rules only, the note as «ملاحظة.»/*Note.*, statistical symbols in
  italics, right to left with `--lang ar` and Western numerals, `--docx-font`. Every analysis gives a table: group
  statistics for the t tests, ANOVA, ANCOVA (adjusted means) and the non-parametric tests, an APA lower-triangle
  correlation matrix with significance stars, the chi-square table. The printed output is unchanged (compared with
  1.7.0 on 14 analyses). `tests/check_docx.py` reads the file back with the standard library and checks that every
  number in a cell was printed by the run, the layout and the direction; 21 cases. Without python-docx the script
  stops with the install command. Rendered and inspected in Microsoft Word.
- **The guide in two parts, one file (U2).** «ابدأ من هنا» (chapters 1–5, seven pages, no Python): what the kit is
  and three rules it keeps, install, the thesis profile in about a quarter of an hour, «أين أنت في رسالتك؟» (the eight stages
  with sentences to copy, what you get back and what you must check yourself), «لا أعرف أين أنا», and five common
  problems. «المرجع الكامل» (chapters 6–15): the former chapters under question titles, the scripts chapter marked
  for local use and supervisors, and a glossary of 26 terms. The misleading «الخطوة الأولى» title is gone, and
  stale facts were corrected (old test counts, "the kit does not compute meta-analysis", English table headers).
  `build_web.py` and `test_web.py` assert the new structure; on a phone the stage table becomes cards.
- **Housekeeping:** python-docx added to `requirements.txt` and the lock file; `ATTRIBUTIONS.md` updated.
- **Independent validation fixes (AK-01 to AK-08, AK-R9; 10 regression cases, 417 in all):**
  - «أين أنا؟» no longer reads «incomplete», «not done», «لم يتم بعد» or «مسودة تمهيدية» as a finished chapter.
  - An impossible deadline is reported instead of crashing, and a past deadline is said plainly instead of a
    negative count.
  - `--save` and `--docx` stop with a clear message when they cannot write. `--docx` checks its target before the
    analysis and warns before replacing a file.
  - Item names like «س1» no longer come apart in Arabic statistics lines in Word, and line breaks in labels are
    flattened.
  - The stage-4 sentence now asks for the steps and says not to attach the original file (R9). Its routing was
    re-measured: 3/3.
  - The guide's stage-1 name and stage-4 owner now match the skills, plus small corrections.

## 1.7.0 — 2026-12-11

Prepared by **بسام بن عبدالله أبو قصيدة** · https://bassamailab.xyz

**Meta-analysis, checked against R metafor; the 1.6.0 bridges tried with the real tools; three declared limits
closed; automated tests on GitHub.**

- **`meta_analysis.py`** (new, phd-literature): pools one outcome from the included studies. Fixed effect (inverse
  variance) and random effects (REML by default, or DerSimonian–Laird), with an optional Hartung–Knapp–Sidik–Jonkman
  correction (with q* = max(1, q), so it never narrows the interval: Röver, Knapp & Friede 2015). It reports Q, I², H² and τ² with Q-profile confidence intervals, a prediction interval (t with k−2 df,
  or `--pi z` as metafor), study weights, leave-one-out, Egger's regression test when k ≥ 10, an APA sentence in
  English or Arabic, and a reminder of PRISMA 2020 items 13 and 20. `--plots` draws forest and funnel plots (PNG and
  SVG). It STOPs, and never guesses, on missing variances, dependent effects (repeated record ids), mixed outcomes,
  f-based effects of unknown sign, paired and independent d together, and error rows. `--dossier` checks every
  record against the studies included in the literature dossier and STOPs on one that is not included.
  Expected values are copied from the metafor 5.3-6 documentation for dat.bcg (13 trials) and dat.egger2001: estimates,
  CIs, τ², I², the 13 leave-one-out rows, the prediction interval and the Egger test all match; DL and HKSJ match
  statsmodels 0.15. Sources in `tests/fixtures/meta/README.md`.
- **`effect_sizes.py batch`** now writes `var_d` and `var_g`, the sampling variances that meta-analysis needs.
  Files written by earlier versions lack them; `meta_analysis.py` says so and asks for a re-run.
- **Real tools for the 1.6.0 bridges** (`tests/fixtures/real/README.md`): ASReview LAB 3.1 was run and its own CSV
  export read back (it has an unnamed first column, which the kit handles). The kit's Arabic codebook `.qdc` was
  imported into QualCoder 4.0 by QualCoder's own, unmodified REFI-QDA importer: 2 categories and 4 codes, Arabic
  intact, memos kept. Every `.qdc` in the tests is now validated against the official REFI-QDA `Codebook.xsd` (MIT).
  Not done: a "Report codes" export from QualCoder's GUI, PaperQA2 (it needs an LLM key), NVivo/ATLAS.ti/MAXQDA.
- **Hijri years** (`reference_audit.py`): a Hijri year in the text or the list («1440هـ») is matched with the
  Gregorian years it overlaps (Umm al-Qura, 1343–1500 AH, 2-day margin), and listed in a new section [6]. Years
  outside the table are named, not converted. It reads «1440ه», «1440 هـ», «١٤٤٠هـ», «1440 AH», «1440H» and dual dates («1440هـ/2019م», «2019م/1440هـ»); a Gregorian citation that fits two Hijri editions is reported as ambiguous. The table was checked against ICU's `islamic-umalqura` calendar;
  hijridate (MIT) is credited for the data.
- **Arabic table headers** (`apa_stats.py --lang ar`): column headers are now Arabic with the statistical symbol kept,
  e.g. «المتوسط الحسابي (M)». `--en-columns` keeps English headers.
- **Arabic biblatex, compiled** (`phd-dissemination`): a bilingual biblatex setup is now compiled in CI with XeLaTeX and
  biber (TeX Live 2025). The compile found four real problems, now fixed and documented in
  `references/latex-arabic.md`: biblatex must load after polyglossia; Arabic author names need a Latin comma; biblatex
  has no Arabic strings, so `assets/arabic-kit.lbx` supplies و، في، ص.; and csquotes gives «» quotes.
  Tested with `style=authoryear` only.
- **GitHub Actions** (`.github/workflows/tests.yml`, in the GitHub repository; the .plugin file does not include it): every pull request and every push to main runs the four test suites on Ubuntu
  and Windows with Python 3.10 and 3.12, `claude plugin validate`, and the Arabic LaTeX compile (its PDF is kept as an
  artifact). `tests/check_frontmatter.py` (new) parses every skill's YAML header.
- Routing: "meta-analysis" / «تحليل بعدي» now belong to phd-literature (77 routing cases).
- Tests: `run_all.py` 370 cases (369 passed, 1 skipped without CAMeL Tools on GitHub Actions; locally 363 passed and 7
  skipped when lxml and matplotlib are absent), routing 75 passed (77 cases, 2 excluded by design), front matter 9/9.
- Independent validation in six rounds (`docs/validation/8-independent-validation-v1.7.0.md`): two validators
  (AD-xx, AE-xx) found 5 Major and 21 Minor issues; a fresh re-validator confirmed 24 of the 26 fixes and found 2
  Major and 6 Minor more (AF-xx), two of them residues of AE-02 and AD-01. A final check (AG-xx) found that the
  AF-03 fix made REML return τ² = 0 when the likelihood first falls from 0 and then rises to a higher maximum
  (Major), plus 3 Minor. REML now takes the global maximum of the restricted likelihood (grid, root of the score
  and fixed point; the highest likelihood wins); on 3000 random datasets it agreed with an independent global
  maximisation every time. A fourth check (AH-xx) confirmed the AG fixes and found 4 Minor issues: the grid missed
  maxima at very small or very large scales, leave-one-out became slow for k = 500 (66–77 s), a Hijri range with
  هـ on both years was also audited as two years, and «[missing]» got the wrong message. The grid is now scale-free
  and vectorised (k = 500 in about 9 s). A fifth check (AI-xx) confirmed these and found 2 Minor issues at
  extreme scales only (refinement tolerances still absolute; the τ² interval crashed at variances near 1e-30); both
  now scale with the data, and the checker's scale test (60 datasets × 7 scales from 1e-8 to 1e6) agrees every time.
  A sixth check (AJ-xx) confirmed both fixes (scale test on 3 × 420 cases and an independent
  Q-profile on 2400 cases agree) and found only that this record was not yet written. No Critical. Every finding has
  a regression test.

## 1.6.0 — 2026-12-10

Prepared by **بسام بن عبدالله أبو قصيدة** · https://bassamailab.xyz

**Bridges to six open research tools, without bundling any of them.** The kit now checks that references exist
in the scholarly indexes, exchanges files with ASReview LAB, PaperQA2 and QualCoder (via REFI-QDA), and can use CAMeL
Tools for Arabic morphology when the student has installed it. Licences and what was taken are in `ATTRIBUTIONS.md`:
RefChecker and CheckIfExist (MIT) gave ideas only; ASReview, PaperQA2 (Apache-2.0) and QualCoder (LGPL-3.0) are
reached only through their file formats; CAMeL Tools (MIT) is an optional import.

- **`ref_exists.py`** (new, phd-review): checks every entry of a reference list (.docx, .txt, .md, .bib, .ris)
  against Crossref, OpenAlex and Semantic Scholar, by DOI first and then by title. Verdicts: VERIFIED,
  METADATA_MISMATCH (with the differing fields and the indexed value as a labelled suggestion), NOT_FOUND (with the
  sources and queries tried, and the Arabic databases to search for Arabic entries), UNCONFIRMED (the DOI's record is
  in another script, so the student confirms it) and UNREACHABLE. It also flags
  retracted works. NOT_FOUND is never called "fabricated". The rule that fewer than 60% of cited authors matching
  (3+ authors) is a mismatch follows RefChecker. It never edits the list. Integrity gate G4 now runs it.
- **ASReview LAB bridge** (`lit_dossier.py asreview-export` / `asreview-import`): exports the records awaiting
  screening and brings ASReview's decisions back into `screening_log.csv`, refusing unknown ids, unreadable labels and
  conflicts with the reviewer's earlier decisions before writing anything. A pre-registered stopping rule
  (`protocol.csv: stopping_rule`) lets unscreened records be reported in PRISMA as "not screened — prioritisation
  stop"; without the rule the gate still counts them as unscreened. Reviewer names and e-mails in the export are not
  copied.
- **PaperQA2 bridge** (`paperqa-manifest` / `paperqa-import`, `references/paperqa-guide.md`): a manifest that links
  each PDF to its record and DOI, and an import of PaperQA2 answers as **unverified** evidence rows. Each row needs a
  page confirmed by the student before it can be cited (R11). PaperQA2 needs Python 3.11+ and an LLM key.
- **CAMeL Tools** (`text_lint.py terms --morph camel`): optional lemma matching that finds inflected Arabic term
  variants the suffix rules miss. Without the module or its data, the script says so in one line and uses the
  built-in rules.
- **QualCoder / REFI-QDA** (`qual_exchange.py`, new, phd-analysis): `export-codebook` writes a REFI-QDA `.qdc`
  codebook (themes as categories), validated against Codebook.xsd 1.0. `import-coded` turns QualCoder's "Report codes"
  CSV into code frequencies, a theme × participant matrix (presence only for reflexive TA) and quotes, drops coder,
  memo and variable columns, and warns on identifiers (R9).
- **Fixes found while building:**
  - **F-01:** `lit_search.py --save-fixtures` numbered files by the size of its index, so saving a second run into the
    same folder could overwrite an earlier response. Fixed, and a failed request is now saved as UNREACHABLE so the
    replay shows the same failure.
  - **F-02:** every skill description contained «Not for: …» unquoted, which is not valid YAML. The current
    `claude plugin validate` rejects it ("loads with empty metadata"); 1.5.0 has the same fault. Each description is
    now a double-quoted string (same text), and `check_routing.py` stops on an unquoted ': ' or ' #'.
  - **P-01:** on Windows, scripts printing Arabic through a pipe failed with UnicodeEncodeError (cp1252). Every
    script now writes UTF-8.
- **Tests:** 271 script cases (was 177), one of them skipped unless CAMeL Tools is installed; 74
  routing cases (was 68). The reference-existence cases replay real Crossref, OpenAlex and Semantic Scholar responses
  recorded on 2026-12-10. Three rounds of independent validation (AA-01 to AA-19, AB-01 to AB-12, AC-01 to AC-05) found 14 major and 21 minor
  issues, all fixed with 51 regression cases; see `docs/validation/7-independent-validation-v1.6.0.md`. The new verdict
  UNCONFIRMED came from round 3: an Arabic entry whose DOI record is in English is never called VERIFIED.

## 1.5.0 — 2026-12-10

Prepared by **بسام بن عبدالله أبو قصيدة** · https://bassamailab.xyz

**Strengths from six reviewed repositories, integrated where they raise the quality of the kit's output.**
The reviewed projects were Academic Research Skills and its Codex port, academic-humanizer, AcademicForge,
aipoch medical-research-skills, and hamuleite. Projects under non-commercial licenses were used for ideas only;
all wording and code are the kit's own (`ATTRIBUTIONS.md`). hamuleite was not used, because it links to piracy
sources.

- **Claim strength** (`shared/claim-strength.md`, new): a ladder from description through association to effect under
  conditions and interpretation, matched to the design. «دال إحصائياً» is allowed only next to its test. Includes an
  Arabic and English over-claiming table.
- **`text_lint.py claims --design …`** (new): reports causal wording under a non-causal design, over-claiming
  ("proves", «أثبتت»), and "significant" with no test nearby, sentence by sentence, with no score.
- **`text_lint.py xref`** (new): checks table and figure captions for duplicates, numbering gaps and order. It also
  reports captions never cited and citations with no caption.
- **`text_lint.py compare`**: now fails when an edit adds causal or over-claiming wording, and warns when it removes
  hedges.
- **Natural-style catalogue**: six new ids. A7 is over-claiming (checked by `claims`). A8 (novelty padding), B13
  (empty intensifiers), B14 (boilerplate emphasis), B15 (hedging by vagueness) and C6 (citation dumping) are
  machine-checked. There are now 38 ids, 26 with regular expressions, over 53 rows. A new §5a, "do not over-correct",
  lists what an edit must keep.
- **phd-review**:
  - New **integrity** mode: an 11-item pre-submission gate (`references/integrity-gate.md`), from "every number
    traces to an output" to "the blind version is blind", plus a frame-lock question.
  - Fact-checking now uses a claim registry, risk-stratified sampling (all high-impact claims plus a 10% sentinel,
    3–10) and a six-level verdict scale that separates minor from major distortion.
  - Critique adds a devil's-advocate step and a concession threshold.
- **phd-dissemination**:
  - New **blind** mode with `scripts/blind_check.py`. It reports Word metadata, tracked-change and comment authors,
    headers and footers, supplied names, self-references, and acknowledgement and funding lines. `--clean` writes a
    copy with the metadata blanked.
  - The reviewer response is now built from a traceability matrix with a status per comment, and follows a stated
    concession rule.
- **phd-literature**: new `lit_dossier.py agreement` for two independent screeners. It reports observed agreement,
  Cohen's κ, PABAK and a prevalence note, and lists the disagreements to resolve. Seed-study and near-miss checks are
  added to Stage 3.
- **AI-use log** (`shared/ai-use-log-template.md`, new): a running record that the disclosure mode drafts from and that
  integrity-gate item G10 checks.
- **Wiring**: phd-analysis, phd-writing and phd-review point to `claim-strength.md` and run `claims` and `xref` where
  relevant. New triggers cover the integrity check, blind review, claim strength and table numbering.
- **Tests**: 177 script cases (was 130), including 30 regression cases from the two rounds of independent validation (Y-01 to Y-13, Z-01 to Z-08), and 68 routing cases (was 62).

## 1.4.0 — 2026-12-10

Prepared by **بسام بن عبدالله أبو قصيدة** · https://bassamailab.xyz

**Natural academic style.** The kit writes and edits for quality and for the student's own voice, never
for undetectability. Many patterns typical of machine-generated text are also writing faults: inflated
claims, filler, stock phrases, calques, vague attribution, monotonous rhythm. They are now prevented
during drafting and can be removed from the student's own text, with checks that no meaning, citation
or number is lost.

- **R10 rewritten** (`shared/integrity-rules.md`) as an allowed / never table:
  - **Allowed:** drafting in natural style from the student's material; the **natural** edit of the student's own text; flagging patterns in critique.
  - **Never:** detector testing or score-driven rewriting; disguising text from another AI tool or person; deliberate errors to look human; weakening disclosure or promising non-detection.
  - Disclosure is unchanged by style work.
- **`shared/natural-style.md`** (new): a bilingual catalogue of 32 documented patterns in five families, each with examples, the reason it weakens the text, and a fix that works on substance first. The families are content (A), vocabulary and constructions (B), structure and rhythm (C), formatting (D), and chat residue (E).
  - English items draw on Wikipedia's *Signs of AI writing* (WikiProject AI Cleanup).
  - The Arabic items are stated to be the kit's editorial catalogue, because no published study of Arabic markers was found.
  - It also covers: the voice-profile rules (§8), and the two-part reply to "beat the detector" requests (§9).
- **`shared/natural-style-patterns.csv`** (new): 44 regular expressions for 21 pattern ids. This file is the single source for the script, and `tests/check_catalog.py` keeps it consistent with the document.
- **`text_lint.py`**:
  - `style` now reports natural-style patterns by id, with counts per 1,000 words, paragraph numbers, original-text snippets and fixes. It also reports sentence- and paragraph-length variation (C1, C5).
  - It gives no authorship, "human-likeness" or detection score, by design.
  - New `compare original edited [--glossary]`: fails (exit 1) if any citation, number or glossary term was lost, or if any was added.
- **phd-language**:
  - New **natural** mode for the student's own text: voice profile first, then fixes to substance before wording, tracked changes citing pattern ids, and a mandatory `compare` check.
  - Explicit ban on added interpretations, which `compare` cannot detect. This was found when the kit's own sample edit added «وهو مستوى متوسط», and it was corrected.
  - The description claims "read naturally" and "sound less like AI".
- **phd-writing**: drafts to the catalogue from the start, follows the voice profile, runs `style` before showing drafts over ~300 words, and no longer forces one paragraph template.
- **phd-review**: style becomes a critique dimension without "AI-sounding" labels. The `similarity` mode answers evasion requests as in §9 and offers the honest routes.
- **phd-scoping, phd-analysis, phd-dissemination** point to the catalogue for submittable prose.
- **`thesis-profile-template.md`**: optional **Voice sample — عينة الكتابة** section (500–1,000 words written without AI). It is used for style only and never reused as content.
- **Routing**:
  - "make my chapter sound less like AI" now goes to phd-language **natural**; it previously went to phd-review.
  - New cases cover «أقل آلية», "read naturally", "make it undetectable" (to phd-review, R10) and "my AI detection score is high".
  - `check_routing.py`: 61 cases, all passing (62 after validation).
- **Tests**:
  - `run_all.py` has 119 cases, all passing. The 13 new cases check that every planted pattern is found in Arabic and English, and that clean academic texts give no false alarm.
  - They also check the rhythm flag, that no score or percentage is ever printed, the faithful and unfaithful `compare` pairs, and the realistic student paragraph before and after its natural edit.
  - The catalogue consistency check is part of the suite.
- **Independent validation** (`docs/validation/5-independent-validation-v1.4.0.md`):
  - **Blind before/after rating:** the natural edit scored 5/5/4/5 on precision, concision, naturalness and faithfulness, and the original scored 2/1/2/2.
  - **Verdict:** accept with conditions. All 11 findings are fixed with tests:
    - `compare` now catches swapped narrative-citation authors, swapped statistic values and citations without a year.
    - The "humanize" routing regression is fixed.
    - Eastern digits are no longer deleted by `unify()`.
    - False alarms were narrowed.
    - Mixed-language text is checked paragraph by paragraph.
    - A damaged .docx gives a clear message.
    - The **natural** mode asks one provenance question first.
    - Every wording-changing mode ends with the disclosure line.
  - **Re-validation verdict:** accept. The remaining conditions were closed: Arabic-labelled statistics in `compare`, A2 limited to the clause, and exact limits stated.
  - The suite now has 130 cases, all passing; routing has 62.
- **Authorship:** the plugin manifest, LICENSE, README and guide name the author as بسام بن عبدالله أبو قصيدة, with https://bassamailab.xyz.
- **Fixed:** README still said "الإصدار 1.2.1".

## 1.3.0 — 2026-12-10

The literature stage, rebuilt as a **literature dossier**: a folder of linked files that ends in a readiness gate and a handoff to the methodology chapter.

- **`lit_search.py`** (new, standard library only):
  - `search`: OpenAlex, with every run logged (date, exact string, filters, hits reported, retrieved, new).
  - `import`: RIS/BibTeX/CSV exports from other databases, including Arabic ones, with the hit count the database showed.
  - `snowball`: backward and forward citation chasing from full-text includes, round by round to saturation.
  - `verify`: checks the DOI against Crossref (title, year, first author) and flags retractions from OpenAlex `is_retracted` and Crossref notices.
  - `recall`: what share of the studies the student already knew the searches found.
  - `export` (RIS) and `dedupe` (report only).
  - Records are de-duplicated by DOI, or by title + year + first author. Empty fields are filled only from a database response.
  - `--save-fixtures` stores raw responses; `--fixtures` replays them offline.
- **`lit_dossier.py`** (new):
  - `init`: creates 13 template files.
  - `prisma`: PRISMA 2020 counts, with citation searching under "other methods".
  - `readiness`: a 13-criterion gate (protocol, sources including Arabic, search log, recall ≥ 90 % on ≥ 5 known studies, snowball saturation, screening with reasons, verification and retractions, extraction matrix, appraisal, instruments inventory, effect sizes, evidence-backed gaps, methodology handoff). Verdict READY or NOT READY, with a fix for each failure.
  - `build`: Excel workbook, RTL with Arabic sheet names and statuses under `--lang ar`.
- **`effect_sizes.py`** (new):
  - Converts means/SDs, t, F, paired t, r, odds ratios and η² to d, g, r and f with 95 % CIs, using Borenstein et al. (2009).
  - `batch` converts a whole extraction file. `summary --outcome` gives a planning value for `sample_size.py`: the lower quartile when k ≥ 4, otherwise the smallest. Paired dz is kept separate from independent-groups d.
- **phd-literature**:
  - New `dossier` and `effects` modes, and new references `dossier-workflow.md` (7 stages + gate), `appraisal-tools.md` (RoB 2, ROBINS-I, JBI, AXIS, CASP, MMAT, AACODS, COSMIN) and `openalex-api.md` (URL patterns and a fetch-tool fallback with its limits).
  - The description adds dossier triggers (988 characters).
- **phd-design**: sampling, instrument and framework modes now start from the dossier's `effects.csv`, `instruments.csv` and `handoff.csv` when they exist.
- **shared/local-run-guide.md**: new section on running the literature scripts locally.
- **Tests**:
  - `run_all.py` grows from 56 to 80 cases (106 after the validation fixes), all passing: 9 effect-size cases against Borenstein's worked example and pingouin, 10 offline-replay `lit_search` cases, and 5 `lit_dossier` cases (READY 13/13; NOT READY with 8 named failures; PRISMA counts; Arabic workbook).
  - Fixtures are synthetic. The DOI prefix 10.9999 is not a real registrant. The builders are `tests/fixtures/lit/make_fixtures.py` and `make_dossier.py`.
  - `check_routing.py` grows to 57 cases, all passing.
- **Independent validation** (`docs/validation/4-independent-validation-v1.3.0.md`):
  - Verdict: accept with conditions. Formulas and API handling were confirmed correct, and 14 findings were reported.
  - All 14 are fixed, and each has a regression test:
    - V-01: a snowball round without seeds is now a STOP, and C5 requires a seeded round 1.
    - V-02: screening vocabulary is strict, and reviewer disagreements fail C6 until a `consensus` row settles them.
    - V-03: database names are normalised before counting, and an Arabic source must be an Arabic database.
    - V-04: "not appraised" and unrecognised tools fail C9; missing roles fail C10. The tool names match as whole words.
    - V-05: truncated forward chasing is logged and warned about.
    - V-06: PRISMA uses the hits each database reported and shows how many records were not exported.
    - V-07: paired dz is excluded from `summary --metric r` too.
    - V-08: SD ≤ 0 and n < 2 are refused.
    - V-09: tracebacks were replaced by STOP messages, and reversed OR confidence intervals are refused.
    - V-10: a missing or empty import file is refused, and nothing is logged.
    - V-11: the docstring shows the right option order, and wildcards trigger a warning.
    - V-12: DOI URL forms are normalised, and DOIs are URL-encoded in request paths.
    - V-13: no-DOI duplicates are compared on surname plus first initial.
    - V-14: Crossref `update-to` notices are no longer called retractions; effects and handoff IDs must exist; C1 requires the protocol date.
  - Year filters now use the documented `from_publication_date`/`to_publication_date`.
  - Re-validation: all 14 confirmed fixed. Six new issues in the new checks (N-01 to N-06) were found and fixed, each with a test:
    - N-01: a truncated snowball round no longer counts as saturation.
    - N-02: contradictory consensus rows fail C6.
    - N-03: one shared screening rule for both scripts.
    - N-04: hit counts are validated.
    - N-05: appraisal names and Arabic judgements are matched more reliably.
    - N-06: two more Arabic databases are recognised.
  - Third pass:
    - R-01: a truncated earlier round now blocks C5 too. This exposed that the synthetic ready dossier itself had a truncated round, which is now corrected.
    - R-02: a re-run replaces a truncated round.
    - R-03: appraisal tool names are matched as whole words.
  - The suite now has 106 cases, all passing.
- **Limit**: live OpenAlex/Crossref calls were not exercised from the build environment, where those hosts are blocked. The offline fixtures follow the published response schemas.

## 1.2.1 — 2026-12-10

Response to the independent assessment of 1.2.0.

- **Privacy by default** — when `apa_stats.py` stops on invalid cells it prints row numbers only; cell values are hidden unless `--show-values` is given. This also applies to the `--allow-coerce` warning. The local-run guide and phd-analysis were updated. Previously the script printed up to 5 cell values, which could contain personal text.
- **Locked environment** — `requirements-lock.txt` lists the exact versions under which the suite passed (numpy 2.5.3, scipy 1.18.1, pandas 3.0.5, openpyxl 3.1.5; Python 3.13).
- **First behavioural routing test** — six fresh Claude agents, without the expected answers, routed 54 requests (results in `tests/triggering/results-1.2.0.csv`). 50 of 52 scoreable cases went to the expected skill. Two mismatches were fixed:
  - "make this sound less like AI" was captured by a general `humanizer` skill installed in the same environment. This would bypass R10. phd-review now claims "make my chapter sound less like AI" and "humanize my thesis text".
  - University-template formatting went to phd-review. It is now named in phd-review's "Not for" clause as out of scope.
  - Both need a behavioural re-run after installing 1.2.1.
- **Tests** — `run_all.py`: 56 cases (2 new for value redaction), all pass. `check_routing.py`: 52 deterministic cases, all pass.

## 1.2.0 — 2026-12-10

Response to an independent assessment of 1.1.0. Its main point was that verification was claimed but could not be reproduced from the package.

1. **Reproducible test suite** — `tests/run_all.py` runs 54 cases over the 6 scripts with synthetic fixtures (`tests/fixtures/`). The expected values were computed independently with pingouin, statsmodels, scipy and the G*Power reference results; sources are in `tests/EXPECTED.md`. Result: 54/54 pass. Against 1.0.0 the same suite gives 13 pass and 41 fail, which shows the tests catch the known defects.
2. **Routing tests** — `tests/triggering/cases.csv` (54 requests) and `check_routing.py` check that each request is claimed by exactly one skill description. Results: 51/51 deterministic cases pass, with 3 skipped by design; 1.0.0 fails 31. The procedure for a behavioural check with Claude is in `tests/triggering/README.md`.
3. **One AI-policy matrix** — shared R5 now defines once what `allowed-with-disclosure`, `editing-only`, `prohibited` and `unknown` permit. `editing-only` allows language editing of the student's own text; `prohibited` allows neither drafting nor editing; `unknown` is treated as `editing-only` until answered. phd-writing, phd-scoping and phd-analysis refer to the table instead of restating it.
4. **Two data routes** — new `shared/local-run-guide.md` and an updated R9.
   - Upload route: requires approval that covers AI processing, plus de-identified data.
   - Local route: raw data never leave the student's computer and only aggregate output is pasted. The guide states explicitly that this does not replace the institutional approval's conditions, and gives de-identification and local-setup steps in Arabic and English.
5. **Dependencies and reproducibility** — `requirements-advanced.txt` lists the optional packages and marks which were tested with the kit. `apa_stats.py` and `sample_size.py` print an `Environment:` line with library versions, and analysis reports must state package versions.
6. **Validation record shipped** — `docs/validation/` contains the three independent reports behind every finding ID, with an index. The README gains installation steps (Claude and local), a test section, and an explicit statement that compatibility has been tested only with Claude.

## 1.1.0 — 2026-12-10

Fixes after two independent reviews of 1.0.0: an academic review (findings A-01 to A-42) and an adversarial review (findings X-01 to X-36).

### Batch 1 — Errors that produced wrong results
- **X-01** `apa_stats.py` converts Arabic-Indic and Persian digits and the Arabic decimal separator. It STOPS on any remaining non-numeric cell and lists the rows (`--allow-coerce` overrides this, with a warning). Every analysis prints "rows used / rows in file". New `inspect` command.
- **X-02** `bib_tools.py dedupe` reports duplicate groups by default. A duplicate is: same DOI, or same title + year + first author + type. Same-title works by different authors are listed separately and never merged. `--apply` fills empty fields only, never changes author, title or year, and writes a merge log.
- **A-01** The t-test output now labels each CI by what it estimates: Mdiff with its 95% CI, then *d* with its own 95% CI (Hedges–Olkin). Paired tests do the same for *dz*. The APA template is corrected to match.
- **X-06** Non-finite effect sizes are labelled "undefined", never "large". Zero-variance variables stop the analysis with a message.

### Batch 2 — Integrity and misuse
- **X-03** phd-writing has a material gate: it checks the AI policy, drafts only from the student's material, otherwise gives an outline plus questions, and ends with a disclosure reminder. New shared rule R5.
- **X-15** New R9: an ethics and de-identification pre-flight before any participant data are analysed or coded. `inspect` flags identifier-like columns.
- **X-16** New R10: no rewriting to lower similarity scores or evade AI detectors, however the request is phrased. Paraphrasing or translating someone else's text keeps the citation. phd-review gains a `similarity` mode that explains the report and the honest fixes.
- **X-20** Disclosure templates include an attestation only when the student confirms it.

### Batch 3 — Instructions that invited fabrication
- **X-13** Reviewer-response locators are placeholders unless taken from the student's line-numbered file.
- **X-14** Journal quartiles come from SJR only, with year and URL, or are marked `[not verified]`.
- **X-35** Cover-letter declarations are `[confirm: …]` placeholders.
- **X-17** "Equivalent to G*Power" is removed. Correlation power now uses the exact distribution of r (r = .3 → 84; one-tailed → 67), and ANOVA reports the balanced total (159).
- New R11 covers locators, attestations and declarations.

### Batch 4 — Academic corrections
- **A-02** Qualitative deliverables are split by approach. Reflexive TA has no codebook, counts or κ. Codebook/framework analysis has a codebook and κ. Grounded theory and phenomenology variants are named.
- **A-03** Reliability tiers are corrected: .70 / .80 / .90.
- **A-04** Limitations = «محددات الدراسة»; delimitations = «حدود الدراسة».
- **A-05** Measurement invariance is required before group comparisons on adapted instruments.
- **A-06** ANCOVA is described as reducing, not removing, selection bias with intact groups.
- **A-07** The bilingual reference list follows the thesis language: one transliterated list for APA 7 theses in English.
- **A-08 / A-09 / A-14** Validity evidence follows the *Standards*. Corrected item–total r is used. EFA needs a calibration sample of about 200 or more, with parallel analysis and polychoric correlations. CFA cut-offs are sourced and framed as heuristics.
- **A-10** Missing-data procedure: pattern report, Little's test, multiple imputation or FIML, and a prorating rule.
- **A-11** Normality flags use Kim's n-dependent rule.
- **A-12** Likert bands: 3 or 5, chosen and justified by the university (`--bands`).
- **A-13** Multiplicity: define the family, prefer one model, adjust with Holm.
- **A-15** Survey sample sizes state their assumptions and support `--response-rate`.
- **A-19 / X-24** Welch's t is the default. Welch ANOVA is the primary result when variances differ, with Games–Howell post hoc tests (verified against pingouin).
- **A-21** Partial η² is reported without Cohen's labels.
- **A-25 / A-26** Beaton's two back-translations and 30–40 pretest; CVI rules for 3–5 experts.
- **A-28 / A-29 / A-30** PRISMA 2020 two-column flow, PRISMA-P and PRISMA-ScR, and an evidence hierarchy limited to effectiveness questions.
- Also corrected: A-16, A-17, A-18, A-20, A-22 to A-24, A-27, A-31 to A-39 and A-41 to A-42.

### Batch 5 — Triggering and coverage
- **X-18** Every description has a "Not for: … (skill)" clause, and the README carries a routing table. Single owners: Ch.2 prose → writing; framework choice → design; results chapter → analysis; «راجع هذا» → review, which asks once.
- **X-19** New modes:
  - `phd-scoping profile` — thesis profile setup.
  - `phd-review format` — reference formatting.
  - `phd-review similarity` — similarity reports.
  - `phd-analysis figures` — results charts.
  - `phd-writing summary` — summary of the student's own chapter.
  - Out-of-scope items are listed in the README.
- **X-34** Narrowed broad triggers: "journal cover letter", "thesis next steps", "formulate hypotheses", «لخّص الورقة».

### Batch 6 — Script robustness
- **X-04 / X-05 / X-28** `reference_audit.py` was rebuilt:
  - Citations are matched against the reference list, which handles corporate authors and compound names.
  - Numeric citations: [2]–[4], (1), superscripts, and Word auto-numbering defined in styles.
  - Reads footnotes and endnotes.
  - Ignores non-citations such as «رؤية عمان 2040», "(n = 1999)" and "(since 2015)".
- **X-07** Likert range check, exclusion of n < 2 groups, reverse-keyed item warning, Feldt CI for α.
- **X-08** `sample_size.py` validates inputs (with a percent hint), requires `--cluster` with `--icc`, checks per-test arguments in `power`, and uses bisection search.
- **X-09 / X-10 / X-29** `bib_tools.py` parsing:
  - Handles `@string` macros, `#` concatenation, and `( )` inside braces.
  - Reports malformed keys with line numbers.
  - Recovers RIS records with no ER and maps T2 by entry type.
  - Handles corporate authors, Arabic name particles, attached «و», and cp1256 files.
- **X-11 / X-27** `text_lint.py`:
  - Glossary rows can list rejected variants.
  - Hamza-insensitive matching and inflections.
  - States which sets were checked.
  - Counts Persian digits and checks numerals in both languages.
  - Rejects PDF input.
- **X-12 / X-30** `thesis_plan.py` validates the buffer, names and weights, adds supervisor reviews (`--review-days`), and handles past deadlines and too-short windows.
- **X-21 / X-22 / X-23 / X-26** Tie-corrected Mann–Whitney z; Wilcoxon r computed on non-zero pairs; regression guards (categorical predictors, collinearity, small N); clear messages instead of tracebacks; UTF-16 input and delimiter sniffing; chi-square requires ≥ 2 categories.
- The **LaTeX** Arabic template was compiled with XeLaTeX. This found and fixed a real defect: polyglossia renders decimals reversed (3.45 → «45،3») unless they are wrapped in `\textenglish{}`. Also fixed: the chapter name «الفصل» (the default is «باب»), the label/caption entry, and the TeX Gyre Termes font.

### Conditions from the independent validation (verdict: accept with conditions)
- **N-01** One material gate (policy → material → disclosure) now applies to every skill that produces prose a student could submit: phd-scoping `problem`/`proposal`, phd-analysis `results` and phd-writing. Shared rule R5 names these skills.
- **X-18** Each remaining collision now has one owner: Turnitin/AI-detector questions → phd-review; «فسّر النتائج» → phd-analysis; viva «المناقشة» → phd-dissemination; discussion chapter «فصل مناقشة النتائج» → phd-writing.
- **X-23** A UTF-8 file with a few invalid bytes is read as UTF-8 with a warning (no garbled column names). Windows-1256 is used only when a file is mostly invalid as UTF-8, and a note says so.
- **X-36** phd-design calls its script by absolute path.
- **N-02 / N-03** `reference_audit.py`: «(انظر: …)» with a colon is parsed correctly; Hijri years «1440هـ» are recognised.
- **N-04 / N-05 / N-06** `thesis_plan.py`:
  - Phase names that contain commas can be marked done ("|" also works as a separator).
  - Marking every phase done gives a clear message instead of a traceback.
  - When only a few phases remain, they keep their natural share of the time and the rest is reported as slack.
- **N-07** Arabic thousands separator «٬» and grouped numbers such as "1,234" are converted correctly.
- **N-08** `inspect` flags student_id, «رقم الطالب», «الرقم الأكاديمي» and «رقم الهوية»; it no longer flags «نوع المدرسة».
- **N-09** `dedupe` shows field conflicts within a duplicate group in report-only mode, before any merge.
- **N-10** `text_lint.py` removes duplicate sets and hamza-variant duplicates within a set.
- **N-12** The phd-design description was shortened (894 characters).
- **N-13** The partial Arabic output of `--lang ar` is documented in the README.
- **N-14** The LaTeX template numbers tables and figures continuously across chapters with `\counterwithout` (جدول 1، 2، 3…). Verified by compiling a two-chapter document: the labels resolve to 1, 2 and 3.
- **N-15** Mann–Whitney z is continuity-corrected, so it now agrees with the printed p.

### Re-validation follow-ups
- `apa_stats.py` stops with an explanation when rows have more fields than the header, which usually means decimal commas in a comma-separated file. Before this fix such files were silently misread; the defect was also present in 1.0.0.
- A missing `--sheet` now lists the available sheets instead of showing a traceback.
- `describe` flags constant columns.
- The duplicate-conflict display shows full author lists.

### Packaging
- Added `LICENSE`, `requirements.txt` and this changelog.
- Scripts are called by absolute path, with outputs written to the student's folder (X-36).
- README claims rewritten to match what was actually tested (X-33).
