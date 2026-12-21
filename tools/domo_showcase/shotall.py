import asyncio, json
from cdp import session
st=json.load(open("state.json"))["pages"]
async def f(page, ctx):
    await page.set_viewport_size({"width":1920,"height":1800})
    for i,(n,pid) in enumerate(st.items()):
        await page.goto(f"https://jay-dev-1114535.domo.com/page/{pid}", wait_until="domcontentloaded")
        await page.wait_for_timeout(9000)
        await page.screenshot(path=f"p{i}.png")
asyncio.run(session(f))
