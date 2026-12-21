import asyncio, sys, json
from cdp import session
pid=sys.argv[1]; out=sys.argv[2]; w=int(sys.argv[3]) if len(sys.argv)>3 else 1440
async def f(page, ctx):
    await page.set_viewport_size({"width":w,"height":2300})
    await page.goto(f"https://jay-dev-1114535.domo.com/page/{pid}", wait_until="domcontentloaded")
    await page.wait_for_timeout(9000)
    await page.screenshot(path=out, full_page=True)
asyncio.run(session(f))
