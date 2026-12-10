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
   ```
2. Run it on your computer.
3. Copy **only the printed output** (it contains aggregate statistics, never individual rows) and paste it to Claude.
4. Claude interprets the results, writes the APA text and suggests the next command.

The `inspect` command prints column names and counts but no individual values from text columns. If a column name itself identifies someone, rename it before pasting. When a script stops on invalid cells it shows the **row numbers only**; the cell values are hidden by default. Add `--show-values` only on your own screen to see them, and do not paste that output.

**Arabic summary — خلاصة بالعربية**
في المسار المحلي تبقى البيانات الخام على جهازك، ولا يرى Claude إلا المخرجات المجمّعة التي تلصقها (متوسطات ونتائج اختبارات). هذا المسار يحمي البيانات من الرفع، لكنه لا يُغني عن الالتزام بشروط الموافقة المؤسسية في التخزين والوصول ومدة الاحتفاظ.
