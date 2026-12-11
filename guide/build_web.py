import base64, re
from pathlib import Path
src = Path("index.html").read_text(encoding="utf-8")
# 1.8.0: two parts («ابدأ من هنا» = chapters 1–5, «المرجع الكامل» = chapters 6–15), in document order
blocks = re.findall(r'(<section class="(?:part|chapter)" id="(?:part\d|ch\d+)">.*?</section>)', src, re.S)
assert sum(b.startswith('<section class="chapter"') for b in blocks) == 15, "expected 15 chapters"
assert sum(b.startswith('<section class="part"') for b in blocks) == 2, "expected 2 parts"
assert blocks[0].startswith('<section class="part" id="part1"') and blocks[6].startswith('<section class="part" id="part2"')
VERSION = re.search(r'<div class="ver">الإصدار ([\d.]+)</div>', src).group(1)
STATS = re.search(r'<div class="stats">(.*?)</div>\s*<div class="foot">', src, re.S).group(1)
DATE = re.search(r'<div class="foot">.*?<span>(\d+ \S+ \d{4})</span></div>', src, re.S).group(1)
body = "\n".join(blocks)
body = re.sub(r"(<table.*?</table>)", r'<div class="tbl">\1</div>', body, flags=re.S)
body = body.replace('style="margin:0"', '')
toc = re.findall(r'<li class="(ch|sub|part)"><a href="#([^"]+)">(?:<span class="n">(\d+)</span>)?<span class="ttl">([^<]+)</span></a></li>', src)
assert sum(k == "ch" for k, *_ in toc) == 15 and sum(k == "part" for k, *_ in toc) == 2
nav = "\n".join(
    f'<li class="{k}"><a href="#{h}">' + (f'<span class="n">{n}</span>' if n else "") + f'<span>{t}</span></a></li>'
    for k, h, n, t in toc)
def b64(f): return base64.b64encode(Path("fonts", f).read_bytes()).decode()
AR = "U+0600-06FF, U+0750-077F, U+FB50-FDFF, U+FE70-FEFF, U+200C-200F"
LA = "U+0000-00FF, U+2000-206F, U+2190-21FF, U+2212"
faces = []
for w in (300, 400, 500, 700, 800, 900):
    faces.append(f'@font-face{{font-family:"Tajawal";font-weight:{w};font-display:swap;src:url(data:font/woff2;base64,{b64(f"tajawal-arabic-{w}-normal.woff2")}) format("woff2");unicode-range:{AR}}}')
for w in (400, 500, 700, 800):
    faces.append(f'@font-face{{font-family:"Tajawal";font-weight:{w};font-display:swap;src:url(data:font/woff2;base64,{b64(f"tajawal-latin-{w}-normal.woff2")}) format("woff2");unicode-range:{LA}}}')
for w in (400, 600):
    faces.append(f'@font-face{{font-family:"Mono";font-weight:{w};font-display:swap;src:url(data:font/woff2;base64,{b64(f"jetbrains-mono-latin-{w}-normal.woff2")}) format("woff2")}}')
css = "\n".join(faces) + "\n" + Path("web.css").read_text(encoding="utf-8")
js = Path("web.js").read_text(encoding="utf-8")
ICON = {
 "menu": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"><path d="M4 7h16M4 12h16M4 17h16"/></svg>',
 "theme": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8z"/></svg>',
 "search": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"><circle cx="11" cy="11" r="7"/><path d="M20 20l-3.5-3.5"/></svg>',
 "up": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"><path d="M12 19V5M5 12l7-7 7 7"/></svg>',
}
html = f'''<!DOCTYPE html>
<html lang="ar" dir="rtl" data-theme="light">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light dark">
<title>دليل تشغيل حزمة الباحث لطلبة الدراسات العليا — الإصدار {VERSION}</title>
<style>{css}</style>
</head>
<body>
<header class="topbar">
  <button class="iconbtn" id="menuBtn" type="button" aria-label="المحتويات">{ICON["menu"]}</button>
  <div class="brand">دليل تشغيل حزمة الباحث<small>الإصدار {VERSION}</small></div>
  <button class="iconbtn" id="themeBtn" type="button" aria-label="الوضع الليلي">{ICON["theme"]}</button>
</header>
<div class="progress"></div>
<nav class="nav" aria-label="المحتويات">
  <div class="search">{ICON["search"]}<input id="q" type="search" placeholder="ابحث في الدليل…  ( / )" autocomplete="off"></div>
  <div class="results"></div>
  <ol class="toc">{nav}</ol>
  <div class="navfoot">يعمل هذا الدليل دون اتصال بالإنترنت: الخطوط والتنسيق والبرمجة كلها داخل هذا الملف.<br>الإصدار {VERSION} · {DATE}<br>إعداد: بسام بن عبدالله أبو قصيدة<br><a href="https://bassamailab.xyz">bassamailab.xyz</a></div>
</nav>
<div class="scrim"></div>
<main><div class="wrap">
<header class="hero"><div class="ring"></div>
  <div class="eyebrow">دليل التشغيل · لطلبة الماجستير والدكتوراه</div>
  <h1>حزمة الباحث لطلبة الدراسات العليا</h1>
  <p>مهارات Claude التي ترافقك من اختيار الموضوع حتى المناقشة والنشر، بالعربية والإنجليزية، بضوابط نزاهة بحثية وحماية لبيانات المشاركين.</p>
  <span class="ver">الإصدار {VERSION}</span>
  <div class="stats">
    {STATS}
  </div>
  <div class="meta">إعداد: بسام بن عبدالله أبو قصيدة · <a href="https://bassamailab.xyz" style="color:#fff">bassamailab.xyz</a> · {DATE} · لمن هذا الدليل: للطالب الذي سيستخدم الحزمة، وللمشرف أو المدرّب الذي سيقدّمها لطلابه. <b>الجزء الأول</b> (الفصول 1–5) يكفيك للعمل، و<b>الجزء الثاني</b> مرجع كامل.</div>
</header>
{body}
<div class="closing"><b>اكتب رسالتك أنت، بأدوات تحترم نزاهتها</b>حزمة الباحث لطلبة الدراسات العليا · الإصدار {VERSION} · ترخيص MIT<br>إعداد: بسام بن عبدالله أبو قصيدة · <a href="https://bassamailab.xyz">bassamailab.xyz</a></div>
</div></main>
<button class="totop" type="button" aria-label="إلى الأعلى">{ICON["up"]}</button>
<script>{js}</script>
</body>
</html>'''
out = Path("guide-web.html"); out.write_text(html, encoding="utf-8")
print(len(html)//1024, "KB;", "external refs:", re.findall(r'(?:src|href)="(https?:[^"]+)"', html))
