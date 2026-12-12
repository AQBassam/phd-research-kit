# Independent validation — 1.8.1 (AL-xx findings)

Reviewer: a fresh AI agent that did not build the change, working on a clean export with its own inputs, with live
calls to doi.org, Crossref, OpenAlex and Semantic Scholar. It is not a human peer review. This file condenses its
reports and adds the fix map.

| Round | Verdict | Findings | Fix |
|---|---|---|---|
| 1 | Not ready | Major: valid DOIs called broken because of how they are written (LaTeX, Markdown, `[doi]`, `?download`, `/full`, line wrap). Major: "corrections not checked" silent on screen. 8 minor (guide count, replay message, unencoded link, bare-DOI lists, no-DOI option, publisher errors, unsearched second source, `--mailto`) | AL-05, AL-06, AL-07 and skill text |
| 2 | Not ready | Major (introduced by the round-1 fix): a DOI that works only when shortened showed as "works" without notice. Major: percent-encoded links called broken. 4 minor | AL-08 |
| 3 | Ready | 2 minor: publisher URLs listed under `DOI TO CORRECT`; `doi.org/` without scheme not seen as a bare link | AL-09, checked by the suite only |

Not tested: whether a model follows the instructions added to the skills (AL-02 to AL-04); their tests check that
the text is present.
