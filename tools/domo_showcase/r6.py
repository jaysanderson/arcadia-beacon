import asyncio, json
from cdp import session
async def f(page, ctx):
    await page.set_viewport_size({"width":1600,"height":1000})
    await page.goto("https://jay-dev-1114535.domo.com/page/-1", wait_until="domcontentloaded"); await page.wait_for_timeout(2000)
    print(await page.evaluate("async()=>(await fetch('/api/content/v1/reportschedules/790621925',{method:'DELETE'})).status"))
    await page.goto("https://jay-dev-1114535.domo.com/page/1925145299", wait_until="domcontentloaded"); await page.wait_for_timeout(6000)
    await page.mouse.click(1531,32); await page.wait_for_timeout(1500)
    await page.get_by_text("Schedule as Report").click(); await page.wait_for_timeout(3000)
    sub=page.locator("input").first
    await page.get_by_label("Email subject").fill("Beacon - Executive summary: daily marketing intelligence report") if False else None
    await page.mouse.click(800,255); await page.keyboard.press("Meta+a"); await page.keyboard.type("Beacon - Executive summary: daily marketing intelligence report")
    await page.mouse.click(1080,835); await page.wait_for_timeout(3500)
    await page.screenshot(path="r3.png")
    print(await page.evaluate("async()=>JSON.stringify(await (await fetch('/api/content/v1/reports')).json()).slice(0,600)"))
asyncio.run(session(f))
