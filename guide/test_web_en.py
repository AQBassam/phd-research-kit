"""Opens the English offline guide (guide-web-en.html, from build_web.py --lang en) with the network disabled.

Checks: left to right; 2 parts and 15 chapters with the Arabic guide's ids; no script errors or network requests;
the instant search finds a skill card, a glossary term from its English and from its Arabic, and nothing for nonsense;
the copy buttons read "Copy" and say "Copied"; the language link opens the Arabic guide at the chapter in view;
no sideways scrolling on a phone; the print button prints and the menus are hidden in print.
"""
import asyncio
import os
import re
from pathlib import Path

from playwright.async_api import async_playwright

CHROME = {"executable_path": "/usr/bin/google-chrome"} if os.path.exists("/usr/bin/google-chrome") else {}
U = Path("guide-web-en.html").resolve().as_uri()
AR_IDS = re.findall(r'<section class="(?:part|chapter)" id="([^"]+)"', Path("index.html").read_text(encoding="utf-8"))


async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(**CHROME)
        ctx = await b.new_context(offline=True, viewport={"width": 1366, "height": 860})
        pg = await ctx.new_page(); errs = []; reqs = []
        pg.on("pageerror", lambda e: errs.append(str(e))); pg.on("console", lambda m: m.type == "error" and errs.append(m.text))
        pg.on("request", lambda r: (not r.url.startswith(("file:", "data:"))) and reqs.append(r.url))
        await pg.goto(U); await pg.wait_for_timeout(800)
        await pg.screenshot(path="e1.png")
        shape = await pg.evaluate("""[document.documentElement.lang, getComputedStyle(document.body).direction,
            document.querySelectorAll('section.part').length, document.querySelectorAll('section.chapter').length,
            [...document.querySelectorAll('section.part, section.chapter')].map(s => s.id)]""")

        async def first_hit(q):
            await pg.fill("#q", q); await pg.wait_for_timeout(250)
            return await pg.evaluate("(document.querySelector('.results a') || {}).getAttribute ? document.querySelector('.results a').getAttribute('href') : null")
        hits = {q: await first_hit(q) for q in ("proofread", "sample size", "effect size", "فاصل الثقة", "snowballing")}
        await pg.fill("#q", "zzqx nowordlikethis"); await pg.wait_for_timeout(250); nothing = await pg.inner_text(".results .count")
        await pg.fill("#q", "")
        await pg.click("#p-phd-language .pcopy"); await pg.wait_for_timeout(200)
        copied = await pg.inner_text("#p-phd-language .pcopy")
        first_copy = await pg.evaluate("(document.querySelector('pre .copy') || {}).textContent")
        # the contents link scrolls smoothly; once it has arrived, a click on the language link (held here, since the
        # page is offline) must carry chapter 8
        await pg.click('.toc a[href="#ch8"]'); await pg.wait_for_timeout(1800)
        lang = await pg.evaluate("""(() => { const a = document.getElementById('langLink');
            a.addEventListener('click', e => e.preventDefault(), { once: true }); a.click();
            return [a.getAttribute('hreflang'), a.href]; })()""")
        await pg.evaluate("window.__printed = 0; window.print = () => { window.__printed++ }; null")
        await pg.click("#printBtn"); printed = await pg.evaluate("window.__printed")
        await pg.emulate_media(media="print")
        hidden = await pg.evaluate("['.topbar', '.nav', '.printbtn'].every(s => [...document.querySelectorAll(s)].every(e => getComputedStyle(e).display == 'none'))")

        m = await b.new_context(offline=True, viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
        mp = await m.new_page(); mp.on("pageerror", lambda e: errs.append(str(e)))
        await mp.goto(U); await mp.wait_for_timeout(600); await mp.screenshot(path="e2.png")
        await mp.click("#menuBtn"); await mp.wait_for_timeout(400); await mp.screenshot(path="e3.png")
        await mp.click('.toc a[href="#ch4"]'); await mp.wait_for_timeout(900); await mp.screenshot(path="e4.png")
        ow = await mp.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
        await b.close()

    print("lang, direction, parts, chapters:", shape[:4])
    print("instant search, first result:", hits, "| no match:", nothing)
    print("copy buttons:", first_copy, "->", copied, "| language link at chapter 8:", lang)
    print("print calls:", printed, "menus hidden in print:", hidden, "| phone overflow px:", ow)
    print("errors:", errs, "network requests:", reqs)
    assert shape[:4] == ["en", "ltr", 2, 15], shape[:4]
    assert shape[4] == AR_IDS, (shape[4], AR_IDS)
    assert hits == {"proofread": "#p-phd-language", "sample size": "#p-phd-design", "effect size": "#g-effect-size",
                    "فاصل الثقة": "#g-confidence-interval-ci", "snowballing": "#g-snowballing"}, hits
    assert nothing.startswith("No results"), nothing
    assert first_copy == "Copy" and copied == "Copied", (first_copy, copied)
    assert lang[0] == "ar" and lang[1].endswith("/guide/#ch8"), lang
    assert printed == 1 and hidden and ow <= 0, (printed, hidden, ow)
    assert not errs and not reqs, (errs, reqs)


asyncio.run(main())
