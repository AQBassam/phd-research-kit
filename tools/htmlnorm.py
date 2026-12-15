"""Small HTML helpers shared by the docs build and its tests (standard library only)."""
import html
import re
from html.parser import HTMLParser

VOID = {"br", "img", "hr", "meta", "link", "input", "source", "wbr", "col", "area", "base", "embed", "param", "track"}


class _Tokens(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out = []

    def handle_starttag(self, tag, attrs):
        self.out.append(("<", tag, tuple(sorted((k, v or "") for k, v in attrs))))

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)

    def handle_endtag(self, tag):
        if tag not in VOID:
            self.out.append((">", tag))

    def handle_data(self, data):
        t = re.sub(r"\s+", " ", data)
        if t.strip():
            if self.out and self.out[-1][0] == "t":
                self.out[-1] = ("t", self.out[-1][1] + t)
            else:
                self.out.append(("t", t))


def tokens(fragment):
    """Structure and text of an HTML fragment, ignoring whitespace-only differences and entity spelling."""
    p = _Tokens()
    p.feed(fragment)
    p.close()
    return [(t[0], t[1].strip()) if t[0] == "t" else t for t in p.out]


def same(a, b):
    return tokens(a) == tokens(b)


def top_level(fragment):
    """Split an HTML fragment into its top-level nodes, returned as raw source strings (text nodes included)."""
    out, depth, start, pos = [], 0, None, 0
    for m in re.finditer(r"<!--.*?-->|<(/?)([a-zA-Z][a-zA-Z0-9]*)\b[^>]*?(/?)>", fragment, re.S):
        if m.group(0).startswith("<!--"):
            continue
        closing, tag, selfclose = m.group(1), m.group(2).lower(), m.group(3)
        if depth == 0 and not closing:
            gap = fragment[pos:m.start()]
            if gap.strip():
                out.append(gap)
            start = m.start()
        if closing:
            depth -= 1
            if depth == 0:
                out.append(fragment[start:m.end()])
                pos = m.end()
        elif tag in VOID or selfclose:
            if depth == 0:
                out.append(fragment[start:m.end()])
                pos = m.end()
        else:
            depth += 1
    tail = fragment[pos:]
    if tail.strip():
        out.append(tail)
    return out


def text(fragment):
    """Plain text of an HTML fragment (for search snippets and llms files)."""
    t = re.sub(r"<[^>]+>", " ", fragment)
    return re.sub(r"\s+", " ", html.unescape(t)).strip()
