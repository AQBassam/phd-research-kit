# Two routes for participant data — مساران لبيانات المشاركين

Claude reads this file when a student wants analysis of participant data (R9), and gives the student the steps for the route they choose.

## Which route? — أي مسار؟

| | Upload route — مسار الرفع | Local route — مسار التشغيل المحلي |
|---|---|---|
| Where the raw data are processed | In Claude's environment | On the student's own computer only |
| Required first | Ethics approval that covers AI processing **and** de-identified data | Python installed (once) |
| What Claude sees | The de-identified file | Only the aggregate output the student pastes (means, test results, tables) |
| Effort for the student | Lowest | One-time setup, then copy-paste commands |
| Institutional approval | Must cover AI processing | Still applies (storage, access, retention); the local route does not replace it |

If approval does not mention AI tools, or the data cannot be fully de-identified (small groups, free-text answers that name people), use the **local route**.

## De-identify before uploading — نزع الهوية قبل الرفع

1. Delete columns with names, phone numbers, e-mails, civil/national ID numbers, student numbers, addresses, and school names that identify individuals.
2. Replace them with codes (T01, T02 … / م1، م2 …); keep the key file separately, never upload it.
3. Check free-text answers for names, then remove or mask them.
4. Merge very small groups (e.g. a category with 1–2 people) whose members could be recognised.
5. Run `apa_stats.py inspect` on the file: no column should be flagged `IDENTIFIER?`.

## Local route, step by step — مسار التشغيل المحلي خطوة بخطوة

**One-time setup — الإعداد لمرة واحدة**
1. Install Python 3.10 or newer from python.org (Windows: tick "Add Python to PATH").
2. Download the kit (the `.plugin` file is a ZIP archive — rename it to `.zip` and extract it), or ask Claude for the single script you need.
3. Open a terminal in the extracted folder and run:
   ```bash
   python -m pip install -r requirements.txt
   ```
   Some computers use `python3` instead of `python`.

**Each analysis — لكل تحليل**
1. Claude gives the exact command, for example:
   ```bash
   python skills/phd-analysis/scripts/apa_stats.py "C:\Users\me\thesis\data.csv" inspect
   python skills/phd-analysis/scripts/apa_stats.py "C:\Users\me\thesis\data.csv" ttest --dv score --group gender --lang ar
   python skills/phd-analysis/scripts/apa_stats.py "C:\Users\me\thesis\data.csv" ttest --dv score --group gender --lang ar --docx results-tables.docx
   ```
   With `--docx` (1.8.0) the APA tables are also written to a Word file on your computer, right to left with `--lang ar`; it holds only aggregate statistics. ومع `--docx` تُكتب الجداول في ملف Word على جهازك بتنسيق APA، وفيه إحصاءات مجمّعة فقط.
2. Run it on your computer.
3. Copy **only the printed output** (it contains aggregate statistics, never individual rows) and paste it to Claude.
4. Claude interprets the results, writes the APA text and suggests the next command.

The `inspect` command prints column names and counts but no individual values from text columns. If a column name itself identifies someone, rename it before pasting. When a script stops on invalid cells it shows the **row numbers only**; the cell values are hidden by default. Add `--show-values` only on your own screen to see them, and do not paste that output.

**Arabic summary — خلاصة بالعربية**
في المسار المحلي تبقى البيانات الخام على جهازك، ولا يرى Claude إلا المخرجات المجمّعة التي تلصقها (متوسطات ونتائج اختبارات). هذا المسار يحمي البيانات من الرفع، لكنه لا يُغني عن الالتزام بشروط الموافقة المؤسسية في التخزين والوصول ومدة الاحتفاظ.

## Literature searching on your computer — البحث في الأدبيات على جهازك

The literature scripts handle no participant data; they run locally because they need internet access
to OpenAlex and Crossref, which a sandboxed session may not have. Same setup as above, then:

```bash
cd "C:\Users\me\thesis\literature"          # your dossier folder
python <kit>/skills/phd-literature/scripts/lit_dossier.py init --dir . --lang ar
python <kit>/skills/phd-literature/scripts/lit_search.py --mailto you@uni.edu search --query "\"assessment literacy\" AND teacher" --from 2015 --to 2025 --query-id Q1
python <kit>/skills/phd-literature/scripts/lit_search.py recall
python <kit>/skills/phd-literature/scripts/lit_dossier.py readiness --dir .
```
Global options (`--mailto`, `--save-fixtures`) go **before** the command name. Add
`--save-fixtures responses` to keep every raw response: anyone can later replay your searches with
`--fixtures responses` and get the same records (useful for your examiners). Paste the printed summaries
to Claude; share the CSV files when you want Claude to draft the matrix, appraisal or gaps.

في هذه المرحلة لا توجد بيانات مشاركين؛ سبب التشغيل المحلي هو حاجة البحث إلى الإنترنت فقط. احتفظ بمجلد `responses` فهو دليل قابلية إعادة البحث.

## Optional tools added in 1.6.0 — أدوات اختيارية أُضيفت في 1.6.0

None of these is needed for the kit to work. Each one runs on your computer, and only files you choose are exchanged.

**Do my references exist? — هل مراجعي موجودة فعلاً؟** (no extra install; needs internet)
```bash
python <kit>/skills/phd-review/scripts/ref_exists.py references.docx --mailto you@uni.edu --out ref_check.csv
```
It checks every entry against Crossref, OpenAlex and Semantic Scholar and gives VERIFIED, METADATA_MISMATCH,
UNCONFIRMED (an Arabic entry whose DOI record is in English: open the DOI and confirm it), NOT_FOUND or UNREACHABLE. NOT_FOUND means "not found in these indexes", never "fabricated": Arabic sources are often
indexed only in Dar Almandumah, Al Manhal or E-Marefa. Add `--save-fixtures responses` to keep the raw answers.
An optional Semantic Scholar key (`SEMANTIC_SCHOLAR_API_KEY`) avoids its rate limit.

**ASReview LAB (prioritised screening)** — `pip install asreview`, then `asreview lab`. Use
`lit_dossier.py asreview-export` to make the file it imports, and `asreview-import` to bring the decisions back to
`screening_log.csv`. Write the stopping rule in `protocol.csv` **before** screening.

**PaperQA2 (evidence from your PDFs)** — needs Python 3.11+, `pip install paper-qa`, and an LLM API key (by default
OpenAI). The PDF text is sent to the model provider you configure, so check your institution's policy first. See
`skills/phd-literature/references/paperqa-guide.md`.

**CAMeL Tools (Arabic morphology for `text_lint.py terms --morph camel`)** — needs Python 3.11 to 3.14 in its own
environment:
```bash
python -m venv camelenv
camelenv\Scripts\python -m pip install camel-tools        # macOS/Linux: camelenv/bin/python
camelenv\Scripts\camel_data -i light
camelenv\Scripts\python <kit>/skills/phd-language/scripts/text_lint.py terms chapter.docx --morph camel
```
The install brings in PyTorch and transformers (about 1 GB on disk), and the "light" data package is larger than its
name suggests: about 540 MB on disk (measured on Windows on 2026-12-10: 536 MB; the downloads alone include an 88.7 MB disambiguation model and several morphology databases). On some systems pip needs a Rust compiler to build one dependency. If anything is
missing, the script says so in one line and uses its built-in rules.

**QualCoder (qualitative coding)** — install it from its own site. `qual_exchange.py export-codebook` writes a
REFI-QDA codebook (`.qdc`) that QualCoder, NVivo, ATLAS.ti and MAXQDA can import; `import-coded` reads QualCoder's
"Report codes" CSV export. Export with **pseudonyms** as case or file names, never real names.

هذه الأدوات كلها اختيارية، وتعمل على جهازك. وما يُرسل إلى خدمات خارجية (نصوص ملفات PDF في PaperQA2، ومدخلات المراجع في
فحص الوجود) لا يتضمن بيانات مشاركين؛ ومع ذلك راجع سياسة جامعتك قبل إرسال نصوص غير منشورة إلى مزوّد نموذج لغوي.

## Meta-analysis on your computer (1.7.0) — التحليل البعدي محلياً

Effect sizes from published studies are not participant data, but the same commands run locally:
```bash
python <kit>/skills/phd-literature/scripts/effect_sizes.py batch --in extraction.csv --out effects.csv
python <kit>/skills/phd-literature/scripts/meta_analysis.py --in effects.csv --metric g --outcome "..." --plots figs --lang ar
```
`--plots` needs `pip install matplotlib` (and `arabic-reshaper python-bidi` for Arabic labels). Paste the printed
report, not the files, if you want Claude to help interpret it.
