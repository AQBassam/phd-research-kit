# Citation Styles — أنماط التوثيق

Use the style recorded in `thesis-profile.md`. If none is recorded, ask once; default to **APA 7** for social sciences/education, **IEEE** for engineering/computing, **Vancouver** for medicine/health.

All rules in `integrity-rules.md` R1 apply: never fill a missing field.

## APA 7

**In-text:** (Author, Year) · (Author & Author, Year) · 3+ authors: (Author et al., Year) · quote: (Author, Year, p. 12)
**Arabic in-text:** (الحارثي، 2020) · (الحارثي والبلوشي، 2020) · (الحارثي وآخرون، 2020) · (الحارثي، 2020، ص 12)

**Journal article**
`Author, A. A., & Author, B. B. (Year). Title of article in sentence case. *Journal Name in Title Case*, *Volume*(Issue), pages. https://doi.org/xxxx`

**Book**
`Author, A. A. (Year). *Title of work in sentence case* (Edition ed.). Publisher.`

**Chapter in edited book**
`Author, A. A. (Year). Chapter title. In E. Editor (Ed.), *Book title* (pp. x–y). Publisher.`

**Thesis/dissertation**
`Author, A. A. (Year). *Title* [Doctoral dissertation, University Name]. Database or URL.`

**Report / grey literature**
`Organization. (Year). *Title* (Report No. x). URL`

**Arabic journal article (APA adapted)**
`الحارثي، سالم بن علي. (2020). عنوان البحث. *اسم المجلة*، *المجلد*(العدد)، الصفحات. https://doi.org/xxxx`

Arabic references: surname first followed by Arabic comma «،», full given names when known. Keep «بن/بنت» as part of the name. Use Western numerals (0–9).

## Ordering a bilingual reference list

Default: two sections — **المراجع العربية** first, then **References (English)** — each alphabetized in its own script. Ignore «ال» when alphabetizing Arabic surnames only if the university guide says so; otherwise alphabetize as written. If the university requires a single merged list or transliteration of Arabic references (common in English-language theses), follow the profile setting `bilingual_reference_list`.

## Chicago (Author-Date)

In-text: (Author Year, page) · Reference: `Author, First. Year. "Title." *Journal* Volume (Issue): pages. https://doi.org/xxxx.`

## IEEE

In-text: [1], [2]–[4] numbered by first appearance.
Reference: `[1] A. Author, B. Author, "Title," *Abbrev. Journal*, vol. x, no. x, pp. xx–xx, Mon. Year, doi: xxxx.`

## Vancouver

In-text: superscript or (1) numbered by first appearance.
Reference: `1. Author AA, Author BB. Title. Abbrev Journal. Year;Vol(Issue):pages. doi:xxxx`

## Field checklist (flag what's missing)

| Type | Required fields |
|---|---|
| Journal article | authors, year, title, journal, volume, pages or article number, DOI if exists |
| Book | authors/editors, year, title, publisher, edition (if not 1st) |
| Chapter | chapter authors, year, chapter title, editors, book title, pages, publisher |
| Thesis | author, year, title, degree type, institution |
| Web/report | author/org, year (or n.d.), title, URL, accessed date if content changes |
