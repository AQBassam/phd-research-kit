#!/usr/bin/env python3
"""thesis_status.py — «أين أنا في رسالتي؟» Where am I in my thesis, and what do I do now?

Reads the student's thesis folder and reports:
  1. the current stage (one of the kit's eight), with the evidence it used;
  2. what is missing for that stage;
  3. the next step, the skill that does it, and one sentence to copy into Claude.

Signals, all read-only:
  - thesis-profile.md: its fields, research questions, design and the chapter status table;
  - a literature dossier (a folder with protocol.csv and records.csv): its readiness gate, from lit_dossier.py;
  - files that look like data (.sav, .xlsx, .csv …): by NAME only. This script never opens them (R9).

It never guesses: when the signals are missing or contradict each other it says it cannot tell, and asks one
question. It writes nothing unless --save is given (thesis-status.md in the folder).

  python3 thesis_status.py "/path/to/my-thesis"            # Arabic (default)
  python3 thesis_status.py "/path/to/my-thesis" --lang en
  python3 thesis_status.py "/path/to/my-thesis" --save
"""
import argparse
import importlib.util
import re
import sys
from datetime import date
from pathlib import Path

for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass

VERSION = "1.14.1"
HERE = Path(__file__).resolve().parent
DATA_EXT = {".sav", ".zsav", ".xlsx", ".xls", ".csv", ".tsv", ".dta", ".rds", ".rdata", ".sas7bdat", ".ods", ".por"}
# Whole names only. A prefix would hide a student's data («effects_survey_students.sav») and with it the
# de-identification reminder (R9). A copy or version suffix is allowed; statistics formats never are.
# «weights», «records», «extraction» or «…_matrix» may be a student's own data, so they are listed: a needless reminder is
# better than a hidden data file.
KIT_OUTPUTS = re.compile(
    r"^(?:copy of )?(?:thesis_plan|thesis[_-]status|dossier|(?:my_)?effects|effects_input|meta_(?:analysis|results)|"
    r"codebook|asreview_(?:input|export)|for_asreview|(?:evidence_)?paperqa|references|refs|ref_exists|ref_check|verify|"
    r"manifest|disagreements|screening_log|(?:library|references|refs)_matrix|claim[_-]ledger(?:[_-]template)?|سجل[ _-]الادعاءات)"
    r"(?:[ _-]?(?:v|ch|chapter|r)?[ _-]?\d{1,2}| ?\(\d{1,2}\)| - copy|[ _-]final)?\.(?:csv|tsv|xlsx|xls|ods)$", re.I)
DOSSIER_FILES = {f"{n}.csv" for n in (  # only inside a dossier; a dossier may be the thesis folder itself
    "protocol", "concepts", "known_studies", "search_log", "records", "screening", "verify", "matrix", "appraisal", "instruments",
    "effects_input", "effects", "gaps", "handoff", "evidence_paperqa", "prioritisation_stop")}

STAGES = {
    1: ("ملف التعريف والموضوع", "Thesis profile and topic"),
    2: ("الدراسات السابقة", "Literature review"),
    3: ("المنهجية والأخلاقيات", "Methodology and ethics"),
    4: ("جمع البيانات", "Data collection"),
    5: ("التحليل", "Analysis"),
    6: ("الصياغة", "Writing"),
    7: ("النقد والتدقيق", "Review and checks"),
    8: ("المناقشة والنشر", "Viva and publication"),
}
CHAPTER_KEYS = {
    "intro": ("introduction", "المقدمة", "مقدمة"),
    "lit": ("literature", "الأدبيات", "الدراسات السابقة", "الإطار النظري"),
    "method": ("method", "المنهجية", "الطريقة والإجراءات", "منهجية"),
    "results": ("results", "findings", "النتائج"),
    "discussion": ("discussion", "المناقشة", "مناقشة", "conclusion", "الخاتمة"),
}
CH_NAMES = {"intro": ("المقدمة", "introduction"), "lit": ("الأدبيات", "literature review"),
            "method": ("المنهجية", "methodology"), "results": ("النتائج", "results"),
            "discussion": ("المناقشة", "discussion")}
STATE_NAMES = {"none": ("لم يبدأ", "not started"), "doing": ("قيد العمل", "in progress"), "done": ("منجز", "done")}
DONE_WORDS = ("done", "complete", "final", "approved", "submitted", "منجز", "مكتمل", "نهائي", "معتمد", "انتهى", "تم")
NOT_DONE = ("not", "incomplete", "unfinished", "partial", "draft", "pending", "ongoing", "progress", "yet", "لم", "لا ",
            "غير", "ليس", "مسودة", "جزئ", "قيد", "بعد", "ناقص")
NOT_STARTED = ("not started", "لم يبدأ", "لم أبدأ", "لم تبدأ", "")
SUBMITTED = ("submitted", "مسلّم", "مسلم", "سُلّم", "سلمت", "تم التسليم")


def T(ar, en):
    return ar if LANG == "ar" else en


def chn(key):
    return T(*CH_NAMES[key])


# ---------------------------------------------------------------- reading the folder

def read_profile(folder):
    p = folder / "thesis-profile.md"
    if not p.exists():
        cands = sorted(folder.glob("*profile*.md")) + sorted(folder.glob("*تعريف*.md"))
        if not cands:
            return None
        p = cands[0]
    text = p.read_text(encoding="utf-8", errors="replace")
    fields = {}
    fm = re.match(r"﻿?---\s*\n(.*?)\n---", text, re.S)
    for line in (fm.group(1) if fm else "").splitlines():
        m = re.match(r"\s*([A-Za-z_]+)\s*:\s*(\"[^\"]*\"|'[^']*'|[^#]*)", line)
        if m:
            fields[m.group(1)] = m.group(2).strip().strip("\"'").strip()
    body = text[fm.end():] if fm else text

    def section(name_re):
        m = re.search(r"^##\s*[^\n]*(?:" + name_re + r")[^\n]*\n(.*?)(?=^##\s|\Z)", body, re.S | re.M | re.I)
        return m.group(1) if m else ""

    rq = [ln for ln in section(r"Research question|أسئلة البحث|سؤال").splitlines()
          if re.sub(r"^\s*(\d+[.)]|[-*])\s*", "", ln).strip()]
    design = {}
    for ln in section(r"Design|التصميم").splitlines():
        m = re.match(r"\s*[-*]\s*([^:—]+?)\s*(?:—[^:]*)?:\s*(.*)", ln)
        if m:
            design[m.group(1).strip().lower()] = m.group(2).strip()
    chapters = {}
    for ln in section(r"Chapters|الفصول").splitlines():
        cells = [c.strip() for c in ln.strip().strip("|").split("|")]
        if len(cells) < 3 or set(cells[0]) <= set("-: ") or cells[1].lower() in ("chapter", "الفصل"):
            continue
        name, status = cells[1], cells[2].lower()
        for key, words in CHAPTER_KEYS.items():
            if key not in chapters and any(w in name.lower() for w in words):
                chapters[key] = status
                break
    return {"path": p, "fields": fields, "rq": rq, "design": design, "chapters": chapters}


def chapter_state(status):
    if status is None:
        return None
    s = status.strip().lower()
    if s in NOT_STARTED:
        return "none"
    # AK-01: negations and drafts are never «done» («not done», «incomplete», «لم يتم بعد», «مسودة تمهيدية»)
    if any(w in s for w in NOT_DONE):
        return "doing"
    words = set(re.findall(r"\w+", s))
    if words & set(DONE_WORDS) or "تم التسليم" in s or "completed" in words:
        return "done"
    return "doing"


def find_dossier(folder):
    for p in [folder, *sorted(x for x in folder.iterdir() if x.is_dir()),
              *sorted(y for x in folder.iterdir() if x.is_dir() for y in x.iterdir() if y.is_dir())]:
        if (p / "protocol.csv").exists() and (p / "records.csv").exists():
            return p
    return None


def dossier_verdict(d):
    path = HERE.parent.parent / "phd-literature" / "scripts" / "lit_dossier.py"
    spec = importlib.util.spec_from_file_location("lit_dossier", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    res = mod.readiness(str(d))
    v, fails = mod.verdict(res)
    return v, [f"{r['id']} {r['criterion_ar'] if LANG == 'ar' else r['criterion']}" for r in fails]


def data_like_files(folder, dossier):
    """Names only. Never opened (R9)."""
    out = []
    dirs = [folder] + [x for x in folder.iterdir() if x.is_dir() and x != dossier and not x.name.startswith(".")]
    for d in dirs:
        for f in sorted(d.iterdir()):
            if d == dossier and f.name in DOSSIER_FILES:
                continue
            if f.is_file() and f.suffix.lower() in DATA_EXT and not KIT_OUTPUTS.match(f.name):
                out.append(f.relative_to(folder).as_posix())
    return out


# ---------------------------------------------------------------- deciding the stage

NEXT = {
    1: ("phd-scoping", "«ساعدني في إعداد ملف تعريف أطروحتي»", "\"help me set up my thesis profile\""),
    2: ("phd-literature", "«أريد مراجعة شاملة للدراسات السابقة حتى أكون جاهزاً للمنهجية»",
        "\"I want a full literature review so that I am ready for methodology\""),
    3: ("phd-design", "«ساعدني في اختيار المنهج وحساب حجم العينة»", "\"help me choose the method and the sample size\""),
    4: ("phd-analysis", "«اشرح لي خطوات نزع الهوية من ملف Excel قبل التحليل» (لا ترفع الملف الأصلي)",
        "\"explain the steps to de-identify my Excel file before the analysis\" (do not attach the original file)"),
    5: ("phd-analysis", "«حلّل البيانات وفق أسئلة البحث»، ثم «اكتب فصل النتائج»",
        "\"analyze my data by research question\", then \"write my results chapter\""),
    6: ("phd-writing", "«اكتب فصل مناقشة النتائج من نتائجي وهذه الدراسات»",
        "\"write my discussion chapter from these results\""),
    7: ("phd-review", "«فحص ما قبل التسليم»", "\"pre-submission integrity check\""),
    8: ("phd-dissemination", "«جهّزني للمناقشة»", "\"prepare me for my viva\""),
}


def decide(folder):
    """Return (stage | None, evidence, missing, question)."""
    ev, miss = [], []
    prof = read_profile(folder)
    if prof is None:
        miss.append(T("ملف تعريف الأطروحة thesis-profile.md غير موجود في المجلد",
                      "thesis-profile.md is not in the folder"))
        return 1, ev, miss, None
    f = prof["fields"]
    ev.append(T(f"ملف التعريف: {prof['path'].name}", f"Profile: {prof['path'].name}"))
    if not f.get("title") or not f.get("field"):
        miss.append(T("عنوان الأطروحة أو التخصص فارغ في ملف التعريف", "the title or field is empty in the profile"))
    if not prof["rq"]:
        miss.append(T("لا أسئلة بحث في ملف التعريف", "no research questions in the profile"))
    if miss:
        return 1, ev, miss, None

    ch = {k: chapter_state(prof["chapters"].get(k)) for k in CHAPTER_KEYS}
    if all(v is None for v in ch.values()):
        return None, ev, miss, T("لم أجد جدول الفصول في ملف التعريف. أيّ الفصول أنجزتَ حتى الآن؟",
                                 "I found no chapter table in the profile. Which chapters have you finished?")
    ev.append(T("حالة الفصول: ", "Chapters: ") + T("، ", ", ").join(
        f"{chn(k)}: {T(*STATE_NAMES[v])}" for k, v in ch.items() if v is not None))

    # contradictions: a later chapter finished while an earlier core chapter has not started
    order = ["lit", "method", "results", "discussion"]
    for i, later in enumerate(order):
        for earlier in order[:i]:
            if ch[later] == "done" and ch[earlier] == "none":
                return None, ev, miss, T(
                    f"ملف التعريف يقول إن فصل «{chn(later)}» منجز وفصل «{chn(earlier)}» لم يبدأ. أيّهما الصحيح؟",
                    f"The profile says the {chn(later)} chapter is done but the {chn(earlier)} chapter has not "
                    "started. Which is right?")

    status_all = " ".join(prof["chapters"].values()).lower()
    if ch["discussion"] == "done" and any(w in status_all for w in SUBMITTED):
        ev.append(T("الفصول مسلّمة", "chapters submitted"))
        return 8, ev, miss, None

    dossier = find_dossier(folder)
    lit_ready = ch["lit"] == "done"
    if dossier:
        v, fails = dossier_verdict(dossier)
        ev.append(T(f"ملف الأدبيات: {dossier.name} — {v}", f"Literature dossier: {dossier.name}: {v}"))
        lit_ready = lit_ready or v == "READY"
        if v != "READY" and ch["method"] in (None, "none"):
            miss.extend(fails[:3])
    if not lit_ready:
        if not dossier:
            miss.append(T("لا ملف أدبيات (مجلد فيه protocol.csv وrecords.csv)، وفصل الأدبيات غير منجز",
                          "no literature dossier (a folder with protocol.csv and records.csv), and the "
                          "literature chapter is not done"))
        return 2, ev, miss, None

    d = prof["design"]
    design_empty = not any(v for v in d.values())
    ethics = f.get("ethics_ai_processing", "unknown")
    if ch["method"] != "done":
        if design_empty:
            miss.append(T("قسم التصميم في ملف التعريف فارغ (المنهج، العينة، الأدوات، التحليل)",
                          "the Design section of the profile is empty"))
        if ch["method"] in (None, "none", "doing"):
            miss.append(T("فصل المنهجية غير منجز", "the methodology chapter is not done"))
        return 3, ev, miss, None

    data = data_like_files(folder, dossier)
    deid = f.get("data_deidentified", "unknown")
    if data:
        ev.append(T("ملفات قد تكون بيانات (بالاسم فقط، لم تُفتح): ", "Files that may be data (names only, not "
                    "opened): ") + T("، ", ", ").join(data[:5]))
    if ch["results"] in (None, "none") and not data:
        miss.append(T("لا ملف بيانات في المجلد بعد: اجمع البيانات في الميدان",
                      "no data file in the folder yet: collect the data in the field"))
        return 4, ev, miss, None
    if ch["results"] != "done" and deid != "yes":
        miss.append(T(f"data_deidentified = {deid} في ملف التعريف: انزع الهوية قبل أي تحليل، أو اتبع المسار المحلي",
                      f"data_deidentified = {deid} in the profile: de-identify before any analysis, or use the "
                      "local route"))
        if ethics != "yes":
            miss.append(T(f"ethics_ai_processing = {ethics}: تأكد أن الموافقة الأخلاقية تسمح بمعالجة البيانات بأدوات "
                          "الذكاء الاصطناعي", f"ethics_ai_processing = {ethics}: check that the ethics approval "
                          "covers processing data with AI tools"))
        return 4, ev, miss, None
    if ch["results"] != "done":
        miss.append(T("فصل النتائج غير منجز", "the results chapter is not done"))
        return 5, ev, miss, None
    if ch["discussion"] != "done" or ch["intro"] in ("none", "doing"):
        if ch["discussion"] != "done":
            miss.append(T("فصل المناقشة غير منجز", "the discussion chapter is not done"))
        if ch["intro"] in ("none", "doing"):
            miss.append(T("المقدمة غير منجزة", "the introduction is not done"))
        return 6, ev, miss, None
    if not (folder / "ai-use-log.md").exists():
        miss.append(T("سجل استخدام الذكاء الاصطناعي ai-use-log.md غير موجود؛ منه يُكتب بيان الإفصاح",
                      "ai-use-log.md is missing; the disclosure statement is written from it"))
    return 7, ev, miss, None


# ---------------------------------------------------------------- report

def report(folder):
    stage, ev, miss, question = decide(folder)
    lines = [T(f"# أين أنا في رسالتي؟ — {folder.name} — {date.today().isoformat()}",
               f"# Where am I in my thesis? {folder.name} ({date.today().isoformat()})"), ""]
    if stage is None:
        lines += [T("لا أستطيع تحديد المرحلة من الملفات.", "I cannot tell the stage from the files."), ""]
        if ev:
            lines += [T("ما وجدته:", "What I found:")] + [f"- {e}" for e in ev] + [""]
        lines += [T("سؤال واحد: ", "One question: ") + question]
        return "\n".join(lines), None
    ar_name, en_name = STAGES[stage]
    lines.append(T(f"**المرحلة {stage} من 8: {ar_name}**", f"**Stage {stage} of 8: {en_name}**"))
    lines += ["", T("ما بنيتُ عليه:", "Evidence:")] + ([f"- {e}" for e in ev] or ["- —"])
    lines += ["", T("ما ينقص هذه المرحلة:", "Missing for this stage:")] + (
        [f"- {m}" for m in miss] or [T("- لا شيء ظاهر في الملفات", "- nothing visible in the files")])
    skill, s_ar, s_en = NEXT[stage]
    if stage == 4 and not any("data_deidentified" in m for m in miss):
        lines += ["", T("الخطوة التالية: اجمع البيانات في الميدان (خارج الحزمة)، ثم احفظ الملف في مجلد الرسالة.",
                        "Next step: collect the data in the field (outside the kit), then save the file in the "
                        "thesis folder.")]
        lines += [T(f"وبعدها المهارة {skill}، واكتب لـ Claude: {s_ar}", f"Then the {skill} skill; write to "
                    f"Claude: {s_en}")]
    else:
        lines += ["", T(f"الخطوة التالية: المهارة {skill}. انسخ إلى Claude:", f"Next step: the {skill} skill. "
                        "Copy into Claude:"), T(s_ar, s_en)]
    if stage == 7:
        lines += [T("ثم للغة: «دقّق لغوياً» (phd-language).", "Then for language: \"proofread\" (phd-language).")]
    dl = (read_profile(folder) or {}).get("fields", {}).get("deadline", "")
    m = re.match(r"(\d{4})-(\d{2})-(\d{2})$", dl)
    try:  # AK-02: an impossible date (2027-13-45, 2027-02-30) is reported, not a traceback
        days = (date(*map(int, m.groups())) - date.today()).days if m else None
    except ValueError:
        days = None
        lines += ["", T(f"الموعد النهائي في ملف التعريف ({dl}) ليس تاريخاً صحيحاً؛ صحّحه بالصيغة YYYY-MM-DD.",
                        f"The deadline in the profile ({dl}) is not a valid date; fix it as YYYY-MM-DD.")]
    if days is not None and days < 0:  # AK-06: a passed deadline is said plainly, never «-345 days left»
        lines += ["", T(f"الموعد النهائي {dl} مضى قبل {-days} يوماً؛ راجع موعدك الجديد مع مشرفك وحدّثه في ملف التعريف.",
                        f"The deadline {dl} passed {-days} days ago; agree a new date with your supervisor and update "
                        "the profile.")]
    elif days is not None:
        lines += ["", T(f"الموعد النهائي {dl}: بقي {days} يوماً. للخطة: «ابنِ خطة إنجاز الأطروحة حتى الموعد النهائي» "
                        "(phd-planning).", f"Deadline {dl}: {days} days left. For a plan: \"plan my thesis timeline\" "
                        "(phd-planning).")]
    lines += ["", T("هذا اقتراح من الملفات لا حكم؛ أنت ومشرفك تقرران.",
                    "This is a suggestion from the files, not a verdict; you and your supervisor decide.")]
    return "\n".join(lines), stage


def main():
    global LANG
    ap = argparse.ArgumentParser(description="Where am I in my thesis, and what do I do now? (read-only)")
    ap.add_argument("folder", help="the thesis folder (with thesis-profile.md)")
    ap.add_argument("--lang", choices=["ar", "en"], default="ar")
    ap.add_argument("--save", action="store_true", help="also write thesis-status.md in the folder")
    ap.add_argument("--version", action="version", version=VERSION)
    a = ap.parse_args()
    LANG = a.lang
    folder = Path(a.folder)
    if not folder.is_dir():
        print(T(f"STOP: المجلد غير موجود: {folder}", f"STOP: folder not found: {folder}"), file=sys.stderr)
        sys.exit(2)
    text, stage = report(folder)
    print(text)
    if a.save:
        out = folder / "thesis-status.md"
        try:  # AK-05: a read-only file or folder gives a STOP, not a traceback
            out.write_text(text + "\n", encoding="utf-8")
        except OSError as e:
            print(T(f"STOP: تعذّر حفظ {out}: {e.strerror or e}", f"STOP: could not save {out}: {e.strerror or e}"),
                  file=sys.stderr)
            sys.exit(2)
        print("\n" + T(f"حُفظ في {out}", f"Saved to {out}"))
    sys.exit(0)


LANG = "ar"
if __name__ == "__main__":
    main()
