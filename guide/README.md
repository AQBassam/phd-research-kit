# Operating guide sources — مصادر دليل التشغيل

The Arabic operating guide ships in two built forms, attached to each GitHub release:

- `دليل تشغيل حزمة الباحث vX.Y.Z.pdf` — an A4 booklet for printing.
- `دليل تشغيل حزمة الباحث vX.Y.Z.html` — one self-contained page that works offline (fonts embedded, no network requests).

| File | Role |
|---|---|
| `index.html`, `style.css` | Print source (Paged.js, A4, RTL, Tajawal) |
| `render.py` | `python render.py index.html out.pdf` (Playwright + Chromium) |
| `build_web.py`, `web.css`, `web.js` | `python build_web.py` → `guide-web.html` (offline page; asserts 2 parts and 15 chapters) |
| `test_web.py` | Opens the offline page with the network disabled: fonts, search, mobile overflow, errors |
| `paged.polyfill.js` | Paged.js 0.4.3 (MIT) |
| `fonts/` | Tajawal and JetBrains Mono woff2 (SIL Open Font License 1.1) |

```bash
pip install playwright && playwright install chromium
cd guide && python render.py index.html guide.pdf && python build_web.py && python test_web.py
```

Paged.js note: the page container must stay `direction: ltr` with `section { direction: rtl }`; an RTL root
makes Paged.js truncate pages.
