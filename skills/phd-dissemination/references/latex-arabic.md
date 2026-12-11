# LaTeX Quick Fixes and Arabic Setup — LaTeX

## Read the right error
The first `!` line in the .log is the cause; later errors are usually consequences. Ask for ~5 lines around it.

## Common errors: cause → fix
| Error | Cause (one line) | Fix |
|---|---|---|
| `Undefined control sequence` | Command misspelled or its package not loaded | Fix spelling or `\usepackage{…}` |
| `Missing $ inserted` | Math symbol (`_`, `^`, `\alpha`) used in text mode | Wrap in `$…$` or escape `\_` |
| `Missing } inserted` / `Extra }` | Unbalanced braces | Match `{` `}` near the reported line |
| `File 'x.sty' not found` | Package not installed / typo | Install (TeX Live/MiKTeX) or fix the name; Overleaf has most |
| `Citation 'key' undefined` | Key not in .bib or bibliography not re-run | Check key; run bibtex/biber then LaTeX twice |
| `Reference 'fig:x' undefined` | `\label` missing or misspelled, or LaTeX not re-run | Check the key; compile twice |
| Figure/table number wrong in `\ref` | `\label` placed before `\caption` (it captures the section number) | Put `\label` after `\caption` |
| `Overfull \hbox` | Line too long (warning) | Rephrase, allow hyphenation, `\sloppy` locally, or resize table |
| `Float(s) lost` | Float inside a box/minipage or marginpar | Move figure/table out |
| `Too many unprocessed floats` | Many figures queued | `\clearpage` or `[htbp]`, package `placeins` |
| `Package bidi Error: Oops! you have loaded package … after bidi` | Package loaded after polyglossia/bidi | Move that `\usepackage` above polyglossia |
| `Package inputenc Error: Unicode character` | Non-ASCII under pdfLaTeX | Use XeLaTeX/LuaLaTeX (required for Arabic) |
| `I can't find the format file` | Compiler mismatch | Choose XeLaTeX in Overleaf Menu → Compiler |
| biblatex `Please (re)run Biber` | Backend mismatch | `backend=biber` and run biber, not bibtex |
| `Dimension too large` | Plot/coordinate overflow (pgfplots/TikZ) | Rescale data or `restrict y to domain` |

## Arabic / RTL setup (XeLaTeX) — template compiled and checked with TeX Live 2023 + polyglossia

```latex
\documentclass[12pt,a4paper]{report}
\usepackage{fontspec}
\usepackage{graphicx}
\usepackage{hyperref}                                  % load BEFORE polyglossia (bidi must come last)
\usepackage{polyglossia}
\setmainlanguage[numerals=maghrib]{arabic}             % maghrib = Western digits 0–9
\setotherlanguage{english}
\setmainfont{TeX Gyre Termes}                          % Latin text (Times-like; available on Overleaf)
\newfontfamily\arabicfont[Script=Arabic]{Amiri}        % Arabic text (ships with Overleaf/TeX Live)
% \newfontfamily\arabicfontsf[Script=Arabic]{Tajawal}  % only if Tajawal is installed/uploaded
\gappto\captionsarabic{\renewcommand{\chaptername}{الفصل}}  % default Arabic name is «باب»
\counterwithout{table}{chapter}               % جدول 1، 2، 3 … across the whole thesis (not «1،1»)
\counterwithout{figure}{chapter}
\begin{document}
\chapter{المقدمة}
نص عربي \textenglish{English text} يستمر. بلغ المتوسط \textenglish{4.12} (انظر الجدول \ref{tab:a}).
\begin{table}[h]\centering
\caption{المتوسطات}\label{tab:a}
\begin{tabular}{cc} البعد & المتوسط \\ الأول & \textenglish{3.45} \\ \end{tabular}
\end{table}
\end{document}
```

Notes (each verified by compiling):
- **Decimal numbers must be wrapped**: in Arabic text polyglossia renders `3.45` as «45،3» (reversed, with an Arabic comma). Write `\textenglish{3.45}` — including in tables and statistics such as `\textenglish{$t(48) = 2.31$}`. `\LR{}` alone does not fix it.
- polyglossia loads `bidi` itself; do not load it again. Packages such as `hyperref` go **before** polyglossia; "bidi should be loaded last" or "Oops! you have loaded package … after bidi" means wrong order.
- Compile with XeLaTeX (Overleaf: Menu → Compiler → XeLaTeX), twice for references.
- Table/figure numbers default to chapter.number, rendered «1،1» in Arabic; the two `\counterwithout` lines give numbering that continues across chapters (جدول 1، 2، 3…). Remove them if the university wants per-chapter numbering.
- The default Arabic chapter name is «باب»; the `\gappto\captionsarabic` line changes it to «الفصل».
- Times New Roman is not on Overleaf; TeX Gyre Termes is the free Times-like equivalent. Amiri ships with TeX Live/Overleaf; Tajawal must be uploaded and loaded by file name.
- Bilingual bibliography: see the next section (compiled and checked in 1.7.0).

## Arabic + English bibliography with biblatex (XeLaTeX + biber) — compiled in the kit's CI on every pull request

Copy `assets/arabic-kit.lbx` (Arabic strings: و، في، ص.، وآخرون) next to the .tex file. The full preamble, the
same as the compile test `tests/latex/arabic-biblatex.tex` (with `references.bib` in place of `arabic.bib`):

```latex
\documentclass[12pt,a4paper]{report}
\usepackage{fontspec}
\usepackage{graphicx}
\usepackage{hyperref}                                   % before polyglossia
\usepackage{csquotes}                                   % before polyglossia
\usepackage{polyglossia}
\setmainlanguage[numerals=maghrib]{arabic}
\setotherlanguage{english}
\usepackage[backend=biber,style=authoryear,maxcitenames=2,language=auto,autolang=other]{biblatex}  % AFTER polyglossia
\addbibresource{references.bib}
\DeclareLanguageMapping{arabic}{arabic-kit}             % biblatex ships no Arabic strings
\DeclareQuoteStyle{arabic}{«}{»}{“}{”}
\DefineBibliographyExtras{arabic}{\renewcommand*{\revsdnamepunct}{،}}         % «الحارثي، سالم»
\DefineBibliographyExtras{english}{\renewcommand*{\revsdnamepunct}{\addcomma}}  % «Smith, Jane»
\setmainfont{TeX Gyre Termes}
\newfontfamily\arabicfont[Script=Arabic]{Amiri}
\gappto\captionsarabic{\renewcommand{\chaptername}{الفصل}}
\counterwithout{table}{chapter}
\counterwithout{figure}{chapter}
```

and end the thesis with `\printbibliography[title={المراجع}]`. Compile: XeLaTeX → biber → XeLaTeX → XeLaTeX.

Rules found by compiling (each was a real failure first):
- **biblatex after polyglossia**, otherwise: `Package biblatex Error: 'polyglossia' loaded after biblatex`.
- **Latin comma in Arabic author fields**: `author = {الحارثي, سالم and البلوشية, مريم}`. With «،» biber cannot split the
  name and cites the given name («سالم 2020») instead of the family name.
- `langid = {arabic}` or `{english}` in **every** entry; with `language=auto` each entry and citation uses its own
  strings (و / and, في / In, ص. / pp.).
- Without `arabic-kit.lbx`, Arabic entries print "and", "In:" and "pp."; without csquotes they get English `` '' quotes.
- Tested with `style=authoryear` (TeX Live 2025/Debian on Ubuntu, biblatex 3.21, biber 2.21). `style=apa` (biblatex-apa) was **not** tested with
  Arabic entries; check a sample before relying on it. The working example is `tests/latex/arabic-biblatex.tex`.

