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
        # Phase 2: the upgrade hub, the prompt cards and the instant search (skill cards first, every word must match)
        async def first_hit(q):
            await pg.fill("#q", q); await pg.wait_for_timeout(250)
            return await pg.evaluate("(document.querySelector('.results a') || {}).getAttribute ? document.querySelector('.results a').getAttribute('href') : null")
        hits = {q: await first_hit(q) for q in ("proofread", "التدقيق اللغوي", "صحح الأخطاء", "حجم العينة", "sample size", "update", "تحديث الحزمة", "predatory journal", "فاصل الثقة", "snowballing")}
        await pg.fill("#q", "zzqx كلمةلاتوجد"); await pg.wait_for_timeout(250); nothing = await pg.inner_text(".results .count")
        print("instant search, first result:", hits, "| no match:", nothing)
        await pg.fill("#q", "")
        hub = await pg.evaluate("[!!document.getElementById('update'), document.querySelectorAll('.pcard').length, document.querySelectorAll('.pcopy').length, document.querySelectorAll('.toc li.top').length]")
        await pg.click("#p-phd-language .pcopy"); await pg.wait_for_timeout(200)
        copied = await pg.inner_text("#p-phd-language .pcopy")
        await pg.locator("#update").screenshot(path="w5-hub.png"); await pg.locator("#prompts").screenshot(path="w6-prompts.png")
        print("hub, cards, copy buttons, top contents entries:", hub, "| copy button after click:", copied)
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
        # 1.9.0: "حفظ كـ PDF / طباعة" calls window.print() and the print stylesheet hides the menus
        await pg.evaluate("window.__printed = 0; window.print = () => { window.__printed++ }; null")  # a bare function would be called by evaluate
        prints = await pg.evaluate("document.querySelectorAll('.js-print').length")
        await pg.click("#printBtn"); printed = await pg.evaluate("window.__printed")
        await pg.emulate_media(media="print")
        hidden = await pg.evaluate("['.topbar', '.nav', '.printbtn'].every(s => [...document.querySelectorAll(s)].every(e => getComputedStyle(e).display == 'none'))")
        # the theme was switched to dark above: print must still come out on white paper with dark text
        paper = await pg.evaluate("[getComputedStyle(document.body).backgroundColor, getComputedStyle(document.body).color, document.documentElement.getAttribute('data-theme')]")
        print("print colours (background, text, theme):", paper)
        await pg.pdf(path="print-test.pdf", format="A4", print_background=True)  # what "Save as PDF" gives
        print("print buttons:", prints, "window.print calls:", printed, "menus hidden in print:", hidden)
        await b.close()
        # 1.8.0: the two-part structure, and the checks above as assertions
        assert (parts, chaps, tocp) == (2, 15, 2), (parts, chaps, tocp)
        assert not errs and not reqs and ow <= 0, (errs, reqs, ow)
        assert (prints, printed, hidden) == (2, 1, True), (prints, printed, hidden)
        assert hits == {"proofread": "#p-phd-language", "التدقيق اللغوي": "#p-phd-language", "صحح الأخطاء": "#p-phd-language",
                        "حجم العينة": "#p-phd-design", "sample size": "#p-phd-design", "update": "#p-phd-planning",
                        "تحديث الحزمة": "#p-phd-planning", "predatory journal": "#p-phd-dissemination",
                        "فاصل الثقة": "#g-confidence-interval-ci", "snowballing": "#g-snowballing"}, hits
        assert nothing.startswith("لا نتائج"), nothing
        assert hub == [True, 9, 18, 2] and copied == "تم النسخ", (hub, copied)
        assert paper[0] in ("rgb(255, 255, 255)", "rgba(0, 0, 0, 0)") and paper[1] != "rgb(255, 255, 255)", paper
asyncio.run(main())
