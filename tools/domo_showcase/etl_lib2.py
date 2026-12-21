import asyncio
from etl_lib import *
async def choose(page,name):
    await page.get_by_text("Choose DataSet").first.click(); await page.wait_for_timeout(2000)
    await page.get_by_placeholder("Search DataSets...").fill(name); await page.wait_for_timeout(2000)
    await page.locator("div[role=dialog] >> text="+name.split(" (")[0]).first.click() if False else None
    await page.get_by_text(name, exact=False).first.click(); await page.wait_for_timeout(1200)
    await page.get_by_role("button", name="Choose DataSet").last.click(); await page.wait_for_timeout(3000)

async def common_start(page):
    await start(page)
    await tile(page,"Input DataSet",480,300)
    await choose(page,"Webinar attendance")
    await page.get_by_role("button", name="Done").click(); await page.wait_for_timeout(1000)
    for t in ("Got it",):
        try: await page.get_by_text(t,exact=True).click(timeout=1500)
        except Exception: pass
    try: await page.mouse.click(1552,234)
    except Exception: pass
    await page.wait_for_timeout(500)
