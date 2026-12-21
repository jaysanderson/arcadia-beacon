import asyncio, json
from cdp import session
async def f(page, ctx):
    await page.set_viewport_size({"width":1600,"height":1000})
    reqs=[]
    page.on("request", lambda r: reqs.append((r.method,r.url)) if r.method!="GET" else None)
    await page.goto("https://jay-dev-1114535.domo.com/datasources/dd030e1c-8d54-4a79-86fa-13dd899df6f3/details/overview", wait_until="domcontentloaded"); await page.wait_for_timeout(5000)
    await page.mouse.click(1514,30); await page.wait_for_timeout(1500)
    await page.get_by_text("Request certification").click(); await page.wait_for_timeout(2000)
    await page.get_by_placeholder("Select a process").click(); await page.wait_for_timeout(1000)
    await page.get_by_text("Marketing",exact=True).last.click(); await page.wait_for_timeout(2000)
    await page.mouse.click(1338,764); await page.wait_for_timeout(3000)
    await page.mouse.click(1033,650); await page.wait_for_timeout(3500)
    await page.screenshot(path="c12.png")
asyncio.run(session(f))
