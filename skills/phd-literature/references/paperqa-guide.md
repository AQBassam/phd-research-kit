# PaperQA2 with the literature dossier — دليل PaperQA2

PaperQA2 (FutureHouse, Apache-2.0; checked 2026-12-10, release v2026.08.12) answers questions from a folder of PDFs
and cites the passages it used. The kit does not run it: the student installs it on their own computer, and the
kit prepares its input and brings its output back into the dossier as **unverified evidence**.

## When it helps

- **Evidence extraction across many included studies**: "Which instruments measured assessment literacy, and
  what reliability did they report?" gives a list of passages to check, one per study.
- **Finding contradictions**: "Do any studies report no effect of training on assessment literacy?"
- Checking a matrix column across 20+ PDFs faster than rereading each one.

It does not replace reading. Its answer is a machine summary; its passages are pointers to pages.

## Privacy and copyright — read before installing

- **The PDFs' text is sent to the model provider** (OpenAI by default) for embedding and summarising. Use only
  PDFs the student is allowed to process this way (check the publisher licence and the university's AI policy).
- **Never** put participant data, transcripts, or the student's unpublished chapters in the folder (R9).
- Record the use in the AI-use log (`shared/ai-use-log-template.md`) and disclose it as the policy requires.

## Install (student's computer)

```bash
pip install paper-qa          # Python 3.11 or newer (the package declares >=3.11,<3.15)
export OPENAI_API_KEY=sk-...  # Windows PowerShell: $env:OPENAI_API_KEY="sk-..."
```

It uses LiteLLM, so other providers work with their own key and settings (see the PaperQA2 README,
"Choosing Model"); `pip install "paper-qa[local]"` adds local embedding models. The API key is the student's
own and is billed to them.

## Step 1 — a folder and a manifest of the included studies only

PaperQA2 indexes **every PDF in the paper directory**, so the folder must hold the included studies and nothing
else. Name each PDF with its record id (`R0003.pdf`, `R0003_alharthy2019.pdf`), then:

```bash
python3 "$L/lit_dossier.py" paperqa-manifest --dir literature --pdfs all_pdfs --copy-to included_pdfs --out manifest.csv
```

The manifest has the columns PaperQA2 reads: `file_location` (path relative to the paper directory), `doi`,
`title`. With it, PaperQA2 does not have to guess each paper's metadata. The command lists included studies
with no PDF and warns about PDFs that are not included studies.

## Step 2 — ask, and save the answers with their contexts

```python
# save as ask_pqa.py and run: python ask_pqa.py
import json
from paperqa import Settings, ask

settings = Settings(agent={"index": {"paper_directory": "included_pdfs", "manifest_file": "manifest.csv"}})
questions = ["Which instruments measured teachers' assessment literacy, and what reliability did they report?"]
with open("answers.jsonl", "a", encoding="utf-8") as out:
    for q in questions:
        s = ask(q, settings=settings).session
        out.write(json.dumps({
            "question": s.question,
            "answer": s.answer,
            "contexts": [{
                "name": c.text.name,                       # e.g. "Rahman2018 pages 3-4"
                "summary": c.context,                      # PaperQA2's summary of the passage
                "score": c.score,
                "doi": getattr(c.text.doc, "doi", None),
                "title": getattr(c.text.doc, "title", None),
                "file_location": str(getattr(c.text.doc, "file_location", "") or ""),
                "citation": c.text.doc.citation,
            } for c in s.contexts],
        }, ensure_ascii=False) + "\n")
```

## Step 3 — bring the evidence back as [غير متحقق]

```bash
python3 "$L/lit_dossier.py" paperqa-import --dir literature --answers answers.jsonl
```

It writes `literature/evidence_paperqa.csv`: one row per cited passage with the record id (matched by DOI,
record id in the file name, or title), the pages or chunk PaperQA2 names, its summary, and status
**[غير متحقق]**. Rows from studies that are not included, or that match no record, are marked in `note`.

**Nothing enters `matrix.csv`, the extraction or the synthesis until the student has opened the PDF, found the
page, written it in `page_confirmed` with the exact words in `confirmed_quote`, and changed the status
themselves** (R1, R2, R7). A PaperQA2 summary is never a quotation and never a page number on its own.

*The kit adapts no PaperQA2 code; it reads the manifest format and the `PQASession` fields documented in its
repository. See `ATTRIBUTIONS.md`.*
