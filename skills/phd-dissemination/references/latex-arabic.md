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
| `Reference 'fig:x' undefined` | `\label` missing or placed before `\caption` | Put `\label` after `\caption`; compile twice |
| `Overfull \hbox` | Line too long (warning) | Rephrase, allow hyphenation, `\sloppy` locally, or resize table |
| `Float(s) lost` | Float inside a box/minipage or marginpar | Move figure/table out |
| `Too many unprocessed floats` | Many figures queued | `\clearpage` or `[htbp]`, package `placeins` |
| `Package bidi Error: Oops! you have loaded package … after bidi` | Package loaded after polyglossia/bidi | Move that `\usepackage` above polyglossia |
| `Package inputenc Error: Unicode character` | Non-ASCII under pdfLaTeX | Use XeLaTeX/LuaLaTeX (required for Arabic) |
| `I can't find the format file` | Compiler mismatch | Choose XeLaTeX in Overleaf Menu → Compiler |
| biblatex `Please (re)run Biber` | Backend mismatch | `backend=biber` and run biber, not bibtex |
| `Dimension too large` | Plot/coordinate overflow (pgfplots/TikZ) | Rescale data or `restrict y to domain` |

## Arabic / RTL setup (XeLaTeX)
```latex
\documentclass[12pt,a4paper]{report}
\usepackage{fontspec}
\usepackage{polyglossia}
\setmainlanguage[numerals=maghrib]{arabic}   % maghrib = Western digits 0–9
\setotherlanguage{english}
\newfontfamily\arabicfont[Script=Arabic]{Amiri}      % or Tajawal / university font
\newfontfamily\arabicfontsf[Script=Arabic]{Tajawal}
\setmainfont{Times New Roman}                         % Latin text
% polyglossia loads bidi automatically under XeLaTeX — do not load bidi again
\begin{document}
نص عربي \textenglish{English text} يستمر.
\end{document}
```
Notes:
- Compile with XeLaTeX (or LuaLaTeX with `babel` + `\babelprovide[import, main]{arabic}`).
- Load `hyperref` (and most layout packages) **before** polyglossia: bidi, which polyglossia loads for Arabic, must come after them. Error "bidi should be loaded last" = wrong load order.
- Western numerals in polyglossia: `numerals=maghrib`.
- Bilingual bibliography: biblatex with `\addbibresource`, set `langid` per entry (`langid = {arabic}`) so punctuation and direction render correctly.
- Fonts must be installed on the system (Overleaf ships Amiri; upload Tajawal .ttf files to the project and load by file name if needed).
