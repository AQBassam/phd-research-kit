# The operating guide in English

`docs/guide/` (Arabic) is the source. This folder is its English translation, **file for file**: the same file names,
the same front matter keys, the same ids, the same HTML structure. Change the Arabic first, then bring the English file
into step in the same pull request.

Built with `python tools/build_docs.py --lang en` (→ `guide/index-en.html`) and `cd guide && python build_web.py --lang en`
(→ `guide-web-en.html`, or `--hosted DIR` for the site's `/guide/en/`). `tests/check_guide_en.py` checks that every
English file matches its Arabic file (front matter ids, heading ids, HTML ids and classes) and that no Arabic text was
left untranslated by mistake.

| File | What it is |
|---|---|
| `01-part1.md` … `17-ch15.md` | The parts and chapters, translated |
| `meta.yml` | The cover figures (same values, English labels) |
| `prompts.yml` | The ready prompt cards (same skills, in the same order; English prompts) |

The glossary is not translated here: `docs/guide/glossary.yml` holds both languages (`meaning` and `meaning_en`), and
`{{GLOSSARY}}` stays in `17-ch15.md`.

## How the English is written

- **Voice.** The same as the landing page at `/en/`: plain, direct, second person ("you"), short sentences, no
  marketing. Say what the kit does and does not do, as the Arabic does. Translate the meaning, not word for word; add
  nothing and leave nothing out.
- **Spelling.** British: analyse, organise, programme (but "program" for software), licence (noun), defence, behaviour,
  colour, centre, catalogue.
- **Terms.** Use the glossary's English for its terms: thesis profile, literature dossier, readiness gate,
  de-identification (verb: de-identify), snowballing, effect size, AI use log, blind review, predatory journal, routing.
  Other fixed terms: skill, plugin, script, the kit, the planning skill, the proofreading skill, supervisor, viva or
  defence (use "defence"), research questions, previous studies (for «الدراسات السابقة» as a stage: "literature review"),
  methodology, participant data, ethics approval.
- **The eight stages**, as on the landing page: 1 Thesis profile and topic (short: Topic), 2 Literature review,
  3 Methodology and ethics (short: Methodology), 4 Data collection, 5 Analysis, 6 Writing, 7 Critique and proofreading,
  8 Defence and publication.
- **Names that stay as they are:** skill names (`phd-scoping` …), file names, commands, code, Claude, Claude Code,
  Cowork, Turnitin, APA, SPSS, product and university names.
- **Prompts the student types** (Arabic «…» in the source): write them as an English-speaking student would type them,
  in “curly quotes”. The skills work in both languages. Keep `[ ]` placeholders, translated: `[your field]`.
- **Arabic that must stay Arabic**: text whose point is Arabic itself (an Arabic sentence being corrected, Arabic style
  patterns, an Arabic term the student will see) stays in Arabic, with a short English gloss in brackets where the
  reader needs it.
- **Numbers.** Western digits, as in the source. Dates as "19 December 2026".
- **Markup.** Keep every HTML tag, class, id and attribute exactly as in the Arabic file (`dir="ltr"` included), every
  `{#id}` and `{: .class }` line, every `{{VERSION}}` and `{{GLOSSARY}}`. Translate the text inside, and the values of
  `label`, `title`, `kicker`, `intro`, `toc_title` and the `title` of each `toc` entry in the front matter. Kickers read
  "Chapter 1", "Chapter 2" …; part labels "Part 1", "Part 2".
