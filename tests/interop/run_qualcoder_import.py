"""run_qualcoder_import.py — interoperability check, run by hand (not by run_all.py); MIT, written for the kit.

Run QualCoder's own REFI-QDA codebook import (refi.RefiImport, unmodified) on a .qdc written by the kit.
Only the GUI helpers (file dialog, message box, Qt designer forms) are stubbed; the parsing and database
writes are QualCoder's code. Nothing of QualCoder (LGPL-3.0) is copied or bundled: QualCoder is cloned separately and imported at run time.
Setup (2026-12-11): git clone https://github.com/ccbogel/QualCoder (4.0, commit a8d324f3); python -m venv v; v/bin/pip install PyQt6
Usage: QT_QPA_PLATFORM=offscreen PYTHONIOENCODING=utf-8 v/bin/python run_qualcoder_import.py QualCoder/src file.qdc"""
import sqlite3, sys, types, importlib, builtins
src, qdc = sys.argv[1], sys.argv[2]
sys.path.insert(0, src)
builtins._ = lambda s: s
helpers = types.ModuleType("qualcoder.helpers")
class Message:
    def __init__(self, app, title, text, icon=None): self.text = text
    def exec(self): print("QualCoder message:", self.text)
helpers.Message = Message
helpers.select_file_to_open = lambda app, title, filt: qdc
helpers.select_file_to_save = lambda *a, **k: ""
helpers.project_name_for_filenames = lambda *a, **k: "p"
sys.modules["qualcoder.helpers"] = helpers
for mod, cls in (("qualcoder.GUI.ui_dialog_refi_export_endings", "Ui_Dialog_refi_export_line_endings"),
                 ("qualcoder.GUI.ui_dialog_colour_selector", "Ui_Dialog_colour_selector")):
    m = types.ModuleType(mod); setattr(m, cls, type(cls, (), {})); sys.modules[mod] = m
from PyQt6 import QtWidgets
qapp = QtWidgets.QApplication.instance() or QtWidgets.QApplication(["x", "-platform", "offscreen"])
refi = importlib.import_module("qualcoder.refi")
conn = sqlite3.connect(":memory:")
conn.execute("CREATE TABLE code_cat (catid integer primary key, name text, owner text, date text, memo text, supercatid integer, unique(name))")
conn.execute("CREATE TABLE code_name (cid integer primary key, name text, memo text, catid integer, owner text,date text, color text, supercid integer, unique(name))")
app = types.SimpleNamespace(conn=conn, project_events=None)
te = types.SimpleNamespace(append=lambda s: print("log:", s))
refi.RefiImport(app, te, "qdc")
print("== code_cat (QualCoder categories)")
for r in conn.execute("select catid, name, memo from code_cat order by catid"): print(r)
print("== code_name (QualCoder codes) with their category")
for r in conn.execute("select n.name, c.name, n.color, substr(n.memo,1,60) from code_name n left join code_cat c on n.catid=c.catid order by n.cid"): print(r)
