import sys, asyncio
from playwright.async_api import async_playwright
from pathlib import Path
import os
# Use the system Chrome when present (it has the Arabic shaping used for the PDF); otherwise Playwright's Chromium.
CHROME = {"executable_path": "/usr/bin/google-chrome"} if os.path.exists("/usr/bin/google-chrome") else {}
src = Path(sys.argv[1]).resolve(); out = sys.argv[2]
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(**CHROME, args=["--allow-file-access-from-files"])
        pg = await b.new_page()
        msgs = []
        pg.on("console", lambda m: msgs.append(m.text))
        pg.on("pageerror", lambda e: msgs.append("PAGEERROR " + str(e)))
        await pg.goto(src.as_uri())
        await pg.wait_for_function("window.__pagedDone === true", timeout=120000)
        n = await pg.evaluate("document.querySelectorAll('.pagedjs_page').length")
        await pg.pdf(path=out, prefer_css_page_size=True, print_background=True, margin={"top":"0","right":"0","bottom":"0","left":"0"})
        print("pages:", n)
        for m in msgs[:15]: print("console:", m[:200])
        await b.close()
asyncio.run(main())
