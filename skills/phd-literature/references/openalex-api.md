# OpenAlex and Crossref — reference for searching and verification

`scripts/lit_search.py` uses these services. Preferred path: the student runs the script on their own
computer (internet access, `--mailto`). This file is for Claude when the script cannot run in-session.

## OpenAlex (api.openalex.org) — free, open scholarly index

| Need | URL pattern |
|---|---|
| Search titles, abstracts, full text | `/works?search=assessment%20literacy&filter=from_publication_date:2015-01-01,to_publication_date:2025-12-31&per-page=25&select=id,doi,display_name,publication_year,authorships,primary_location,type,language,cited_by_count,is_retracted` |
| Title + abstract only | `/works?filter=title_and_abstract.search:assessment%20literacy` |
| By language / type | add `language:ar`, `type:article` inside `filter=` (comma = AND, `\|` = OR) |
| One work by DOI | `/works/doi:10.1016/j.tate.2016.05.010` |
| References of a work (backward) | `/works/W123?select=id,referenced_works` then `/works?filter=openalex_id:W1\|W2\|…` |
| Works citing a work (forward) | `/works?filter=cites:W123` |
| Retraction flag | field `is_retracted` |
| Paging beyond 10 000 | `cursor=*`, then `meta.next_cursor` |

Notes: Boolean AND/OR/NOT in uppercase; quotes for phrases; stemming, no wildcard. Coverage of
Arabic-language journals is thin: OpenAlex never replaces an Arabic database search. Add
`mailto=you@uni.edu` (polite pool). If OpenAlex requires an API key for the student's volume, the
script reads `--api-key` or the `OPENALEX_API_KEY` environment variable.

## Crossref (api.crossref.org) — DOI registration metadata

- `/works/{doi}` returns `message.title`, `message.author[].family`, `message.issued.date-parts`,
  `message.container-title`, and notices in `message["updated-by"]` / `message["update-to"]`
  (types such as retraction, withdrawal, correction). HTTP 404 = the DOI is not registered with
  Crossref (it may be a DataCite or mEDRA DOI: check `https://doi.org/{doi}`).
- Neither Crossref notices nor OpenAlex `is_retracted` is complete. For each included study also look
  at the publisher's page; a "RETRACTED" banner there settles it.

## When the script cannot run here (fallback through the fetch tool)

1. Say first that the documented route is the local script and offer `shared/local-run-guide.md`.
2. If the student wants it done here: fetch the API URL with the fetch tool and ask for **the exact
   field values as JSON, unchanged** (id, doi, display_name, publication_year, first author,
   is_retracted). The fetch tool summarises pages with a smaller model, so:
   - keep `per-page` ≤ 25 so nothing is dropped;
   - add to records.csv only values present in the returned text; never complete a field from memory;
   - re-fetch `/works/doi:…` for every study that will be **included** and compare title and year before
     marking it verified;
   - log each fetch in search_log.csv as database "OpenAlex (fetched in session)", with the URL in
     `filters` and the `meta.count` as hits.
3. Results obtained this way are fine for scoping. For the thesis's reported search, the student
   should re-run the same strings with the script (or the database itself) and keep that log.
