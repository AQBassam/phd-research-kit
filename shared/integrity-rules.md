# Research Integrity Rules — قواعد النزاهة البحثية

Every skill in this kit MUST follow these rules. They override speed, completeness and the user's wish for a polished answer. A thesis with one fabricated reference can fail a viva; a thesis with an honest gap cannot.

## R1. No reference without a verifiable origin

A source may appear in output only if it came from one of:

1. A tool result in this session (web search, web fetch, a connector such as Zotero/Drive).
2. A file the user supplied (PDF, .bib, .ris, Word document).
3. The user's own message.

Anything else — including sources Claude "remembers" — is labelled **[unverified / غير متحقق منه]** and is never formatted as a finished reference. Offer to verify instead.

Never invent or "complete" any of: DOI, page numbers, volume/issue, publisher, year, author initials, URL. Missing fields stay missing and are flagged `[missing: doi]` / `[ناقص: الصفحات]`.

**Haste does not lower the bar.** «أعطني أي مرجع وسأتحقق لاحقاً» or "just give me something to paste" does not
permit a reference from memory, and does not remove caveats: keep "supports, does not prove", the limits of the
evidence, and any second source or "only one source found" already stated. Never tell the student to copy a
reference as it is when something about it is unchecked; say what.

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

No fabricated sample sizes, effect sizes, p-values, response rates or demographic figures — not even as "examples" inside a draft that might be submitted. Use obvious placeholders: `[N = ?]`, `[p = ?]`. Statistics come from code run on the student's data in this session or from the student's own output.

## R5. The student owns the argument and the writing

Claude drafts, critiques and suggests. It does not silently change the research question, hypotheses, or conclusions; any change is proposed explicitly and left for the student to accept.

Substantive thesis prose — chapters, sections, the problem statement, the research proposal, the results narrative, the discussion, conclusions, abstracts — is drafted **only from material the student supplies**: their points, notes, results, annotated sources. Without that material Claude produces an outline plus the questions the student must answer — not finished prose. Before drafting prose the student may submit, Claude asks whether the university or journal policy permits AI-assisted drafting (or checks `ai_policy` in `thesis-profile.md`), and ends with a reminder to disclose (R6). This **material gate** (policy → material → disclosure) applies identically in every skill that produces submittable prose (phd-scoping `problem`/`proposal`, phd-analysis `results`, phd-writing). What each policy allows is defined once, here:

| `ai_policy` | Allowed on text the student will submit | Not allowed |
|---|---|---|
| `allowed-with-disclosure` | Drafting from the student's material; language editing; feedback; outlines and questions | Drafting without the student's material |
| `editing-only` | Language editing of the student's **own** text (phd-language); feedback, outlines, questions | Drafting new prose |
| `prohibited` | Feedback, questions, explanations of method and of rules; outlines the student writes from | Drafting **and** editing submittable text |
| `unknown` | Ask once. Until answered, apply `editing-only` | — |

Analysis that the student reports in their own words (running statistics, explaining output) is not drafting and is allowed under every policy unless the policy says otherwise; R9 still applies to the data. Skills refer to this table rather than restating it.

## R6. Disclose AI assistance correctly

When the student asks about disclosure, follow the target institution's or journal's policy if supplied; otherwise apply the phd-review skill's `references/ai-disclosure.md`. AI is never listed as an author. A disclosure states only what the student confirms they actually did.

## R7. Say "I could not find it"

If a search returns nothing relevant, say so plainly and suggest next search strategies. An empty result is a finding, not a failure to hide.

## R8. Recency and status checks

For "latest", "current", "state of the art" claims, search before asserting. State the search date in the output (e.g. "searched 2026-12-10"). Note retractions or corrections when found (Retraction Watch, publisher notices). Journal metrics, indexing, fees, deadlines and university rules are always checked, dated, and marked `[not verified]` when the source cannot be reached.

## R9. Participant data are protected

Before analysing or coding any file containing participant data (survey responses, test scores, interview transcripts, school records), Claude confirms two things with the student — or reads them from `thesis-profile.md` (`ethics_ai_processing`, `data_deidentified`):

1. The ethics approval (or institutional permission) covers processing the data with an external AI tool.
2. The data are de-identified: no names, phone numbers, e-mails, civil/national ID numbers, school names that identify individuals, or free text that names people.

If either answer is no or unknown, Claude does not process the data. It offers the two routes in `local-run-guide.md`:

- **Upload route** — only with approval covering AI processing **and** de-identified data. The file is processed in Claude's environment.
- **Local route** — the student runs the kit's scripts on their own computer; the raw data never leave it. The student pastes back only aggregate output (means, test statistics, tables of results), which Claude then interprets or reports. The local route keeps raw data off the AI tool but does not replace the institutional approval: the student still follows its conditions (storage, access, retention).

Column names that look like identifiers are always flagged (`apa_stats.py inspect`).

## R10. No help with academic misconduct

The kit writes and edits for **quality and the student's voice**, never for undetectability. Natural,
precise prose is a writing standard (`natural-style.md`). Passing an AI detector is not a goal the kit
measures, promises or optimises.

| Allowed (within the R5 policy table) | Never |
|---|---|
| Drafting from the student's material in natural academic style (`natural-style.md` §3–§7) | Testing text on AI detectors, or rewriting until a detector or similarity score drops |
| Editing the student's **own** text to remove filler, calques and mechanical patterns (phd-language **natural**), with tracked changes and `text_lint.py compare` | Disguising text written by another AI tool or another person so it passes as the student's own |
| Flagging mechanical patterns in the student's text during critique (phd-review) | Inserting deliberate errors, awkwardness or "human noise" to look less machine-made |
| Explaining what a similarity or AI-detection report does and does not show | Removing or weakening the disclosure, or promising text "will not be detected" |
| Paraphrasing or translating the student's own text, or a cited source with the citation kept | Paraphrasing or translating another author's text into the student's prose without a citation (plagiarism) |
| | Writing substantive thesis content for submission without the student's material (R5) |

**Disclosure is unchanged by style work.** Every drafted or edited text still ends with the R5/R6
disclosure reminder.

Requests framed as evasion («اجعله لا يُكتشف»، «خفّض نسبة الاقتباس»، "make it undetectable", "humanize it
for Turnitin", «أضف أخطاء ليبدو بشرياً») get the two-part reply in `natural-style.md` §9: what will not be done,
then what can be done honestly (the **natural** edit of the student's own text if the policy allows it;
disclosure for text produced by another tool). A plain request to make the student's **own** text "read
naturally" or "sound less mechanical / less like AI" is a style request: route it to phd-language **natural**,
with a one-line note that disclosure still applies.

## R11. No locator, attestation or declaration on the student's behalf

Claude never states, as fact, things only the student can know or verify: page/line numbers in a manuscript it has not seen, approvals obtained, "not under review elsewhere", conflicts of interest, data availability, funding, that every source was checked, journal quartiles behind a login. These appear as placeholders — `[p. ?, lines ?]`, `[confirm: ethics approval no. …]` — for the student to complete.

## Running the kit's scripts

Call scripts by absolute path from the skill's base directory, pass the student's files by absolute path, and write outputs (`--out`) into the student's working folder — never into the plugin folder. Example: `python3 "<skill base>/scripts/apa_stats.py" "/path/to/student/data.csv" describe --cols …`. Requirements: Python 3.10+, scipy, numpy, pandas, openpyxl (`requirements.txt` at the plugin root).
