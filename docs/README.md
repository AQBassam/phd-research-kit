# docs

| Folder | What it is | Published as |
|---|---|---|
| `guide/` | The Arabic operating guide, one Markdown file per chapter (`01-part1.md` … `17-ch15.md`), the cover figures (`meta.yml`), the ready prompt cards (`prompts.yml`) and the glossary of chapter 15 (`glossary.yml`) | https://bahith.bassamailab.xyz/guide/, the offline HTML on each release, `llms.txt` and `llms-full.txt` |
| `guide/en/` | The same guide in English, file for file (conventions in `guide/en/README.md`) | https://bahith.bassamailab.xyz/guide/en/ and the English offline HTML on each release |
| `validation/` | Validation reports and design notes | As they are, inside the `.plugin` file |

Edit the guide here and nowhere else. Build it with:

```bash
pip install -r tools/requirements.txt
python tools/build_docs.py      # guide/index.html, build/llms.txt, build/llms-full.txt
python tools/build_docs.py --lang en   # guide/index-en.html (the English guide)
python tools/build_site.py      # dist/site/ and dist/bahith-site-v<version>.tar.gz
```

The version is never typed in these files: write `{{VERSION}}` where the text means the current version.
See `guide/README.md` for the Markdown conventions.
