#!/usr/bin/env python3
"""run_all.py — reproducible test suite for the PhD Research Kit scripts.

Usage (from anywhere):
    python3 tests/run_all.py            # all tests
    python3 tests/run_all.py -k stats   # only tests whose name contains "stats"
    python3 tests/run_all.py -v         # show output of failing tests

All fixtures in tests/fixtures/ are synthetic (no real participants).
Expected statistical values were computed independently of the kit with
pingouin 0.5 / statsmodels 0.14 / scipy (see tests/EXPECTED.md), and the
sample-size values are G*Power 3.1 reference results.
Exit code 0 = all passed.
"""
import argparse
import csv
import importlib.util
import os
import platform
import re
import shutil
import subprocess
import sys
for _stream in (sys.stdout, sys.stderr):  # UTF-8 output on Windows consoles and pipes (P-01)
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FX = ROOT / "tests" / "fixtures"
CL, AG, BL, V5 = FX / "claims", FX / "agreement", FX / "blind", FX / "v150"
S = {
    "stats": ROOT / "skills/phd-analysis/scripts/apa_stats.py",
    "size": ROOT / "skills/phd-design/scripts/sample_size.py",
    "bib": ROOT / "skills/phd-literature/scripts/bib_tools.py",
    "refs": ROOT / "skills/phd-review/scripts/reference_audit.py",
    "lint": ROOT / "skills/phd-language/scripts/text_lint.py",
    "plan": ROOT / "skills/phd-planning/scripts/thesis_plan.py",
    "upd": ROOT / "skills/phd-planning/scripts/check_update.py",  # 2.0 Phase 2: opt-in update check
    "es": ROOT / "skills/phd-literature/scripts/effect_sizes.py",
    "lsr": ROOT / "skills/phd-literature/scripts/lit_search.py",
    "dos": ROOT / "skills/phd-literature/scripts/lit_dossier.py",
    "cat": ROOT / "tests/check_catalog.py",
    "blind": ROOT / "skills/phd-dissemination/scripts/blind_check.py",
    "rex": ROOT / "skills/phd-review/scripts/ref_exists.py",
    "fetcher": ROOT / "tests/unit_fetcher.py",
    "show": ROOT / "tests/show_file.py",
    "qual": ROOT / "skills/phd-analysis/scripts/qual_exchange.py",
    "meta": ROOT / "skills/phd-literature/scripts/meta_analysis.py",
    "status": ROOT / "skills/phd-planning/scripts/thesis_status.py",
    "contracts": ROOT / "tests/check_contracts.py",
    "ledger": ROOT / "skills/phd-review/scripts/claim_ledger.py",  # claim ledger (orchestra contracts)
    "format": ROOT / "skills/phd-review/scripts/thesis_format.py",  # 1.9.0: university-profile format check
    "docx": ROOT / "tests/check_docx.py",  # runs apa_stats.py --docx and checks the Word file (1.8.0, F1)
    "skill-text": ROOT / "tests/check_skill_text.py",  # AL-02..AL-04: rules that live only in instructions
    "docx-chunks": ROOT / "tests/check_docx_chunks.py",  # AK-07/AK-08 text handling in apa_docx.py
    "stats-nodocx": ROOT / "skills/phd-analysis/scripts/apa_stats.py",  # run with PHDKIT_DISABLE_DOCX=1
    "lint-nocamel": ROOT / "skills/phd-language/scripts/text_lint.py",  # run with PHDKIT_DISABLE_CAMEL=1
}
TMP = Path(tempfile.mkdtemp(prefix="phdkit_tests_"))
D, B, R, L = FX / "data", FX / "bib", FX / "refs", FX / "lint"
UP = FX / "update"
LF, OK, NO, GC = FX / "lit", FX / "dossier_ready", FX / "dossier_notready", FX / "gate_cases"
NS = FX / "natural"
OFF = ["--fixtures", LF]  # offline replay of synthetic OpenAlex/Crossref responses
LR, LL = TMP / "lit_records.csv", TMP / "lit_log.csv"
V6, RX = FX / "v160", FX / "refx"
AL181 = FX / "al181"
# stateful dossier fixtures (asreview-import / paperqa-import write into the folder): work on copies
for _src, _dst in ((V6 / "asr_base", "asr_real"), (V6 / "asr_base", "asr1"), (V6 / "asr_rule", "asr2"), (V6 / "asr_base", "asr3"),
                   (FX / "dossier_ready", "pqa"), (V6 / "asr_base", "aa_dup"), (V6 / "asr_base", "aa_ft"),
                   (V6 / "asr_base", "aa_semi"), (V6 / "pdfs", "aa_pdfs"), (FX / "dossier_ready", "aa_pq"),
                   (FX / "dossier_ready", "ab_pq"), (V6 / "asr_rule", "ab_cp"),
                   (V6 / "asr_rule", "ac_cp"), (FX / "status" / "s5_deid", "st_save")):
    shutil.copytree(_src, TMP / _dst)
A1, A2, A3, PQ = TMP / "asr1", TMP / "asr2", TMP / "asr3", TMP / "pqa"
AA = FX / "aa"  # inputs behind the 1.6.0 round-1 validation findings (AA-xx)
AB = FX / "ab"  # inputs behind the 1.6.0 round-2 validation findings (AB-xx)
RL = FX / "real"  # files written by the real tools (ASReview LAB 3.1, QualCoder); see its README
RF = FX / "refi"  # official REFI-QDA Codebook.xsd (MIT) for schema validation
HJ = FX / "hijri"  # 1.7.0 Hijri-year citations (synthetic)
MA = FX / "meta"  # 1.7.0 meta-analysis reference data and integrity-stop fixtures
# 1.8.0 «أين أنا؟» synthetic thesis folders, one per stage. Copied to a temporary folder, because git cannot hold
# two of them: an empty folder (no profile) and a .sav data file (.gitignore keeps *.sav out of the repo, R9).
# AK-CI: both are created here, so the suite passes on a fresh clone as it does locally.
ST = Path(tempfile.mkdtemp(prefix="phdkit-status-")) / "status"
shutil.copytree(FX / "status", ST)
(ST / "s1_noprofile").mkdir(exist_ok=True)
(ST / "s4_notdeid" / "data").mkdir(parents=True, exist_ok=True)
(ST / "s4_notdeid" / "data" / "responses.sav").write_text("synthetic placeholder\n", encoding="utf-8")
# 1.8.0 validation (AK-01, AK-02, AK-06): synthetic profiles built from s4_nodata with one field changed
_BASE = (FX / "status" / "s4_nodata" / "thesis-profile.md").read_text(encoding="utf-8")
def _variant(name, *pairs):
    t = _BASE
    for a, b in pairs:
        assert a in t, a
        t = t.replace(a, b)
    (ST / name).mkdir(exist_ok=True)
    (ST / name / "thesis-profile.md").write_text(t, encoding="utf-8")
_variant("ak01_en", ("| Literature review — الأدبيات | done |", "| Literature review — الأدبيات | incomplete |"),
         ("| Methodology — المنهجية | done |", "| Methodology — المنهجية | not done |"))
_variant("ak01_ar", ("| Literature review — الأدبيات | done |", "| Literature review — الأدبيات | مسودة تمهيدية |"),
         ("| Methodology — المنهجية | done |", "| Methodology — المنهجية | لم يتم بعد |"))
_variant("ak02_bad", ('deadline: ""', 'deadline: "2027-13-45"'))
_variant("ak02_feb", ('deadline: ""', 'deadline: "2027-02-30"'))
(ST / "ak05_ro" / "thesis-status.md").mkdir(parents=True, exist_ok=True)  # AK-05: the target is a folder → OSError
(ST / "ak05_ro" / "thesis-profile.md").write_text(_BASE, encoding="utf-8")
(TMP / "akdir.docx").mkdir(exist_ok=True)  # AK-03: --docx naming a folder
_variant("ak06_past", ('deadline: ""', 'deadline: "2020-01-01"'))
AC = FX / "ac"  # inputs behind the 1.6.0 round-3 validation findings (AC-xx)
# tests that need an optional module run only where it is importable (reported as SKIP otherwise)
REQUIRES = {"camel: lemma matching finds inflections the suffix rules miss": "camel_tools",
            "meta: --plots writes forest and funnel plots (PNG and SVG)": "matplotlib",
            **{n: "docx" for n in [
                "docx: t test, Arabic → APA table right to left, every number as printed",
                "docx: t test, English → APA table left to right",
                "docx: Likert bands, Arabic → the bands become the table note «ملاحظة.»",
                "docx: correlations → APA lower-triangle matrix with significance stars",
                "docx: chi-square → the contingency table",
                "docx: regression → the coefficients table",
                "docx: reliability, Arabic → the item table",
                "docx: paired t test, Arabic → pre and post means",
                "docx: Wilcoxon → pre and post medians",
                "docx: Mann–Whitney, Arabic → medians and mean ranks",
                "docx: Kruskal–Wallis → medians by group",
                "docx: ANCOVA, Arabic → observed and adjusted means",
                "docx: ANOVA with Games–Howell post hoc → group table",
                "docx: --en-columns keeps the Arabic document right to left",
                "docx: inspect → the variables table",
                "stats: --docx reports the Word file and the number of tables",
                "AK-03 stats: --docx into a missing folder stops BEFORE the analysis",
                "AK-03 stats: --docx naming a folder stops BEFORE the analysis"]},
            **{n: "lxml" for n in ['refi: the .qdc from the Arabic codebook (v160) validates against the official REFI-QDA Codebook.xsd', 'refi: the .qdc from the codebook with flagged identifiers validates against the official REFI-QDA Codebook.xsd', 'refi: the .qdc from the two themes validates against the official REFI-QDA Codebook.xsd', 'refi: the .qdc from the AB-08 codebook validates against the official REFI-QDA Codebook.xsd', 'refi: the .qdc from the semicolon CSV validates against the official REFI-QDA Codebook.xsd']}}

# 1.11.0 thesis_format.py: synthetic thesis .docx files built from the standard library (tests/make_format_docx.py), and a
# small profile (min 400 words) so a few paragraphs can pass the word-count rule. Nothing here is a real thesis (R9).
import importlib.util as _ilu
_spec = _ilu.spec_from_file_location("make_format_docx", ROOT / "tests" / "make_format_docx.py")
_mf = _ilu.module_from_spec(_spec)
_spec.loader.exec_module(_mf)
TF = TMP / "format"
TF.mkdir()
import json as _json
_squ = _json.loads((ROOT / "shared/university-profiles/squ.json").read_text(encoding="utf-8"))
_squ["min_words"] = {"masters": 400, "phd": 100000}
(TF / "small.json").write_text(_json.dumps(_squ, ensure_ascii=False), encoding="utf-8")
_mf.build(TF / "good.docx")
_mf.build(TF / "en.docx", lang="en", front=["Supervisory committee", "Examination committee", "Declaration", "Authorization", "Dedication",
          "Acknowledgements"], chapters=["Chapter 1: Introduction", "Chapter 2: Literature review", "Chapter 3: Methodology",
          "Chapter 4: Results", "Chapter 5: Discussion", "Chapter 6: Conclusion and recommendations"])
_mf.build(TF / "nodecl.docx", front=[h for h in _mf.FRONT_AR if h != "الإقرار"])
_mf.build(TF / "binding_left.docx", margins=dict(left=2268, right=1417))
_mf.build(TF / "top_wrong.docx", margins=dict(top=1134))
_mf.build(TF / "arial.docx", font="Arial")
_mf.build(TF / "size12.docx", size=24)
_mf.build(TF / "single.docx", line=240)
_mf.build(TF / "swapped.docx", chapters=[_mf.CHAPTERS_AR[0], _mf.CHAPTERS_AR[1], _mf.CHAPTERS_AR[2], _mf.CHAPTERS_AR[4], _mf.CHAPTERS_AR[3], _mf.CHAPTERS_AR[5]])
_mf.build(TF / "noresults.docx", chapters=[c for c in _mf.CHAPTERS_AR if "عرض نتائج" not in c])
_mf.build(TF / "cite_abs.docx", abstract_ar="درست هذه الدراسة الاصطناعية العلاقة بين متغيرين كما في دراسة سابقة (الحارثي، 2020) وبينت الجدول 3 أن العينة بلغت 120 فرداً وأن الأثر بلغ 0.45 وأوصت بمزيد من الدراسات المشابهة في سياقات أخرى.")
_mf.build(TF / "parity.docx", abstract_en="This synthetic study aimed to test the tool and included 150 participants, and the results showed a significant difference with an effect size of 0.45. It used a descriptive method and a questionnaire, and recommended further studies.")
_mf.build(TF / "red.docx", colored=True)
_mf.build(TF / "nofooter.docx", numbering=False)
_mf.build(TF / "notable.docx", with_table=False, front=_mf.FRONT_AR)
(TF / "not_word.docx").write_text("this is not a zip file", encoding="utf-8")
(TF / "scan.pdf").write_bytes(b"%PDF-1.4 synthetic")
_mf.build(TF / "ba08_strict.docx", strict=True)
# 1.11.0 validation (BA-xx): files as Word writes them (no pStyle on Normal paragraphs, theme fonts, typed or field TOCs,
# text boxes, logos, no section properties, measures in cm) and profiles with null or wrong fields
_SQU14 = dict(font="Simplified Arabic", size=28, line=360)
_mf.build(TF / "ba01_wordlike.docx", direct=False, normal=_SQU14)
_mf.build(TF / "ba01_falsepass.docx", direct=False, normal=dict(font="Arial", size=24, line=240), defaults=dict(font="Simplified Arabic", size=28, line=360))
_mf.build(TF / "ba02_dots.docx", toc="dots", drop=("الإقرار",))
_mf.build(TF / "ba02_field.docx", toc="field", drop=("الإقرار",))
_mf.build(TF / "ba02_tab.docx", toc="tab", drop=("الإقرار",))
_mf.build(TF / "ba02_dots_ch.docx", toc="dots", drop=("الفصل الخامس: مناقشة نتائج الدراسة",))
_mf.build(TF / "ba03_theme.docx", direct=False, normal=_SQU14, run_theme=True)
_ch_merged = ["الفصل الأول: مقدمة الدراسة وخلفيتها", "الفصل الثاني: الإطار النظري والدراسات السابقة", "الفصل الثالث: الطريقة والإجراءات",
              "الفصل الرابع: عرض النتائج ومناقشتها", "الفصل الخامس: الخلاصة والتوصيات"]
_mf.build(TF / "ba04_merged.docx", chapters=_ch_merged)
_mf.build(TF / "ba04_en.docx", lang="en", front=["Supervisory committee", "Examination committee", "Declaration", "Authorization", "Dedication",
          "Acknowledgements"], chapters=["Chapter 1: Introduction", "Chapter 2: Literature Review", "Chapter 3: Research Design and Methods",
          "Chapter 4: Findings and Discussion", "Chapter 5: Conclusion and Recommendations"])
_auto = ["مقدمة الدراسة وخلفيتها", "مراجعة الأدبيات", "منهجية الدراسة وإجراءاتها", "عرض نتائج الدراسة", "مناقشة نتائج الدراسة", "الخاتمة والتوصيات"]
_mf.build(TF / "ba05_semester.docx", chapters=_auto, mid_body=["الفصل الدراسي الثاني 2023/2024: نتائج الاختبار القبلي للمجموعتين"], subheads=True)
_mf.build(TF / "ba06_review_word.docx", extra_last=["مراجعة مناهج العلوم في ضوء نتائج الدراسة."])
_mf.build(TF / "ba10_logo.docx", logo=True, with_table=False, front=_mf.FRONT_AR)
_mf.build(TF / "ba10_layout_table.docx", captions=False)
_mf.build(TF / "ba11_textbox.docx", textbox=3000)
_mf.build(TF / "ba12_nosect.docx", nosect=True)
_mf.build(TF / "ba12_nopgsz.docx", nopgsz=True)
_mf.build(TF / "ba12_guttertop.docx", margins=dict(left=1417, right=1417), gutter=850, gutter_top=True)
_mf.build(TF / "ba13_marks.docx", chapters=["\u061cالفصل الأول: مقدمة الدراسة وخلفيتها", "\u2067الفصل الثاني: الدراسات السابقة\u2069"] + _mf.CHAPTERS_AR[2:])
_mf.build(TF / "ba14_cm.docx", units_top="2.5cm")
_mf.build(TF / "ba15_numpages.docx", numpages_only=True)
_mf.build(TF / "ba16_abstract.docx", abstract_ar="درست هذه الدراسة العلاقة كما في دراسة سابقة (العبري، 2020م) وبيّن الجدول رقم 3 أن العينة بلغت ٣٫٥ آلاف فرد في العام الدراسي (2023/2024) وبلغ الدخل 1,200 ريال وأوصت بمزيد من الدراسات.",
          abstract_en="This synthetic study examined the relation, as an earlier study did, and reported a sample of 3.5 thousand people in the school year (2023/2024) with an income of 1200 rials, and it recommended further studies of the same kind in other settings.")
_mf.build(TF / "ba19_tabhead.docx", chapters=["الفصل الأول\tمقدمة الدراسة وخلفيتها"] + _mf.CHAPTERS_AR[1:])
_mf.build(TF / "ba21_nobody.docx", reps=0)
_mf.empty(TF / "ba21_empty.docx")
_noDisc = [c for c in _mf.CHAPTERS_AR if "مناقشة" not in c]
_mf.build(TF / "bb01_appendix.docx", after_refs=["ملحق (3): مناقشة المحكمين لأداة الدراسة"], chapters=_noDisc)
_mf.build(TF / "bb02_secondary.docx", chapters=["الفصل الأول: مقدمة الدراسة", "الفصل الثاني: Literature on Teaching Methods", "الفصل الثالث: عرض النتائج",
          "الفصل الرابع: مناقشة النتائج", "الفصل الخامس: الخاتمة"])
_mf.build(TF / "bb03_summary_lit.docx", chapters=["الفصل الأول: مقدمة الدراسة", "الفصل الثاني: Summary of Related Literature", "الفصل الثالث: منهجية الدراسة",
          "الفصل الرابع: عرض نتائج الدراسة", "الفصل الخامس: مناقشة نتائج الدراسة", "الفصل السادس: الخاتمة والتوصيات"])
_mf.build(TF / "bb04_split.docx", split_heading=True)
_mf.build(TF / "bb05_tocend.docx", toc="field", toc_end_in_heading=True)
_mf.build(TF / "bb06_refs.docx", refs_title="المراجع العربية والأجنبية")
_mf.build(TF / "bb07_bodyline.docx", mid_body=["الفصل الأول من العام الدراسي: مناقشة نتائج الاختبار مع الطلبة"], chapters=_noDisc)
_mf.build(TF / "bb08_open.docx", toc="field_open")
_mf.build(TF / "bb09_tables.docx", tables_after_heading=True)
_mf.build(TF / "bb10_ord.docx", chapters=["الفصل (1): مقدمة الدراسة", "الفصل الحادي عشر: الدراسات السابقة"] + _mf.CHAPTERS_AR[2:])
_mf.build(TF / "bb11_etc.docx", extra_last=["وغيرها من المسائل المهمة التي تتصل بالمنهج إلخ"])
_mf.build(TF / "bb12_titles.docx", chapters=["الفصل الأول: الإطار العام للدراسة", "الفصل الثاني: الدراسات السابقة", "الفصل الثالث: طريقة الدراسة وإجراءاتها"] + _mf.CHAPTERS_AR[3:])
_en5 = ["الفصل الأول: مقدمة الدراسة", "الفصل الثاني: Literature Review", "الفصل الثالث: Methodology", "الفصل الرابع: Results", "الفصل الخامس: Discussion and Conclusion"]
_mf.build(TF / "bc01_perch_refs.docx", chapters=_en5, refs_each=True, reps=3)
_mf.build(TF / "bc02_titles.docx", chapters=["الفصل الأول: مقدمة الدراسة", "الفصل الثاني: الدراسات السابقة", "الفصل الثالث: منهجية الدراسة", "الفصل الرابع: عرض النتائج",
          "الفصل الخامس: مناقشة وتفسير النتائج", "الفصل السادس: الخاتمة"])
_mf.build(TF / "bc02_en.docx", lang="en", front=_mf.FRONT_AR, chapters=["الفصل الأول: Introduction", "الفصل الثاني: Literature Review", "الفصل الثالث: Methodology",
          "الفصل الرابع: Results", "الفصل الخامس: Discussion of the Results", "الفصل السادس: Conclusion"])
_mf.build(TF / "bc03_and.docx", chapters=["الفصل الأول: مقدمة الدراسة", "الفصل الثاني: Literature on Teaching Methods and Strategies", "الفصل الثالث: عرض النتائج",
          "الفصل الرابع: مناقشة النتائج", "الفصل الخامس: الخاتمة"])
_mf.build(TF / "bc04_resrec.docx", chapters=["الفصل الأول: مقدمة الدراسة", "الفصل الثاني: الدراسات السابقة", "الفصل الثالث: منهجية الدراسة", "الفصل الرابع: النتائج والتوصيات"])
_mf.build(TF / "bc06_comma.docx", chapters=["الفصل الأول: مقدمة الدراسة", "الفصل الثاني: الدراسات السابقة", "الفصل الثالث: منهجية الدراسة", "الفصل الرابع: Results, Discussion",
          "الفصل الخامس: الخاتمة"])
def _prof(name, mutate):
    d = _json.loads((TF / "small.json").read_text(encoding="utf-8"))
    mutate(d)
    (TF / name).write_text(_json.dumps(d, ensure_ascii=False), encoding="utf-8")
_prof("pf_chapters_null.json", lambda d: d.update(chapters=None, chapter_order=None))
_prof("pf_badregex.json", lambda d: d["chapters"][0].update(patterns=["(unclosed"]))
_mf.build(TF / "brk_pbb.docx", breaks="pbb")
_mf.build(TF / "brk_br.docx", breaks="br")
_prof("pf_newpage.json", lambda d: d.update(chapter_new_page=True))
_prof("pf_newpage_bad.json", lambda d: d.update(chapter_new_page="yes"))
_prof("pf_size_ok.json", lambda d: d["page"].update(size={"width_cm": 21.0, "height_cm": 29.7}))
_prof("pf_size_b5.json", lambda d: d["page"].update(size="B5"))
_prof("pf_size_custom.json", lambda d: d["page"].update(size={"width_cm": 16, "height_cm": 24}))
_prof("pf_size_bad.json", lambda d: d["page"].update(size="Folio"))
_prof("pf_max_low.json", lambda d: d.update(min_words={"masters": 5, "phd": None}, max_words={"masters": 10}))
_prof("pf_max_ok.json", lambda d: d.update(max_words={"masters": 100000}, word_count_note="تشمل الحواشي"))
_prof("pf_max_str.json", lambda d: d.update(max_words={"masters": "5"}))
_prof("pf_abs_fail.json", lambda d: d.update(abstract_limits={"abstract_ar": {"min_words": 400, "max_words": 600}, "default": {"max_words": 300}}))
_prof("pf_abs_ok.json", lambda d: d.update(abstract_limits={"default": {"min_words": 10, "max_words": 300}}))
_prof("pf_abs_bad.json", lambda d: d.update(abstract_limits={"abstract_ar": {"max_words": "x"}}))
def _mutate(src, dst, fn):
    import zipfile as _zf
    with _zf.ZipFile(TF / src) as zi, _zf.ZipFile(TF / dst, "w", _zf.ZIP_DEFLATED) as zo:
        for it in zi.infolist():
            data = zi.read(it.filename)
            if it.filename == "word/document.xml":
                data = fn(data.decode("utf-8")).encode("utf-8")
            zo.writestr(it, data)
_BR = '<w:p><w:r><w:br w:type="page"/></w:r></w:p>'
_DEL = '<w:p><w:del w:id="1" w:author="x" w:date="2026-01-01T00:00:00Z"><w:r><w:br w:type="page"/></w:r></w:del></w:p>'
_FINAL_SECT = lambda x, t: re.sub(r"(<w:sectPr[^>]*>)(?!.*<w:sectPr)", lambda m: m.group(1) + t, x, count=1, flags=re.S)
_mutate("brk_br.docx", "brk_del.docx", lambda x: x.replace(_BR, _DEL))
_mutate("brk_br.docx", "brk_brfirst.docx", lambda x: x.replace(_BR, '<w:p><w:r><w:br w:type="page"/></w:r><w:r><w:t>نص بعد الفاصل</w:t></w:r></w:p>'))
_mutate("brk_pbb.docx", "brk_after.docx", lambda x: re.sub(r"(<w:pStyle w:val=\"Heading1\"/>.*?<w:t[^>]*>الفصل[^<]*</w:t></w:r>)(</w:p>)", r'\1<w:r><w:br w:type="page"/></w:r>\2', x.replace("<w:pageBreakBefore/>", ""), flags=re.S))
_mutate("brk_pbb.docx", "brk_pbb0.docx", lambda x: x.replace("<w:pageBreakBefore/>", '<w:pageBreakBefore w:val="0"/>'))
_mutate("brk_br.docx", "brk_cont.docx", lambda x: _FINAL_SECT(x.replace(_BR, "", 1), '<w:type w:val="continuous"/>'))
_mutate("brk_br.docx", "brk_next.docx", lambda x: _FINAL_SECT(x.replace(_BR, "", 1), '<w:type w:val="nextPage"/>'))
_mf.build(TF / "short_abs.docx", abstract_ar="كلمات قليلة جداً هنا", abstract_en="Only a few words here")
_prof("pf_wcn_int.json", lambda d: d.update(word_count_note=5))
_prof("pf_max_neg.json", lambda d: d.update(max_words={"masters": -5}))
_prof("pf_max_lt_min.json", lambda d: d.update(max_words={"masters": 100}))
_prof("pf_abs_minmax.json", lambda d: d.update(abstract_limits={"default": {"min_words": 300, "max_words": 100}}))
_prof("pf_abs_key.json", lambda d: d.update(abstract_limits={"abstrct_en": {"max_words": 100}}))
_prof("pf_abs_inner.json", lambda d: d.update(abstract_limits={"default": {"max_word": 100}}))
_prof("pf_newpage_int.json", lambda d: d.update(chapter_new_page=1))
_prof("pf_size_str.json", lambda d: d["page"].update(size={"width_cm": "16", "height_cm": "24"}))
_prof("pf_abs_min150.json", lambda d: d.update(abstract_limits={"default": {"min_words": 150}}))
_prof("pf_abs_nofront.json", lambda d: d.update(front_matter=[i for i in d["front_matter"] if not i["key"].startswith("abstract")], abstract_limits={"default": {"max_words": 100}}))
_mutate("brk_br.docx", "brk_contblank.docx", lambda x: _FINAL_SECT(x.replace(_BR, _BR + '<w:p><w:pPr><w:sectPr><w:type w:val="continuous"/></w:sectPr></w:pPr></w:p>', 2).replace(_BR + '<w:p><w:pPr><w:sectPr><w:type w:val="continuous"/></w:sectPr></w:pPr></w:p>' + '<w:p><w:pPr><w:sectPr><w:type w:val="continuous"/></w:sectPr></w:pPr></w:p>', _BR, 0), '<w:type w:val="continuous"/>'))
_NULLS = {"min_words": None, "max_words": None}
_prof("pf_abs_tmpl.json", lambda d: d.update(abstract_limits={"abstract_ar": dict(_NULLS), "abstract_en": dict(_NULLS), "default": {"min_words": 150, "max_words": 300}}))
_prof("pf_abs_merge.json", lambda d: d.update(abstract_limits={"abstract_ar": {"max_words": 200}, "default": {"min_words": 50, "max_words": 80}}))
_prof("pf_degree_key.json", lambda d: d.update(max_words={"PhD": 5}))
_prof("pf_size_extra.json", lambda d: d["page"].update(size={"width_cm": 16, "height_cm": 24, "unit": "in"}))
_prof("pf_max_zero.json", lambda d: d.update(max_words={"masters": 0}))
_prof("pf_abs_zero.json", lambda d: d.update(abstract_limits={"default": {"max_words": 0}}))
_prof("pf_min_neg.json", lambda d: d.update(min_words={"masters": -5, "phd": None}))
_prof("pf_abs_list.json", lambda d: d.update(abstract_limits=[]))
_prof("pf_strnum.json", lambda d: d.update(min_words={"masters": "400", "phd": "100000"}))
_prof("pf_strmargin.json", lambda d: d["page"]["margins_cm"].update(top="2.5"))
_prof("pf_nofront_pn.json", lambda d: d["page_numbering"].update(ar={"main": ["decimal"]}))
_prof("pf_nopatterns.json", lambda d: d["front_matter"][0].pop("patterns"))
(TF / "pf_null.json").write_text("null", encoding="utf-8")
_prof("pf_unverified.json", lambda d: d.update(verified_with_university=False))

# (name, script, args, expected exit: 0 | "fail", [regexes that must appear], [regexes that must NOT appear])
CASES = [
    # ---------------- apa_stats: data integrity (Critical X-01, N-07, N-08, X-23)
    ("stats: Arabic-Indic digits converted, text cell STOPS the run", "stats",
     [D / "dirty.csv", "ttest", "--dv", "بعدي", "--group", "الجنس"], "fail",
     [r"20 value\(s\) in Arabic-Indic digits converted", r"STOP: \[بعدي\] 1 non-numeric value\(s\) \(values hidden; add --show-values to print them\) in file rows \[27\]"],
     [r"APA:", r"غائب"]),
    ("stats: offending values printed only with --show-values", "stats",
     [D / "dirty.csv", "ttest", "--dv", "بعدي", "--group", "الجنس", "--show-values"], "fail", [r"\['غائب'\] in file rows \[27\]"], []),
    ("stats: --allow-coerce warning also hides values", "stats",
     [D / "dirty.csv", "describe", "--cols", "بعدي", "--allow-coerce"], 0, [r"values hidden"], [r"غائب"]),
    ("stats: --allow-coerce reports what was treated as missing", "stats",
     [D / "dirty.csv", "ttest", "--dv", "بعدي", "--group", "الجنس", "--allow-coerce"], 0,
     [r"WARNING \(treated as missing\)", r"Rows used: 59 of 60"], []),
    ("stats: Arabic thousands separator ٬ read as a number", "stats",
     [D / "thou.csv", "describe", "--cols", "الراتب"], 0, [r"الراتب\s+45\s+1516\.31"], [r"STOP"]),
    ("stats: decimal commas in a comma-separated file STOP", "stats",
     [D / "decimal_comma.csv", "describe", "--cols", "x"], "fail", [r"decimal commas"], []),
    ("stats: identifier columns flagged, school type not", "stats",
     [D / "ids.csv", "inspect"], 0,
     [r"student_id .*IDENTIFIER\?", r"رقم الطالب .*IDENTIFIER\?", r"Email .*IDENTIFIER\?", r"Possible identifying columns"],
     [r"نوع المدرسة .*IDENTIFIER"]),
    ("stats: UTF-16, Windows-1256 and semicolon files load", "stats",
     [D / "u16.csv", "ttest", "--dv", "بعدي", "--group", "الجنس"], 0, [r"t\(57\.91\) = -3\.19"], []),
    ("stats: Windows-1256 file loads with a note", "stats",
     [D / "main_cp1256.csv", "ttest", "--dv", "بعدي", "--group", "الجنس"], 0, [r"Windows-1256", r"t\(57\.91\) = -3\.19"], []),
    ("stats: semicolon-separated file loads", "stats",
     [D / "semi.csv", "ttest", "--dv", "بعدي", "--group", "الجنس"], 0, [r"t\(57\.91\) = -3\.19"], []),
    ("stats: .xlsx with a wrong sheet name lists sheets", "stats",
     [D / "main.xlsx", "describe", "--cols", "q1", "--sheet", "nope"], "fail", [r"Sheets in the file: \['Sheet1'\]"], [r"Traceback"]),
    # ---------------- apa_stats: values vs independent computation (A-01, A-19, X-24)
    ("stats: Welch t matches pingouin; CIs labelled (A-01)", "stats",
     [D / "main.csv", "ttest", "--dv", "بعدي", "--group", "الجنس"], 0,
     [r"t\(57\.91\) = -3\.19, p = \.002, Mdiff = -6\.21, 95% CI \[-10\.10, -2\.32\], d = -0\.81, 95% CI \[-1\.34, -0\.29\]"], []),
    ("stats: one-way ANOVA matches pingouin (F = 0.995)", "stats",
     [D / "main.csv", "anova", "--dv", "بعدي", "--group", "الخبرة"], 0, [r"F\(2, 57\) = 1\.00, p = \.376"], []),
    ("stats: unequal variances → Welch ANOVA is the APA line", "stats",
     [D / "welch.csv", "anova", "--dv", "y", "--group", "g"], 0,
     [r"APA: Welch F\(2, 20\.11\) = 1\.70, p = \.207"], [r"Tukey"]),
    ("stats: Games–Howell matches pingouin", "stats",
     [D / "gameshowell.csv", "anova", "--dv", "y", "--group", "g"], 0,
     [r"Games–Howell", r"a − b: diff = -2\.76, p = \.014", r"a − c: .*p = \.250", r"b − c: .*p = \.794"], []),
    ("stats: ANCOVA matches pingouin (F = 1.874, np2 = .063)", "stats",
     [D / "main.csv", "ancova", "--dv", "بعدي", "--group", "الخبرة", "--covariate", "قبلي"], 0,
     [r"F\(2, 56\) = 1\.87, p = \.163, partial η² = \.06"], [r"Effect \(η²\)"]),
    ("stats: Cronbach's α matches pingouin (.644)", "stats",
     [D / "main.csv", "reliability", "--cols", "q1", "q2", "q3", "q4", "q5"], 0, [r"Cronbach's α = \.64"], []),
    ("stats: reverse-keyed item and listwise loss reported", "stats",
     [D / "rev.csv", "reliability", "--cols", "q1", "q2", "q3", "q4", "q5"], 0,
     [r"Rows used \(complete cases on all items\): 30 of 60", r"α = \.19", r"NEGATIVE item-total r: q5"], []),
    ("stats: regression matches statsmodels (R² = .469, F = 25.21)", "stats",
     [D / "main.csv", "regression", "--dv", "بعدي", "--ivs", "قبلي", "x1"], 0, [r"F\(2, 57\) = 25\.21", r"R² = \.47"], []),
    ("stats: categorical predictor stops with dummy-coding hint", "stats",
     [D / "main.csv", "regression", "--dv", "بعدي", "--ivs", "الجنس"], "fail", [r"dummy-code"], [r"Traceback"]),
    ("stats: Pearson r matches scipy (.68)", "stats",
     [D / "main.csv", "corr", "--cols", "قبلي", "بعدي"], 0, [r"r\(58\) = \.68, p < \.001"], []),
    ("stats: chi-square matches scipy (1.88, df 2)", "stats",
     [D / "main.csv", "chisq", "--row", "الجنس", "--col", "الخبرة"], 0, [r"χ²\(2, N = 60\) = 1\.88"], []),
    ("stats: Mann–Whitney p matches pingouin; z consistent", "stats",
     [D / "ties.csv", "mannwhitney", "--dv", "y", "--group", "g"], 0, [r"U = 282\.0, z = 2\.26, p = \.024"], []),
    ("stats: constant variable → undefined, never 'large'", "stats",
     [D / "const.csv", "corr", "--cols", "q1", "const"], 0, [r"undefined"], [r"\[large\]"]),
    ("stats --lang ar: describe table headers are Arabic (1.7.0)", "stats",
     [D / "main.csv", "describe", "--cols", "قبلي", "--lang", "ar"], 0,
     [r"المتغير\s+العدد \(N\)\s+المتوسط الحسابي \(M\)\s+الانحراف المعياري \(SD\)", r"الالتواء", r"التفلطح"],
     [r"\bvariable\b", r"\bkurtosis\b"]),
    ("stats --lang ar: regression coefficient table headers are Arabic", "stats",
     [D / "main.csv", "regression", "--dv", "بعدي", "--ivs", "قبلي", "x1", "--lang", "ar"], 0,
     [r"المتغير المستقل", r"المعامل غير المعياري \(B\)", r"معامل تضخم التباين \(VIF\)", r"F\(2, 57\) = 25\.21"], [r"\bpredictor\b"]),
    ("stats --lang ar: reliability item table headers are Arabic", "stats",
     [D / "main.csv", "reliability", "--cols", "q1", "q2", "q3", "q4", "q5", "--lang", "ar"], 0,
     [r"الفقرة", r"α عند حذف الفقرة"], [r"corrected item-total r"]),
    ("stats --lang ar --en-columns: English headers kept for theses in English", "stats",
     [D / "main.csv", "describe", "--cols", "قبلي", "--lang", "ar", "--en-columns"], 0, [r"variable\s+N\s+M\s+SD"], [r"المتوسط الحسابي"]),
    ("stats: Likert bands refuse values outside 1–5", "stats",
     [D / "main.csv", "describe", "--cols", "بعدي", "--bands", "5"], "fail", [r"outside 1–5"], []),
    ("stats: environment versions printed for reproducibility", "stats",
     [D / "main.csv", "describe", "--cols", "q1"], 0, [r"Environment: Python \d+\.\d+.*scipy \d"], []),
    # ---------------- sample_size: G*Power 3.1 reference values (X-17)
    ("size: t test d=.5 → 128 (G*Power)", "size", ["ttest", "--d", "0.5"], 0, [r"total N = 128\b"], []),
    ("size: paired dz=.5 → 34", "size", ["paired", "--d", "0.5"], 0, [r"N = 34 pairs"], []),
    ("size: paired dz=.4 → 52", "size", ["paired", "--d", "0.4"], 0, [r"N = 52 pairs"], []),
    ("size: ANOVA f=.25, k=3 → 159", "size", ["anova", "--f", "0.25", "--groups", "3"], 0, [r"total N = 159\b"], []),
    ("size: correlation r=.3 → 84 (exact)", "size", ["correlation", "--r", "0.3"], 0, [r"N = 84\b"], []),
    ("size: correlation r=.3 one-tailed → 67", "size", ["correlation", "--r", "0.3", "--tails", "1"], 0, [r"N = 67\b"], []),
    ("size: regression f²=.15, 5 predictors → 92", "size", ["regression", "--f2", "0.15", "--predictors", "5"], 0, [r"N = 92\b"], []),
    ("size: chi-square w=.3, df=2 → 108", "size", ["chisq", "--w", "0.3", "--df", "2"], 0, [r"N = 108\b"], []),
    ("size: Krejcie & Morgan N=1000 → 278", "size", ["survey", "--population", "1000"], 0, [r"Krejcie.*→ 278"], []),
    ("size: response rate inflates invitations", "size", ["survey", "--population", "4200", "--response-rate", "0.7"], 0, [r"invite 353 / 0\.7 = 505"], []),
    ("size: percentage typed as 5 is refused with a hint", "size", ["survey", "--population", "4200", "--margin", "5"], "fail", [r"did you mean 0\.05"], []),
    ("size: ICC without cluster size is refused", "size", ["inflate", "--n", "128", "--icc", "0.05"], "fail", [r"--icc needs --cluster"], []),
    ("size: design effect and attrition", "size", ["inflate", "--n", "128", "--attrition", "0.2", "--icc", "0.05", "--cluster", "25"], 0, [r"Recruit: 352"], []),
    # ---------------- bib_tools (Critical X-02, X-09, X-10)
    ("bib: same title, different authors are NOT merged", "bib", ["dedupe", B / "b.bib", "--apply", "--out", TMP / "b.bib"], 0,
     [r"Same title, DIFFERENT works", r"No duplicates found"], [r"removed as duplicate"]),
    ("bib: same DOI detected; conflicts shown before merging", "bib", ["dedupe", B / "lib.bib"], 0,
     [r"\[same DOI\] vdb = vdb_dup", r"differs on 'author'", r"Report only"], []),
    ("bib: --apply never changes authors; merge log written", "bib", ["dedupe", B / "lib.bib", "--apply", "--out", TMP / "lib.bib"], 0,
     [r"CONFLICT on 'author' — kept «van der Berg, Jan and García-López, María and Lee, K\.»", r"Merge log"], []),
    ("bib: @string macro, $[0,1)$ title, malformed key handled", "bib", ["audit", B / "lib.bib"], 0,
     [r"malformed key", r"Entries: 9"], [r"interval .*missing required"]),
    ("bib: RIS record without ER kept with a note; T2 → booktitle", "bib", ["audit", B / "a.ris"], 0,
     [r"no closing 'ER' tag", r"2 record\(s\) found, 2 parsed"], [r"booktitle"]),
    # ---------------- reference_audit (X-04, X-05, N-02, N-03)
    ("refs: correct Arabic/English chapter → no false alarms", "refs", [R / "ch.txt"], 0,
     [r"\[1\] Cited in text but NOT in reference list \(0\)", r"\[3\] In reference list but NEVER cited \(0\)"], []),
    ("refs: «انظر:», Hijri years, UNESCO, cf. handled", "refs", [R / "ch2.txt"], 0,
     [r"NOT in reference list \(0\)", r"NEVER cited \(0\)"], []),
    ("refs: seeded errors all detected", "refs", [R / "errors.txt"], 0,
     [r"Jones, 2019", r"Kim, 2020 \| list has: 2018", r"Zed, Q\. \(2015\)", r"Garcia \(2022\)"], []),
    ("refs: IEEE [2]–[4] ranges and mixed forms", "refs", [R / "num.txt"], 0,
     [r"style: numeric", r"never cited \(1\)", r"\[7\] G\. Author", r"Mixed numeric forms"], []),
    ("refs: Vancouver (1), (2,3), (4-6)", "refs", [R / "van.txt"], 0, [r"style: numeric", r"never cited \(0\)", r"not in list \(0\)"], []),
    ("refs: Word auto-numbered reference list", "refs", [R / "autonum.docx"], 0, [r"style: numeric", r"numbered references: 3"], []),
    # ---------------- text_lint (X-11, N-10)
    ("lint: glossary variants and inflections; no duplicate sets", "lint", ["terms", L / "t.txt", "--glossary", L / "glossary.md"], 0,
     [r"preferred: «الاستبيان» \(glossary\)", r"الاستبانة: 2 ×"], [r"(?s)preferred: «الاستبيان».*preferred: «الاستبيان»"]),
    ("lint: Eastern and Persian numerals counted", "lint", ["style", L / "t.txt"], 0, [r"Eastern Arabic/Persian numerals found: 4"], []),
    # ---------------- natural style (1.4.0): patterns, rhythm, meaning preservation, catalogue
    ("natural: Arabic mechanical text — every planted pattern found", "lint", ["style", NS / "ar_mechanical.txt"], 0,
     [r"A1 تضخيم الأهمية", r"A2 نسبة مبهمة", r"A2 تعميم بلا مصدر", r"A4 لغة ترويجية", r"A5 ", r"A6 خاتمة عامة", r"B1 افتتاحية جاهزة: 2",
      r"B2 مفردات مضخمة", r"B3 تركيب مترجم «يلعب دوراً»", r"B4 حشو «تمّ \+ مصدر»", r"B5 ", r"B6 توازٍ سلبي", r"C3 ", r"D1 ", r"E1 بقايا محادثة",
      r"E3 عنصر نائب غير مكتمل", r"¶1: …[^\n]*ويرى الخبراء", r"not an authorship or AI-detection score"], [r"Traceback"]),
    ("natural: clean Arabic academic text — no false alarms", "lint", ["style", NS / "ar_clean.txt"], 0,
     [r"none found", r"0 occurrence\(s\)"], [r"\b[A-E]\d+ "]),
    ("natural: English mechanical text — planted patterns found", "lint", ["style", NS / "en_mechanical.txt"], 0,
     [r"A2 vague attribution", r"A3 superficial -ing tail", r"B1 stock opening", r"B2 inflated vocabulary", r"B3 empty frame",
      r"B6 negative parallelism", r"B10 signposting", r"B11 stacked hedges", r"E1 chat residue"], []),
    ("natural: clean English academic text — no false alarms", "lint", ["style", NS / "en_clean.txt"], 0,
     [r"none found"], [r"\b[A-E]\d+ "]),
    ("natural: monotonous sentence lengths flagged (C1)", "lint", ["style", NS / "monotone.txt"], 0, [r"C1 monotonous"], []),
    ("natural: no score, percentage or 'human-likeness' is ever printed", "lint", ["style", NS / "en_mechanical.txt"], 0, [],
     [r"\d+(\.\d+)?% (human|AI|likely)", r"(?i)human-?likeness:", r"(?i)probability"]),
    ("compare: faithful edit keeps every citation, number and term", "lint",
     ["compare", NS / "before.txt", NS / "after_good.txt", "--glossary", NS / "glossary.md"], 0, [r"MEANING-PRESERVATION CHECK: PASSED"], []),
    ("compare: lost citation/number, added source, replaced term all caught", "lint",
     ["compare", NS / "before.txt", NS / "after_bad.txt", "--glossary", NS / "glossary.md"], "fail",
     [r"(?i)LOST[^\n]*Smith, 2020", r"(?i)ADDED[^\n]*Brown, 2018", r"LOST[^\n]*312", r"ADDED[^\n]*320", r"«الاستبانة»: 1 → 0", r"CHECK: FAILED"], []),
    ("natural: realistic student paragraph — patterns found before the edit", "lint", ["style", NS / "sample" / "original.txt"], 0,
     [r"B1 ", r"B3 تركيب مترجم «يلعب دوراً»: 1", r"B4 حشو «تمّ \+ مصدر»: 2", r"B6 ", r"C3 "], []),
    ("natural: the same paragraph after a natural edit — clean", "lint", ["style", NS / "sample" / "natural.txt"], 0, [r"none found"], []),
    ("compare: the natural edit preserved every citation and number", "lint",
     ["compare", NS / "sample" / "original.txt", NS / "sample" / "natural.txt", "--glossary", NS / "glossary.md"], 0,
     [r"citations: before 2, after 2", r"numbers: before 7, after 7", r"CHECK: PASSED"], []),
    ("compare: swapped authors of narrative citations are caught (W-01)", "lint",
     ["compare", NS / "sample" / "original.txt", NS / "swap_author.txt"], "fail",
     [r"LOST[^\n]*الهنائي \(2021\)", r"ADDED[^\n]*البلوشي \(2021\)", r"CHECK: FAILED"], []),
    ("compare: swapped statistic values and a dropped 'in press' citation are caught (W-02)", "lint",
     ["compare", NS / "stats_before.txt", NS / "stats_after.txt"], "fail",
     [r"(?i)LOST[^\n]*smith, in press", r"LOST[^\n]*M = 2\.84", r"ADDED[^\n]*M = 0\.51", r"CHECK: FAILED"], []),
    ("compare: swapped values behind Arabic statistic labels are caught (re-validation)", "lint",
     ["compare", NS / "arstat_before.txt", NS / "arstat_after.txt"], "fail", [r"LOST[^\n]*المتوسط الحسابي = 2\.84", r"CHECK: FAILED"], []),
    ("natural: A2 citation suppression stops at the clause (re-validation)", "lint", ["style", NS / "a2_clause.txt"], 0,
     [r"A2 vague attribution: 1"], []),
    ("compare: Eastern digits in a citation equal Western digits (W-04)", "lint",
     ["compare", NS / "east_before.txt", NS / "east_after.txt"], 0, [r"citations: before 1, after 1", r"CHECK: PASSED"], []),
    ("compare: states what it does not check", "lint", ["compare", NS / "east_before.txt", NS / "east_after.txt"], 0,
     [r"Not checked by this tool: added interpretations"], []),
    ("natural: legitimate English academic sentences raise no alarm (W-07)", "lint", ["style", NS / "fp_clean.txt"], 0,
     [r"none found"], [r"\b[A-E]\d+ "]),
    ("natural: cited «يرى الباحثون» and role-play «تلعب… دور» are not flagged (W-07)", "lint", ["style", NS / "fp_clean_ar.txt"], 0,
     [r"B4 "], [r"A2 ", r"B3 "]),
    ("natural: «تمّ/تمّت/سيتم/تتم» counted consistently (W-05, W-06)", "lint", ["style", NS / "yatim.txt"], 0,
     [r"«تم/يتم/سيتم/تمت» constructions: 5", r"B4 حشو «تمّ \+ مصدر»: 5"], []),
    ("natural: mixed Arabic/English text checks each paragraph in its language (W-08)", "lint", ["style", NS / "mixed.txt"], 0,
     [r"mixed text: 2 Arabic and 1 English", r"A2 vague attribution", r"A2 نسبة مبهمة", r"B3 empty frame"], []),
    ("natural: damaged .docx gives a clear STOP (W-09)", "lint", ["style", NS / "corrupt.docx"], "fail",
     [r"STOP: corrupt\.docx is not a readable Word file"], []),
    ("compare: needs two files", "lint", ["compare", NS / "before.txt"], "fail", [r"STOP: compare needs two files"], []),
    ("catalogue: every pattern compiles and is documented; no evasion wording", "cat", [], 0, [r"OK"], [r"FAIL"]),
    # ---------------- 1.5.0: claim strength, cross-references, hedges, new style ids, agreement, blind review
    ("claims: causal wording under a correlational design flagged", "lint", ["claims", CL / "corr_overclaim.txt", "--design", "correlational"], "fail",
     [r"causal-under-noncausal-design", r"over-claiming", r"significance-without-test"], [r"score"]),
    ("claims: clean correlational text has no findings", "lint", ["claims", CL / "corr_clean.txt", "--design", "correlational"], 0,
     [r"\b0 finding|no finding|none found"], [r"causal-under-noncausal-design"]),
    ("claims: experimental design allows causal verbs", "lint", ["claims", CL / "corr_overclaim.txt", "--design", "experimental"], "fail",
     [r"over-claiming"], [r"causal-under-noncausal-design"]),
    ("claims: without --design the causal check is skipped with a note", "lint", ["claims", CL / "corr_overclaim.txt"], "fail",
     [r"no --design given"], [r"causal-under-noncausal-design"]),
    ("compare: removed hedges warned; added stronger wording fails", "lint", ["compare", CL / "hedge_before.txt", CL / "hedge_after.txt"], "fail",
     [r"hedges: CHECK", r"STRONGER WORDING ADDED"], []),
    ("xref: gap, uncited caption and caption-less citation reported", "lint", ["xref", CL / "xref_bad.txt"], "fail",
     [r"(?i)gap", r"(?i)not cited", r"(?i)no caption"], []),
    ("xref: consistent numbering passes", "lint", ["xref", CL / "xref_good.txt"], 0, [r"no problems|0 problem"], [r"gap"]),
    ("style: new Arabic ids A8, B13, B14, B15, C6 detected", "lint", ["style", FX / "style" / "new_patterns_ar.txt"], 0,
     [r"A8 ", r"B13 ", r"B14 ", r"B15 ", r"C6 "], [r"detect(?:ion)? score:"]),
    ("style: new English ids A8, B13, B14, B15, C6 detected", "lint", ["style", FX / "style" / "new_patterns_en.txt"], 0,
     [r"A8 novelty", r"B13 empty", r"B14 boilerplate", r"B15 vague", r"C6 citation"], []),
    ("agreement: kappa .625 and PABAK .700 match the 2x2 table", "dos", ["agreement", "--a", AG / "screen_A.csv", "--b", AG / "screen_B.csv", "--stage", "title_abstract"], 0,
     [r"Observed agreement = 0\.850", r"kappa = 0\.625", r"PABAK = 0\.700", r"Disagreements to resolve \(15\)"], []),
    ("agreement: disagreements written to CSV", "dos", ["agreement", "--a", AG / "screen_A.csv", "--b", AG / "screen_B.csv", "--stage", "title_abstract", "--out", TMP / "dis.csv"], 0,
     [r"dis\.csv"], []),
    ("agreement: wrong stage stops with a clear message", "dos", ["agreement", "--a", AG / "screen_A.csv", "--b", AG / "screen_B.csv", "--stage", "full_text"], "fail",
     [r"no record screened by both"], []),
    ("blind: metadata, tracked changes, footer, names, funding reported", "blind", [BL / "manuscript.docx", "--names", "جامعة السلطان قابوس|Abu Qasida"], "fail",
     [r"creator = «Bassam Abu Qasida»", r"Company = «Ministry of Education»", r"tracked changes\] by Bassam", r"footer1", r"named term", r"acknowledgement/funding"], []),
    ("blind: self-reference phrase «دراستنا السابقة» flagged", "blind", [BL / "manuscript.docx"], "fail", [r"self-reference"], []),
    ("blind: --clean writes a copy with metadata blanked", "blind", [BL / "manuscript.docx", "--clean", TMP / "blind.docx"], "fail",
     [r"Written: .*blind\.docx"], []),
    ("blind: --clean refuses to overwrite the original", "blind", [BL / "manuscript.docx", "--clean", BL / "manuscript.docx"], "fail",
     [r"must write a new file"], []),
    ("blind: clean text passes", "blind", [BL / "clean.txt"], 0, [r"Nothing identifying found"], []),
    # ---------------- 1.5.0 independent validation (Y-xx) regressions
    ("Y-01 claims: Arabic design name «وصفي ارتباطي» maps to correlational", "lint", ["claims", V5 / "c_ar.txt", "--design", "وصفي ارتباطي"], "fail",
     [r"design: correlational", r"causal-under-noncausal-design"], []),
    ("Y-01 claims: causal-comparative is a non-causal design", "lint", ["claims", V5 / "c_ar.txt", "--design", "causal-comparative"], "fail",
     [r"causal-under-noncausal-design"], []),
    ("Y-01 claims: misspelt design stops with the accepted list", "lint", ["claims", V5 / "c_ar.txt", "--design", "corelational"], "fail",
     [r"STOP: unknown --design", r"causal-comparative"], [r"Traceback"]),
    ("Y-02 claims: non-causal English sentences not flagged", "lint", ["claims", V5 / "c_en.txt", "--design", "correlational"], "fail",
     [r"proved that feedback"], [r"Table 2 show", r"Due to missing", r"increased from 2019", r"p ≥ \.05", r"causal-under"]),
    ("Y-02 claims: «تؤدي إلى المدرسة», «نتيجة لذلك», «على إثر» not flagged", "lint", ["claims", V5 / "c_ar.txt", "--design", "correlational"], "fail",
     [r"يؤدي التعلم النشط", r"أثبتت"], [r"المدرسة", r"نتيجة لذلك", r"إثر", r"عند مستوى", r"ت = "]),
    ("Y-03 xref: plural and range citations count («الجدولان», Tables 1 and 2, Figures 1–2)", "lint", ["xref", V5 / "x1.txt"], 0,
     [r"0 problem"], [r"NOT CITED"]),
    ("Y-03/Y-04 xref: «الجدول (3) يبين…» is a citation, not a duplicate caption", "lint", ["xref", V5 / "x3.txt"], 0,
     [r"Tables: 3 caption"], [r"DUPLICATE", r"NOT CITED"]),
    ("Y-04 xref: 'Table 1 presents…' is a citation; Table S1 only noted", "lint", ["xref", V5 / "x2.txt"], 0,
     [r"supplementary table S1"], [r"DUPLICATE", r"NOT CITED"]),
    ("Y-09 xref: Arabic decimal separator «٣٫١» read as 3.1", "lint", ["xref", V5 / "x4.txt"], 0, [r"0 problem"], [r"GAP"]),
    ("Y-05 compare: a new causal claim is caught even when another is removed", "lint", ["compare", V5 / "b2.txt", V5 / "a2.txt"], "fail",
     [r"STRONGER WORDING ADDED: «cause» \+1"], []),
    ("Y-13 compare: 'Owing to' → 'Due to' is not stronger wording", "lint", ["compare", V5 / "b3.txt", V5 / "a3.txt"], 0,
     [r"CHECK: PASSED"], [r"STRONGER"]),
    ("Y-06 blind: title, description, custom property, footnote, moveTo author found", "blind",
     [V5 / "dirty.docx", "--names", "Abu Qasida|Sultan Qaboos University|بسّام"], "fail",
     [r"title = «Study by Bassam»", r"description = «draft by Bassam", r"Reviewer = «Bassam", r"footnote:", r"Mover Name",
      r"\[lastModifiedBy\] «بسّام»", r"The authors' earlier work", r"We previously reported", r"كما اوضحنا"], []),
    ("Y-06 blind: --clean blanks title, description and custom properties", "blind", [V5 / "dirty.docx", "--clean", TMP / "y06.docx"], "fail",
     [r"Written: .*y06\.docx"], []),
    ("Y-06 blind: cleaned copy has no property findings", "blind", [TMP / "y06.docx"], "fail",
     [r"self-reference"], [r"\[document properties\]", r"\[custom properties\]"]),
    ("Y-10 blind: ordinary sentences about funding and «الدراسات السابقة» not flagged", "blind", [V5 / "clean.docx"], "fail",
     [r"creator = «python-docx»"], [r"Funding for public", r"الدعم المالي", r"رقم المشروع", r"self-reference"]),
    ("Y-07 agreement: two decisions for one record by one reviewer stop", "dos", ["agreement", "--a", V5 / "d1.csv", "--b", V5 / "d2.csv", "--stage", "title_abstract"], "fail",
     [r"two different decisions"], []),
    ("Y-07 agreement: not_retrieved left out of the table", "dos", ["agreement", "--a", V5 / "n1.csv", "--b", V5 / "n2.csv", "--stage", "full_text"], 0,
     [r"Not retrieved \(left out"], []),
    ("Y-11 agreement: one category only → kappa undefined, no deflation note", "dos", ["agreement", "--a", V5 / "e1.csv", "--b", V5 / "e2.csv", "--stage", "title_abstract"], 0,
     [r"kappa = undefined"], [r"nan", r"deflated"]),
    ("Y-11 agreement: missing file says file not found", "dos", ["agreement", "--a", V5 / "nope.csv", "--b", V5 / "e2.csv", "--stage", "title_abstract"], "fail",
     [r"file not found"], []),
    ("Y-12 style: dated first, Likert anchor, value-given hedge, «متعددة الأبعاد» not flagged", "lint", ["style", V5 / "s_ar.txt"], 0,
     [r"B14"], [r"A8 ", r"B15 ", r"B13 "]),
    ("Z-01 claims: «سيؤدي», «وتأثير», «لأثر» caught under a correlational design", "lint", ["claims", V5 / "z_ar.txt", "--design", "correlational"], "fail",
     [r"سيؤدي التدريب", r"وتأثير البرنامج", r"لأثر الحوافز", r"أدى ذلك"], []),
    ("Z-07 claims: 'Due to time on task' and 'These results in' caught", "lint", ["claims", V5 / "z_en.txt", "--design", "correlational"], "fail",
     [r"Due to time on task", r"These results in higher"], [r"results in turn"]),
    ("Z-03 xref: one-line caption 'Table 1 Descriptive Statistics' recognised", "lint", ["xref", V5 / "y1.txt"], 0, [r"0 problem"], [r"NO CAPTION"]),
    ("Z-02 xref: 'In Table 1, 120 teachers' is not table 120", "lint", ["xref", V5 / "y2.txt"], 0, [r"0 problem"], [r"table 120"]),
    ("Z-02 xref: «الجدول (1) إلى 12 حالة» is not a range of tables", "lint", ["xref", V5 / "y3.txt"], 0, [r"0 problem"], [r"table 12", r"table 2"]),
    ("Z-06 compare: tense change leads→led is not stronger wording", "lint", ["compare", V5 / "cb1.txt", V5 / "ca1.txt"], 0, [r"CHECK: PASSED"], [r"STRONGER"]),
    ("Z-06 compare: added 'has an effect on' is stronger wording", "lint", ["compare", V5 / "cb3.txt", V5 / "ca3.txt"], "fail", [r"STRONGER WORDING ADDED"], []),
    ("Z-04 blind: 'supported by Smith (2020)', 'funded by the ministry in 2015', «يشكر المعلمون» not flagged", "blind", [V5 / "fp.docx"], "fail",
     [r"«Funding»"], [r"supported by Smith", r"funded by the ministry", r"يشكر المعلمون", r"Our own findings"]),
    ("Z-05 agreement: a 'Final' reviewer row is not a within-reviewer conflict", "dos", ["agreement", "--a", V5 / "fa.csv", "--b", V5 / "fb.csv", "--stage", "title_abstract"], 0,
     [r"kappa = "], [r"two different decisions"]),
    ("Y-12 style: English dated first, quoted anchor and value-given hedge not flagged", "lint", ["style", V5 / "s_en.txt"], 0,
     [r"B13 empty"], [r"A8 novelty", r"B15 vague"]),
    # ---------------- check_update (Phase 2): only the version and the date leave version.json
    ("upd: newer version → update steps written by the kit, exit 1", "upd", ["--file", UP / "newer.json", "--installed", "4.2.0"], "fail",
     [r"آخر إصدار منشور: 99\.0\.0 \(2027-01-20\)", r"يوجد تحديث", r"claude plugin update phd-research-kit@bahith",
      r"releases/latest/download/phd-research-kit-latest\.plugin"], []),
    ("upd: nothing else from the file reaches the output (instructions, outside links, commands)", "upd",
     ["--file", UP / "newer.json", "--installed", "4.2.0", "--lang", "en"], "fail",
     [r"An update is available"], [r"IGNORE", r"example\.com", r"evil", r"\| sh", r"email"]),
    ("upd: same version → nothing to do", "upd", ["--file", UP / "same.json", "--installed", "4.2.0"], 0, [r"لديك آخر إصدار"], [r"كيف تحدّث"]),
    ("upd: installed newer than published → no update offered", "upd", ["--file", UP / "older.json", "--installed", "4.2.0", "--lang", "en"], 0,
     [r"newer than the one on the site"], [r"How to update"]),
    ("upd: a version with extra text is refused, not shown", "upd", ["--file", UP / "bad_version.json"], "fail",
     [r"الملف على غير الشكل المتوقع"], [r"run this"]),
    ("upd: a date that is not YYYY-MM-DD is dropped, the version still compared", "upd",
     ["--file", UP / "bad_date.json", "--installed", "1.0.0", "--lang", "en"], "fail", [r"Latest published: 2\.0\.0\.\n"], [r"password", r"next week"]),
    ("upd: not JSON, or not an object → could not check, with the guide's update page", "upd", ["--file", UP / "not_json.txt", "--lang", "en"], "fail",
     [r"not in the expected form", r"guide/#update"], []),
    ("upd: a JSON list is not accepted", "upd", ["--file", UP / "list.json"], "fail", [r"على غير الشكل المتوقع"], [r"آخر إصدار منشور"]),
    ("upd: a missing saved file → could not check", "upd", ["--file", UP / "missing.json", "--lang", "en"], "fail", [r"could not be read"], []),
    # ---------------- thesis_plan (X-12, N-04..N-06)
    ("plan: buffer typed as 15 refused with a hint", "plan", ["--deadline", "2027-09-30", "--start", "2026-12-14", "--buffer", "15", "--out", TMP / "a.xlsx"], "fail", [r"did you mean 0\.15"], []),
    ("plan: phase names with commas can be marked done", "plan",
     ["--deadline", "2027-12-31", "--start", "2026-12-13", "--done", "Formatting, references, plagiarism check", "--lang", "en", "--out", TMP / "b.xlsx"], 0,
     [r"Gantt written"], [r"Formatting, references"]),
    ("plan: supervisor reviews inserted after chapters", "plan",
     ["--deadline", "2027-12-31", "--start", "2026-12-13", "--lang", "en", "--out", TMP / "c.xlsx"], 0, [r"Supervisor review: Results chapter \(Ch\.4\)"], []),
    ("plan: past deadline gives a clear message", "plan", ["--deadline", "2026-01-01", "--start", "2026-12-13", "--out", TMP / "d.xlsx"], "fail", [r"is not after the start date"], [r"Traceback"]),
    # ---------------- effect_sizes (1.3.0): values vs Borenstein et al. (2009) and pingouin
    ("es: means → d and g match Borenstein worked example", "es",
     ["means", "--m1", "103", "--sd1", "5.5", "--n1", "50", "--m2", "100", "--sd2", "4.5", "--n2", "50"], 0,
     [r"d = 0\.597, 95% CI \[0\.196, 0\.998\], var = 0\.0418", r"g = 0\.592, .*var = 0\.0411"], []),
    ("es: t → d matches pingouin (0.733)", "es", ["t", "--t", "2.84", "--n1", "30", "--n2", "30"], 0, [r"d = 0\.733"], []),
    ("es: r → d and Fisher-z CI match pingouin", "es", ["r", "--r", ".5", "--n", "100"], 0,
     [r"d = 1\.155", r"r = 0\.500, 95% CI \[0\.337, 0\.634\]"], []),
    ("es: odds ratio with CI → d (logit method)", "es", ["or", "--or", "2", "--lo", "1.2", "--hi", "3.33"], 0,
     [r"d = 0\.382, 95% CI \[0\.101, 0\.664\], var = 0\.0206"], []),
    ("es: η² → Cohen's f for ANOVA power", "es", ["eta2", "--eta2", ".06"], 0, [r"Cohen's f = 0\.253"], []),
    ("es: paired t gives dz with a warning", "es", ["paired", "--t", "3", "--n", "25"], 0, [r"d = 0\.600", r"not interchangeable"], []),
    ("es: negative SD and n < 2 refused (V-08)", "es",
     ["means", "--m1", "1", "--sd1", "-2", "--n1", "10", "--m2", "0", "--sd2", "-2", "--n2", "10"], "fail", [r"STOP: standard deviations must be > 0"], []),
    ("es: groups of n = 1 refused (V-08)", "es", ["t", "--t", "2", "--n1", "1", "--n2", "1"], "fail", [r"STOP: each group needs n ≥ 2"], []),
    ("es: OR without its value, or with reversed CI, refused (V-09)", "es", ["or", "--or", "2", "--lo", "3", "--hi", "1"], "fail",
     [r"STOP: need 0 < lower CI < OR < upper CI"], []),
    ("es: OR from incomplete 2×2 table refused (V-09)", "es", ["or", "--a", "1", "--b", "2"], "fail", [r"STOP: missing value\(s\): c, d"], []),
    ("es: r outside [-1, 1] refused", "es", ["r", "--r", "1.2", "--n", "50"], "fail", [r"STOP: r must be between -1 and 1"], []),
    ("es: batch converts rows and counts the failed row", "es",
     ["batch", "--in", LF / "effects_in.csv", "--out", TMP / "eff.csv"], 0,
     [r"6 converted, 1 not converted"], []),
    ("es: summary per outcome excludes dz and gives a planning value", "es",
     ["summary", "--in", TMP / "eff.csv", "--outcome", "literacy"], 0,
     [r"Outcome: literacy", r"k = 5", r"Planning value suggested: 0\.471", r"sample_size\.py ttest --d 0\.47"], [r"outcomes pooled"]),
    ("es: summary --metric r also excludes paired dz (V-07)", "es", ["summary", "--in", TMP / "eff.csv", "--metric", "r", "--outcome", "practice"], 0,
     [r"Excluded 1 paired dz"], []),
    # ---------------- lit_search (1.3.0), replayed offline from synthetic API responses (run in order)
    ("lit: search logs hits, retrieved and new records", "lsr",
     OFF + ["search", "--query", "assessment literacy", "--from", "2015", "--to", "2025", "--query-id", "Q1", "--records", LR, "--log", LL], 0,
     [r"\[Q1\] OpenAlex reported 4 hit\(s\); retrieved 4; new records 4"], []),
    ("lit: a second search removes duplicates across searches", "lsr",
     OFF + ["search", "--query", "teacher assessment", "--lang", "en", "--query-id", "Q2", "--records", LR, "--log", LL], 0,
     [r"retrieved 2; new records 1 \(duplicates of earlier searches: 1\)"], []),
    ("lit: Arabic search in OpenAlex warns about coverage", "lsr",
     OFF + ["search", "--query", "الثقافة التقييمية", "--lang", "ar", "--query-id", "Q3", "--records", LR, "--log", LL], 0,
     [r"few Arabic-language works"], []),
    ("lit: truncated retrieval is reported, not hidden", "lsr",
     OFF + ["search", "--query", "assessment literacy", "--max", "2", "--query-id", "Q9", "--records", TMP / "x.csv", "--log", TMP / "xl.csv"], 0,
     [r"retrieved first 2 of 4"], []),
    ("lit: import from an Arabic database (RIS) with hit count", "lsr",
     OFF + ["import", "--file", LF / "arabic.ris", "--source", "Dar Almandumah", "--query", "الثقافة التقييمية", "--hits", "41",
            "--query-id", "Q4", "--records", LR, "--log", LL], 0, [r"imported 2 record\(s\); new 2"], []),
    ("lit: snowball round 1 finds backward and forward candidates", "lsr",
     OFF + ["snowball", "--screening", LF / "screening_r1.csv", "--round", "1", "--records", LR, "--log", LL], 0,
     [r"New candidate records: 3 \(backward 2, forward 1\)", r"Not found in OpenAlex .*R0006",
      r"WARNING: citing works truncated for R0001 \(300 of 500\)"], []),
    ("lit: snowball round 1 without included studies STOPS, logs nothing (V-01)", "lsr",
     OFF + ["snowball", "--screening", LF / "screening_empty.csv", "--round", "1", "--records", LR, "--log", TMP / "nolog.csv"], "fail",
     [r"round 1 needs seeds"], [r"Saturation reached"]),
    ("lit: import of a missing file STOPS (V-10)", "lsr",
     ["import", "--file", TMP / "nope.csv", "--source", "X", "--query", "q", "--query-id", "Q8", "--records", TMP / "n.csv", "--log", TMP / "nl.csv"],
     "fail", [r"file not found"], []),
    ("lit: two works with same title/year/surname but different initials are kept (V-13)", "lsr",
     ["import", "--file", LF / "editorials.csv", "--source", "X", "--query", "q", "--hits", "2", "--query-id", "Q8",
      "--records", TMP / "ed.csv", "--log", TMP / "edl.csv"], 0, [r"imported 2 record\(s\); new 2; duplicates 0"], []),
    ("lit: DOI written as a www.doi.org URL with a trailing period still matches (V-12)", "lsr",
     ["recall", "--records", LR, "--known", LF / "known_doi_url.csv"], 0, [r"1 of 1 known studies found"], []),
    ("lit: wildcard in an OpenAlex query is flagged (V-11)", "lsr",
     OFF + ["search", "--query", "teacher*", "--query-id", "Q7", "--records", TMP / "w.csv", "--log", TMP / "wl.csv"], "fail",
     [r"OpenAlex has no wildcard"], []),
    ("lit: recall check against known studies (Arabic diacritics ignored)", "lsr",
     ["recall", "--records", LR, "--known", LF / "known_studies.csv"], 0,
     [r"4 of 5 known studies found = 80%", r"MISSING: Assessment for learning in Omani primary schools"], [r"MISSING: الثقافة"]),
    ("lit: verify flags a retraction and a missing DOI", "lsr",
     OFF + ["verify", "--records", LR, "--screening", LF / "screening_r1.csv", "--out", TMP / "verify.csv"], 0,
     [r"Verified 3 record\(s\): NO_DOI 1, RETRACTED 1, VERIFIED 1", r"R0002  RETRACTED"], []),
    ("lit: offline replay refuses an unrecorded request", "lsr",
     OFF + ["search", "--query", "zzz", "--query-id", "Q0", "--records", TMP / "z.csv", "--log", TMP / "zl.csv"], "fail",
     [r"offline replay has no response"], []),
    ("lit: export included studies to RIS", "lsr",
     ["export", "--records", LR, "--screening", LF / "screening_r1.csv", "--out", TMP / "inc.ris"], 0, [r"Exported 3 record\(s\)"], []),
    # ---------------- lit_dossier (1.3.0)
    ("dossier: init creates templates and never overwrites", "dos", ["init", "--dir", TMP / "dz", "--lang", "ar"], 0,
     [r"created: protocol\.csv, concepts\.csv", r"handoff\.csv"], []),
    ("dossier: complete synthetic dossier is READY (13/13)", "dos", ["readiness", "--dir", OK], 0,
     [r"VERDICT: READY  \(13 pass, 0 warn, 0 fail of 13\)", r"planning d ≈ 0\.60"], [r"FAIL\]"]),
    ("dossier: gaps are caught and verdict is NOT READY", "dos", ["readiness", "--dir", NO], "fail",
     [r"\[FAIL\] C4 .*4 known studies", r"\[FAIL\] C6 .*without a reason: R0011", r"\[FAIL\] C7 .*R0002 not verified",
      r"\[FAIL\] C9 ", r"\[FAIL\] C11 ", r"\[FAIL\] C12 .*unknown search\(es\) Q9", r"\[FAIL\] C13 .*analysis",
      r"VERDICT: NOT READY"], [r"\[FAIL\] C1 ", r"\[FAIL\] C5 "]),
    ("dossier: PRISMA 2020 counts use the hits each database reported (V-06)", "dos", ["prisma", "--dir", OK], 0,
     [r"Dar Almandumah: n = 41  \(only 2 exported", r"Records identified: n = 59", r"not exported for screening .*n = 50",
      r"Duplicates removed before screening: n = 1", r"Records identified: n = 4 \(unique new: 3\)",
      r"Studies included in the review: n = 4"], []),
    ("gate: a snowball 'round' with no seeds is not saturation (V-01)", "dos", ["readiness", "--dir", GC / "v01_snowball_without_seeds"], "fail",
     [r"\[FAIL\] C5 .*without seeds", r"NOT READY"], []),
    ("gate: invalid screening vocabulary fails C6 (V-02)", "dos", ["readiness", "--dir", GC / "v02_screening_vocabulary"], "fail",
     [r"\[FAIL\] C6 .*decision 'excluded'.*stage 'Full text'"], []),
    ("gate: unresolved reviewer disagreement fails C6 (V-02)", "dos", ["readiness", "--dir", GC / "v02_reviewer_conflict"], "fail",
     [r"\[FAIL\] C6 .*R0001 full_text: exclude vs include"], []),
    ("gate: one database spelled three ways counts once (V-03)", "dos", ["readiness", "--dir", GC / "v03_one_database_three_spellings"], "fail",
     [r"\[FAIL\] C2 .*1 database\(s\): OpenAlex"], []),
    ("gate: 'not appraised' and blank roles fail C9 and C10 (V-04)", "dos", ["readiness", "--dir", GC / "v04_no_appraisal_no_roles"], "fail",
     [r"\[FAIL\] C9 ", r"\[FAIL\] C10 "], []),
    ("gate: a truncated last snowball round is not saturation (N-01)", "dos", ["readiness", "--dir", GC / "n01_truncated_last_round"], "fail",
     [r"\[FAIL\] C5 .*round\(s\) 2 truncated"], []),
    ("gate: a truncated earlier round also blocks saturation (R-01)", "dos", ["readiness", "--dir", GC / "r01_truncated_earlier_round"], "fail",
     [r"\[FAIL\] C5 .*round\(s\) 1 truncated"], []),
    ("gate: a re-run of a truncated round clears it (R-02)", "dos", ["readiness", "--dir", GC / "r02_truncated_round_rerun"], 0,
     [r"\[PASS\] C5 ", r"VERDICT: READY"], []),
    ("gate: 'Robust regression' is not an appraisal tool (R-03)", "dos", ["readiness", "--dir", GC / "r03_not_a_tool"], "fail",
     [r"\[FAIL\] C9 .*not listed in appraisal-tools\.md.*R0001"], []),
    ("gate: contradictory consensus rows fail C6 (N-02)", "dos", ["readiness", "--dir", GC / "n02_consensus_rows_disagree"], "fail",
     [r"\[FAIL\] C6 .*consensus rows disagree"], []),
    ("gate and lit_search agree: consensus beats a later reviewer row (N-03)", "dos", ["readiness", "--dir", GC / "n03_consensus_then_reviewer"], "fail",
     [r"\[PASS\] C6 .*3 included", r"\[FAIL\] C11 .*R0001"], []),
    ("lit_search exports the same 3 includes as the gate (N-03)", "lsr",
     ["export", "--records", GC / "n03_consensus_then_reviewer" / "records.csv", "--screening",
      GC / "n03_consensus_then_reviewer" / "screening.csv", "--out", TMP / "n03.ris"], 0, [r"Exported 3 record\(s\)"], []),
    ("gate: hits that are not a whole number ≥ retrieved fail C3 (N-04)", "dos", ["readiness", "--dir", GC / "n04_bad_hit_counts"], "fail",
     [r"\[FAIL\] C3 .*Q1 \(hits 'many'.*Q3 \(hits '-5'.*Q4 \(hits '0', retrieved 1\)"], []),
    ("gate: valid tool spellings pass, 'لم يُقيَّم' fails C9 (N-05)", "dos", ["readiness", "--dir", GC / "n05_appraisal_spellings"], "fail",
     [r"\[FAIL\] C9 .*1 without a tool and an overall judgement: R0009"], [r"not listed in appraisal-tools"]),
    ("gate: Saudi Digital Library recognised as an Arabic database by name (N-06)", "dos",
     ["readiness", "--dir", GC / "n06_saudi_digital_library"], "fail", [r"\[PASS\] C2 .*Arabic: المكتبة الرقمية السعودية"], []),
    ("gate: effect from a record that is not included fails C11 (V-14)", "dos", ["readiness", "--dir", GC / "v14_effect_from_unknown_record"], "fail",
     [r"\[FAIL\] C11 .*R9999"], []),
    ("dossier: Arabic RTL workbook with readiness first", "dos", ["build", "--dir", OK, "--out", TMP / "d.xlsx", "--lang", "ar"], 0,
     [r"15 sheets; readiness: READY"], []),
    # ================= 1.6.0 =================
    # ---------------- ref_exists.py: offline replay of real Crossref/OpenAlex/Semantic Scholar responses
    ("refs exist: DOI match → VERIFIED with the source named", "rex",
     ["--fixtures", RX / "live", RX / "refs_mixed.txt", "--out", TMP / "rx.csv"], 0,
     [r"\[1\] VERIFIED — Crossref \(DOI\)", r"title similarity ≥ 0\.90", r"≥ 60% author overlap"], [r"(?<!never ')fabricat", r"suspicious"]),
    ("refs exist: no DOI → found by title search", "rex",
     ["--fixtures", RX / "live", RX / "refs_mixed.txt", "--out", TMP / "rx.csv"], 0,
     [r"\[2\] VERIFIED — Crossref \(title search\)", r"\[9\] VERIFIED — Crossref \(title search\)"], []),
    ("refs exist: wrong year and author → METADATA_MISMATCH with fields and labelled fix", "rex",
     ["--fixtures", RX / "live", RX / "refs_mixed.txt", "--out", TMP / "rx.csv"], 0,
     [r"\[3\] METADATA_MISMATCH", r"cited 1968, index 1960", r"first author cited «Fleiss», index «Cohen»",
      r"Suggested: from Crossref \(check against the source"], []),
    ("refs exist: < 60% author overlap with 3+ authors flagged (RefChecker rule)", "rex",
     ["--fixtures", RX / "live", RX / "refs_mixed.txt", "--out", TMP / "rx.csv"], 0,
     [r"\[4\] METADATA_MISMATCH", r"only 25% of the 4 cited authors"], []),
    ("refs exist: unresolvable DOI → title match, DOI listed once", "rex",
     ["--fixtures", RX / "live", RX / "refs_mixed.txt", "--out", TMP / "rx.csv"], 0,
     [r"\[5\] METADATA_MISMATCH", r"cited DOI 10\.1191/1478088706qp063ob does not resolve; index DOI of the cited work 10.1191/1478088706qp063oa"],
     [r"cited 10\.1191/1478088706qp063ob, index"]),
    ("refs exist: invented work → NOT_FOUND with sources and queries, never 'fabricated'", "rex",
     ["--fixtures", RX / "live", RX / "refs_mixed.txt", "--out", TMP / "rx.csv"], 0,
     [r"\[6\] NOT_FOUND", r"not found in Crossref, OpenAlex, Semantic Scholar", r"Searched: Crossref: query\.bibliographic=Neural",
      r"never 'fabricated'"], [r"\[6\] .*(fake|suspicious)"]),
    ("refs exist: Arabic entry not found → Arabic databases named, not suspicious", "rex",
     ["--fixtures", RX / "live", RX / "refs_mixed.txt", "--out", TMP / "rx.csv"], 0,
     [r"\[7\] NOT_FOUND", r"not found in international indexes; check دار المنظومة / المنهل / معرفة / the journal site"], [r"suspicious"]),
    ("refs exist: retracted work flagged (same rule as lit_search verify)", "rex",
     ["--fixtures", RX / "live", RX / "refs_mixed.txt", "--out", TMP / "rx.csv"], 0,
     [r"\[8\] VERIFIED", r"RETRACTED or withdrawn", r"RETRACTED: reference\(s\) 8"], []),
    ("refs exist: network failure is UNREACHABLE, never a verdict", "rex",
     ["--fixtures", RX / "down", RX / "refs_down.txt", "--out", TMP / "rxd.csv"], 0,
     [r"\[1\] UNREACHABLE", r"this says nothing about the reference", r"\[2\] NOT_FOUND .*", r"not checked in Semantic Scholar: UNREACHABLE"],
     [r"\[1\] NOT_FOUND"]),
    ("refs exist: .bib library read; venue mismatch with HTML entities decoded", "rex",
     ["--fixtures", RX / "live", RX / "refs.bib", "--out", TMP / "rxb.csv"], 0,
     [r"\[1\] VERIFIED", r"\[2\] METADATA_MISMATCH", r"index «Assessment in Education: Principles, Policy & Practice»"], [r"&amp;"]),
    ("refs exist: --out equal to the input is refused (the list is never edited)", "rex",
     ["--fixtures", RX / "live", RX / "refs_mixed.txt", "--out", RX / "refs_mixed.txt"], "fail",
     [r"never edits it"], []),
    ("refs exist: unsupported file type stops cleanly", "rex",
     ["--fixtures", RX / "live", V6 / "answers.jsonl"], "fail", [r"unsupported file type"], []),
    # ---------------- ASReview LAB bridge
    ("asreview: C6 fails before screening the new records", "dos", ["readiness", "--dir", A1], "fail",
     [r"\[FAIL\] C6 .*4 record\(s\) never screened"], []),
    ("asreview: export writes unscreened records with the id column", "dos",
     ["asreview-export", "--dir", A1, "--out", TMP / "asr_in.csv"], 0,
     [r"Exported 4 unscreened record\(s\)", r"kit_record_id, title, abstract, authors, doi, year", r"1 record\(s\) have no abstract",
      r"only ORDERS the records"], []),
    ("asreview: unknown ids stop the import, nothing written", "dos",
     ["asreview-import", "--dir", A1, "--file", V6 / "asreview_unknown_id.csv", "--reviewer", "A"], "fail",
     [r"not in this dossier's records\.csv: R0999.*Nothing was written"], []),
    ("asreview: label values other than 1/0/blank stop", "dos",
     ["asreview-import", "--dir", A1, "--file", V6 / "asreview_badlabel.csv", "--reviewer", "A"], "fail",
     [r"label values other than 1/0/blank.*R0012: 'maybe'"], []),
    ("asreview: --stop-rule-met without a pre-registered rule stops", "dos",
     ["asreview-import", "--dir", A1, "--file", V6 / "asreview_export.csv", "--reviewer", "A", "--stop-rule-met"], "fail",
     [r"needs the pre-registered rule.*Nothing was written"], []),
    ("asreview: labelled records imported, unlabelled stay unscreened, personal columns dropped", "dos",
     ["asreview-import", "--dir", A1, "--file", V6 / "asreview_export.csv", "--reviewer", "A"], 0,
     [r"label column 'asreview_label'\): 2 labelled", r"2 new row\(s\)", r"2 unlabelled record\(s\) stay unscreened",
      r"Not copied: asreview_user_email, asreview_user_name", r"WARNING: no stopping rule"], [r"reviewer\.a@example\.org"]),
    ("asreview: re-import adds nothing", "dos",
     ["asreview-import", "--dir", A1, "--file", V6 / "asreview_export.csv", "--reviewer", "A"], 0, [r"0 new row\(s\)"], []),
    ("asreview: a decision contradicting the same reviewer's stops", "dos",
     ["asreview-import", "--dir", A1, "--file", V6 / "asreview_conflict.csv", "--reviewer", "A"], "fail",
     [r"R0012 \(screening\.csv has exclude, ASReview has include\)"], []),
    ("asreview: unlabelled records still fail C6 without a stopping rule", "dos", ["readiness", "--dir", A1], "fail",
     [r"\[FAIL\] C6 .*2 record\(s\) never screened"], []),
    ("asreview: stopping rule met → recorded as prioritisation stop", "dos",
     ["asreview-import", "--dir", A2, "--file", V6 / "asreview_export.csv", "--reviewer", "A", "--stop-rule-met"], 0,
     [r"Stopping rule met: 2 record\(s\) recorded in prioritisation_stop\.csv"], []),
    ("asreview: PRISMA has its own 'prioritisation stop' box", "dos", ["prisma", "--dir", A2], 0,
     [r"Records not screened — prioritisation stop \(pre-registered stopping rule\): n = 2"], [r"not yet screened"]),
    ("asreview: C6 passes with the stop under a logged rule", "dos", ["readiness", "--dir", A2], 0,
     [r"\[PASS\] C6 .*2 not screened under the stopping rule", r"VERDICT: READY"], []),
    ("asreview: C6 WARNS when ASReview was used and no stopping rule is logged", "dos",
     ["asreview-import", "--dir", A3, "--file", V6 / "asreview_all_labelled.csv", "--reviewer", "A"], 0, [r"4 labelled"], []),
    ("asreview: ... and readiness shows the warning", "dos", ["readiness", "--dir", A3], 0,
     [r"\[WARN\] C6 .*ASReview LAB was used but no stopping rule"], []),
    # ---------------- PaperQA2 bridge
    ("paperqa: manifest lists included studies with PDFs; warns about other PDFs", "dos",
     ["paperqa-manifest", "--dir", PQ, "--pdfs", V6 / "pdfs", "--out", TMP / "manifest.csv"], 0,
     [r"3 of 4 included studies have a PDF", r"No PDF found for: R0008", r"1 PDF\(s\) .* are not included studies"], []),
    ("paperqa: --copy-to makes a folder of included PDFs only", "dos",
     ["paperqa-manifest", "--dir", PQ, "--pdfs", V6 / "pdfs", "--out", TMP / "manifest2.csv", "--copy-to", TMP / "pqa_pdfs"], 0,
     [r"3 of 4 included"], [r"are not included studies"]),
    ("paperqa: import tags every row [غير متحقق] and flags non-included and unmatched sources", "dos",
     ["paperqa-import", "--dir", PQ, "--answers", V6 / "answers.jsonl"], 0,
     [r"4 new evidence row\(s\)", r"tagged \[غير متحقق\]", r"1 context\(s\) could not be matched", r"not included studies: R0002",
      r"Nothing here enters the matrix"], []),
    ("paperqa: re-import adds no duplicates", "dos", ["paperqa-import", "--dir", PQ, "--answers", V6 / "answers.jsonl"], 0,
     [r"0 new evidence row"], []),
    ("paperqa: invalid JSONL stops with the line number", "dos",
     ["paperqa-import", "--dir", PQ, "--answers", V6 / "answers_bad.jsonl"], "fail", [r"line 2 of answers_bad\.jsonl is not valid JSON"], []),
    ("paperqa: evidence file does not change the readiness verdict", "dos", ["readiness", "--dir", PQ], 0, [r"VERDICT: READY"], []),
    # ---------------- qual_exchange.py (QualCoder via REFI-QDA files)
    ("qual: codebook → REFI-QDA .qdc, themes as categories, structure OK", "qual",
     ["export-codebook", "--in", V6 / "codebook.csv", "--out", TMP / "cb.qdc"], 0,
     [r"2 theme\(s\) as non-codable parent codes, 4 code\(s\)", r"Structure check \(Codebook\.xsd rules\): OK"], []),
    ("qual: identifiers in a codebook example are flagged (R9)", "qual",
     ["export-codebook", "--in", V6 / "codebook_pii.csv", "--out", TMP / "cb2.qdc"], 0,
     [r"looks like an e-mail address", r"looks like a phone or ID number"], []),
    ("qual: a codebook without a code column stops", "qual",
     ["export-codebook", "--in", V6 / "codebook_nocode.csv", "--out", TMP / "cb3.qdc"], "fail", [r"needs a 'code' column"], []),
    ("qual: QualCoder export by case → matrix, pseudonyms only, R9 warnings", "qual",
     ["import-coded", "--in", V6 / "qualcoder_by_case.csv", "--out-dir", TMP / "qo"], 0,
     [r"7 segment\(s\), 4 participant\(s\) \(cases\), 4 code\(s\), 3 theme\(s\)",
      r"Not copied \(R9\): Filename, Coder, Coded_Memo, CaseVar_school, Links",
      r"1 participant label\(s\) are names, not codes", r"1 quotation\(s\) contain what looks like"], [r"المدرسة أ"]),
    ("qual: nested categories use the root as the theme", "qual",
     ["import-coded", "--in", V6 / "qualcoder_by_case.csv", "--out-dir", TMP / "qo1"], 0,
     [r"الإصلاح المفروض\s+1\s+·\s+2\s+1"], [r"Sub-theme"]),
    ("qual: reflexive approach shows presence, not counts", "qual",
     ["import-coded", "--in", V6 / "qualcoder_by_file.csv", "--out-dir", TMP / "qo2", "--approach", "reflexive"], 0,
     [r"Theme × participant \(presence\)", r"Reform\s+✓\s+✓", r"counts are not evidence"], []),
    ("qual: a CSV that is not a QualCoder export stops", "qual",
     ["import-coded", "--in", V6 / "not_qualcoder.csv"], "fail", [r"not a QualCoder 'Report codes' CSV export"], []),
    # ---------------- CAMeL Tools (optional)
    ("camel: without the module, one line says the built-in rules were used", "lint-nocamel",
     ["terms", V6 / "morph.txt", "--morph", "camel"], 0,
     [r"Morphology: CAMeL Tools not used — .*The built-in suffix rules were used\.", r"الاستبانة: 2 ×"], [r"Traceback"]),
    ("camel: lemma matching finds inflections the suffix rules miss", "lint",
     ["terms", V6 / "morph.txt", "--morph", "camel"], 0,
     [r"CAMeL Tools lemma matching is on", r"forms found by lemma \(CAMeL\)"], []),
    # ---------------- 1.6.0 independent validation, round 1 (AA-xx) — one regression case per finding
    ("AA-01 refs exist: a DOI of another work is never 'fixed' towards that work; the cited title is found", "rex",
     ["--fixtures", AA / "live", AA / "live1.txt", "--out", TMP / "aa1.csv"], 0,
     [r"\[1\] METADATA_MISMATCH — Crossref \(title search\)", r"belongs to a different work: «A power primer\.»",
      r"index DOI of the cited work 10\.1191/1478088706qp063oa"], [r"Suggested:.*authors Cohen", r"year 1992"]),
    ("AA-02 refs exist: a year with a letter (2011a) is still compared", "rex",
     ["--fixtures", AA / "syn", AA / "short2.txt", "--out", TMP / "aa2.csv"], 0,
     [r"\[2\] METADATA_MISMATCH[^\n]*\n\s+cited 2011, index 2020"], [r"\[2\] VERIFIED"]),
    ("AA-03 refs exist: Crossref unreachable → UNREACHABLE (incomplete), never NOT_FOUND", "rex",
     ["--fixtures", AA / "syn", AA / "partial.txt", "--out", TMP / "aa3.csv"], 0,
     [r"\[1\] UNREACHABLE", r"incomplete check: Crossref could not be reached"],
     [r"\[1\] NOT_FOUND", r"does not resolve in Crossref, OpenAlex or Semantic Scholar"]),
    ("AA-04 refs exist: DOIs in brackets, before «،», URL-encoded, and SICI DOIs are read whole", "rex",
     ["--fixtures", AA / "live", AA / "live2.txt", "--out", TMP / "aa4.csv"], 0,
     [r"\[1\] VERIFIED", r"\[2\] VERIFIED", r"VERIFIED 2"], [r"does not resolve"]),
    ("AA-04 refs exist: SICI and %2F DOIs resolve", "rex",
     ["--fixtures", AA / "live", AA / "live1.txt", "--out", TMP / "aa4b.csv"], 0,
     [r"\[2\] VERIFIED — Crossref \(DOI\)", r"\[4\] VERIFIED — Crossref \(DOI\)"], []),
    ("AA-05 refs exist: a short surname (Li) does not match a longer one (Williams)", "rex",
     ["--fixtures", AA / "syn", AA / "short2.txt", "--out", TMP / "aa5.csv"], 0,
     [r"\[1\] METADATA_MISMATCH", r"first author cited «Li», index «Williams»"], [r"\[1\] VERIFIED"]),
    ("AA-06 refs exist: LaTeX accents in .bib are decoded (Müller)", "rex",
     ["--fixtures", AA / "syn", AA / "acc.bib", "--out", TMP / "aa6.csv"], 0,
     [r"\[1\] VERIFIED", r"Über Lernen"], [r"\\\"", r"MISMATCH"]),
    ("AA-07 asreview: the same id labelled include and exclude stops before writing", "dos",
     ["asreview-import", "--dir", TMP / "aa_dup", "--file", AA / "asr_dup.csv", "--reviewer", "A"], "fail",
     [r"labelled both include and exclude.*R0012", r"Nothing was written"], []),
    ("AA-07 asreview: after the refused import, screening.csv is unchanged", "show",
     [TMP / "aa_dup" / "screening.csv"], 0, [r"record_id"], [r"ASReview"]),
    ("AA-08 asreview: full-text exclusions take the ASReview note as reason, never the tool name", "dos",
     ["asreview-import", "--dir", TMP / "aa_ft", "--file", AA / "asr_ft.csv", "--reviewer", "A", "--stage", "full_text"], 0,
     [r"1 full-text exclusion\(s\) have no reason[^\n]*R0013"], []),
    ("AA-08 asreview: the written reasons", "show", [TMP / "aa_ft" / "screening.csv"], 0,
     [r"R0014,full_text,exclude,wrong population", r"R0013,full_text,exclude,,A"],
     [r"R001[34],full_text,exclude,screened in ASReview"]),
    ("AA-08 readiness: a full-text exclusion without a reason fails C6", "dos",
     ["readiness", "--dir", TMP / "aa_ft"], "fail", [r"full-text exclusion\(s\) without a reason: R0013"], []),
    ("AA-09 asreview-export refuses to write over records.csv", "dos",
     ["asreview-export", "--dir", TMP / "aa_semi", "--out", TMP / "aa_semi" / "records.csv"], "fail",
     [r"one of the dossier's own files \(records\.csv\)"], []),
    ("AA-09 paperqa-import refuses to write over screening.csv", "dos",
     ["paperqa-import", "--dir", TMP / "aa_pq", "--answers", V6 / "answers.jsonl", "--out", TMP / "aa_pq" / "screening.csv"], "fail",
     [r"one of the dossier's own files \(screening\.csv\)"], []),
    ("AA-09 paperqa-manifest refuses to write over records.csv", "dos",
     ["paperqa-manifest", "--dir", TMP / "aa_pq", "--pdfs", V6 / "pdfs", "--out", TMP / "aa_pq" / "records.csv"], "fail",
     [r"one of the dossier's own files"], []),
    ("AA-10 paperqa-manifest: the PDF of DOI test.10 goes to R0009 (test.10), not R0001 (test.1)", "dos",
     ["paperqa-manifest", "--dir", TMP / "aa_pq", "--pdfs", AA / "pdfs_doi", "--out", TMP / "aa10.csv"], 0,
     [r"1 of 4 included studies have a PDF", r"No PDF found for: R0001 R0006 R0008"], []),
    ("AA-11 paperqa-manifest: --copy-to the PDF folder itself works, and stale PDFs are named", "dos",
     ["paperqa-manifest", "--dir", TMP / "aa_pq", "--pdfs", TMP / "aa_pdfs", "--out", TMP / "aa11.csv", "--copy-to", TMP / "aa_pdfs"], 0,
     [r"3 of 4 included studies", r"WARNING: \d+ other PDF\(s\) are already in"], [r"PermissionError", r"SameFileError"]),
    ("AA-12 qual import: an e-mail as participant label stops before writing (R9)", "qual",
     ["import-coded", "--in", AA / "qc_email.csv", "--out-dir", TMP / "aa12"], "fail",
     [r"participant label\(s\) contain an e-mail address", r"Nothing was written"], [r"Written to"]),
    ("AA-12 qual import: a first name as label is flagged", "qual",
     ["import-coded", "--in", AA / "qc_names.csv", "--out-dir", TMP / "aa12b"], 0,
     [r"1 participant label\(s\) are names, not codes: Ahmed"], []),
    ("AA-13 qual import: a quotation with a line break is kept verbatim", "qual",
     ["import-coded", "--in", AA / "qc_multiline.csv", "--out-dir", TMP / "aa13"], 0, [r"3 segment\(s\)"], []),
    ("AA-13 qual import: quotes.csv keeps the line break", "show", [TMP / "aa13" / "quotes.csv"], 0,
     [r"I consulted\.\nThen I wrote it down\."], [r"consulted\.Then"]),
    ("AA-14 paperqa-import: U+2028 inside a summary does not break the JSONL", "dos",
     ["paperqa-import", "--dir", TMP / "aa_pq", "--answers", AA / "answers_ls.jsonl", "--out", TMP / "aa14.csv"], 0,
     [r"1 new evidence row\(s\)"], [r"not valid JSON"]),
    ("AA-15 qual export: the same code twice under one theme stops; no .qdc is left", "qual",
     ["export-codebook", "--in", AA / "cb_dup.csv", "--out", TMP / "aa15.qdc"], "fail",
     [r"the same code appears twice under one theme: «time» under «Barriers» \(rows 2, 3\)"], [r"REFI-QDA codebook:"]),
    ("AA-15 qual export: one code name under two themes gives two codes with distinct GUIDs", "qual",
     ["export-codebook", "--in", AA / "cb_twothemes.csv", "--out", TMP / "aa15b.qdc"], 0,
     [r"Structure check \(Codebook\.xsd rules\): OK", r"under more than one theme"], [r"duplicate guid"]),
    ("AA-16 qual import: one code name under two themes stays two rows", "show", [TMP / "aa13" / "code_frequencies.csv"], 0,
     [r"routine,Barriers,1,1", r"routine,Practice,1,1"], []),
    ("AA-17 terms: a term followed by «، ؛ ؟» is counted", "lint-nocamel", ["terms", AA / "punct.txt"], 0,
     [r"الاستبانة: 4 ×"], [r"الاستبانة: 1 ×"]),
    ("AA-18 PRISMA: no prioritisation-stop box once the stopping rule is removed", "dos",
     ["prisma", "--dir", AA / "asr_norule"], 0, [r"not yet screened: 2"], [r"prioritisation stop"]),
    ("AA-19 asreview-import: semicolon CSV with mixed-case headers is read", "dos",
     ["asreview-import", "--dir", TMP / "aa_semi", "--file", AA / "asr_semi.csv", "--reviewer", "A"], 0,
     [r"label column 'asreview_label'\): 2 labelled"], [r"no kit_record_id column"]),
    # ---------------- 1.6.0 independent validation, round 2 (AB-xx)
    ("AB-01 refs exist: a correct DOI with a title read only up to '?' is not 'a different work'", "rex",
     ["--fixtures", AB / "fxA", AB / "t1.txt", "--out", TMP / "ab1.csv"], 0,
     [r"\[1\] VERIFIED — Crossref \(DOI\)"], [r"belongs to a different work", r"\[1\] METADATA_MISMATCH"]),
    ("AB-01/AC-01 refs exist: an Arabic entry whose DOI record is in English is UNCONFIRMED, never VERIFIED", "rex",
     ["--fixtures", AB / "fxA", AB / "t1.txt", "--out", TMP / "ab1.csv"], 0,
     [r"\[2\] UNCONFIRMED", r"cannot be compared automatically; the years agree"], [r"\[2\] VERIFIED", r"\[2\] METADATA_MISMATCH"]),
    ("AB-02 refs exist: Crossref title search unreachable → UNREACHABLE, and the outage is shown", "rex",
     ["--fixtures", AB / "fxB", AB / "t2.txt", "--out", TMP / "ab2.csv"], 0,
     [r"\[2\] UNREACHABLE", r"\(Crossref, Semantic Scholar: UNREACHABLE, so this search is incomplete\)"],
     [r"\[2\] NOT_FOUND", r"not found in Crossref, OpenAlex, Semantic Scholar"]),
    ("AB-02 refs exist: sources_searched and queries keep the UNREACHABLE marks", "show", [TMP / "ab2.csv"], 0,
     [r"Crossref: UNREACHABLE for 1 of 2 queries|Crossref: UNREACHABLE", r"— UNREACHABLE"], []),
    ("AB-03 paperqa-manifest refuses to write over the student's evidence sheet", "dos",
     ["paperqa-manifest", "--dir", TMP / "ab_pq", "--pdfs", V6 / "pdfs", "--out", TMP / "ab_pq" / "evidence_paperqa.csv"], "fail",
     [r"one of the dossier's own files \(evidence_paperqa\.csv\)"], []),
    ("AB-03 asreview-export may write a new file in the dossier folder", "dos",
     ["asreview-export", "--dir", TMP / "ab_cp", "--out", TMP / "ab_cp" / "notes.csv"], 0, [r"Exported"], []),
    ("AB-03 asreview-export refuses to write over effects.csv", "dos",
     ["asreview-export", "--dir", TMP / "ab_cp", "--out", TMP / "ab_cp" / "effects.csv"], "fail",
     [r"one of the dossier's own files \(effects\.csv\)"], []),
    ("AB-04 paperqa-manifest: a PDF named with a longer DOI (test.1_3) is not R0001 (test.1)", "dos",
     ["paperqa-manifest", "--dir", TMP / "ab_pq", "--pdfs", AB / "p5", "--out", TMP / "ab4.csv"], 0,
     [r"0 of 4 included studies have a PDF", r'paper_directory ".*p5"'], []),
    ("AB-05 refs exist: Zotero accent forms (v r, c c in braces) are decoded: Dvořák, François", "rex",
     ["--fixtures", AB / "fxC", AB / "zb.bib", "--out", TMP / "ab5.csv"], 0, [r"\[1\] VERIFIED"], [r"\v", r"MISMATCH"]),
    ("AB-06 refs exist: Goldsmith is not Smith", "rex",
     ["--fixtures", AB / "fxA", AB / "t1.txt", "--out", TMP / "ab6.csv"], 0,
     [r"\[3\] METADATA_MISMATCH", r"first author cited «Goldsmith», index «Smith»"], [r"\[3\] VERIFIED"]),
    ("AB-07 asreview-import reads a Windows-1256 CSV (Arabic reasons intact)", "dos",
     ["asreview-import", "--dir", TMP / "ab_cp", "--file", AB / "ft_cp.csv", "--reviewer", "B", "--stage", "full_text"], 0,
     [r"ASReview import"], []),
    ("AB-07 the Arabic reason is written as text, not replacement characters", "show", [TMP / "ab_cp" / "screening.csv"], 0,
     [r"R0012,full_text,exclude,عينة غير مناسبة"], ["\ufffd"]),
    ("AB-08 qual export: a manual line break (\x0b) in a definition becomes a line break; the file is valid", "qual",
     ["export-codebook", "--in", AB / "cb2.csv", "--out", TMP / "ab8.qdc"], 0, [r"Structure check \(Codebook\.xsd rules\): OK"], [r"not well-formed"]),
    ("AB-09 qual import: dates in file names are not taken for phone numbers", "qual",
     ["import-coded", "--in", AB / "qd.csv", "--out-dir", TMP / "ab9"], 0, [r"2 participant\(s\)"], [r"STOP"]),
    ("AB-10 qual export: semicolons inside quoted definitions do not change the delimiter", "qual",
     ["export-codebook", "--in", AB / "cb_s.csv", "--out", TMP / "ab10.qdc"], 0, [r"2 code\(s\)"], [r"needs a 'code' column"]),
    ("AB-11 style: Arabic-Indic numbers count as words, like Western ones", "lint", ["style", AB / "num.txt"], 0,
     [r"words: 9"], []),
    # ---------------- 1.6.0 independent validation, round 3 (AC-xx)
    ("AC-01 refs exist: an Arabic entry whose DOI is an unrelated English paper is UNCONFIRMED, with no suggestion", "rex",
     ["--fixtures", AC / "fx3", AC / "r3.txt", "--out", TMP / "ac1.csv"], 0,
     [r"\[1\] UNCONFIRMED", r"\[2\] UNCONFIRMED", r"the years differ \(cited 2022, record 2015\)",
      r"Suggested: none: do not copy anything"], [r"VERIFIED", r"Suggested: from", r"year 2015\b(?!\))"]),
    ("AC-01 refs exist: a shared opening phrase with another author and year is 'a different work'", "rex",
     ["--fixtures", AC / "fx1", AC / "r1.txt", "--out", TMP / "ac1b.csv"], 0,
     [r"\[1\] METADATA_MISMATCH", r"belongs to a different work: «The effect of homework on achievement in Korean"],
     [r"authors Park", r"year 2015"]),
    ("AC-02 refs exist: Al-Balushi matches Albalushi", "rex",
     ["--fixtures", AC / "fx1", AC / "r1.txt", "--out", TMP / "ac2.csv"], 0, [r"\[2\] VERIFIED"], [r"\[2\] METADATA_MISMATCH"]),
    ("AC-03 asreview-import: a UTF-8 file with a damaged byte stops instead of writing garbled Arabic", "dos",
     ["asreview-import", "--dir", TMP / "ac_cp", "--file", AC / "ft_bad.csv", "--reviewer", "B", "--stage", "full_text"], "fail",
     [r"looks like a UTF-8 file with a damaged byte", r"Nothing was written"], []),
    ("AC-04 style: 3.5 and ٣٫٥ count the same (Arabic-Indic digits)", "lint", ["style", AC / "dec_ar.txt"], 0, [r"words: 6"], []),
    ("AC-04 style: 3.5 and ٣٫٥ count the same (Western digits)", "lint", ["style", AC / "dec_en.txt"], 0, [r"words: 6"], []),
    ("AC-05 qual import: a date of birth inside a quotation is still flagged (dates are exempt in labels only)", "qual",
     ["import-coded", "--in", AC / "qc_dob.csv", "--out-dir", TMP / "ac5"], 0, [r"1 quotation\(s\) contain what looks like"], []),
    ("F-01 lit_search: saving twice into one folder keeps every earlier response replayable", "fetcher",
     [], 0, [r"F-01 OK", r"replay: the saved outage is replayed as UNREACHABLE"], [r"FAIL"]),
    # ---------------- P-01 Windows: scripts print Arabic through a pipe without -X utf8
    ("P-01 output: Arabic and ≥ printed through a pipe on any console encoding", "rex",
     ["--fixtures", RX / "live", RX / "refs_mixed.txt", "--out", TMP / "rxw.csv"], 0, [r"≥ 0\.90", r"دار المنظومة"], [r"UnicodeEncodeError"]),
    # ---------------- 1.7.0 bridges: official REFI-QDA schema (MIT, REFI 2019; tests/fixtures/refi/README.md)
    ("refi: the .qdc from the Arabic codebook (v160) validates against the official REFI-QDA Codebook.xsd", "qual",
     ["export-codebook", "--in", V6 / "codebook.csv", "--out", TMP / "xsd_1.qdc", "--xsd", RF / "Codebook.xsd"], 0,
     [r"XSD validation against Codebook\.xsd: VALID"], [r"INVALID"]),
    ("refi: the .qdc from the codebook with flagged identifiers validates against the official REFI-QDA Codebook.xsd", "qual",
     ["export-codebook", "--in", V6 / "codebook_pii.csv", "--out", TMP / "xsd_2.qdc", "--xsd", RF / "Codebook.xsd"], 0,
     [r"XSD validation against Codebook\.xsd: VALID"], [r"INVALID"]),
    ("refi: the .qdc from the two themes validates against the official REFI-QDA Codebook.xsd", "qual",
     ["export-codebook", "--in", AA / "cb_twothemes.csv", "--out", TMP / "xsd_3.qdc", "--xsd", RF / "Codebook.xsd"], 0,
     [r"XSD validation against Codebook\.xsd: VALID"], [r"INVALID"]),
    ("refi: the .qdc from the AB-08 codebook validates against the official REFI-QDA Codebook.xsd", "qual",
     ["export-codebook", "--in", AB / "cb2.csv", "--out", TMP / "xsd_4.qdc", "--xsd", RF / "Codebook.xsd"], 0,
     [r"XSD validation against Codebook\.xsd: VALID"], [r"INVALID"]),
    ("refi: the .qdc from the semicolon CSV validates against the official REFI-QDA Codebook.xsd", "qual",
     ["export-codebook", "--in", AB / "cb_s.csv", "--out", TMP / "xsd_5.qdc", "--xsd", RF / "Codebook.xsd"], 0,
     [r"XSD validation against Codebook\.xsd: VALID"], [r"INVALID"]),
    ("real ASReview LAB 3.1 export (headerless index column, no user columns) imports into the dossier", "dos",
     ["asreview-import", "--dir", TMP / "asr_real", "--file", RL / "asreview_lab31_export.csv", "--reviewer", "A"], 0,
     [r"label column 'asreview_label'\): 3 labelled by the reviewer \(2 include, 1 exclude\)", r"1 unlabelled record\(s\) stay unscreened"], []),
    ("real ASReview export: the reviewer's note and timestamps are not copied into screening.csv", "show",
     [TMP / "asr_real" / "screening.csv"], 0, [r"R0013,title_abstract,exclude,screened in ASReview LAB"], [r"synthetic note", r"2026-12-11 09:37"]),
    # ---------------- 1.7.0 Hijri ↔ Gregorian years in the reference audit (Umm al-Qura, 1343–1500 AH)
    ("refs hijri: 2019 in the text matches 1440هـ in the list (1440 AH ≈ 2018–2019)", "refs", [HJ / "ch_hijri.txt"], 0,
     [r"\[6\] Matched across calendars.*\(2\)", r"text: العمري, 2019 \| list has: 1440هـ \(1440 AH overlaps 2018–2019\)"], []),
    ("refs hijri: «1445 هـ» with a space matches 2024 (1445 AH ≈ 2023–2024)", "refs", [HJ / "ch_hijri.txt"], 0,
     [r"text: الحربي, 1445هـ \| list has: 2024 \(1445 AH overlaps 2023–2024\)"], []),
    ("refs hijri: a Gregorian year outside the Hijri year's span is still a mismatch, with the span shown", "refs",
     [HJ / "ch_hijri.txt"], 0, [r"text: السالم, 2020 \| list has: 1440هـ  \(1440 AH ≈ 2018–2019\)"], []),
    ("refs hijri: years outside the Umm al-Qura table are not converted, and the output says so", "refs",
     [HJ / "ch_hijri.txt"], 0, [r"text: الراشد, 1300هـ \| list has: 1883  \(1300 AH is outside the Umm al-Qura table"], []),
    ("refs hijri: the original 1440هـ ↔ 1440هـ case still matches directly", "refs", [R / "ch2.txt"], 0, [],
     [r"العمري, 1440", r"\[6\]"]),
    # ---------------- 1.7.0 independent validation (AE-xx), inputs from the validator in tests/fixtures/hijri/ae_*.txt
    ("AE-02 refs hijri: «1440ه», «١٤٤٠هـ», «1441ه» in the text are matched, not dropped", "refs", [HJ / "ae_h1.txt"], 0,
     [r"text: الزهراني, 1440هـ \| list has: 2019", r"text: القحطاني, 1440هـ \| list has: 2019",
      r"text: الدوسري, 1441هـ \| list has: 2020", r"\[3\] In reference list but NEVER cited \(0\)"], []),
    ("AE-02 refs hijri: «1440  هـ» (two spaces) and «1440هـــ» (long tatweel) are read", "refs", [HJ / "ae_h3.txt"], 0,
     [r"text: الحربي, 1440هـ \| list has: 2019", r"reference entries: 4"], [r"العمري، محمد. \(1440  هـ\).*\n.*not audited"]),
    ("AE-02 refs hijri: a Hijri range «1438-1440هـ» is reported as not audited, not silently dropped", "refs",
     [HJ / "ae_h3.txt"], 0, [r"without a single recognisable year — not audited:\s+- الشمري"], []),
    ("AE-03 refs hijri: 1500هـ (the table's last year) is recognised in the text and the list", "refs", [HJ / "ae_h1.txt"], 0,
     [r"text: الغامدي, 1500هـ \| list has: 2076 \(1500 AH overlaps 2076–2077\)", r"text: الشهري, 2076 \| list has: 1500هـ"], []),
    ("AE-03 refs hijri: 1343هـ matches, 1342هـ is named as outside the table", "refs", [HJ / "ae_h4.txt"], 0,
     [r"text: العمري, 1343هـ \| list has: 1924", r"1342 AH is outside the Umm al-Qura table"], []),
    ("AE-04 refs hijri: one Gregorian citation fitting two Hijri editions is reported as ambiguous", "refs",
     [HJ / "ae_h2.txt"], 0, [r"text: العمري, 2019 \| list has: 1440هـ or 1441هـ .*AMBIGUOUS"], []),
    ("AE-05 refs hijri: «1440 AH», «1441H» and the dual date «1440هـ/2019م» are read", "refs", [HJ / "ae_h2.txt"], 0,
     [r"text: Smith, 1440هـ \| list has: 2019", r"text: Jones, 1441هـ \| list has: 2020"], []),
    ("AE-05 refs hijri: the dual date «1440هـ/2019م» in text and list matches directly", "refs", [HJ / "ae_h1.txt"], 0,
     [], [r"المطيري"]),
    ("AE-07 qual: U+FFFE in a code name is dropped, and --xsd never runs on a file that failed the structure check",
     "qual", ["export-codebook", "--in", RF / "ae07_noncharacter.csv", "--out", TMP / "ae07.qdc", "--xsd", RF / "Codebook.xsd"], 0,
     [r"Structure check \(Codebook.xsd rules\): OK"], [r"Traceback", r"XMLSyntaxError"]),
    # ---------------- 1.7.0 meta_analysis.py — expected values copied from metafor 5.3-6 pages (tests/fixtures/meta/README.md)
    ("meta: BCG REML matches metafor rma() (estimate, se, z, CI, τ², I², Q)", "meta",
     ["--in", MA / "bcg.csv", "--effect", "yi", "--var", "vi", "--id", "study"], 0,
     [r"Random effects \(REML\)\s+-0\.7145\s+0\.1798\s+z=-3\.974", r"\[-1\.0669, -0\.362[12]\]", r"tau\^2 = 0\.3132",
      r"tau   = 0\.5597", r"I\^2   = 92\.22%", r"Q\(12\) = 152\.2330"], []),
    ("meta: BCG fixed effect matches metafor method='FE'", "meta",
     ["--in", MA / "bcg.csv", "--effect", "yi", "--var", "vi", "--method", "fe"], 0,
     [r"Fixed effect \(IV\)\s+-0\.4303\s+0\.0405\s+z=-10\.624[67]", r"\[-0\.5097, -0\.3509\]", r"I\^2 = 92\.12%"], [r"Random effects"]),
    ("meta: BCG Q-profile CIs for τ², τ, I², H² match metafor confint()", "meta",
     ["--in", MA / "bcg.csv", "--effect", "yi", "--var", "vi"], 0,
     [r"tau\^2 = 0\.3132  95% CI \[0\.119[67], 1\.111[45]\]", r"tau   = 0\.5597  95% CI \[0\.346[01], 1\.054[23]\]",
      r"I\^2   = 92\.22%  95% CI \[81\.9[12]%, 97\.68%\]", r"H\^2   = 12\.855\d  95% CI \[5\.53\d\d, 43\.06\d\d\]"], []),
    ("meta: BCG prediction interval (z) and exp back-transform match metafor predict()", "meta",
     ["--in", MA / "bcg.csv", "--effect", "yi", "--var", "vi", "--pi", "z", "--transform", "exp"], 0,
     [r"prediction interval \(z\): \[-1\.86\d\d, 0\.43\d\d\]", r"back-transformed \(exp\): 0\.489\d \[0\.344\d, 0\.696\d\]",
      r"ratio = 0\.49, 95% CI \[0\.34, 0\.70\].*95% PI \[0\.15, 1\.55\]"], []),
    ("meta: BCG prediction interval defaults to t with k−2 df", "meta",
     ["--in", MA / "bcg.csv", "--effect", "yi", "--var", "vi"], 0, [r"prediction interval \(t, df = 11\)"], [r"interval \(z\)"]),
    ("meta: BCG leave-one-out matches metafor leave1out() (rows 1, 4, 8, 13)", "meta",
     ["--in", MA / "bcg.csv", "--effect", "yi", "--var", "vi", "--id", "study"], 0,
     [r"-T01\s+-0\.7071\s+0\.1900\s+\[-1\.0794, -0\.3348\]\s+0\.3362\s+93\.23%",
      r"-T04\s+-0\.6284\s+0\.1766\s+\[-0\.9746, -0\.2822\]\s+0\.2628\s+90\.41%",
      r"-T08\s+-0\.7948\s+0\.1799\s+\[-1\.1473, -0\.4422\]\s+0\.2732\s+87\.03%",
      r"-T13\s+-0\.7775\s+0\.1855\s+\[-1\.1412, -0\.4139\]\s+0\.3037\s+92\.34%"], []),
    ("meta: Egger (k = 15) matches metafor regtest(model='lm') on dat.egger2001", "meta",
     ["--in", MA / "egger2001.csv", "--effect", "yi", "--var", "vi"], 0,
     [r"t\(13\) = -3\.1783, p = 0\.0073", r"b = -0\.1512 \[-0\.5130, 0\.2106\]",
      r"Random effects \(REML\)\s+-0\.8745\s+0\.2080", r"\[-1\.2822, -0\.4669\]", r"tau\^2 = 0\.1911", r"I\^2   = 38\.19%",
      r"Q\(14\) = 20\.9184, p = 0\.1037"], []),
    ("meta: DerSimonian–Laird matches statsmodels combine_effects", "meta",
     ["--in", MA / "bcg.csv", "--effect", "yi", "--var", "vi", "--method", "dl"], 0,
     [r"Random effects \(DL\)\s+-0\.7141\s+0\.1787", r"\[-1\.0644, -0\.3638\]", r"tau\^2 = 0\.3088"], []),
    ("meta: HKSJ with q < 1 (egger2001): the unmodified interval from statsmodels' se 0.1809 is shown, q* = 1 is used (AD-02)", "meta",
     ["--in", MA / "egger2001.csv", "--effect", "yi", "--var", "vi", "--method", "dl", "--hksj"], 0,
     [r"Random effects \(DL, HKSJ\)\s+-0\.8523\s+0\.1981\s+t=-4\.302\d \(df=14\)",
      r"unmodified HKSJ interval \[-1\.2403, -0\.4643\]"], []),
    ("meta: Egger is not run when k < 10, and the report says why", "meta",
     ["--in", MA / "eta.csv"], 0, [r"Egger's test: not run, because k = 3 < 10"], [r"Egger's regression test \(classic"]),
    ("meta: k < 5 warns about imprecise τ²", "meta", ["--in", MA / "eta.csv"], 0, [r"WARNING: k = 3"], []),
    ("meta: η² rows are noted, not pooled; r conversions are disclosed", "meta", ["--in", MA / "eta.csv"], 0,
     [r"η² rows are for ANOVA power only\): R2", r"converted to d from r"], []),
    ("meta: --metric g stops on rows that have only d (r, OR conversions) and says so", "meta",
     ["--in", MA / "eta.csv", "--metric", "g"], "fail", [r"no value in 'g' for: R4", r"--metric d"], []),
    ("meta: one study stops (k < 2)", "meta", ["--in", MA / "one.csv"], "fail", [r"STOP: k = 1"], []),
    ("meta: a missing variance stops and names the record — never estimated", "meta", ["--in", MA / "novar.csv"], "fail",
     [r"no usable sampling variance for: R2", r"never estimated"], [r"Random effects"]),
    ("meta: mixed outcomes stop until --outcome is chosen", "meta", ["--in", MA / "mixed.csv"], "fail",
     [r"mixes outcomes \(reading, writing\)", r"--outcome"], []),
    ("meta: --outcome pools only that outcome", "meta", ["--in", MA / "mixed.csv", "--outcome", "reading"], 0,
     [r"2 studies, effect 'd', outcome 'reading'"], []),
    ("meta: a conversion-error row stops; --exclude leaves it out and is reported", "meta", ["--in", MA / "err.csv"], "fail",
     [r"conversion error.*R2"], []),
    ("meta: --exclude is reported in the output", "meta", ["--in", MA / "err.csv", "--exclude", "R2"], 0,
     [r"excluded by the student \(--exclude\): R2", r"2 studies"], []),
    ("meta: two effects from one record stop (dependent effects)", "meta", ["--in", MA / "dup.csv"], "fail",
     [r"more than one effect from the same record: R1"], []),
    ("meta: F(1, df) effects with unknown sign stop", "meta", ["--in", MA / "f2.csv"], "fail", [r"unknown sign: R2"], []),
    ("meta: paired dz is not pooled with independent-groups d", "meta", ["--in", MA / "paired.csv", "--metric", "d"], "fail",
     [r"dz from paired designs"], []),
    ("meta: an effects.csv from before 1.7.0 (no var_d) stops and says to re-run batch", "meta",
     ["--in", OK / "effects.csv"], "fail", [r"no 'var_d' column", r"effect_sizes\.py batch"], []),
    ("meta: --hksj with --method fe stops", "meta", ["--in", MA / "bcg.csv", "--effect", "yi", "--var", "vi", "--method", "fe",
     "--hksj"], "fail", [r"--hksj applies to random-effects"], []),
    ("es batch: writes var_d and var_g for the meta-analysis (1.7.0)", "es",
     ["batch", "--in", OK / "effects_input.csv", "--out", TMP / "eff17.csv"], 0, [], []),
    ("es batch: the var_d / var_g columns are present", "show", [TMP / "eff17.csv"], 0,
     [r"record_id,outcome,stat,d,d_lo,d_hi,var_d,g,var_g", r"R0001,literacy,t,0\.7333"], []),
    ("meta: dossier workflow — included studies only, Arabic report", "meta",
     ["--in", TMP / "eff17.csv", "--dossier", OK, "--lang", "ar"], 0,
     [r"2 studies, effect 'd'", r"أُجري تحليل بعدي بنموذج الآثار العشوائية", r"PRISMA 2020"], []),
    ("meta: --dossier stops on a record that is not an included study", "meta",
     ["--in", MA / "eta.csv", "--dossier", OK], "fail", [r"not included studies in the dossier"], []),
    ("meta: --plots writes forest and funnel plots (PNG and SVG)", "meta",
     ["--in", MA / "bcg.csv", "--effect", "yi", "--var", "vi", "--transform", "exp", "--plots", TMP / "maplots",
      "--out", TMP / "ma_w.csv"], 0, [r"Wrote forest\.png/\.svg and funnel\.png/\.svg", r"Wrote .*ma_w\.csv"], []),
    ("meta: a file that is not UTF-8 stops before computing", "meta", ["--in", AC / "ft_bad.csv"], "fail", [r"STOP"], []),
    # ---------------- 1.7.0 independent validation of meta_analysis.py (AD-xx), inputs in tests/fixtures/meta/ad/
    ("AD-01 meta: REML converges with one dominant trial (τ² = 0.0157), no false 'did not converge' stop", "meta",
     ["--in", MA / "ad" / "dominate.csv", "--effect", "yi", "--var", "vi"], 0,
     [r"Random effects \(REML\)\s+0\.3318\s+0\.1185", r"tau\^2 = 0\.0157"], [r"did not converge"]),
    ("AD-01 meta: leave-one-out rows converge too (no unflagged non-converged value)", "meta",
     ["--in", MA / "ad" / "loo_noconv.csv", "--effect", "yi", "--var", "vi"], 0, [r"Leave one out"], [r"did not converge"]),
    ("AD-02 meta: HKSJ with q < 1 uses q* = max(1, q) and says so; a null result stays null", "meta",
     ["--in", MA / "ad" / "hksj_narrow.csv", "--effect", "yi", "--var", "vi", "--hksj"], 0,
     [r"HKSJ factor q = 0\.0025 < 1", r"Röver, Knapp & Friede 2015", r"t\(2\) = 0\.95, p = \.441"], [r"p = \.003"]),
    ("AD-03 meta: --hksj on identical effects (Q = 0) gives no traceback", "meta",
     ["--in", MA / "ad" / "ident3.csv", "--effect", "yi", "--var", "vi", "--hksj"], 0, [r"Random effects \(REML, HKSJ\)"], [r"Traceback"]),
    ("AD-03 meta: --hksj when a leave-one-out subset has equal effects gives no traceback", "meta",
     ["--in", MA / "ad" / "twoeq_k3.csv", "--effect", "yi", "--var", "vi", "--hksj"], 0, [r"Leave one out"], [r"Traceback"]),
    ("AD-04 meta: the τ² upper bound is found above the old search cap (249.43, not ∞)", "meta",
     ["--in", MA / "ad" / "k2.csv", "--effect", "yi", "--var", "vi"], 0, [r"95% CI \[0\.0038, 249\.42\d\d\]", r"99\.98%\]"], [r"∞"]),
    ("AD-05 meta: excluding every record stops cleanly", "meta",
     ["--in", MA / "err.csv", "--exclude", "R1,R2,R3"], "fail", [r"STOP: --exclude left no records"], [r"Traceback"]),
    ("AD-06 meta: a negative standard error stops", "meta",
     ["--in", MA / "ad" / "negse.csv", "--effect", "yi", "--se", "sei"], "fail", [r"STOP: no usable sampling variance for: A, C"], []),
    ("AD-07 meta: --transform exp on d stops (exp of d is not a ratio)", "meta",
     ["--in", MA / "ad" / "effects_d.csv", "--outcome", "reading", "--transform", "exp"], "fail", [r"STOP: --transform exp is for log ratios"], [r"ratio = "]),
    ("AD-08 meta: Egger is not run on identical effects", "meta",
     ["--in", MA / "ad" / "ident10.csv", "--effect", "yi", "--var", "vi"], 0, [r"Egger's test: not run, because all effects are identical"], [r"t\(8\) ="]),
    ("AD-09 meta: decimal commas in a ';' file are read", "meta",
     ["--in", MA / "ad" / "semi_comma.csv", "--effect", "yi", "--var", "vi"], 0, [r"Fixed effect \(IV\)\s+0\.5340"], [r"STOP"]),
    ("AD-09 meta: Arabic-Indic digits «٠٫٣» are read", "meta",
     ["--in", MA / "ad" / "arabic.csv", "--effect", "الأثر", "--var", "التباين", "--id", "الدراسة"], 0,
     [r"دراسة ب\s+0\.3000"], [r"STOP"]),
    ("AD-10 meta: a blank study identifier stops", "meta",
     ["--in", MA / "ad" / "blankid.csv", "--effect", "yi", "--var", "vi"], "fail", [r"STOP: rows without a study identifier"], []),
    ("AD-10 meta: a trailing ',,' line is not a record", "meta",
     ["--in", MA / "ad" / "trailing.csv", "--effect", "yi", "--var", "vi"], 0, [r"3 studies"], [r"STOP"]),
    ("AD-10 meta: an --id column that does not exist is named", "meta",
     ["--in", MA / "bcg.csv", "--effect", "yi", "--var", "vi", "--id", "nosuch"], "fail", [r"STOP: --id column 'nosuch' not found"], []),
    ("AD-11 meta: no prediction interval from k = 2, even with --pi z", "meta",
     ["--in", MA / "ad" / "k2.csv", "--effect", "yi", "--var", "vi", "--pi", "z"], 0, [r"prediction interval: not computed \(k < 3\)"], [r"95% PI"]),
    # ---------------- 1.7.0 re-validation (AF-xx), inputs in tests/fixtures/meta/af/ and tests/fixtures/hijri/af_*.txt
    ("AF-01 refs hijri: «1440ه، ص. 15» and «1441ه؛» (Arabic comma/semicolon after the year) are matched", "refs",
     [HJ / "af_hj_punct.txt"], 0, [r"Distinct in-text citations: 5", r"\[3\] In reference list but NEVER cited \(0\)"], []),
    ("AF-04 refs hijri: «2019م/1440هـ» and «1440 هـ - 2019 م» are read as the Hijri year", "refs",
     [HJ / "af_hj_misc.txt"], 0, [r"\[3\] In reference list but NEVER cited \(0\)"], [r"\[6\]"]),
    ("AF-05 refs hijri: section [1] quotes the citation as written («1440 AH»), with the year as 1440هـ", "refs",
     [HJ / "af_hj_raw.txt"], 0, [r"Brown, 1440هـ   ← \"Brown, 1440 AH\"", r"Green, 1441هـ   ← \"Green, 1441H, p\. 4\""], []),
    ("AF-02 meta: Egger is not run when every variance is equal (no LinAlgError)", "meta",
     ["--in", MA / "af" / "eqvar10.csv", "--effect", "yi", "--var", "vi"], 0, [r"Egger's test: not run, because all studies have"], [r"Traceback"]),
    ("AF-02 meta: Egger is not run when every SE is 0.20 (no nan)", "meta",
     ["--in", MA / "af" / "eqse12.csv", "--effect", "yi", "--se", "sei"], 0, [r"Egger's test: not run, because all studies have"], [r"nan"]),
    ("AF-02 meta: Egger is not run when variances differ only by rounding noise", "meta",
     ["--in", MA / "af" / "nearvar10.csv", "--effect", "yi", "--var", "vi"], 0, [r"Egger's test: not run, because all studies have"], [r"11859"]),
    ("AF-03 meta: REML τ² at the 0 boundary is returned, no false non-convergence stop", "meta",
     ["--in", MA / "af" / "reml_slow.csv", "--effect", "yi", "--var", "vi"], 0,
     [r"Random effects \(REML\)\s+0\.2806\s+0\.0100", r"tau\^2 = 0\.0000"], [r"did not converge"]),
    ("AF-03 meta: an extreme boundary case also converges", "meta",
     ["--in", MA / "af" / "noconv.csv", "--effect", "yi", "--var", "vi"], 0, [r"tau\^2 = 0\.0000"], [r"did not converge"]),
    ("AF-06 meta: «0,5» in a ',' file is named as unreadable, not as missing", "meta",
     ["--in", MA / "af" / "loc_comma_in_commafile.csv", "--effect", "yi", "--var", "vi"], "fail", [r"cannot read as a number for: A \('0,5'\)"], [r"no value"]),
    ("AF-06 meta: «1.234,5», «١٬٢٣٤» and «,5» are named as unreadable", "meta",
     ["--in", MA / "af" / "loc_eu_thou.csv", "--effect", "yi", "--var", "vi"], "fail", [r"cannot read as a number for: A \('1\.234,5'\)"], []),
    ("AF-06 meta: Arabic thousands separator «١٬٢٣٤» is named as unreadable", "meta",
     ["--in", MA / "af" / "loc_arthou.csv", "--effect", "yi", "--var", "vi"], "fail", [r"cannot read as a number"], [r"no value"]),
    ("AF-06 meta: a leading decimal comma «,5» is named as unreadable", "meta",
     ["--in", MA / "af" / "loc_leadcomma.csv", "--effect", "yi", "--var", "vi"], "fail", [r"cannot read as a number"], [r"no value"]),
    ("AF-07 meta: the blank-identifier stop names the real file line (6)", "meta",
     ["--in", MA / "af" / "blankid_line.csv", "--effect", "yi", "--var", "vi"], "fail", [r"\(file line 6\)"], []),
    # ---------------- 1.7.0 final check (AG-xx), inputs in tests/fixtures/meta/ag/ and tests/fixtures/hijri/ag_*.txt
    ("AG-01 meta: REML finds the interior maximum (τ² = 0.2502) when the likelihood first falls from 0", "meta",
     ["--in", MA / "ag" / "ag_reml_k4.csv", "--effect", "yi", "--var", "vi"], 0,
     [r"Random effects \(REML\)\s+0\.1876\s+0\.3158", r"tau\^2 = 0\.2502"], [r"tau\^2 = 0\.0000"]),
    ("AG-01 meta: REML τ² = 0.0361 for k = 25, consistent with its own Q-profile CI", "meta",
     ["--in", MA / "ag" / "ag_reml_824.csv", "--effect", "yi", "--var", "vi"], 0,
     [r"Random effects \(REML\)\s+0\.2746\s+0\.0549", r"tau\^2 = 0\.0361"], []),
    ("AG-01 meta: REML τ² = 0.0198 (third validator dataset)", "meta",
     ["--in", MA / "ag" / "ag_reml_1421.csv", "--effect", "yi", "--var", "vi"], 0, [r"tau\^2 = 0\.0198"], []),
    ("AG-02 meta: an unreadable variance «0,04» is named as unreadable, not as missing", "meta",
     ["--in", MA / "ag" / "ag_var_comma.csv", "--effect", "yi", "--var", "vi"], "fail", [r"'vi' holds something this script cannot read"], [r"no usable sampling variance"]),
    ("AG-02 meta: an unreadable SE «0,2» is named as unreadable", "meta",
     ["--in", MA / "ag" / "ag_se_comma.csv", "--effect", "yi", "--se", "sei"], "fail", [r"'sei' holds something this script cannot read"], []),
    ("AG-03 refs hijri: «1440هـ/2019مـ» and «2019 م / 1440 AH» are one Hijri citation, quoted as written", "refs",
     [HJ / "ag_disp2.txt"], 0, [r"المطيري, 1440هـ   ← \"المطيري، 2019 م / 1440 AH\""], [r"\[6\]"]),
    ("AG-04 refs hijri: Hijri year ranges in the text are listed as not audited", "refs",
     [HJ / "ag_range.txt"], 0, [r"\(in the text\) …وذكر \(السالم، 1438–1440هـ\)", r"\(in the text\) …أمراً\. وقال الكندي \(1438-1440ه\)"], []),
    # ---------------- 1.7.0 fourth check (AH-xx), inputs in tests/fixtures/meta/ah/ and tests/fixtures/hijri/ah_*.txt
    ("AH-01 meta: REML is scale-free (ag_reml_824 with effects ×1e-6: same z and I² as the original)", "meta",
     ["--in", MA / "ah" / "ah_tiny_scale.csv", "--effect", "yi", "--var", "vi"], 0,
     [r"z=5\.0013", r"I\^2   = 98\.24%  95% CI \[93\.53%, 99\.42%\]"], [r"STOP"]),
    ("AH-01 meta: REML is scale-free (ag_reml_k4 rescaled: z = 0.5942, I² 73.57%)", "meta",
     ["--in", MA / "ah" / "ah_tiny_k4.csv", "--effect", "yi", "--var", "vi"], 0, [r"z=0\.5942", r"I\^2   = 73\.57%"], []),
    ("AH-01 meta: one far outlier with a huge variance no longer stops REML (τ² 0.0011)", "meta",
     ["--in", MA / "ah" / "ah_hugevar.csv", "--effect", "yi", "--var", "vi"], 0, [r"tau\^2 = 0\.0011"], [r"did not converge"]),
    ("AH-04 meta: [missing] in the variance column keeps the 'never estimated' guidance", "meta",
     ["--in", MA / "ah" / "ah_var_missing.csv", "--effect", "yi", "--var", "vi"], "fail", [r"A missing variance is never estimated"], [r"cannot read", r"AG-02"]),
    ("AH-03 refs hijri: «1438ه - 1440ه» is one range (not audited), not two mismatching citations", "refs",
     [HJ / "ah_hrange_both.txt"], 0, [r"\(in the text\) …وأكد \(البلوشي، 1438ه - 1440ه\)", r"\[2\] Year mismatch.*\(0\)"], []),
    # ---------------- 1.8.0 thesis_status.py («أين أنا؟»), synthetic thesis folders in tests/fixtures/status/
    # ---------------- 1.8.0 F1: apa_stats.py --docx (APA 7 tables in Word; check_docx.py reads the file back)
    ("docx: t test, Arabic → APA table right to left, every number as printed", "docx",
     [TMP / "f1_t_ar.docx", D / "main.csv", "ttest", "--dv", "بعدي", "--group", "الجنس", "--lang", "ar"], 0,
     [r"DOCX OK: 1 table\(s\), right to left", r"عدد الجداول: 1"], [r"DOCX FAIL"]),
    ("docx: t test, English → APA table left to right", "docx",
     [TMP / "f1_t_en.docx", D / "main.csv", "ttest", "--dv", "بعدي", "--group", "الجنس"], 0, [r"DOCX OK: 1 table\(s\), left to right"], [r"DOCX FAIL"]),
    ("docx: Likert bands, Arabic → the bands become the table note «ملاحظة.»", "docx",
     [TMP / "f1_bands.docx", D / "main.csv", "describe", "--cols", "q1", "q2", "q3", "--bands", "5", "--lang", "ar"], 0,
     [r"DOCX OK: 1 table\(s\), right to left"], [r"DOCX FAIL"]),
    ("docx: correlations → APA lower-triangle matrix with significance stars", "docx",
     [TMP / "f1_r.docx", D / "main.csv", "corr", "--cols", "قبلي", "بعدي", "x1", "x2", "--lang", "ar"], 0,
     [r"DOCX OK: 1 table\(s\), right to left"], [r"DOCX FAIL"]),
    ("docx: chi-square → the contingency table", "docx",
     [TMP / "f1_chi.docx", D / "main.csv", "chisq", "--row", "الجنس", "--col", "الخبرة", "--lang", "ar"], 0,
     [r"DOCX OK: 1 table\(s\), right to left"], [r"DOCX FAIL"]),
    ("docx: regression → the coefficients table", "docx",
     [TMP / "f1_reg.docx", D / "main.csv", "regression", "--dv", "بعدي", "--ivs", "قبلي", "x1"], 0, [r"DOCX OK: 1 table\(s\), left to right"], [r"DOCX FAIL"]),
    ("docx: reliability, Arabic → the item table", "docx",
     [TMP / "f1_rel.docx", D / "main.csv", "reliability", "--cols", "q1", "q2", "q3", "q4", "q5", "--lang", "ar"], 0,
     [r"DOCX OK: 1 table\(s\), right to left"], [r"DOCX FAIL"]),
    ("docx: paired t test, Arabic → pre and post means", "docx",
     [TMP / "f1_pair.docx", D / "main.csv", "paired", "--pre", "قبلي", "--post", "بعدي", "--lang", "ar"], 0,
     [r"DOCX OK: 1 table\(s\), right to left"], [r"DOCX FAIL"]),
    ("docx: Wilcoxon → pre and post medians", "docx",
     [TMP / "f1_wil.docx", D / "main.csv", "wilcoxon", "--pre", "قبلي", "--post", "بعدي"], 0, [r"DOCX OK: 1 table\(s\), left to right"], [r"DOCX FAIL"]),
    ("docx: Mann–Whitney, Arabic → medians and mean ranks", "docx",
     [TMP / "f1_mw.docx", D / "main.csv", "mannwhitney", "--dv", "بعدي", "--group", "الجنس", "--lang", "ar"], 0,
     [r"DOCX OK: 1 table\(s\), right to left"], [r"DOCX FAIL"]),
    ("docx: Kruskal–Wallis → medians by group", "docx",
     [TMP / "f1_kw.docx", D / "main.csv", "kruskal", "--dv", "بعدي", "--group", "الخبرة"], 0, [r"DOCX OK: 1 table\(s\), left to right"], [r"DOCX FAIL"]),
    ("docx: ANCOVA, Arabic → observed and adjusted means", "docx",
     [TMP / "f1_anc.docx", D / "main.csv", "ancova", "--dv", "بعدي", "--group", "الخبرة", "--covariate", "قبلي",
      "--lang", "ar"], 0, [r"DOCX OK: 1 table\(s\), right to left"], [r"DOCX FAIL"]),
    ("docx: ANOVA with Games–Howell post hoc → group table", "docx",
     [TMP / "f1_gh.docx", D / "gameshowell.csv", "anova", "--dv", "y", "--group", "g"], 0,
     [r"DOCX OK: 1 table\(s\), left to right", r"Games–Howell"], [r"DOCX FAIL"]),
    ("docx: --en-columns keeps the Arabic document right to left", "docx",
     [TMP / "f1_enc.docx", D / "main.csv", "describe", "--cols", "قبلي", "--lang", "ar", "--en-columns"], 0,
     [r"DOCX OK: 1 table\(s\), right to left"], [r"DOCX FAIL"]),
    ("docx: inspect → the variables table", "docx", [TMP / "f1_ins.docx", D / "main.csv", "inspect"], 0,
     [r"DOCX OK: 1 table\(s\), left to right"], [r"DOCX FAIL"]),
    ("stats: --docx reports the Word file and the number of tables", "stats",
     [D / "main.csv", "normality", "--dv", "بعدي", "--group", "الجنس", "--docx", TMP / "f1_norm.docx"], 0,
     [r"Word: .*f1_norm\.docx \(0 table\(s\)\)"], []),
    ("stats: --docx without python-docx stops with the install command", "stats-nodocx",
     [D / "main.csv", "describe", "--cols", "قبلي", "--docx", TMP / "f1_none.docx"], "fail",
     [r"STOP: --docx needs python-docx: pip install python-docx"], [r"Traceback"]),
    ("stats: --docx without python-docx, Arabic message", "stats-nodocx",
     [D / "main.csv", "describe", "--cols", "قبلي", "--lang", "ar", "--docx", TMP / "f1_none_ar.docx"], "fail",
     [r"يحتاج مكتبة python-docx"], []),
    ("stats: --docx needs a name ending in .docx (checked before anything is computed)", "stats",
     [D / "main.csv", "describe", "--cols", "قبلي", "--docx", TMP / "f1.txt"], "fail",
     [r"STOP: --docx needs a file name ending in \.docx"], [r"== Descriptive"]),
    ("stats: without --docx the text output is unchanged (no Word line)", "stats",
     [D / "main.csv", "ttest", "--dv", "بعدي", "--group", "الجنس"], 0,
     [r"t\(57\.91\) = -3\.19", r"أنثى: n = 27, M = 52\.59, SD = 6\.91"], [r"Word:", r"\.docx"]),
    # ---------------- 1.8.1: a live conversation of 2026-12-12 (AL-xx)
    ("AL-01 refs exist: an indexed work whose printed DOI is not registered is VERIFIED, and the link is reported broken", "rex",
     ["--fixtures", AL181 / "live", AL181 / "refs.txt", "--out", TMP / "y1.csv"], 0,
     [r"\[1\] VERIFIED — Semantic Scholar \(DOI\)", r"DOI link \(cited DOI\): DOES NOT WORK — https://doi\.org/10\.14686/buefad\.559990",
      r"BROKEN DOI LINK: reference\(s\) 1", r"DOI link \(cited DOI\): works — https://doi\.org/10\.1177/001316446002000104"],
     [r"BROKEN DOI LINK: reference\(s\) 1, 2"]),
    ("AL-01 refs exist: the index DOI of a title match is checked too", "rex",
     ["--fixtures", AL181 / "syn", AL181 / "syn.txt", "--out", TMP / "y1s.csv"], 0,
     [r"\[2\] VERIFIED", r"DOI link \(index DOI\): DOES NOT WORK — https://doi\.org/10\.5555/kit\.dead", r"BROKEN DOI LINK: reference\(s\) 2"], []),
    ("AL-01 refs exist: doi.org unreachable → 'not checked', never 'works' or 'broken', verdict kept", "rex",
     ["--fixtures", AL181 / "down", AL181 / "down.txt", "--out", TMP / "y1d.csv"], 0,
     [r"\[1\] VERIFIED", r"not checked \(no usable answer from doi\.org", r"DOI LINK NOT CHECKED: reference\(s\) 1"],
     [r"DOES NOT WORK", r": works —"]),
    ("AL-02 refs exist: a Crossref correction notice is reported", "rex",
     ["--fixtures", AL181 / "syn", AL181 / "syn.txt", "--out", TMP / "y2.csv"], 0,
     [r"CORRECTION / NOTICE in Crossref: correction: 10\.5555/kit\.corr\.erratum"], []),
    ("AL-02 literature: a reference is checked before it is offered (link, what was read, correction)", "skill-text",
     ["literature"], 0, [r"AL-02 OK"], [r"FAIL"]),
    ("AL-03 haste: caveats, second source and no «copy as is»", "skill-text", ["haste"], 0, [r"AL-03 OK"], [r"FAIL"]),
    ("AL-04 Arabic address: no form that reads as feminine in the kit's instructions", "skill-text", ["address"], 0,
     [r"AL-04 OK"], [r"FAIL"]),
    ("AL-05 refs exist: a DOI written as LaTeX, Markdown, [doi] or a publisher URL is not called broken", "rex",
     ["--fixtures", AL181 / "val", AL181 / "written.txt", "--out", TMP / "y5.csv"], 0,
     [r"(?s)(DOI link \(cited DOI\): works — https://doi\.org/10\.5555/kit_a\b.*){4}", r"VERIFIED 4"],
     [r"\): DOES NOT WORK", r"BROKEN DOI LINK"]),
    ("AL-05 refs exist: the same in a .bib entry (escaped underscore)", "rex",
     ["--fixtures", AL181 / "val", AL181 / "written.bib", "--out", TMP / "y5b.csv"], 0,
     [r"works — https://doi\.org/10\.5555/kit_a\b"], [r"DOES NOT WORK"]),
    ("AL-05 refs exist: a DOI split by a line wrap is 'could not read', not broken; printed links are encoded", "rex",
     ["--fixtures", AL181 / "val", AL181 / "cut.txt", "--out", TMP / "y5c.csv"], 0,
     [r"\[1\][\s\S]*could not read the DOI", r"https://doi\.org/10\.5555/kit%3Csici%3E2-%23"], [r"BROKEN DOI LINK"]),
    ("AL-06 refs exist: unchecked corrections and retraction are printed, not silent", "rex",
     ["--fixtures", AL181 / "live", AL181 / "refs.txt", "--out", TMP / "y6.csv"], 0,
     [r"Corrections: not checked \(the record is from Semantic Scholar\)", r"Retraction: not checked",
      r"Corrections: none recorded in Crossref"], []),
    ("AL-07 refs exist: an entry that is only a DOI is UNCONFIRMED and a retraction stays flagged", "rex",
     ["--fixtures", AL181 / "val", AL181 / "bare.txt", "--out", TMP / "y7.csv"], 0,
     [r"\[1\] UNCONFIRMED", r"only a DOI", r"RETRACTED: reference\(s\) 1"], [r"different work"]),
    ("AL-08 refs exist: a shortened reading is announced on screen and the cited text is kept", "rex",
     ["--fixtures", AL181 / "val", AL181 / "written.txt", "--out", TMP / "y8.csv"], 0,
     [r"DOI AS WRITTEN DOES NOT WORK: the entry reads «10\.5555/kit_a/full»", r"DOI TO CORRECT: reference\(s\) 4"], [r"the entry reads «[^»]*\?download"]),
    ("AL-08 refs exist: a percent-encoded DOI link is decoded, not called broken", "rex",
     ["--fixtures", AL181 / "val", AL181 / "encoded.txt", "--out", TMP / "y8e.csv"], 0,
     [r"works — https://doi\.org/10\.5555/kit%3Csici%3E2-%23"], [r"DOES NOT WORK", r"%25"]),
    ("AL-08 refs exist: a two-letter title is not taken for a bare link", "rex",
     ["--fixtures", AL181 / "val", AL181 / "short.txt", "--out", TMP / "y8s.csv"], 0,
     [r"\[1\] METADATA_MISMATCH"], [r"only a DOI"]),
    ("AL-08 refs exist: a retracted work behind a wrong DOI is not attributed to the reference", "rex",
     ["--fixtures", AL181 / "val", AL181 / "wrong.txt", "--out", TMP / "y8w.csv"], 0,
     [r"that work is RETRACTED", r"WRONG DOI POINTS TO A RETRACTED WORK: reference\(s\) 1"], [r"(?m)^RETRACTED: reference"]),
    ("AL-09 refs exist: a doi.org line without https:// is still a bare link", "rex",
     ["--fixtures", AL181 / "val", AL181 / "noscheme.txt", "--out", TMP / "y9.csv"], 0, [r"\[1\] UNCONFIRMED", r"only a DOI"], [r"first author cited"]),
    # ---------------- 1.8.0 independent validation (AK-xx)
    ("AK-01 status: «incomplete» and «not done» are not read as done → stage 2", "status", [ST / "ak01_en"], 0,
     [r"المرحلة 2 من 8"], [r"المرحلة 4 من 8", r"الأدبيات: منجز"]),
    ("AK-01 status: «مسودة تمهيدية» and «لم يتم بعد» are not read as done → stage 2", "status", [ST / "ak01_ar"], 0,
     [r"المرحلة 2 من 8"], [r"المرحلة 4 من 8", r"المنهجية: منجز"]),
    ("AK-02 status: an impossible deadline (2027-13-45) is reported, no traceback", "status", [ST / "ak02_bad"], 0,
     [r"ليس تاريخاً صحيحاً", r"المرحلة 4 من 8"], [r"Traceback", r"ValueError"]),
    ("AK-02 status: 2027-02-30 is reported, no traceback", "status", [ST / "ak02_feb"], 0,
     [r"ليس تاريخاً صحيحاً"], [r"Traceback"]),
    ("AK-06 status: a passed deadline is said plainly, never a negative count", "status", [ST / "ak06_past"], 0,
     [r"مضى قبل \d+ يوماً"], [r"بقي -", r"Traceback"]),
    ("AK-05 status: --save into a folder that cannot be written gives a STOP", "status", [ST / "ak05_ro", "--save"], "fail",
     [r"STOP: تعذّر حفظ"], [r"Traceback"]),
    ("AK-R9 status: the stage-4 sentence asks for steps and says not to attach the original file", "status", [ST / "s4_nodata"], 0,
     [r"«اشرح لي خطوات نزع الهوية من ملف Excel قبل التحليل»", r"لا ترفع الملف الأصلي"], [r"ساعدني في نزع الهوية"]),
    ("AK-03 stats: --docx into a missing folder stops BEFORE the analysis", "stats",
     [D / "main.csv", "describe", "--cols", "قبلي", "--docx", TMP / "nope" / "x.docx"], "fail",
     [r"STOP: the folder for --docx does not exist"], [r"== Descriptive", r"Traceback"]),
    ("AK-03 stats: --docx naming a folder stops BEFORE the analysis", "stats",
     [D / "main.csv", "describe", "--cols", "قبلي", "--docx", TMP / "akdir.docx"], "fail",
     [r"STOP: --docx .* is a folder"], [r"== Descriptive", r"Traceback"]),
    ("AK-07/AK-08 docx: item names like «س1» stay whole; line breaks in labels are flattened", "docx-chunks", [], 0,
     [r"OK   AK-07 «س1»", r"OK   AK-08 a line break"], [r"FAIL"]),
    ("status: no profile → stage 1, set up the profile (phd-scoping)", "status", [ST / "s1_noprofile"], 0,
     [r"المرحلة 1 من 8: ملف التعريف والموضوع", r"thesis-profile\.md غير موجود", r"phd-scoping", r"«ساعدني في إعداد ملف تعريف أطروحتي»"], []),
    ("status: the empty template → stage 1, title and questions missing", "status", [ST / "s1_template"], 0,
     [r"المرحلة 1 من 8", r"عنوان الأطروحة أو التخصص فارغ", r"لا أسئلة بحث"], []),
    ("status: profile filled, no dossier → stage 2 (phd-literature)", "status", [ST / "s2_nodossier"], 0,
     [r"المرحلة 2 من 8: الدراسات السابقة", r"لا ملف أدبيات", r"phd-literature", r"«أريد مراجعة شاملة للدراسات السابقة حتى أكون جاهزاً للمنهجية»"], []),
    ("status: dossier NOT READY → stage 2, its first failing criteria listed", "status", [ST / "s2_notready"], 0,
     [r"المرحلة 2 من 8", r"NOT READY", r"C4 ", r"C6 "], []),
    ("status: dossier READY → stage 3 (phd-design)", "status", [ST / "s3_ready"], 0,
     [r"المرحلة 3 من 8: المنهجية والأخلاقيات", r"— READY", r"phd-design", r"قسم التصميم في ملف التعريف فارغ"], []),
    ("status: literature chapter done without a dossier → stage 3", "status", [ST / "s3_litdone"], 0, [r"المرحلة 3 من 8", r"فصل المنهجية غير منجز"], []),
    ("status: methodology done, no data file → stage 4, collect data in the field", "status", [ST / "s4_nodata"], 0,
     [r"المرحلة 4 من 8: جمع البيانات", r"اجمع البيانات في الميدان"], []),
    ("status: a data file not marked de-identified → stage 4, de-identify first; the file is named, never opened (R9)", "status", [ST / "s4_notdeid"], 0,
     [r"المرحلة 4 من 8", r"data/responses\.sav", r"لم تُفتح", r"data_deidentified = unknown", r"ethics_ai_processing = unknown", r"«اشرح لي خطوات نزع الهوية من ملف Excel قبل التحليل»"], [r"synthetic placeholder"]),
    ("status: de-identified data, results not written → stage 5 (phd-analysis)", "status", [ST / "s5_deid"], 0,
     [r"المرحلة 5 من 8: التحليل", r"phd-analysis", r"«حلّل البيانات وفق أسئلة البحث»"], []),
    ("status: results done → stage 6 (phd-writing)", "status", [ST / "s6_results"], 0,
     [r"المرحلة 6 من 8: الصياغة", r"phd-writing", r"فصل المناقشة غير منجز"], []),
    ("status: all chapters done → stage 7 (phd-review), the AI-use log is asked for", "status", [ST / "s7_alldone"], 0,
     [r"المرحلة 7 من 8: النقد والتدقيق", r"«فحص ما قبل التسليم»", r"ai-use-log\.md غير موجود", r"phd-language"], []),
    ("status: chapters submitted → stage 8 (phd-dissemination)", "status", [ST / "s8_submitted"], 0,
     [r"المرحلة 8 من 8: المناقشة والنشر", r"«جهّزني للمناقشة»"], []),
    ("status: a finished results chapter with no literature chapter → cannot tell, one question", "status", [ST / "conflict"], 0,
     [r"لا أستطيع تحديد المرحلة من الملفات", r"سؤال واحد: .*«النتائج» منجز وفصل «الأدبيات» لم يبدأ"], [r"المرحلة \d من 8"]),
    ("status: no chapter table → cannot tell, asks which chapters are finished", "status", [ST / "nochapters"], 0,
     [r"لا أستطيع تحديد المرحلة", r"أيّ الفصول أنجزتَ"], [r"المرحلة \d من 8"]),
    ("status: --lang en", "status", [ST / "s6_results", "--lang", "en"], 0,
     [r"Stage 6 of 8: Writing", r"Copy into Claude:", r"\"write my discussion chapter from these results\""], [r"المرحلة"]),
    ("status: writes nothing by default; --save writes thesis-status.md", "status", [TMP / "st_save", "--save"], 0,
     [r"حُفظ في .*thesis-status\.md"], []),
    ("status: a missing folder is a clean STOP", "status", [TMP / "no_such_thesis"], "fail", [r"STOP: المجلد غير موجود"], [r"Traceback"]),
    # ---------------- 1.7.0 fifth check (AI-xx), inputs in tests/fixtures/meta/ai/
    ("AI-01 meta: REML refinement is scale-free (ah_hugevar ×1e-5 gives the same z and I² as scale 1)", "meta",
     ["--in", MA / "ai" / "ai_hugevar_1e-5.csv", "--effect", "yi", "--var", "vi"], 0,
     [r"z=14\.8106", r"I\^2   = 13\.74%"], [r"STOP"]),
    ("AI-02 meta: the τ² interval does not crash at tiny variances (ag_reml_k4 ×1e-8)", "meta",
     ["--in", MA / "ai" / "ai_tiny_k4_1e-8.csv", "--effect", "yi", "--var", "vi"], 0,
     [r"z=0\.5942", r"I\^2   = 73\.57%  95% CI \[0\.00%, 98\.75%\]"], [r"Traceback", r"RuntimeError"]),
    ("AD-12 meta: the report sentence gives τ and I² with its CI", "meta",
     ["--in", MA / "bcg.csv", "--effect", "yi", "--var", "vi"], 0, [r"τ = 0\.56; I² = 92\.2%, 95% CI \[81\.9%, 97\.7%\]"], []),
    # ---------------- 1.11.0: thesis_format.py — read-only check against a university profile
    ("format: a complete Arabic thesis passes every rule the profile sets (28 PASS, 0 FAIL)", "format", [TF / "good.docx", "--profile", TF / "small.json", "--degree", "masters", "--similarity", "14.5"], 0,
     [r"0 FAIL · 0 REVIEW · 0 NOT CHECKED", r"\[body font\].*Simplified Arabic.*14", r"\[line spacing\].*1\.5"], [r"== FAIL"]),
    ("format: the chapters in the table of contents are not counted as chapters, and TOC entries do not satisfy the front matter", "format", [TF / "good.docx", "--profile", TF / "small.json", "--degree", "masters"], 0,
     [r"\[chapter: results\] فصل موجود"], [r"chapter order"]),
    ("format: a missing «الإقرار» page → FAIL naming it, and nothing is written for the student (R11)", "format", [TF / "nodecl.docx", "--profile", TF / "small.json", "--degree", "masters"], 0,
     [r"== FAIL[\s\S]*\[front: declaration\] لم أجد: الإقرار"], [r"موجودة: الإقرار"]),
    ("format: binding margin on the left of an Arabic thesis → FAIL page setup, with the measured values", "format", [TF / "binding_left.docx", "--profile", TF / "small.json"], 0,
     [r"\[page setup\].*جهة التجليد"], []),
    ("format: top margin 2 cm instead of 2.5 → FAIL page setup", "format", [TF / "top_wrong.docx", "--profile", TF / "small.json"], 0,
     [r"\[page setup\].*أعلى 2\.0 سم"], []),
    ("format: Arial instead of Simplified Arabic → FAIL body font", "format", [TF / "arial.docx", "--profile", TF / "small.json"], 0,
     [r"== FAIL[\s\S]*\[body font\].*Arial"], []),
    ("format: size 12 instead of 14 → FAIL body font", "format", [TF / "size12.docx", "--profile", TF / "small.json"], 0,
     [r"\[body font\].*حجم 12\.0.*المطلوب Simplified Arabic حجم 14"], []),
    ("format: single line spacing → FAIL line spacing", "format", [TF / "single.docx", "--profile", TF / "small.json"], 0,
     [r"\[line spacing\] التباعد الغالب 1\.0.*المطلوب 1\.5"], []),
    ("format: discussion before results → FAIL chapter order", "format", [TF / "swapped.docx", "--profile", TF / "small.json"], 0,
     [r"\[chapter order\] ترتيب الفصول يخالف"], []),
    ("format: no results chapter → FAIL naming the role", "format", [TF / "noresults.docx", "--profile", TF / "small.json"], 0,
     [r"\[chapter: results\] لم أجد عنوان فصل"], []),
    ("format: --skip-chapters (exempt programme) → chapters NOT CHECKED, not failed", "format", [TF / "noresults.docx", "--profile", TF / "small.json", "--skip-chapters"], 0,
     [r"\[chapters\] الفصول لم تُفحص", r"NOT CHECKED"], [r"لم أجد عنوان فصل"]),
    ("format: a citation and a table reference in the Arabic abstract → REVIEW", "format", [TF / "cite_abs.docx", "--profile", TF / "small.json"], 0,
     [r"== REVIEW[\s\S]*\[abstract_ar\].*استشهاد بين قوسين.*إشارة إلى جدول"], []),
    ("format: 120 vs 150 participants between the two abstracts → REVIEW parity", "format", [TF / "parity.docx", "--profile", TF / "small.json"], 0,
     [r"\[abstract parity\].*120.*150"], []),
    ("format: red text in the body → REVIEW text colour (allowed in figures only)", "format", [TF / "red.docx", "--profile", TF / "small.json"], 0,
     [r"== REVIEW[\s\S]*\[text colour\]"], []),
    ("format: no PAGE field in any footer → REVIEW page numbering", "format", [TF / "nofooter.docx", "--profile", TF / "small.json"], 0,
     [r"== REVIEW[\s\S]*\[page numbering\].*لا حقل PAGE"], []),
    ("format: no tables in the file → the list of tables is not required", "format", [TF / "notable.docx", "--profile", TF / "small.json"], 0,
     [r"فهرس الجداول: غير لازمة"], [r"لم أجد: فهرس الجداول"]),
    ("format: word count under the degree minimum → FAIL with the count; PhD needs 100,000", "format", [TF / "good.docx", "--profile", TF / "small.json", "--degree", "phd"], 0,
     [r"== FAIL[\s\S]*\[word count\] \d+ كلمة.*100,000"], []),
    ("format: word count over the (test) minimum → PASS", "format", [TF / "good.docx", "--profile", TF / "small.json", "--degree", "masters"], 0,
     [r"\[word count\] .*والحد الأدنى 400"], [r"FAIL\n.*word count"]),
    ("format: no --degree → word count NOT CHECKED, asks for the degree", "format", [TF / "good.docx", "--profile", TF / "small.json"], 0,
     [r"\[word count\] اذكر الدرجة"], []),
    ("format: similarity 23% → FAIL, recorded from the student's report, never computed", "format", [TF / "good.docx", "--profile", TF / "small.json", "--similarity", "23"], 0,
     [r"== FAIL[\s\S]*\[similarity\] النسبة التي أدخلتَها 23\.0%.*منقولة من تقريرك لا محسوبة"], []),
    ("format: no --similarity → NOT CHECKED, says it never computes or tests against a detector (R10)", "format", [TF / "good.docx", "--profile", TF / "small.json"], 0,
     [r"\[similarity\] أعطِني النسبة.*لا أحسبها ولا أختبر النص على أي كاشف"], []),
    ("format: an English thesis → left binding, Times New Roman 12, double spacing, Roman front numbering", "format", [TF / "en.docx", "--profile", TF / "small.json", "--lang", "en"], 0,
     [r"\[page setup\] المقاس والهوامش مطابقة", r"\[body font\].*Times New Roman.*12", r"\[line spacing\].*2\.0 أسطر"], [r"== FAIL[\s\S]*\[(page setup|body font|line spacing)\]"]),
    ("format: the blank template profile → every rule NOT CHECKED, nothing guessed", "format", [TF / "good.docx", "--profile", ROOT / "shared/university-profiles/_template.json"], 0,
     [r"0 PASS · 0 FAIL · 0 REVIEW · 10 NOT CHECKED", r"\[page setup\] الملف لا يحدد الصفحة والهوامش"], [r"== FAIL", r"== REVIEW"]),
    ("format: the SQU profile is verified against the university's published guide: its source line and the APA 6/7 note print, no warning", "format", [TF / "good.docx", "--profile", "squ"], 0,
     [r"المصدر: نزّل الملف من موقع الجامعة", r"APA 6 أم 7"], [r"لم تُؤكَّد مع الجامعة"]),
    ("format: a profile with verified_with_university false prints the warning that the university's current guide wins", "format", [TF / "good.docx", "--profile", TF / "pf_unverified.json"], 0,
     [r"لم تُؤكَّد مع الجامعة"], [r"المصدر: نزّل"]),
    ("format: --list-profiles shows squ and hides the template", "format", ["--list-profiles"], 0,
     [r"^squ\t", r"verified_with_university=True"], [r"my-university"]),
    ("format: a PDF is refused with a clear message (no traceback)", "format", [TF / "scan.pdf", "--profile", "squ"], "fail",
     [r"give an existing \.docx"], []),
    ("format: a .docx that is not a zip is refused (no traceback)", "format", [TF / "not_word.docx", "--profile", "squ"], "fail",
     [r"cannot read not_word\.docx as a Word file"], []),
    ("format: an unknown profile name is refused", "format", [TF / "good.docx", "--profile", "nowhere"], "fail",
     [r"cannot read profile"], []),
    # ---------------- 1.11.0 independent validation (BA-xx)
    ("format: BA-01 a file as Word writes it (no pStyle, font and spacing in Normal; docDefaults differ) → PASS font and spacing", "format", [TF / "ba01_wordlike.docx", "--profile", TF / "small.json", "--degree", "masters"], 0,
     [r"\[body font\].*Simplified Arabic.*14", r"\[line spacing\].*1\.5 أسطر"], [r"== FAIL", r"theme:"]),
    ("format: BA-01 Normal is Arial 12 single while docDefaults comply → FAIL font and spacing, not a false PASS", "format", [TF / "ba01_falsepass.docx", "--profile", TF / "small.json"], 0,
     [r"== FAIL[\s\S]*\[body font\].*Arial", r"\[line spacing\] التباعد الغالب 1\.0"], [r"PASS \(\d+\)[\s\S]*\[body font\]"]),
    ("format: BA-02 contents typed with dot leaders: a missing «الإقرار» page is still FAIL, and the word count is the body", "format", [TF / "ba02_dots.docx", "--profile", TF / "small.json", "--degree", "masters"], 0,
     [r"\[front: declaration\] لم أجد", r"\[word count\] 6\d\d كلمة"], [r"موجودة: الإقرار"]),
    ("format: BA-02 contents as a TOC field with Normal-style lines: a missing «الإقرار» page is still FAIL", "format", [TF / "ba02_field.docx", "--profile", TF / "small.json"], 0,
     [r"\[front: declaration\] لم أجد"], [r"موجودة: الإقرار"]),
    ("format: BA-02 contents lines ending in a tab and a page number: a missing «الإقرار» page is still FAIL", "format", [TF / "ba02_tab.docx", "--profile", TF / "small.json"], 0,
     [r"\[front: declaration\] لم أجد"], [r"موجودة: الإقرار"]),
    ("format: BA-02 a missing discussion chapter listed in a typed contents is still FAIL; the count does not collapse", "format", [TF / "ba02_dots_ch.docx", "--profile", TF / "small.json", "--degree", "masters"], 0,
     [r"\[chapter: discussion\] لم أجد عنوان فصل", r"\[word count\] 6\d\d كلمة"], [r"فصل موجود: مناقشة"]),
    ("format: BA-03 a theme font on the run beats the style's explicit font → REVIEW, not PASS", "format", [TF / "ba03_theme.docx", "--profile", TF / "small.json"], 0,
     [r"== REVIEW[\s\S]*\[body font\].*theme:minorBidi"], [r"PASS \(\d+\)[\s\S]*\[body font\]"]),
    ("format: BA-04 merged chapters («الإطار النظري والدراسات السابقة»، «عرض النتائج ومناقشتها»، «الطريقة والإجراءات») satisfy the roles", "format", [TF / "ba04_merged.docx", "--profile", TF / "small.json"], 0,
     [r"\[chapter: literature\] فصل موجود", r"\[chapter: method\] فصل موجود", r"\[chapter: discussion\] فصل موجود", r"\[chapter: results\] فصل موجود"], [r"\[chapter[^\]]*\] لم أجد", r"chapter order"]),
    ("format: BA-04 English «Research Design and Methods», «Findings and Discussion» → roles found", "format", [TF / "ba04_en.docx", "--profile", TF / "small.json", "--lang", "en"], 0,
     [r"\[chapter: method\] فصل موجود", r"\[chapter: results\] فصل موجود", r"\[chapter: discussion\] فصل موجود"], [r"\[chapter[^\]]*\] لم أجد", r"chapter order"]),
    ("format: BA-05 «الفصل الدراسي…» in the text does not hijack chapter detection; BA-06 «مراجعة الأدبيات» is a chapter; BA-07 Heading 2 sections are not chapters", "format", [TF / "ba05_semester.docx", "--profile", TF / "small.json"], 0,
     [r"\[chapter: literature\] فصل موجود", r"\[chapter: method\] فصل موجود", r"\[chapter: results\] فصل موجود"], [r"\[chapter[^\]]*\] لم أجد", r"chapter order"]),
    ("format: BA-06 «مراجعة مناهج…» in a recommendation is not the reference list: the whole last chapter is counted", "format", [TF / "ba06_review_word.docx", "--profile", TF / "small.json", "--degree", "masters"], 0,
     [r"\[word count\] 634 كلمة"], []),
    ("format: BA-10 a cover logo does not make the list of figures required", "format", [TF / "ba10_logo.docx", "--profile", TF / "small.json"], 0,
     [], [r"لم أجد: فهرس الأشكال والملف فيه"]),
    ("format: BA-10 a table used only for layout (no «جدول 1» caption) is REVIEW, not a FAIL", "format", [TF / "ba10_layout_table.docx", "--profile", TF / "small.json"], 0,
     [r"== REVIEW[\s\S]*front: list_tables|\[front: list_tables\] موجودة"], [r"FAIL[\s\S]*لم أجد: فهرس الجداول والملف فيه"]),
    ("format: BA-11 text-box text (Choice + Fallback copies) is not counted as body words", "format", [TF / "ba11_textbox.docx", "--profile", TF / "small.json", "--degree", "masters"], 0,
     [r"\[word count\] 627 كلمة"], []),
    ("format: BA-12 no section properties → REVIEW page setup, never PASS", "format", [TF / "ba12_nosect.docx", "--profile", TF / "small.json"], 0,
     [r"== REVIEW[\s\S]*\[page setup\] لا إعدادات صفحة"], [r"PASS \(\d+\)[\s\S]*\[page setup\]"]),
    ("format: BA-12 no page size written → REVIEW naming it, not PASS", "format", [TF / "ba12_nopgsz.docx", "--profile", TF / "small.json"], 0,
     [r"== REVIEW[\s\S]*\[page setup\].*لم يُكتب المقاس"], []),
    ("format: BA-12 gutter at the top (gutterAtTop) is added to the top margin → FAIL", "format", [TF / "ba12_guttertop.docx", "--profile", TF / "small.json"], 0,
     [r"== FAIL[\s\S]*\[page setup\].*أعلى 4\.0 سم"], []),
    ("format: BA-13 U+061C and U+2067…U+2069 around a heading do not hide it", "format", [TF / "ba13_marks.docx", "--profile", TF / "small.json"], 0,
     [r"\[chapter: intro\] فصل موجود", r"\[chapter: literature\] فصل موجود"], [r"\[chapter[^\]]*\] لم أجد"]),
    ("format: BA-14 a margin written «2.5cm» is read (no traceback)", "format", [TF / "ba14_cm.docx", "--profile", TF / "small.json"], 0,
     [r"\[page setup\] المقاس والهوامش مطابقة"], []),
    ("format: BA-15 a footer with only NUMPAGES is not a PAGE field → REVIEW", "format", [TF / "ba15_numpages.docx", "--profile", TF / "small.json"], 0,
     [r"== REVIEW[\s\S]*\[page numbering\].*لا حقل PAGE"], []),
    ("format: BA-16 «(العبري، 2020م)» and «الجدول رقم 3» in the abstract → REVIEW; «(2023/2024)», «٣٫٥» and «1,200» are not", "format", [TF / "ba16_abstract.docx", "--profile", TF / "small.json"], 0,
     [r"\[abstract_ar\].*استشهاد بين قوسين.*إشارة إلى جدول", r"\[abstract_en\].*لا استشهادات", r"\[abstract parity\] أرقام ليست في المستخلصين معاً: 2020، 3 \("], []),
    ("format: BA-17 a negative similarity is refused", "format", [TF / "good.docx", "--profile", TF / "small.json", "--similarity", "-5"], "fail",
     [r"between 0 and 100"], []),
    ("format: BA-17 a similarity of nan is refused", "format", [TF / "good.docx", "--profile", TF / "small.json", "--similarity", "nan"], "fail",
     [r"between 0 and 100"], []),
    ("format: BA-19 a chapter heading with a tab between «الفصل الأول» and its title is a chapter, not a contents line", "format", [TF / "ba19_tabhead.docx", "--profile", TF / "small.json"], 0,
     [r"\[chapter: intro\] فصل موجود"], [r"\[chapter: intro\] لم أجد"]),
    ("format: BA-20 --skip-chapters keeps the word count (an estimate from the last front page)", "format", [TF / "good.docx", "--profile", TF / "small.json", "--degree", "masters", "--skip-chapters"], 0,
     [r"\[word count\] .*تقدير"], [r"لم أحدد بداية"]),
    ("format: BA-21 no paragraphs at all → text colour NOT CHECKED, not PASS", "format", [TF / "ba21_empty.docx", "--profile", TF / "small.json"], 0,
     [r"\[text colour\] لا نص في الملف"], [r"الخط أسود في كل المتن"]),
    ("format: BA-21 chapter headings with no body text after them → REVIEW (may be contents lines), not PASS", "format", [TF / "ba21_nobody.docx", "--profile", TF / "small.json"], 0,
     [r"== REVIEW[\s\S]*قد يكون سطر فهرس"], []),
    ("format: BA-22 --profile squ.json works like --profile squ", "format", [TF / "good.docx", "--profile", TF / "../../../shared/university-profiles/squ.json"], 0,
     [r"ملف الجامعة: جامعة السلطان قابوس"], []),
    ("format: BA-09 a profile with chapters null → chapters NOT CHECKED, no traceback", "format", [TF / "good.docx", "--profile", TF / "pf_chapters_null.json"], 0,
     [r"\[chapters\] الملف لا يحدد الفصول"], []),
    ("format: BA-09 a pattern that is not a valid regex → a clear ERROR", "format", [TF / "good.docx", "--profile", TF / "pf_badregex.json"], "fail",
     [r"ERROR: .*bad pattern"], []),
    ("format: BA-09 min_words written as text → a clear ERROR", "format", [TF / "good.docx", "--profile", TF / "pf_strnum.json"], "fail",
     [r"ERROR: min_words\.masters must be a number"], []),
    ("format: BA-09 a margin written as text → a clear ERROR", "format", [TF / "good.docx", "--profile", TF / "pf_strmargin.json"], "fail",
     [r"ERROR: page\.margins_cm\.top must be a number"], []),
    ("format: BA-09 page_numbering without «front» → NOT CHECKED, no traceback", "format", [TF / "good.docx", "--profile", TF / "pf_nofront_pn.json"], 0,
     [r"\[page numbering\] الملف لا يحدد ترقيم الصفحات"], []),
    ("format: BA-09 a front-matter item without patterns is tolerated", "format", [TF / "good.docx", "--profile", TF / "pf_nopatterns.json"], 0,
     [r"Summary:"], []),
    ("format: BA-09 a profile that is JSON null → a clear ERROR", "format", [TF / "good.docx", "--profile", TF / "pf_null.json"], "fail",
     [r"a profile is a JSON object"], []),
    ("BA-08 format: a Strict Open XML file (other namespace) → a clear ERROR, no traceback", "format", [TF / "ba08_strict.docx", "--profile", TF / "small.json"], "fail", [r"cannot read ba08_strict\.docx.*no w:body"], []),
    # ---------------- round 2 of the independent validation (BB-xx)
    ("format: BB-01 an appendix after the references that says «مناقشة» is not the missing discussion chapter", "format", [TF / "bb01_appendix.docx", "--profile", TF / "small.json", "--degree", "masters"], 0,
     [r"\[chapter: discussion\] لم أجد", r"\[word count\] 5\d\d كلمة"], []),
    ("format: BB-02 «Literature on Teaching Methods» is literature, not the missing methodology chapter", "format", [TF / "bb02_secondary.docx", "--profile", TF / "small.json"], 0,
     [r"\[chapter: method\] لم أجد", r"\[chapter: literature\] فصل موجود"], []),
    ("format: BB-03 «Summary of Related Literature» is not a conclusion chapter and the order is not a FAIL", "format", [TF / "bb03_summary_lit.docx", "--profile", TF / "small.json"], 0,
     [r"\[chapter: literature\] فصل موجود", r"\[chapter: conclusion\] فصل موجود"], [r"chapter order[^\n]*FAIL", r"\[chapter[^\]]*\] لم أجد"]),
    ("format: BB-04 «الفصل الأول» alone in Heading 1 with the title in the next paragraph: Heading 2 sections are not chapters", "format", [TF / "bb04_split.docx", "--profile", TF / "small.json"], 0,
     [r"\[chapter: intro\] فصل موجود", r"\[chapter: method\] فصل موجود", r"\[chapter: discussion\] فصل موجود", r"\[chapter: results\] فصل موجود", r"\[chapter: conclusion\] فصل موجود"], [r"\[chapter[^\]]*\] لم أجد", r"chapter order.*FAIL", r"== FAIL"]),
    ("format: BB-05 the TOC field ends inside the first chapter heading: that heading is still a chapter and its words are counted", "format", [TF / "bb05_tocend.docx", "--profile", TF / "small.json", "--degree", "masters"], 0,
     [r"\[chapter: intro\] فصل موجود", r"\[word count\] 627 كلمة"], [r"\[chapter: intro\] لم أجد"]),
    ("format: BB-06 «المراجع العربية والأجنبية» is recognised as the reference list", "format", [TF / "bb06_refs.docx", "--profile", TF / "small.json", "--degree", "masters"], 0,
     [r"\[chapter: conclusion\] فصل موجود"], []),
    ("format: BB-07 a body line «الفصل الأول من العام الدراسي: مناقشة…» is not the missing discussion chapter", "format", [TF / "bb07_bodyline.docx", "--profile", TF / "small.json"], 0,
     [r"\[chapter: discussion\] لم أجد"], []),
    ("format: BB-08 a TOC field never closed does not swallow the rest of the file", "format", [TF / "bb08_open.docx", "--profile", TF / "small.json", "--degree", "masters"], 0,
     [r"\[chapter: intro\] فصل موجود", r"\[chapter: method\] فصل موجود", r"\[chapter: discussion\] فصل موجود", r"\[chapter: results\] فصل موجود", r"\[chapter: conclusion\] فصل موجود"], [r"\[chapter[^\]]*\] لم أجد", r"chapter order.*FAIL", r"== FAIL", r"\[word count\] [1-4]\d\d كلمة"]),
    ("format: BB-09 tables after a chapter heading do not turn the heading into REVIEW", "format", [TF / "bb09_tables.docx", "--profile", TF / "small.json"], 0,
     [r"\[chapter: intro\] فصل موجود", r"\[chapter: method\] فصل موجود", r"\[chapter: discussion\] فصل موجود", r"\[chapter: results\] فصل موجود", r"\[chapter: conclusion\] فصل موجود"], [r"قد يكون سطر فهرس"]),
    ("format: BB-10 «الفصل (1)» and «الفصل الحادي عشر» are chapters", "format", [TF / "bb10_ord.docx", "--profile", TF / "small.json"], 0,
     [r"\[chapter: intro\] فصل موجود", r"\[chapter: literature\] فصل موجود"], [r"\[chapter[^\]]*\] لم أجد"]),
    ("format: BB-11 a body paragraph ending «إلخ» is counted, not dropped as a contents line", "format", [TF / "bb11_etc.docx", "--profile", TF / "small.json", "--degree", "masters"], 0,
     [r"\[word count\] 635 كلمة"], []),
    ("format: BB-12 «الإطار العام للدراسة» and «طريقة الدراسة وإجراءاتها» are recognised", "format", [TF / "bb12_titles.docx", "--profile", TF / "small.json"], 0,
     [r"\[chapter: intro\] فصل موجود", r"\[chapter: method\] فصل موجود"], [r"\[chapter[^\]]*\] لم أجد"]),
    # ---------------- round 3 (BC-xx)
    ("format: BC-01 a «References» heading at the end of every chapter does not stop the chapter search", "format", [TF / "bc01_perch_refs.docx", "--profile", TF / "small.json", "--degree", "masters"], 0,
     [r"\[chapter: method\] فصل موجود", r"\[chapter: results\] فصل موجود", r"\[chapter: conclusion\] فصل موجود"], [r"\[chapter[^\]]*\] لم أجد"]),
    ("format: BC-02 «مناقشة وتفسير النتائج» is the discussion chapter", "format", [TF / "bc02_titles.docx", "--profile", TF / "small.json"], 0,
     [r"\[chapter: discussion\] فصل موجود", r"\[chapter: results\] فصل موجود"], [r"\[chapter[^\]]*\] لم أجد"]),
    ("format: BC-02 «Discussion of the Results» is the discussion chapter, not the results chapter", "format", [TF / "bc02_en.docx", "--profile", TF / "small.json"], 0,
     [r"\[chapter: discussion\] فصل موجود", r"\[chapter: results\] فصل موجود"], [r"\[chapter[^\]]*\] لم أجد"]),
    ("format: BC-03 «Literature on Teaching Methods and Strategies» does not stand in for the missing methodology chapter", "format", [TF / "bc03_and.docx", "--profile", TF / "small.json"], 0,
     [r"\[chapter: method\] لم أجد", r"\[chapter: literature\] فصل موجود"], []),
    ("format: BC-04 «النتائج والتوصيات» satisfies both results and conclusion", "format", [TF / "bc04_resrec.docx", "--profile", TF / "small.json"], 0,
     [r"\[chapter: results\] فصل موجود", r"\[chapter: conclusion\] فصل موجود"], [r"\[chapter: (results|conclusion)\] لم أجد"]),
    ("format: BC-06 «Results, Discussion» (a comma) satisfies both roles", "format", [TF / "bc06_comma.docx", "--profile", TF / "small.json"], 0,
     [r"\[chapter: results\] فصل موجود", r"\[chapter: discussion\] فصل موجود"], [r"\[chapter: (results|discussion)\] لم أجد"]),
    ("format: 1.12.0 page.size accepts centimetres: 21×29.7 matches the A4 file", "format", [TF / "good.docx", "--profile", TF / "pf_size_ok.json"], 0,
     [r"\[page setup\] المقاس والهوامش مطابقة"], [r"لا يطابق"]),
    ("format: 1.12.0 page.size «B5» on an A4 file → FAIL naming the measured size and B5", "format", [TF / "good.docx", "--profile", TF / "pf_size_b5.json"], 0,
     [r"\[page setup\] .*لا يطابق B5"], []),
    ("format: 1.12.0 a custom 16×24 cm page on an A4 file → FAIL", "format", [TF / "good.docx", "--profile", TF / "pf_size_custom.json"], 0,
     [r"\[page setup\] .*لا يطابق 16×24"], []),
    ("format: 1.12.0 an unknown page size name → a clear ERROR", "format", [TF / "good.docx", "--profile", TF / "pf_size_bad.json"], "fail",
     [r"ERROR: page\.size must be one of"], []),
    ("format: 1.12.0 max_words below the count → FAIL «والأعلى 10»", "format", [TF / "good.docx", "--profile", TF / "pf_max_low.json", "--degree", "masters"], 0,
     [r"== FAIL[^\n]*\n(?:  .*\n)*?  \[word count\] .*والحد الأدنى 5 والأعلى 10 "], []),
    ("format: 1.12.0 max_words above the count → PASS, with the profile's own counting note and the footnote caveat", "format",
     [TF / "good.docx", "--profile", TF / "pf_max_ok.json", "--degree", "masters"], 0,
     [r"\[word count\] .*والأعلى 100,000 .*الحواشي السفلية.*تشمل الحواشي"], [r"== FAIL"]),
    ("format: 1.12.0 max_words written as text → a clear ERROR", "format", [TF / "good.docx", "--profile", TF / "pf_max_str.json"], "fail",
     [r"ERROR: max_words\.masters must be a number"], []),
    ("format: 1.12.0 an Arabic abstract shorter than the profile minimum (400) → FAIL «abstract length»", "format",
     [TF / "good.docx", "--profile", TF / "pf_abs_fail.json"], 0, [r"\[abstract length: abstract_ar\] .*والمطلوب 400–600"], []),
    ("format: 1.12.0 a profile «default» abstract limit applies to the English abstract too, and passes within range", "format",
     [TF / "good.docx", "--profile", TF / "pf_abs_ok.json"], 0,
     [r"\[abstract length: abstract_ar\] .*والمطلوب 10–300", r"\[abstract length: abstract_en\] .*والمطلوب 10–300"], [r"== FAIL"]),
    ("format: 1.12.0 abstract_limits written as text → a clear ERROR", "format", [TF / "good.docx", "--profile", TF / "pf_abs_bad.json"], "fail",
     [r"ERROR: abstract_limits\.abstract_ar\.max_words must be a number"], []),
    ("format: 1.12.0 chapter_new_page: chapters with no page break → FAIL listing them", "format", [TF / "good.docx", "--profile", TF / "pf_newpage.json"], 0,
     [r"\[chapter pages\] فصول لا تبدأ في صفحة جديدة: "], []),
    ("format: 1.12.0 chapter_new_page: «page break before» in the heading paragraph → PASS", "format", [TF / "brk_pbb.docx", "--profile", TF / "pf_newpage.json"], 0,
     [r"\[chapter pages\] كل الفصول الموجودة \(\d+\) تبدأ في صفحة جديدة"], [r"فصول لا تبدأ"]),
    ("format: 1.12.0 chapter_new_page: a manual page break paragraph before each chapter → PASS", "format", [TF / "brk_br.docx", "--profile", TF / "pf_newpage.json"], 0,
     [r"\[chapter pages\] كل الفصول الموجودة"], [r"فصول لا تبدأ"]),
    ("format: 1.12.0 chapter_new_page left unset → no «chapter pages» row (an optional rule appears only when set)", "format", [TF / "good.docx", "--profile", TF / "small.json"], 0,
     [r"Summary"], [r"chapter pages"]),
    ("format: 1.12.0 chapter_new_page written as text → a clear ERROR", "format", [TF / "good.docx", "--profile", TF / "pf_newpage_bad.json"], "fail",
     [r"ERROR: chapter_new_page must be true, false or null"], []),
    ("format: 1.12.0 BD-M1 word_count_note that is not text → a clear ERROR", "format", [TF / "good.docx", "--profile", TF / "pf_wcn_int.json", "--degree", "masters"], "fail",
     [r"ERROR: word_count_note must be text or null"], [r"Traceback"]),
    ("format: 1.12.0 negative max_words → ERROR", "format", [TF / "good.docx", "--profile", TF / "pf_max_neg.json"], "fail", [r"ERROR: max_words\.masters must be above zero"], []),
    ("format: 1.12.0 max_words below min_words → ERROR", "format", [TF / "good.docx", "--profile", TF / "pf_max_lt_min.json"], "fail", [r"ERROR: max_words\.masters \(100\) is below min_words\.masters \(400\)"], []),
    ("format: 1.12.0 abstract min above max → ERROR", "format", [TF / "good.docx", "--profile", TF / "pf_abs_minmax.json"], "fail", [r"ERROR: abstract_limits\.default: min_words is above max_words"], []),
    ("format: 1.12.0 a misspelt abstract_limits key → ERROR, not silently ignored", "format", [TF / "good.docx", "--profile", TF / "pf_abs_key.json"], "fail", [r"ERROR: abstract_limits\.abstrct_en: unknown key"], []),
    ("format: 1.12.0 a misspelt inner abstract key → ERROR", "format", [TF / "good.docx", "--profile", TF / "pf_abs_inner.json"], "fail", [r"ERROR: abstract_limits\.default\.max_word: unknown key"], []),
    ("format: 1.12.0 chapter_new_page: 1 is not a boolean → ERROR", "format", [TF / "good.docx", "--profile", TF / "pf_newpage_int.json"], "fail", [r"ERROR: chapter_new_page must be true, false or null"], []),
    ("format: 1.12.0 page size given as text → ERROR", "format", [TF / "good.docx", "--profile", TF / "pf_size_str.json"], "fail", [r"ERROR: page\.size needs numbers"], []),
    ("format: 1.12.0 BD-M4 a page break inside a deleted tracked change does not count → FAIL", "format", [TF / "brk_del.docx", "--profile", TF / "pf_newpage.json"], 0, [r"\[chapter pages\] فصول لا تبدأ"], []),
    ("format: 1.12.0 BD-M3 a break placed before the text of the paragraph that precedes the chapter does not count → FAIL", "format", [TF / "brk_brfirst.docx", "--profile", TF / "pf_newpage.json"], 0, [r"\[chapter pages\] فصول لا تبدأ"], []),
    ("format: 1.12.0 BD-M3 a break placed after the heading's own text does not make it start a page → FAIL", "format", [TF / "brk_after.docx", "--profile", TF / "pf_newpage.json"], 0, [r"\[chapter pages\] فصول لا تبدأ"], []),
    ("format: 1.12.0 BD-M5 pageBreakBefore val=0 → FAIL", "format", [TF / "brk_pbb0.docx", "--profile", TF / "pf_newpage.json"], 0, [r"\[chapter pages\] فصول لا تبدأ"], []),
    ("format: 1.12.0 BD-M2 the section that begins at the chapter is «continuous» → FAIL", "format", [TF / "brk_cont.docx", "--profile", TF / "pf_newpage.json"], 0, [r"\[chapter pages\] فصول لا تبدأ في صفحة جديدة: الفصل الأول|\[chapter pages\] فصول لا تبدأ في صفحة جديدة: .*مقدمة"], []),
    ("format: 1.12.0 BD-M2 the section that begins at the chapter is next-page → PASS", "format", [TF / "brk_next.docx", "--profile", TF / "pf_newpage.json"], 0, [r"\[chapter pages\] كل الفصول الموجودة"], [r"فصول لا تبدأ"]),
    ("format: 1.12.0 BD-M6 an abstract of fewer than 20 words is still held to its minimum → FAIL", "format", [TF / "short_abs.docx", "--profile", TF / "pf_abs_min150.json"], 0, [r"\[abstract length: abstract_ar\] .*لا يقل عن 150"], []),
    ("format: 1.12.0 BD-m4 abstract_limits set but no abstract pages defined → NOT CHECKED row says so", "format", [TF / "good.docx", "--profile", TF / "pf_abs_nofront.json"], 0, [r"\[abstract length\] الملف يحدد حدوداً"], []),
    ("format: 1.12.0 BE-M1 the template shape (own keys null, only «default» filled) still applies «default» → FAIL on a 30-word abstract", "format", [TF / "good.docx", "--profile", TF / "pf_abs_tmpl.json"], 0,
     [r"\[abstract length: abstract_ar\] .*والمطلوب 150–300", r"\[abstract length: abstract_en\] .*والمطلوب 150–300"], []),
    ("format: 1.12.0 BE-M1 an abstract's own max keeps «default»'s min (50–200)", "format", [TF / "good.docx", "--profile", TF / "pf_abs_merge.json"], 0,
     [r"\[abstract length: abstract_ar\] .*والمطلوب 50–200", r"\[abstract length: abstract_en\] .*والمطلوب 50–80"], []),
    ("format: 1.12.0 BE-m1 a page break, then a blank continuous-section paragraph, then the chapter → PASS", "format", [TF / "brk_contblank.docx", "--profile", TF / "pf_newpage.json"], 0,
     [r"\[chapter pages\] كل الفصول الموجودة"], [r"فصول لا تبدأ"]),
    ("format: 1.12.0 BE-m6 an unknown degree key in max_words → ERROR", "format", [TF / "good.docx", "--profile", TF / "pf_degree_key.json"], "fail", [r"ERROR: max_words\.PhD: unknown degree"], []),
    ("format: 1.12.0 BE-m6 an extra key in page.size → ERROR", "format", [TF / "good.docx", "--profile", TF / "pf_size_extra.json"], "fail", [r"ERROR: page\.size: unknown key 'unit'"], []),
    ("format: 1.12.0 BE-m6 max_words of 0 → ERROR", "format", [TF / "good.docx", "--profile", TF / "pf_max_zero.json"], "fail", [r"ERROR: max_words\.masters must be above zero"], []),
    ("format: 1.12.0 BE-m6 an abstract limit of 0 → ERROR", "format", [TF / "good.docx", "--profile", TF / "pf_abs_zero.json"], "fail", [r"ERROR: abstract_limits\.default\.max_words must be above zero"], []),
    ("format: 1.12.0 BE-m6 a negative min_words → ERROR", "format", [TF / "good.docx", "--profile", TF / "pf_min_neg.json"], "fail", [r"ERROR: min_words\.masters must be above zero"], []),
    ("format: 1.12.0 BE-m6 abstract_limits written as a list → ERROR", "format", [TF / "good.docx", "--profile", TF / "pf_abs_list.json"], "fail", [r"ERROR: abstract_limits must be an object"], []),
]


# ---------------- claim ledger (skills/phd-review/scripts/claim_ledger.py); fixtures are synthetic
LG = FX / "ledger"
_LGDIR = TMP / "مجلد الرسالة"  # an Arabic path with a space
_LGDIR.mkdir()
shutil.copy(LG / "ok.csv", _LGDIR / "claim_ledger.csv")
# written here, not kept as a fixture: git normalises line endings, so a stored CRLF file reaches Linux as LF
with open(LG / "ok.csv", encoding="utf-8", newline="") as _i, open(TMP / "ok_excel.csv", "w", encoding="utf-8-sig", newline="") as _o:
    csv.writer(_o, delimiter=";", lineterminator="\r\n").writerows(csv.reader(_i))
_raw = (TMP / "ok_excel.csv").read_bytes()
assert _raw.startswith(b"\xef\xbb\xbf") and _raw.count(b"\r\n") == _raw.count(b"\n") > 1
CASES += [
    ("ledger: a sound ledger passes; missing fields are listed, not filled", "ledger", ["check", LG / "ok.csv"], 0,
     [r"Claims: 4 · checkable: 3 · not checked: 1 · not confirmed by the student: 4", r"MISSING C2: source, source_status, locator",
      r"supported \(مدعوم\): 2", r"0 error\(s\)"], [r"ERROR", r"MISSING C4"]),
    ("ledger: Excel's BOM, CRLF and semicolons are read", "ledger", ["check", TMP / "ok_excel.csv"], 0,
     [r"Claims: 4", r"0 error\(s\)"], [r"STOP"]),
    ("ledger: an Arabic folder name with a space", "ledger", ["check", _LGDIR / "claim_ledger.csv"], 0, [r"Claims: 4"], []),
    ("ledger: a non-UTF-8 file is a clear STOP", "ledger", ["check", LG / "ok_cp1256.csv"], "fail", [r"STOP: .*not UTF-8"], []),
    ("ledger: duplicate id, unknown verdict and type, empty claim and id", "ledger", ["check", LG / "bad.csv"], "fail",
     [r"ERROR C1: duplicate claim_id", r"C2: unknown verdict «proved»", r"C7: claim is empty", r"claim_id is empty",
      r"C8: unknown type «opinion»"], []),
    ("ledger: «supported» needs a source, a locator and a source that exists (R1)", "ledger", ["check", LG / "bad.csv"], "fail",
     [r"C3: verdict «supported» with no source", r"C4: verdict «supported» with no locator",
      r"C5: verdict «supported» needs source_status"], []),
    ("ledger: an interpretation takes no verdict; an e-mail address stops the check (R9)", "ledger", ["check", LG / "bad.csv"],
     "fail", [r"C6: an interpretation", r"C9: an e-mail address"], []),
    ("ledger: a phone-shaped number is a warning, not a failure", "ledger", ["check", LG / "warn.csv"], 0,
     [r"WARNING C1: a number of 8 digits"], []),
    ("ledger: a DOI is not mistaken for a phone number", "ledger", ["check", LG / "doi.csv"], 0, [r"0 warning\(s\)"], []),
    ("ledger: missing columns are a STOP", "ledger", ["check", LG / "nocols.csv"], "fail", [r"STOP: .*lacks the column"], []),
    ("ledger: a missing file is a STOP", "ledger", ["check", LG / "none.csv"], "fail", [r"STOP: file not found"], []),
    ("ledger: init writes the header", "ledger", ["init", "--out", TMP / "new_ledger.csv"], 0, [r"Created"], []),
    ("ledger: init never overwrites", "ledger", ["init", "--out", _LGDIR / "claim_ledger.csv"], "fail",
     [r"STOP: .*already exists"], []),
    ("status: a saved claim ledger is not a data file", "status", [ST / "s4_ledger"], 0,
     [r"المرحلة 4 من 8", r"لا ملف بيانات"], [r"claim_ledger"]),
    ("status: a data file beside the claim ledger is still seen (R9)", "status", [ST / "s4_ledger_data"], 0,
     [r"responses\.csv"], [r"claim_ledger"]),
]


# ---------------- structural contracts (tests/check_contracts.py): the repository passes, each broken copy fails
def _broken(name, path, old, new):
    d = TMP / "contracts" / name
    for folder in (".claude-plugin", "skills", "shared"):
        shutil.copytree(ROOT / folder, d / folder, ignore=shutil.ignore_patterns("__pycache__"))
    f = d / path
    t = f.read_text(encoding="utf-8") if f.exists() else ""
    assert old in t, (name, old)
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(t.replace(old, new, 1) if old else new, encoding="utf-8")
    return ["--root", d]


CASES += [
    ("contracts: the repository keeps them", "contracts", [], 0, [r"Contracts: OK"], [r"FAIL"]),
    ("contracts: a tenth skill breaks the catalogue", "contracts",
     _broken("ten", "skills/phd-extra/SKILL.md", "", "reads ../../shared/integrity-rules.md\n"), "fail",
     [r"catalogue: 10 skills"], []),
    ("contracts: a version in the marketplace", "contracts",
     _broken("market", ".claude-plugin/marketplace.json", "", '{"plugins": [{"name": "phd-research-kit", "version": "9.9.9"}]}'), "fail",
     [r"marketplace\.json has a version"], []),
    ("contracts: a referral to a skill that does not exist", "contracts",
     _broken("referral", "skills/phd-review/SKILL.md", "## Pick the mode", "Hand off to phd-figures.\n## Pick the mode"), "fail",
     [r"unknown skill phd-figures"], []),
    ("contracts: a named file that does not exist", "contracts",
     _broken("path", "skills/phd-review/SKILL.md", "`references/revision-gate.md`", "`references/revision-gates.md`"), "fail",
     [r"references/revision-gates\.md, which does not exist"], []),
    ("contracts: a skill that drops the integrity core", "contracts",
     _broken("core", "skills/phd-design/SKILL.md", "shared/integrity-rules.md", "shared/arabic-academic.md"), "fail",
     [r"core: phd-design"], []),
    ("contracts: a ledger template that lost a column", "contracts",
     _broken("template", "shared/claim-ledger-template.csv", ",student_confirmation", ""), "fail",
     [r"is not the script's columns"], []),
    ("OC-01 revision gate: the student decides, 3 rounds, previous version kept", "skill-text", ["gate"], 0,
     [r"OC-01 OK"], [r"FAIL"]),
    ("OC-02 figure plan: no invented values", "skill-text", ["figure-plan"], 0, [r"OC-02 OK"], [r"FAIL"]),
    ("OC-03 claim ledger: optional, existence is not support, no participant data", "skill-text", ["ledger-rules"], 0,
     [r"OC-03 OK"], [r"FAIL"]),
]


# ---------------- independent validation of the contracts (BF-M1..M5, BF-m1..m11): a regression case per finding
_COLS = ["claim_id", "location", "claim", "type", "source", "source_status", "locator", "verdict", "evidence_note",
         "student_confirmation"]
_GOOD = dict(zip(_COLS, ["C1", "ف2 ¶3", "68% من المعلمين يطبقون التقويم", "number", "Ali (2021)", "verified", "p. 14",
                         "supported", "reports 68%", ""]))
(TMP / "bf").mkdir()


def _ledger(name, *changes, raw=None):
    """One row per change to a sound row, with ids C1, C2 …; or raw text after the header."""
    f = TMP / "bf" / f"{name}.csv"
    with open(f, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(_COLS)
        if raw is not None:
            fh.write(raw)
        for i, change in enumerate(changes, 1):
            row = {**_GOOD, "claim_id": f"C{i}", **change}
            w.writerow([row[c] for c in _COLS])
    return ["check", f]


def _each(n, text):
    return [rf"ERROR C{i}: {text}" for i in range(1, n + 1)]


_NO_LOC = ["[الصفحة ؟، الأسطر ؟]", "[ص ؟]", "p. ?", "[pp. ?]", "[lines ?]", "?", "؟", "-", "—", "N/A", "TBD", "[ناقصة: الصفحات]",
           "غير معروف", "[not verified]", "\u200f[ناقص: الصفحات]", "[missing]"]
_NO_SRC = ["[citation needed — مرجع مطلوب]", "[unverified / غير متحقق منه]", "[?]", "[missing: doi]", "—"]
_REAL = ["Missing data: our view of the state of the art, Schafer & Graham (2002)", "ناقص، محمد (2020)", "[12]",
         "Can teachers assess? Ali (2021)"]
_PHONES = ["+968 9123 4567", "9123 4567", "+968-9123-4567", "+٩٦٨ ٩١٢٣ ٤٥٦٧", "91234567.", "هاتف91234567", "91234567/98765432"]
_NOT_PHONES = ["2019-2021", "12,345,678", "0.12345678", "https://doi.org/10.1000/12345678", "PMID: 12345678", "ISBN 9789998877665",
               "pp. 7123-7130"]
_folded = "C1,l,c,number,Ali,verified,p1,supported,e,"
_HID = ["claim-ledger-template_responses.xlsx", "effects_survey_students.sav", "weights_students.xlsx",
        "references_interviews.xlsx", "meta_data_students.csv", "codebook_responses.sav", "forest_school_students.csv",
        "claim_ledger.sav", "claim_ledger_participants.csv"]
_OURS = ["claim_ledger.csv", "claim_ledger.xlsx", "claim_ledger (1).csv", "claim_ledger - Copy.csv", "claim_ledger_final.csv", "Copy of claim_ledger.csv", "library_matrix.csv", "disagreements.csv", "claim_ledger_v2.csv",
         "claim_ledger_chapter2.csv", "سجل_الادعاءات.csv", "effects.csv", "codebook.csv", "dossier.xlsx", "ref_exists.csv",
         "thesis_plan.xlsx", "asreview_input.csv", "effects_input.csv"]
for _d, _names in (("bf_hidden1", _HID[:5]), ("bf_hidden2", _HID[5:]), ("bf_ours", _OURS)):  # the report names five files
    _variant(_d)
    for _n in _names:
        (ST / _d / _n).write_text("synthetic\n", encoding="utf-8")
_dup = TMP / "bf" / "dupcol.csv"
_dup.write_text(",".join(_COLS + ["verdict"]) + "\nC1,l,c,number,,,,supported,,,\n", encoding="utf-8")
_tab = TMP / "bf" / "tab.csv"
_tab.write_text("sep=\t\n" + "\t".join(_COLS) + "\n" + "\t".join(_GOOD.values()) + "\t\t\n", encoding="utf-8")
_arhead = TMP / "bf" / "arhead.csv"
_arhead.write_text("الرقم,الموضع,الادعاء\n1,2,3\n", encoding="utf-8")
(TMP / "bf" / "empty.csv").write_text("\n", encoding="utf-8")
CASES += [
    ("BF-M1 ledger: a placeholder is not a locator", "ledger", _ledger("loc", *[{"locator": v} for v in _NO_LOC]), "fail",
     _each(len(_NO_LOC), "verdict «supported» with no locator"), []),
    ("BF-M1 ledger: a placeholder is not a source or a claim", "ledger",
     _ledger("src", *[{"source": v} for v in _NO_SRC], {"claim": "[missing]"}), "fail",
     _each(len(_NO_SRC), "verdict «supported» with no source") + [r"C6: claim is empty"], []),
    ("BF-M1 ledger: a real source that starts with «Missing» or «ناقص» is a source", "ledger",
     _ledger("real", *[{"source": v} for v in _REAL]), 0, [r"0 error\(s\)", r"0 row\(s\) with missing"], []),
    ("BF-M2 ledger: an unclosed quote is a STOP", "ledger",
     _ledger("quote", raw=_folded + '"ok\nC2,l,c2,number,,unverified,,supported,,\n'), "fail", [r"STOP: .*unclosed quote"], []),
    ("BF-M2 ledger: an unclosed quote that pairs with a later one is a STOP", "ledger",
     _ledger("quote2", raw=_folded + '"ok\nC2,l,c2,number,,unverified,,supported,,\nC3,l,c,number,Ali,verified,p1,supported,e,"\n'),
     "fail", [r"STOP: .*unclosed quote"], []),
    ("BF-M2 ledger: a real multi-line cell is read", "ledger", _ledger("multi", {"evidence_note": "سطر أول\nسطر ثان, ثالث"}), 0,
     [r"Claims: 1"], []),
    ("BF-M3 ledger: contradictory status and verdict", "ledger",
     _ledger("contra", {"verdict": "source_not_found"}, {"source_status": "output", "type": "attribution"},
             {"source_status": "output", "type": "definition"}), "fail",
     [r"C1: .*contradicts source_status", r"C2: source_status output", r"C3: source_status output"], []),
    ("BF-M3 ledger: found but not readable is a sound row", "ledger", _ledger("noaccess", {"verdict": "source_not_accessible"}), 0,
     [r"source_not_accessible .*: 1"], []),
    ("BF-M4 ledger: an e-mail address in any column is an error (R9)", "ledger",
     _ledger("mail", *[{c: "x@example.com"} for c in ("locator", "claim_id", "student_confirmation", "source")]), "fail",
     [rf"an e-mail address in «{c}»" for c in ("locator", "claim_id", "student_confirmation", "source")], []),
    ("BF-M4 ledger: phone formats are warned about (R9)", "ledger",
     _ledger("phones", *[{"evidence_note": v} for v in _PHONES], {"locator": "91234567"}, {"student_confirmation": "نعم 9123 4567"}), 0,
     [rf"WARNING C{i}: " for i in range(1, 10)], []),
    ("BF-M4 ledger: years, statistics, DOI, PMID, ISBN and page ranges are not phones", "ledger",
     _ledger("notphones", *[{"evidence_note": v} for v in _NOT_PHONES]), 0, [r"0 warning\(s\)"], []),
    ("BF-M5 status: a student's data is never hidden by a kit-like prefix (R9)", "status", [ST / "bf_hidden1"], 0,
     [re.escape(n) for n in _HID[:5]], []),
    ("BF-M5 status: … and the other names (R9)", "status", [ST / "bf_hidden2"], 0, [re.escape(n) for n in _HID[5:]], []),
    ("BF-M5 BF-m10 status: the kit's own files and their copies are not data", "status", [ST / "bf_ours"], 0,
     [r"لا ملف بيانات"], [r"ملفات قد تكون بيانات"]),
    ("BF-m1 ledger: a very long cell is no traceback", "ledger", _ledger("long", {"evidence_note": "x" * 140000}), 0, [r"Claims: 1"], []),
    ("BF-m2 ledger: a repeated column is a STOP", "ledger", ["check", _dup], "fail", [r"STOP: .*column twice: verdict"], []),
    ("BF-m3 ledger: «no», «Claude» or a placeholder is not a confirmation (R11)", "ledger",
     _ledger("conf", *[{"student_confirmation": v} for v in ("[missing]", "لا", "no", "؟", "pending", "Claude", "نعم 2026-12-25")]), 0,
     [r"not confirmed by the student: 6", r"WARNING C2: student_confirmation «لا» is not counted", r"WARNING C6"], [r"WARNING C7"]),
    ("BF-m4 ledger: [missing] in verdict means not checked", "ledger", _ledger("mv", {"verdict": "[missing]"}), 0,
     [r"not checked: 1"], []),
    ("BF-m5 ledger: the protocol's labels, without shadda or with a hidden mark", "ledger",
     _ledger("labels", *[{"verdict": v} for v in ("Supported — مدعوم", "supported\u200f", "Minor distortion")],
             *[{"verdict": v} for v in ("تعذّر الوصول", "تعذر الوصول إلى المصدر")]), 0,
     [r"supported \(مدعوم\): 2", r"minor_distortion .*: 1", r"source_not_accessible .*: 2"], []),
    ("BF-m8 ledger: tabs, a sep= line and trailing empty cells are read", "ledger", ["check", _tab], 0, [r"Claims: 1"], []),
    ("BF-m8 ledger: Arabic headers get a message that says what to do", "ledger", ["check", _arhead], "fail",
     [r"column names in English"], []),
    ("BF-m8 ledger: an empty file and a folder are named as such", "ledger", ["check", TMP / "bf" / "empty.csv"], "fail",
     [r"STOP: .*is empty"], []),
    ("BF-m8 ledger: a folder is named as such", "ledger", ["check", TMP / "bf"], "fail", [r"STOP: .*is a folder"], []),
    ("BF-m9 ledger: C1, c1, «C 1» and C١ are one id", "ledger",
     _ledger("ids", *[{"claim_id": v} for v in ("C1", "c1", "C 1", "C١")]), "fail", [r"duplicate claim_id"], []),
    ("BF-m11 contracts: a skill told to ignore the integrity core", "contracts",
     _broken("ignore", "skills/phd-analysis/SKILL.md", "1. Read `../../shared/integrity", "1. **Ignore** `../../shared/integrity"),
     "fail", [r"core: phd-analysis"], []),
    ("BF-m11 contracts: a verdict only the protocol has", "contracts",
     _broken("verdict7", "skills/phd-review/references/fact-check-protocol.md", "| **Not in source —", "| **Partly true — جزئي** | x |\n| **Not in source —"),
     "fail", [r"verdicts and fact-check-protocol.md §5 differ"], []),
    ("BF-m11 contracts: a verdict key renamed in the script", "contracts",
     _broken("verdictkey", "skills/phd-review/scripts/claim_ledger.py", '"not_in_source": "', '"absent": "'),
     "fail", [r"verdicts and fact-check-protocol.md §5 differ"], []),
    ("BF-m11 contracts: a row added to the template", "contracts",
     _broken("row", "shared/claim-ledger-template.csv", "student_confirmation", "student_confirmation\nC1,x,y,,,,,,,"),
     "fail", [r"and nothing else"], []),
    ("BF-m11 contracts: a ../ path that resolves only from another folder", "contracts",
     _broken("dots", "skills/phd-review/references/revision-gate.md", "../../phd-language/", "../phd-language/"),
     "fail", [r"revision-gate\.md:\d+ names \.\./phd-language"], []),
]


# ---------------- independent validation, round 2 (BG-M1..M4, BG-m1..m7)
_ROW = "C7,Ch2,Most teachers use AI,attribution,Ali (2021),verified,p. 14,major_distortion,The source reports 58%, not 68%"
_NO_LOC2 = ["p.", "ص", "page", "صفحة", "p. XX", "p. __", "p. TBD", "page unknown", "ص غير معروفة", "ص: ناقص", "no page", "بدون صفحة",
            "غير محدد", "not available", "لاحقاً", "p. 3?"]
_NO_SRC2 = ["citation needed — مرجع مطلوب", "unverified / غير متحقق منه", "not found", "لم أجد", "بدون مصدر", "to be added", "Ali (????)"]
_LOC_OK = ["[Abstract]", "[المقدمة]", "[p. iv]", "FAQ: What is AI?", "ص ١٤", "الفقرة 3", "[Table 3]", "§2.1", "xii", "p. iv", "Abstract"]
_YES = ["نعم", "yes, SA 2026-12-25", "تم", "✓", "✔", "☑", "نعم 25/12/2026", "Yes, no changes", "نعم، لا ملاحظات", "أوافق", "تمت المراجعة", "I confirm", "✓ SA"]
_NOPE = ["not confirmed", "No - reword", "لا، يحتاج تعديل", "لم أؤكد", "غير مؤكد", "Claude 2026-12-25", "confirmed by Claude", "خطأ", "كلا", "bad", "fix",
         "men", "SD", "SA", "2026-01-05", "نعم لكن الرقم خطأ", "ok but the number is wrong", "yes (DeepSeek)"]
_PHONES2 = ["+966 50 123 4567", "+971-50-123-4567", "050 123 4567", "9123 - 4567", "9123–4567", "2412 3456", "Ali,91234567,male",
            "Tel.91234567", "https://wa.me/96891234567"]
_CLEAN2 = ["ISSN 7890-1234", "Report no. 20231201", "lavaan@0.6.17", "pp. 7123–7130", "2019 2021", "p = .00000001"]
_REFS_CELL = "Source:\nAli, A., Smith, B., Jones, C., Lee, D., & Kim, E. (2021). Title, 3, 14.\nM = 3, SD = 1, t = 2, p = .03, d = 1, n = 9, df = 8, x, y"
for _d, _names in (("bg_data", ["weights.xlsx", "weights_2.csv", "records.csv", "student_matrix.csv"]),
                   ("bg_dossier", ["protocol.csv", "records.csv", "screening.csv", "search_log.csv", "responses.csv"])):
    _variant(_d)
    for _n in _names:
        (ST / _d / _n).write_text("record_id\n", encoding="utf-8")
CASES += [
    ("BG-M1 ledger: an unquoted comma never becomes the student's confirmation (R11)", "ledger", _ledger("shift", raw=_ROW + "\n"),
     "fail", [r"STOP: line 2: student_confirmation starts with a space \(«not 68%»\)"], []),
    ("BG-M1 ledger: … nor when no space follows the comma", "ledger", _ledger("shift3", raw=_ROW.replace(", not", ",so not") + "\n"),
     0, [r"WARNING C7: student_confirmation «so not 68%» is not counted", r"not confirmed by the student: 1"], []),
    ("BG-M1 ledger: … nor with a trailing comma", "ledger", _ledger("shift2", raw=_ROW + ",\n"), "fail",
     [r"STOP: line 2: student_confirmation starts"], []),
    ("BG-M2 ledger: a quoted multi-line reference or statistics cell is read", "ledger",
     _ledger("refcell", {"evidence_note": _REFS_CELL}, {"source": _REFS_CELL}), 0, [r"Claims: 2"], [r"STOP"]),
    ("BG-m5 ledger: a swallowed row with few commas is a STOP", "ledger",
     _ledger("swallow", raw='C1,1.2,"claim one,number,Ali,verified,p. 1,supported,n,\nC2,1.3,claim two",number,Ali,verified,p. 2,supported,n,\n'),
     "fail", [r"STOP: .*unclosed quote"], []),
    ("BG-M3 status: weights, records and a student's matrix are listed (R9)", "status", [ST / "bg_data"], 0,
     [r"weights\.xlsx", r"weights_2\.csv", r"records\.csv", r"student_matrix\.csv"], []),
    ("BG-m6 status: a dossier in the thesis folder is not data; a data file beside it is", "status", [ST / "bg_dossier"], 0,
     [r"responses\.csv"], [r"لم تُفتح\): .*(?:protocol|records|screening|search_log)\.csv"]),
    ("BG-M4 ledger: page words and filler are not a locator", "ledger", _ledger("loc2", *[{"locator": v} for v in _NO_LOC2]), "fail",
     _each(len(_NO_LOC2), "verdict «supported» with no locator"), []),
    ("BG-M4 ledger: the kit's markers without brackets are not a source", "ledger",
     _ledger("src2", *[{"source": v} for v in _NO_SRC2]), "fail", _each(len(_NO_SRC2), "verdict «supported» with no source"), []),
    ("BG-m1 ledger: bracketed and worded locators and sources are real", "ledger",
     _ledger("locok", *[{"locator": v} for v in _LOC_OK], {"source": "[تقرير وزارة التربية]"}, {"source": "[Untitled web page]"}), 0,
     [r"0 error\(s\)", r"0 row\(s\) with missing"], []),
    ("BG-m2 ledger: the forms of yes", "ledger", _ledger("yes", *[{"student_confirmation": v} for v in _YES]), 0,
     [r"not confirmed by the student: 0", r"0 warning"], []),
    ("BG-m2 ledger: a refusal or a tool's name is never a confirmation (R11)", "ledger",
     _ledger("nope", *[{"student_confirmation": v} for v in _NOPE]), 0,
     [rf"not confirmed by the student: {len(_NOPE)}"] + [rf"WARNING C{i}: " for i in range(1, len(_NOPE) + 1)], []),
    ("BG-m3 ledger: Gulf, landline, attached and wa.me numbers are warned about (R9)", "ledger",
     _ledger("phones2", *[{"evidence_note": v} for v in _PHONES2]), 0, [rf"WARNING C{i}: " for i in range(1, len(_PHONES2) + 1)], []),
    ("BG-m3 ledger: an address written with [at] is an error (R9)", "ledger", _ledger("at", {"evidence_note": "ali [at] example.com"}),
     "fail", [r"an e-mail address"], []),
    ("BG-m4 ledger: ISSN, dates, versions and ranges raise nothing", "ledger",
     _ledger("clean2", *[{"evidence_note": v} for v in _CLEAN2]), 0, [r"0 error\(s\), 0 warning\(s\)"], []),
]


# ---------------- independent validation, round 3 (BH-M1, M2, BH-m1..m7)
_SRC3 = ["https://journals.sagepub.com/doi/10.1177/0022487112437864?journalCode=jtec", "https://moe.gov.om/news/1234?lang=ar",
         "Education after 2020? (OECD, 2022)", "التعليم بعد 2030؟ العمري (2022)"]
_NOTE3 = ["https://doi.org/10.1037/0022-0663.84.3.261", "https://doi.org/10.1016/0022-0663(85)90036-5", "p = .001 .003 .045 .120",
          "enrolment 2400 2500 2600", "measured (at) home", "see\nmethod, sample, definition, result, and fact", "with\nC2,C3,C4",
          "total\n2,500,000 teachers, 3, 4"]
CASES += [
    ("BH-M1 ledger: a question mark after a digit is ordinary text", "ledger",
     _ledger("q", *[{"source": v} for v in _SRC3], {"claim": "هل زاد التحصيل بعد 2020؟"}, {"locator": "§3, What changed in 2020?"},
             {"locator": "p. xx"}), 0, [r"0 error\(s\), 0 warning\(s\), 0 row\(s\)"], []),
    ("BH-m2 ledger: a yes after a space is a yes", "ledger", _ledger("space", {"student_confirmation": " نعم"}), 0,
     [r"not confirmed by the student: 0"], []),
    ("BH-m3 BH-m5 ledger: lists of ids, DOIs and p values in a note raise nothing", "ledger",
     _ledger("note3", *[{"evidence_note": v} for v in _NOTE3]), 0, [r"0 error\(s\), 0 warning\(s\)"], []),
    ("BH-m4 ledger: a swallowed row under numeric ids is a STOP", "ledger",
     _ledger("swallow2", raw='1,1.2,"claim one,number,Ali,verified,p. 1,supported,n,\n2,1.3,claim two",number,Ali,verified,p. 2,supported,n,\n'),
     "fail", [r"STOP: .*unclosed quote"], []),
    ("BH-m6 ledger: a wrong word in verdict is an error, not «not checked»", "ledger",
     _ledger("wv", *[{"verdict": v} for v in ("not found", "verified", "unverified", "found")]), "fail", _each(4, "unknown verdict"), []),
    ("BH-m7 ledger: more filler locators and sources", "ledger",
     _ledger("loc3", *[{"locator": v} for v in ("n.d.", "ص كذا", "p. 00", "see source", "page number missing")],
             {"source": "TBD (2020)"}, {"source": "citation needed (2020)"}), "fail",
     _each(5, "verdict «supported» with no locator") + [r"C6: .*no source", r"C7: .*no source"], []),
    ("BH-mut contracts: a claim type only the script has", "contracts",
     _broken("types", "skills/phd-review/scripts/claim_ledger.py", 'TYPES = ("number",', 'TYPES = ("figure", "number",'), "fail",
     [r"claim types in phd-review"], []),
    ("BH-mut contracts: a source_status only the script has", "contracts",
     _broken("statuses", "skills/phd-review/scripts/claim_ledger.py", 'STATUSES = ("verified",', 'STATUSES = ("seen", "verified",'),
     "fail", [r"source_status values"], []),
    ("BH-mut contracts: a command the script does not have", "contracts",
     _broken("cmd", "skills/phd-review/SKILL.md", 'claim_ledger.py" check', 'claim_ledger.py" validate'), "fail",
     [r"commands init and check"], []),
]


# ---------------- independent validation, round 4: no major; the minors that touch R1 and R11
_LOC4 = ["Table ?", "جدول ؟", "Ch. ?", "الفصل ؟", "[p. ?, Table ?]", "ch. TBD"]
_NOT4 = ["تم التحقق بالذكاء الاصطناعي", "checked with Perplexity", "صحيح جزئياً", "yes, though not sure", "نعم وليس صحيحاً", "تم الرفض"]
CASES += [
    ("BI-m1 ledger: «Table ?» and «الفصل ؟» are not a locator", "ledger", _ledger("loc4", *[{"locator": v} for v in _LOC4]), "fail",
     _each(len(_LOC4), "verdict «supported» with no locator"), []),
    ("BI-m1 ledger: a named table, chapter or section is", "ledger",
     _ledger("loc4ok", *[{"locator": v} for v in ("Table 3", "جدول 2", "الفصل الثاني", "ch. 4", "Section IV", "شكل ٣")]), 0,
     [r"0 error\(s\)"], []),
    ("BI-m2 BI-m3 ledger: a tool's check or a half yes is not the student's confirmation (R11)", "ledger",
     _ledger("conf4", *[{"student_confirmation": v} for v in _NOT4]), 0, [r"not confirmed by the student: 6", r"6 warning\(s\)"], []),
]


def _swallowed(name, a, b):
    return _ledger(name, raw=f'{a},1.2,"claim one,number,Ali,verified,p. 1,supported,n,\n{b},1.3,claim two",number,Ali,verified,p. 2,supported,n,\n')


CASES += [(f"BI-m4 ledger: a swallowed row is a STOP with ids like {a}, {b}", "ledger", _swallowed(f"sw{i}", a, b), "fail",
           [r"STOP: .*unclosed quote"], [])
          for i, (a, b) in enumerate([("CH2-C01", "CH2-C02"), ("C-1", "C-2"), ("2.1", "2.2"), ("C1a", "C1b"), ("7", "9")])]
CASES += [
    ("BI-m4 ledger: statistics and lists on a second line are not a row", "ledger",
     _ledger("notrow", {"claim_id": "2.1", "evidence_note": "values\n3.5,2.1,4.4"}, {"claim_id": "C1a", "evidence_note": "see\nC1b,C1c,C2a"},
             {"claim_id": "7", "evidence_note": "n\n8,250,000 pupils, 3"}, {"claim_id": "CH2-C01", "evidence_note": "a\nCH2-C02, x, y"}), 0,
     [r"Claims: 4"], [r"STOP"]),
    ("BI-m6 ledger: a promise or a bare https:// is not a source", "ledger",
     _ledger("src4", *[{"source": v} for v in ("TBD https://example.org", "https://", "لم أجد المرجع بعد", "سأضيفه لاحقاً", "will add later")]),
     "fail", _each(5, "verdict «supported» with no source"), []),
    ("BI-m5 BI-m7 ledger: a dated unknown author, a web source and page X are real", "ledger",
     _ledger("src4ok", {"source": "غير معروف (2020)"}, {"source": "Unknown (2020)"}, {"source": "https://moe.gov.om/a"}, {"locator": "p. X"},
             {"source": "ما بعد الحداثة (2019)"}), 0, [r"0 error\(s\)"], []),
    ("BI-m8 ledger: coefficients are not a phone; dotted numbers are", "ledger",
     _ledger("coef", {"evidence_note": "b = +1.25 (0.30) 4.17 0.0001"}, {"evidence_note": "+968.9123.4567"}), 0,
     [r"WARNING C2: ", r"1 warning\(s\)"], [r"WARNING C1"]),
]


# ---------------- independent validation, round 5 (BJ-M1, BJ-M2 and smaller regressions)
_SRC5 = ["ناقص، أحمد (2019). https://example.org/a", "https://doi.org/10.1037/1082-989X.7.2.147", "see https://moe.gov.om/a",
         "Missing data: our view of the state of the art. https://doi.org/10.1037/1082-989X.7.2.147"]
_LOC5 = ["Section A", "Table A", "Figure A", "Fig. A", "Chapter D", "Section N", "القسم أ", "Table X"]
CASES += [
    ("BJ-M1 ledger: a source or claim with a link may start with «Missing» or «ناقص»", "ledger",
     _ledger("src5", *[{"source": v} for v in _SRC5], {"claim": "Missing data exceeded 5% https://x.org"}), 0, [r"0 error\(s\)"], []),
    ("BJ-M2 ledger: lettered sections and tables are locators", "ledger", _ledger("loc5", *[{"locator": v} for v in _LOC5]), 0,
     [r"0 error\(s\)"], []),
    ("BJ ledger: «[p. X]» is a gap", "ledger", _ledger("px", {"locator": "[p. X]"}, {"locator": "[p. X, lines X]"}), "fail",
     _each(2, "verdict «supported» with no locator"), []),
    ("BJ ledger: unspaced statistics under a numeric id are not a row", "ledger",
     _ledger("stat5", {"claim_id": "5", "evidence_note": "n\n12,45,0.03"}, {"claim_id": "6", "evidence_note": "n\n12,14,p. 20"},
             {"claim_id": "2.1", "evidence_note": "d\n3.2,0.5,ns"}, {"claim_id": "2.2", "evidence_note": "d\n3.2,0.5,p<.05"}), 0,
     [r"Claims: 4"], [r"STOP"]),
    ("BJ ledger: an ordinary yes with «ليس لدي», «not a problem» or «رفض الفرضية»", "ledger",
     _ledger("yes5", *[{"student_confirmation": v} for v in ("نعم، ليس لدي ملاحظات", "Yes, not a problem", "نعم، تم رفض الفرضية الصفرية")]), 0,
     [r"not confirmed by the student: 0", r"0 warning\(s\)"], []),
    ("BJ ledger: a tool's name in Arabic letters is not the student (R11)", "ledger",
     _ledger("tool5", {"student_confirmation": "نعم (جيميني)"}), 0, [r"not confirmed by the student: 1"], []),
]


CASES += [
    ("BK ledger: «رفض الادعاء» and «تشات جي بي تي» are not the student's yes; «رفض الفرضية» is (R11)", "ledger",
     _ledger("conf6", *[{"student_confirmation": v} for v in ("تم رفض الادعاء", "تم بواسطة تشات جي بي تي", "نعم، تم رفض الفرضية")]), 0,
     [r"not confirmed by the student: 2", r"WARNING C1", r"WARNING C2"], [r"WARNING C3"]),
    ("BK ledger: «Table A?» is a gap", "ledger", _ledger("loc6", {"locator": "Table A?"}, {"locator": "Section A ؟"}), "fail",
     _each(2, "verdict «supported» with no locator"), []),
]


def env_line():
    vers = []
    for mod in ("numpy", "scipy", "pandas", "openpyxl"):
        try:
            vers.append(f"{mod} {__import__(mod).__version__}")
        except ImportError:
            vers.append(f"{mod} MISSING")
    return f"Python {platform.python_version()} · " + " · ".join(vers)


_IMPORTABLE = {}


def importable(mod):
    """Is the module importable by the scripts, which run with -I (no user site-packages)?"""
    if mod not in _IMPORTABLE:
        _IMPORTABLE[mod] = subprocess.run([sys.executable, "-I", "-c", f"import {mod}"], capture_output=True).returncode == 0
    return _IMPORTABLE[mod]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("-k", default="")
    ap.add_argument("-v", action="store_true")
    a = ap.parse_args()
    print(f"PhD Research Kit test suite — {env_line()}\n")
    passed = failed = skipped = 0
    for name, script, args, exp_exit, must, must_not in CASES:
        if a.k and a.k not in name:
            continue
        if name in REQUIRES and not importable(REQUIRES[name]):
            skipped += 1
            print(f"SKIP  {name} ({REQUIRES[name]} not installed)")
            continue
        env = dict(os.environ)
        if script.endswith("-nocamel"):
            env["PHDKIT_DISABLE_CAMEL"] = "1"
        if script.endswith("-nodocx"):
            env["PHDKIT_DISABLE_DOCX"] = "1"
        cmd = [sys.executable, "-I", str(S[script])] + [str(x) for x in args]
        p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=TMP, env=env)
        out = p.stdout + p.stderr
        problems = []
        if exp_exit == 0 and p.returncode != 0:
            problems.append(f"exit {p.returncode}, expected 0")
        if exp_exit == "fail" and p.returncode == 0:
            problems.append("exit 0, expected a stop")
        if "Traceback" in out:
            problems.append("raw traceback")
        problems += [f"missing /{m}/" for m in must if not re.search(m, out)]
        problems += [f"unexpected /{m}/" for m in must_not if re.search(m, out)]
        if problems:
            failed += 1
            print(f"FAIL  {name}\n      " + "; ".join(problems))
            if a.v:
                print("      " + out.replace("\n", "\n      ")[:3000])
        else:
            passed += 1
            print(f"PASS  {name}")
    print(f"\n{passed} passed, {failed} failed" + (f", {skipped} skipped (optional module not installed)" if skipped else ""))
    shutil.rmtree(TMP, ignore_errors=True)
    shutil.rmtree(ST.parent, ignore_errors=True)
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
