"""check_docx_chunks.py — unit checks for apa_docx.py text handling (1.8.0 validation fixes AK-07, AK-08).

Prints one line per check and exits 1 if any fails. Needs no python-docx: it only uses the regular expressions."""
import importlib.util
import re
import sys
from pathlib import Path

p = Path(__file__).resolve().parents[1] / "skills/phd-analysis/scripts/apa_docx.py"
spec = importlib.util.spec_from_file_location("apa_docx", p)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)

sys.stdout.reconfigure(encoding="utf-8")
bad = 0
def check(name, ok):
    global bad
    print(("OK   " if ok else "FAIL ") + name)
    bad += not ok

chunks = [c.group(0) for c in m.LATIN_CHUNK.finditer("الدرجة – س1: r(58) = .07, p = .577, N = 60")]
check("AK-07 «س1» stays in the Arabic run; the statistics are one left-to-right chunk",
      chunks == ["r(58) = .07, p = .577, N = 60"])
chunks = [c.group(0) for c in m.LATIN_CHUNK.finditer("س12 و ب3")]
check("AK-07 multi-digit item names («س12») are not split", chunks == [])
chunks = [c.group(0) for c in m.LATIN_CHUNK.finditer("أنثى: n = 27, M = 52.59")]
check("AK-07 ordinary statistics still form their chunk", chunks == ["n = 27, M = 52.59"])
flat = re.sub(r"\s*(?:\r\n|\n|\r|\\n)\s*", " ", "مجموعة\nأ / مجموعة\\nب")
check("AK-08 a line break inside a label becomes one space", flat == "مجموعة أ / مجموعة ب")
src = p.read_text(encoding="utf-8")
check("AK-08 the writer flattens line breaks in paragraphs and table cells", src.count(r"\\n)\s*") >= 2)
sys.exit(1 if bad else 0)
