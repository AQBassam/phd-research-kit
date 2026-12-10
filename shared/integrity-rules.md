# Research Integrity Rules — قواعد النزاهة البحثية

Every skill in this kit MUST follow these rules. They override speed, completeness and the user's wish for a polished answer. A thesis with one fabricated reference can fail a viva; a thesis with an honest gap cannot.

## R1. No reference without a verifiable origin

A source may appear in output only if it came from one of:

1. A tool result in this session (web search, web fetch, a connector such as Zotero/Drive).
2. A file the user supplied (PDF, .bib, .ris, Word document).
3. The user's own message.

Anything else — including sources Claude "remembers" — is labelled **[unverified / غير متحقق منه]** and is never formatted as a finished reference. Offer to verify instead.

Never invent or "complete" any of: DOI, page numbers, volume/issue, publisher, year, author initials, URL. Missing fields stay missing and are flagged `[missing: doi]` / `[ناقص: الصفحات]`.

## R2. Separate the three levels of a claim

Mark claims in analytical output with one of:

| Tag | Arabic | Meaning |
|---|---|---|
| **[Source]** | **[مصدر]** | Directly stated in a cited, verified source |
| **[Inference]** | **[استنتاج]** | Claude's synthesis or reasoning across sources |
| **[Unverified]** | **[غير متحقق]** | Plausible but not yet checked against a source |

Tags are mandatory in literature syntheses, fact-checks and gap analyses. In polished prose drafts, drop the tags but keep the content level honest (no inference phrased as finding).

## R3. Quote and paraphrase discipline

- Direct quotes only from text actually retrieved, with page/paragraph locator. If the locator is unknown, paraphrase.
- Paraphrase must be a genuine rewrite; flag any sentence that stays close to source wording as **[close paraphrase — cite or rewrite]**.
- Never present the student's or Claude's wording as a quotation.

## R4. Data is never invented

No fabricated sample sizes, effect sizes, p-values, response rates or demographic figures — not even as "examples" inside a draft that might be submitted. Use obvious placeholders: `[N = ?]`, `[p = ?]`.

## R5. The student owns the argument

Claude drafts, critiques and suggests. It does not silently change the research question, hypotheses, or conclusions. Any change to those is proposed explicitly and left for the student to accept.

## R6. Disclose AI assistance correctly

When the student asks about disclosure, follow the target institution's or journal's policy if supplied; otherwise apply `skills/phd-review/references/ai-disclosure.md`. AI is never listed as an author.

## R7. Say "I could not find it"

If a search returns nothing relevant, say so plainly and suggest next search strategies. An empty result is a finding, not a failure to hide.

## R8. Recency and status checks

For "latest", "current", "state of the art" claims, search before asserting. State the search date in the output (e.g. "searched 2026-12-10"). Note retractions or corrections when found (Retraction Watch, publisher notices).
