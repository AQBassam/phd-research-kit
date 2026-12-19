# Operating guide sources — مصادر دليل التشغيل

**The text of the guide lives in `docs/guide/` (one Markdown file per chapter). Edit it there, not here.**
`guide/index.html` is generated and not kept in git.

The guide is published in three forms, all built from `docs/guide/`:

- **On the site**, at https://bahith.bassamailab.xyz/guide/ (`tools/build_site.py`), with a "حفظ كـ PDF / طباعة"
  button that prints with `@media print` in `web.css` (A4, light colours, no menus).
- **Offline page**, `researcher-kit-guide-vX.Y.Z.html` and `researcher-kit-guide-latest.html`, attached to each release.
- **PDF booklet** (Paged.js), built by hand when wanted: `render.py`. Releases no longer attach it.

| File | Role |
|---|---|
| `../docs/guide/*.md`, `../docs/guide/meta.yml` | The text: chapters, parts, cover figures |
| `../docs/guide/glossary.yml` | The glossary of chapter 15, filled in where the chapter has `{{GLOSSARY}}`; each row gets an id `g-…` and its own hit in the instant search |
| `template.html` | The page around the text: cover, table of contents, `{{VERSION}}`, `{{DATE}}` |
| `../tools/build_docs.py` | `docs/guide` + `template.html` → `index.html`; also `llms.txt`, `llms-full.txt` |
| `style.css`, `render.py`, `paged.polyfill.js` | PDF booklet: `python render.py index.html out.pdf` (Playwright + Chromium; Paged.js 0.4.3, MIT) |
| `build_web.py`, `web.css`, `web.js` | `python build_web.py` → `guide-web.html` (offline); `--hosted DIR` → the site's `/guide/` |
| `test_web.py` | Opens the offline page with the network disabled: fonts, search, print button, mobile overflow, errors |
| `template-en.html`, `test_web_en.py` | The English guide: its template (`build_docs.py --lang en` → `index-en.html`; `build_web.py --lang en` → `guide-web-en.html`, or the site's `/guide/en/`), and the same offline checks in English plus the language link |
| `fonts/` | Tajawal and JetBrains Mono woff2 (SIL Open Font License 1.1) |

```bash
pip install -r tools/requirements.txt
python tools/build_docs.py                      # guide/index.html, build/llms.txt, build/llms-full.txt
cd guide && python build_web.py                 # guide-web.html
pip install playwright && playwright install chromium
python test_web.py && python render.py index.html guide.pdf
```

In Markdown, the guide's boxes (callouts, cards, tables with classes, scripts) stay as HTML blocks; headings take an
id with `{#id}` and a paragraph a class with `{: .small }` on the next line. Write `{{VERSION}}` where the text means
the current version; the build fills it in. Historical versions ("new in 1.7.0") are typed.

Paged.js note: the page container must stay `direction: ltr` with `section { direction: rtl }`; an RTL root
makes Paged.js truncate pages.
