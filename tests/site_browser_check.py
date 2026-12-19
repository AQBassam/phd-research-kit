"""Open the built site (dist/site) in Chromium: the landing page on a computer and a phone, and the guide's way back.

    python tests/site_browser_check.py dist/site     # needs playwright + chromium; writes site-*.png beside it

Checks: no script errors; no outside requests; every image loads; no sideways scrolling on a phone; the stage table
shows its column names on a computer and a label in every cell on a phone; the guide's «صفحة الحزمة» link leads
back to the landing page.
"""
import asyncio
import functools
import http.server
import sys
import threading
from pathlib import Path

from playwright.async_api import async_playwright

SITE = Path(sys.argv[1] if len(sys.argv) > 1 else "dist/site").resolve()
OUT = SITE.parent

# Served over http on this machine, as nginx serves it: file:// pages cannot load fonts (CORS) and a folder link such
# as the guide's "../" would open the browser's own file listing instead of index.html.
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass
SERVER = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(SITE)))
threading.Thread(target=SERVER.serve_forever, daemon=True).start()
BASE = f"http://127.0.0.1:{SERVER.server_address[1]}/"


async def main():
    errs, reqs = [], []
    async with async_playwright() as p:
        b = await p.chromium.launch()

        async def page(**ctx):
            c = await b.new_context(**ctx)

            async def only_local(route):  # anything outside the site is recorded and refused
                if route.request.url.startswith(BASE):
                    await route.continue_()
                else:
                    reqs.append(route.request.url); await route.abort()
            await c.route("**/*", only_local)
            pg = await c.new_page()
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.on("console", lambda m: m.type == "error" and errs.append(m.text))
            return pg

        home = BASE
        pc = await page(viewport={"width": 1366, "height": 900})
        await pc.goto(home); await pc.wait_for_timeout(500)
        # the install drawings load lazily; ask for them now and wait, so "broken" means broken, not "not yet needed"
        await pc.evaluate("Promise.all([...document.images].map(i => { i.loading = 'eager'; return i.decode().catch(() => null); }))")
        await pc.screenshot(path=str(OUT / "site-desktop.png"), full_page=True)
        heads = await pc.evaluate("[...document.querySelectorAll('table.stages thead th')].map(t => t.offsetHeight > 0 && t.innerText.trim())")
        broken = await pc.evaluate("[...document.images].filter(i => !(i.complete && i.naturalWidth > 0)).map(i => i.src)")
        # the navigator (no script): opening a stage shows its line (skill, guide link, next stage) in that row only
        await pc.goto(home + "#stage-3"); await pc.wait_for_timeout(300)
        nav = await pc.evaluate("[...document.querySelectorAll('table.stages .go')].filter(g => g.offsetHeight > 0).map(g => g.closest('tr').id)")
        await pc.locator("#stages").screenshot(path=str(OUT / "site-navigator.png"))
        await pc.click("#stage-3 .go .next"); await pc.wait_for_timeout(300)
        nav_next = await pc.evaluate("[location.hash, [...document.querySelectorAll('table.stages .go')].filter(g => g.offsetHeight > 0).map(g => g.closest('tr').id)]")
        await pc.click("#install details.path:nth-of-type(2) summary"); await pc.wait_for_timeout(200)
        await pc.locator("#install").screenshot(path=str(OUT / "site-install.png"))
        # the guide: the way back to the landing page
        await pc.goto(BASE + "guide/"); await pc.wait_for_timeout(400)
        await pc.click("#homeLink"); await pc.wait_for_timeout(400)
        back = pc.url
        # the English guide (/guide/en/): its fonts come from /guide/fonts/, and its language link opens the Arabic
        # guide at the same chapter
        await pc.goto(BASE + "guide/en/"); await pc.wait_for_timeout(700)
        # bring chapter 4 into view once the fonts have settled (a jump to #ch4 on arrival can land short of it when
        # the text above grows as the fonts load)
        await pc.evaluate("document.getElementById('ch4').scrollIntoView({ behavior: 'instant' })"); await pc.wait_for_timeout(300)
        gen = await pc.evaluate("""[document.documentElement.lang, document.documentElement.dir,
            [...document.fonts].filter(f => f.status == 'loaded').length, document.querySelectorAll('section.chapter').length]""")
        await pc.click("#langLink"); await pc.wait_for_timeout(500)
        gen_to = await pc.evaluate("[location.pathname, location.hash, document.documentElement.lang]")

        ph = await page(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
        await ph.goto(home); await ph.wait_for_timeout(500)
        await ph.screenshot(path=str(OUT / "site-phone.png"), full_page=True)
        ow = await ph.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
        labels = await ph.evaluate("[...document.querySelectorAll('table.stages tbody .lbl')].filter(l => l.offsetHeight > 0).length")
        # every cell of a stage spans the row on a phone: the prompt and the result read across, not a word a line
        narrow = await ph.evaluate("""(() => { const t = document.querySelector('table.stages');
            return [...t.querySelectorAll('tbody th, tbody td')].filter(c => c.offsetWidth < t.offsetWidth * 0.75)
                .map(c => c.innerText.trim().slice(0, 30)); })()""")
        # the English page (/en/): same sheet, left to right; no sideways scrolling on a phone, and the navigator
        await ph.goto(home + "en/#stage-6"); await ph.wait_for_timeout(500)
        await ph.screenshot(path=str(OUT / "site-en-phone.png"), full_page=True)
        en = await ph.evaluate("""[document.documentElement.scrollWidth - document.documentElement.clientWidth,
            getComputedStyle(document.body).direction,
            [...document.querySelectorAll('table.stages .go')].filter(g => g.offsetHeight > 0).map(g => g.closest('tr').id),
            [...document.images].filter(i => i.loading !== 'lazy' && !(i.complete && i.naturalWidth > 0)).map(i => i.src),
            // on overflow, the elements that stick out (tag.class and width), to say what to fix
            [...document.querySelectorAll('body *')].filter(e => { const r = e.getBoundingClientRect();
                return r.width && (r.right > innerWidth + 1 || r.left < -1); }).slice(0, 8)
                .map(e => e.tagName.toLowerCase() + '.' + e.className + ' ' + Math.round(e.getBoundingClientRect().width))]""")
        await pc.goto(home + "en/"); await pc.wait_for_timeout(500)
        await pc.screenshot(path=str(OUT / "site-en-desktop.png"), full_page=True)
        await pc.click("nav.nav a.lang"); await pc.wait_for_timeout(300)
        to_ar = await pc.evaluate("[location.pathname, document.documentElement.lang]")
        await b.close()

    print("stage table headers:", heads)
    print("broken images:", broken, "| phone sideways overflow px:", ow, "| phone cell labels shown:", labels)
    print("phone stage cells narrower than the table:", narrow)
    print("guide home link went to:", back)
    print("English guide (lang, dir, fonts loaded, chapters):", gen, "| its language link went to:", gen_to)
    print("navigator: open line at #stage-3:", nav, "| after «المرحلة التالية»:", nav_next)
    print("English page (phone overflow, direction, open line at #stage-6, broken images):", en, "| its language link:", to_ar)
    print("errors:", errs, "| outside requests:", reqs)
    assert len(heads) == 3 and all(heads), heads
    assert not broken and ow <= 0 and labels == 24, (broken, ow, labels)
    assert not narrow, narrow
    assert back in (BASE, BASE + "index.html"), back
    assert gen[:2] == ["en", "ltr"] and gen[2] > 0 and gen[3] == 15, gen
    assert gen_to == ["/guide/", "#ch4", "ar"], gen_to
    assert nav == ["stage-3"] and nav_next == ["#stage-4", ["stage-4"]], (nav, nav_next)
    assert en[0] <= 0 and en[1] == "ltr" and en[2] == ["stage-6"] and not en[3], en
    assert to_ar == ["/", "ar"], to_ar
    assert not errs and not reqs, (errs, reqs)


asyncio.run(main())
SERVER.shutdown()
