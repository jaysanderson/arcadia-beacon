import asyncio, json
from cdp import session
async def f(page, ctx):
    await page.set_viewport_size({"width":1600,"height":1000})
    await page.goto("https://jay-dev-1114535.domo.com/admin/certifiedcontent/certified-cards", wait_until="domcontentloaded"); await page.wait_for_timeout(4000)
    await page.get_by_text("Certified DataSets",exact=True).click(); await page.wait_for_timeout(3500)
    await page.get_by_text("EDIT TO ENABLE").nth(2).click(); await page.wait_for_timeout(2500)
    await page.get_by_text("ADD APPROVER STEP").click(); await page.wait_for_timeout(1500)
    await page.get_by_placeholder("Person, group, or placeholder description").click()
    await page.keyboard.type("Jay"); await page.wait_for_timeout(2500)
    await page.get_by_text("Jay Sanderson",exact=True).last.click(); await page.wait_for_timeout(1000)
    await page.mouse.click(1557,100); await page.wait_for_timeout(800)
    await page.screenshot(path="c8a.png")
    await page.mouse.click(1550,34); await page.wait_for_timeout(3000)
    await page.screenshot(path="c8.png")
asyncio.run(session(f))
