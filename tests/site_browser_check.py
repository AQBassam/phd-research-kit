"""Open the built site (dist/site) in Chromium: the landing page on a computer and a phone, and the guide's way back.

    python tests/site_browser_check.py dist/site     # needs playwright + chromium; writes site-*.png beside it

Checks: no script errors; no outside requests; every image loads; no sideways scrolling on a phone; the stage table
shows its column names on a computer and a label in every cell on a phone; the guide's «صفحة الحزمة» link leads
back to the landing page.
"""
import asyncio
import sys
from pathlib import Path

from playwright.async_api import async_playwright

SITE = Path(sys.argv[1] if len(sys.argv) > 1 else "dist/site").resolve()
OUT = SITE.parent


async def main():
    errs, reqs = [], []
    async with async_playwright() as p:
        b = await p.chromium.launch()

        async def page(**ctx):
            c = await b.new_context(offline=True, **ctx)
            pg = await c.new_page()
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.on("console", lambda m: m.type == "error" and errs.append(m.text))
            pg.on("request", lambda r: (not r.url.startswith(("file:", "data:"))) and reqs.append(r.url))
            return pg

        home = (SITE / "index.html").as_uri()
        pc = await page(viewport={"width": 1366, "height": 900})
        await pc.goto(home); await pc.wait_for_timeout(500)
        # the install drawings load lazily; ask for them now and wait, so "broken" means broken, not "not yet needed"
        await pc.evaluate("Promise.all([...document.images].map(i => { i.loading = 'eager'; return i.decode().catch(() => null); }))")
        await pc.screenshot(path=str(OUT / "site-desktop.png"), full_page=True)
        heads = await pc.evaluate("[...document.querySelectorAll('table.stages thead th')].map(t => t.offsetHeight > 0 && t.innerText.trim())")
        broken = await pc.evaluate("[...document.images].filter(i => !(i.complete && i.naturalWidth > 0)).map(i => i.src)")
        await pc.click("#install details.path:nth-of-type(2) summary"); await pc.wait_for_timeout(200)
        await pc.locator("#install").screenshot(path=str(OUT / "site-install.png"))
        # the guide: the way back to the landing page
        await pc.goto((SITE / "guide" / "index.html").as_uri()); await pc.wait_for_timeout(400)
        await pc.click("#homeLink"); await pc.wait_for_timeout(400)
        back = pc.url

        ph = await page(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
        await ph.goto(home); await ph.wait_for_timeout(500)
        await ph.screenshot(path=str(OUT / "site-phone.png"), full_page=True)
        ow = await ph.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
        labels = await ph.evaluate("[...document.querySelectorAll('table.stages tbody .lbl')].filter(l => l.offsetHeight > 0).length")
        await b.close()

    print("stage table headers:", heads)
    print("broken images:", broken, "| phone sideways overflow px:", ow, "| phone cell labels shown:", labels)
    print("guide home link went to:", back)
    print("errors:", errs, "| outside requests:", reqs)
    assert len(heads) == 3 and all(heads), heads
    assert not broken and ow <= 0 and labels == 24, (broken, ow, labels)
    assert back.rstrip("/").endswith(("site/index.html", "site")), back
    assert not errs and not reqs, (errs, reqs)


asyncio.run(main())
