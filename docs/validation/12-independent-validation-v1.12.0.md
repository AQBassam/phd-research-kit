# Independent validation of 1.12.0 — the new optional profile rules of `thesis_format.py` (BD-, BE-xx findings)

Two rounds by a fresh validator (Opus) per round, working from a clean unzip with its own Word-style files and profiles.
Round 1 verdict: **not ready** (7 Major, 9 Minor). Round 2: **accept with conditions** (0 Critical, 1 Major, 8 Minor);
the round-1 fixes were all confirmed with the validator's own repros. No third round was run: the round-2 findings were
fixed with regression cases and the full suite (565 passed, 0 failed).

## Resolution (builder's note, not part of the reports)

- **BD-M1 … M7** (round 1): fixed, each with a `BD-` regression case: a non-text `word_count_note` crashed; the section-break
  type was read from the wrong `sectPr`; a page break counted wherever it sat; breaks inside deleted tracked changes
  counted; a direct `pageBreakBefore` of 0 did not override the style; abstracts under 20 words escaped their limits;
  `_template.json` pre-set A4.
- **BD-m1 … m4, m8** (round 1): fixed (numeric ranges, `max_words` below `min_words`, unknown `abstract_limits` keys, no
  row when `abstract_limits` is set without abstract pages, docs). **BD-m6** (`B5` means ISO B5) is documented.
- **BE-M1** (round 2): each abstract bound now falls back to `default` on its own. **BE-m1, m4, m5, m6, m8**: fixed with cases.
- **Declared limits, not fixed:** BE-m2 (a continuous section break that changes page size or orientation is reported as
  not starting a page), BE-m3 (`pageBreakBefore` in `docDefaults`; a zero-width-space-only run after a break), BE-m7 (a
  section with a page size but no margins skips the size check and gives REVIEW), BD-m7, BD-m9 (pre-existing: the parity
  row is printed when neither abstract was extracted). The README lists the first two.
