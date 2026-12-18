"""Draw the landing page's share image (site/assets/share-card.jpg, 1200x630).

    pip install pillow fonttools brotli        # Pillow must be built with libraqm for Arabic shaping
    python tools/make_share_image.py           # writes site/assets/share-card.jpg

The card carries no version number, so it stays true from release to release. Fonts are the site's own Tajawal
woff2 files, converted in memory. If the card's file name changes, change og:image in site/index.html and the list
in site/deploy/verify.sh, and the new name makes WhatsApp and LinkedIn fetch it again instead of a cached copy.
"""
import io, sys
from pathlib import Path
from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFont, ImageFilter, features

ROOT = Path(__file__).resolve().parent.parent
FONTS = ROOT / "site" / "assets" / "fonts"
OUT = ROOT / "site" / "assets" / "share-card.jpg"
if not features.check("raqm"):
    sys.exit("Pillow was built without libraqm: Arabic letters would not join. Install a Pillow wheel with raqm.")
_cache = {}
def _font(script, w, s):
    key = (script, w)
    if key not in _cache:
        t = TTFont(FONTS / f"tajawal-{script}-{w}-normal.woff2"); t.flavor = None
        buf = io.BytesIO(); t.save(buf); _cache[key] = buf.getvalue()
    return ImageFont.truetype(io.BytesIO(_cache[key]), s, layout_engine=ImageFont.Layout.RAQM)
def ar(w, s): return _font("arabic", w, s)
def la(w, s): return _font("latin", w, s)
W, H = 1200, 630
RTL = dict(direction='rtl', language='ar')

# background: diagonal teal gradient
img = Image.new('RGB', (W, H))
a, b = (4, 44, 52), (0, 140, 166)
px = img.load()
for y in range(H):
    for x in range(W):
        t = min(1, max(0, (x * 0.55 + (H - y) * 0.45) / (W * 0.55 + H * 0.45)))
        px[x, y] = tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))
# soft rings for depth
glow = Image.new('L', (W, H), 0); g = ImageDraw.Draw(glow)
for r, v in ((520, 38), (380, 30), (250, 24)):
    g.ellipse((W - 140 - r, -120 - r, W - 140 + r, -120 + r), outline=v, width=3)
    g.ellipse((60 - r, H + 60 - r, 60 + r, H + 60 + r), outline=v, width=3)
img = Image.composite(Image.new('RGB', (W, H), (255, 255, 255)), img, glow.filter(ImageFilter.GaussianBlur(1)))
d = ImageDraw.Draw(img)

def centered(text, font, y, fill, rtl=True):
    kw = RTL if rtl else {}
    w = d.textlength(text, font=font, **kw)
    d.text(((W - w) / 2, y), text, font=font, fill=fill, **kw)

centered('لطلبة الماجستير والدكتوراه', ar(500, 30), 78, (178, 236, 245))
centered('حزمة الباحث', ar(900, 118), 118, (255, 255, 255))

# mixed line: Arabic + "Claude"
s_ar, f_ar, f_la = 'تسع مهارات بحثية مجانية تُضاف إلى ', ar(500, 36), la(700, 36)
w1 = d.textlength(s_ar, font=f_ar, **RTL); w2 = d.textlength('Claude', font=f_la)
x0 = (W - (w1 + w2)) / 2; y = 282
d.text((x0 + w2, y), s_ar, font=f_ar, fill=(235, 250, 252), **RTL)
d.text((x0, y + 2), 'Claude', font=f_la, fill=(255, 255, 255))

# stage chips, right to left, two rows
stages = ['اختيار الموضوع', 'الدراسات السابقة', 'المنهجية', 'التحليل', 'الكتابة',
          'التدقيق اللغوي', 'النقد والتحقق', 'إدارة المشروع', 'المناقشة والنشر']
fc = ar(500, 25)
rows = [stages[:5], stages[5:]]
yy = 362
for row in rows:
    ws = [d.textlength(s, font=fc, **RTL) + 40 for s in row]
    total = sum(ws) + 14 * (len(row) - 1)
    x = (W + total) / 2
    for s, w in zip(row, ws):
        d.rounded_rectangle((x - w, yy, x, yy + 48), radius=24, fill=(255, 255, 255), outline=None)
        d.text((x - w / 2, yy + 24), s, font=fc, fill=(4, 72, 84), anchor='mm', **RTL)
        x -= w + 14
    yy += 62

# footer
d.line((90, 520, W - 90, 520), fill=(120, 200, 214), width=1)
ff = ar(500, 26)
t = 'مجانية ومفتوحة المصدر، بالعربية والإنجليزية'
d.text((W - 90 - d.textlength(t, font=ff, **RTL), 545), t, font=ff, fill=(220, 245, 249), **RTL)
d.text((90, 545), 'bahith.bassamailab.xyz', font=la(700, 28), fill=(255, 255, 255))
out = Path(sys.argv[1]) if len(sys.argv) > 1 else OUT
img.save(out, 'JPEG', quality=88, optimize=True, progressive=True)
print(f'{out}: {out.stat().st_size // 1024} KB')
