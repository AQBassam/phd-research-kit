#!/usr/bin/env python3
"""unit_fetcher.py — checks of lit_search.Fetcher that need a fake network (no internet used).

F-01: saving responses twice into the same folder must keep every earlier response replayable
      (1.5.0 numbered files by the size of the index and could overwrite another request's file).
Soft mode: a network failure raises Unreachable and is saved, so it replays as the same failure.
"""
import json
import sys
import tempfile
import urllib.error
from pathlib import Path
for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "skills" / "phd-literature" / "scripts"))
import lit_search as ls  # noqa: E402

ls.time.sleep = lambda s: None
ANSWERS = {"a": {"v": "A"}, "b": {"v": "B"}, "c": {"v": "C"}}


class FakeResp:
    def __init__(self, data):
        self.data = data

    def read(self):
        return json.dumps(self.data).encode()

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def fake_urlopen(req, timeout=None):
    q = req.full_url.split("q=")[1].split("&")[0]
    if q == "down":
        raise urllib.error.URLError("simulated outage")
    return FakeResp(ANSWERS[q])


ls.urllib.request.urlopen = fake_urlopen
d = Path(tempfile.mkdtemp())
f1 = ls.Fetcher(save=d)
f1.get("https://x.test/api", {"q": "a"})
f1.get("https://x.test/api", {"q": "b"})
f2 = ls.Fetcher(save=d, soft=True)          # second run into the same folder
f2.get("https://x.test/api", {"q": "a"})    # the same request again
f2.get("https://x.test/api", {"q": "c"})    # a new request
try:
    f2.get("https://x.test/api", {"q": "down"})
    print("FAIL: no Unreachable in soft mode")
except ls.Unreachable:
    print("soft mode: network failure raised Unreachable")
rep = ls.Fetcher(fixtures=d, soft=True)
got = {q: rep.get("https://x.test/api", {"q": q})["v"] for q in "abc"}
print("replayed:", got)
try:
    rep.get("https://x.test/api", {"q": "down"})
    print("FAIL: outage not replayed")
except ls.Unreachable:
    print("replay: the saved outage is replayed as UNREACHABLE")
ok = got == {"a": "A", "b": "B", "c": "C"}
print("F-01 OK: every saved response replays as itself" if ok else "F-01 FAIL: a saved response was overwritten")
sys.exit(0 if ok else 1)
