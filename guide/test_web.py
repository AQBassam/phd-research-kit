import asyncio
from pathlib import Path
import os
# Use the system Chrome when present (it has the Arabic shaping used for the PDF); otherwise Playwright's Chromium.
CHROME = {"executable_path": "/usr/bin/google-chrome"} if os.path.exists("/usr/bin/google-chrome") else {}
from playwright.async_api import async_playwright
U = Path("guide-web.html").resolve().as_uri()
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(**CHROME)
        ctx = await b.new_context(offline=True, viewport={"width": 1366, "height": 860})
        pg = await ctx.new_page(); errs = []; reqs = []
        pg.on("pageerror", lambda e: errs.append(str(e))); pg.on("console", lambda m: m.type == "error" and errs.append(m.text))
        pg.on("request", lambda r: (not r.url.startswith(("file:", "data:"))) and reqs.append(r.url))
        await pg.goto(U); await pg.wait_for_timeout(800)
        fonts = await pg.evaluate("document.fonts.check('16px Tajawal') && [...document.fonts].filter(f=>f.status=='loaded').length")
        print("loaded font faces:", fonts)
        await pg.screenshot(path="w1.png")
        await pg.click('a[href="#ch6"]'); await pg.wait_for_timeout(900); await pg.screenshot(path="w2.png")
        await pg.fill("#q", "الاستبانه"); await pg.wait_for_timeout(300)
        print("search:", await pg.inner_text(".results .count"))
        await pg.screenshot(path="w3.png")
        await pg.click("#themeBtn"); await pg.fill("#q", ""); await pg.click('a[href="#ch7"]'); await pg.wait_for_timeout(900); await pg.screenshot(path="w4.png")
        m = await b.new_context(offline=True, viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
        mp = await m.new_page(); mp.on("pageerror", lambda e: errs.append(str(e)))
        await mp.goto(U); await mp.wait_for_timeout(600); await mp.screenshot(path="m1.png")
        await mp.click("#menuBtn"); await mp.wait_for_timeout(400); await mp.screenshot(path="m2.png")
        await mp.click('a[href="#ch4"]')  # the stage table, on a phone; await mp.wait_for_timeout(900); await mp.screenshot(path="m3.png")
        ow = await mp.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
        print("mobile horizontal overflow px:", ow)
        print("errors:", errs, "network requests:", reqs)
        parts = await pg.evaluate("document.querySelectorAll('section.part').length")
        chaps = await pg.evaluate("document.querySelectorAll('section.chapter').length")
        tocp = await pg.evaluate("document.querySelectorAll('.toc li.part').length")
        print("parts:", parts, "chapters:", chaps, "toc part headings:", tocp)
        await b.close()
        # 1.8.0: the two-part structure, and the checks above as assertions
        assert (parts, chaps, tocp) == (2, 15, 2), (parts, chaps, tocp)
        assert not errs and not reqs and ow <= 0, (errs, reqs, ow)
asyncio.run(main())
