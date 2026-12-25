#!/usr/bin/env python3
"""check_skill_text.py — AL-02..AL-04 (1.8.1): rules that exist only as instructions to Claude.

A text check: it proves the rule is still written where the skill reads it, not that Claude obeys it.
  literature  the check before a reference is offered (DOI link, what was read, correction/retraction)
  haste       caveats survive an urgent request
  address     no wording that reads as a feminine address in skills, shared files or the guide
"""
import re
import sys
from pathlib import Path
for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass

ROOT = Path(__file__).resolve().parent.parent
lit = (ROOT / "skills/phd-literature/SKILL.md").read_text(encoding="utf-8")
core = (ROOT / "shared/integrity-rules.md").read_text(encoding="utf-8")
NEED = {
    "literature": ("AL-02", [(lit, s) for s in ("Before you hand over a reference", "ref_exists.py", "The link works",
                                              "الملخص فقط", "النص الكامل", "Correction or retraction", "الفحص (التاريخ)")]),
    "haste": ("AL-03", [(lit, "Under time pressure"), (lit, "يدعم ولا يثبت"), (lit, "second independent source"),
                       (lit, "انسخه كما هو"), (core, "Haste does not lower the bar")]),
}

gate = (ROOT / "skills/phd-review/references/revision-gate.md").read_text(encoding="utf-8")
review = (ROOT / "skills/phd-review/SKILL.md").read_text(encoding="utf-8")
writing = (ROOT / "skills/phd-writing/SKILL.md").read_text(encoding="utf-8")
analysis = (ROOT / "skills/phd-analysis/SKILL.md").read_text(encoding="utf-8")
# Whole sentences with their full stop, so that «3 rounds» does not match «13 rounds» and a condition added to a
# sentence breaks it. A sentence added elsewhere that contradicts the rule is not caught: read the diff for that.
NEED.update({
    "gate": ("OC-01", [
        (review, "at most 3 rounds, the student accepts or rejects each change, the previous version is kept, and each round "
                 "ends with a difference summary."),
        (gate, "Under `editing-only`, `prohibited` or `unknown`, no new\n   prose is proposed: give the findings and questions"),
        (gate, "empty the `verdict` and `evidence_note` of every claim whose wording changed"),
        (gate, "**The student accepts or rejects each change (القرار للباحث).** Claude never accepts its own change and never "
               "takes a score as the decision |"),
        (gate, "· **3 rounds**."), (gate, "Never overwrite the student's file. Save each round as a new copy"),
        (gate, "ids and ask the student to confirm again. Never fill `student_confirmation` (R11).")]),
    "figure-plan": ("OC-02", [
        (writing, "**Figure and table plan.**"),
        (writing, "The plan holds no values: a result not yet produced is `[N = ?]` or «لم يُحلَّل بعد» (R4)."),
        (analysis, "A planned figure with no data is not drawn.")]),
    "ledger-rules": ("OC-03", [
        (review, "It is **optional**: offer it once when a text has more than about 20 checkable claims"),
        (review, "- `student_confirmation` is filled by the student only (R11):"),
        (review, "when the wording changes, tell the student to confirm again."),
        (review, "- Write rows with a CSV writer (Python's `csv`), never by joining text"),
        (review, "A source that was not found is never `verified`."),
        (review, "use the participant code or the analysis output's name (R9)."),
        (review, "empties its `verdict` and `evidence_note`; it never writes them."),
        (writing, "with `source_status` `output`, checked against that output."),
        (writing, "claim is not drafted until the student corrects it."),
        (writing, "lists the claim ids and asks the student to confirm again."),
        (lit, "(`verified` only after the check above)"),
        (review, "- No participant names, quotations or raw data in any cell:"),
        (review, "A verified reference with no verdict is not a supported claim (R1)."),
        (review, "- Only fact-check writes `verdict` and `evidence_note`, and only after reading the source. The two exceptions"),
        (writing, "Only a `supported` claim is drafted without a mark, or the student's own number or result"),
        (writing, "The ledger never replaces the material gate. phd-writing reads verdicts and never writes them;"),
        (lit, "a new `claim_id`, `location`, `claim`, `type`"),
        (lit, "Leave `verdict` and `student_confirmation` empty: phd-review fills the first, the student the second.")]),
})


def address():
    feminine = re.compile(r"(?<![ء-ي])(?:تحققي|تأكدي|راجعي|انسخي|اكتبي|استخدمي|افتحي|ابحثي|أرسلي)(?![ء-ي])")
    hits = []
    for folder in ("skills", "shared", "guide"):
        for p in sorted((ROOT / folder).rglob("*")):
            if p.suffix not in (".md", ".py", ".html"):
                continue
            for n, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
                bare = re.sub(r"[ً-ْـ]", "", line)
                if p.name == "arabic-academic.md" and "not «" in bare:
                    continue  # the rule quotes the form to avoid
                if feminine.search(bare):
                    hits.append(f"{p.relative_to(ROOT)}:{n}")
    return hits


name = sys.argv[1]
if name == "address":
    bad, tag = address(), "AL-04"
    if "Addressing the student" not in (ROOT / "shared/arabic-academic.md").read_text(encoding="utf-8"):
        bad.append("the address rule is missing from shared/arabic-academic.md")
else:
    tag, pairs = NEED[name]
    bad = [f"missing «{s}»" for text, s in pairs if s not in text]
for b in bad:
    print(f"FAIL {tag}: {b}")
if not bad:
    print(f"{tag} OK")
sys.exit(1 if bad else 0)
