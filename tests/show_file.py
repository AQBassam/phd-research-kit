#!/usr/bin/env python3
"""show_file.py — prints a text file the test suite wrote, so a case can check what is inside it."""
import sys
for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass
with open(sys.argv[1], encoding="utf-8-sig") as f:
    print(f.read())
