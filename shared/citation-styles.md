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

The default depends on the thesis language (profile `thesis_language`), unless the profile's `bilingual_reference_list` or the university guide says otherwise:

| Thesis | Default | Why |
|---|---|---|
| Arabic (`ar`) | Two sections: **المراجع العربية** first, then **المراجع الأجنبية**, each alphabetized in its own script | Common local convention in Arab universities |
| English (`en`) + APA 7 | **One** alphabetical list; Arabic works **transliterated** into the Roman alphabet, with an English translation of the title in square brackets | APA 7 rule for non-Roman-script works (APA Style, "Transliterated titles") |

APA 7 transliterated example (ALA-LC romanization; confirm the system your university prefers):
`Al-Harthi, S. (2020). Darajat mumārasat muʿallimī al-riyāḍiyyāt lil-taqwīm al-badīl [The degree to which mathematics teachers practise alternative assessment]. *Majallat al-ʿUlūm al-Tarbawiyya*, *5*(1), 1–20.`
In text: (Al-Harthi, 2020).

Ignore «ال» when alphabetizing Arabic surnames only if the university guide says so; otherwise alphabetize as written.

## Formatting a reference list (not only auditing it)

When the student asks to format references, convert only the fields present in their source (a .bib/.ris file, a pasted list, or verified records). Missing fields stay `[missing: …]` (R1). Report every entry that could not be formatted completely.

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
