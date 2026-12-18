import asyncio, sys, time
from playwright.async_api import async_playwright
base=sys.argv[1]
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(); pg=await b.new_page(viewport={'width':1440,'height':900},device_scale_factor=2)
        errs=[]; pg.on('console',lambda m: errs.append(m.text) if m.type=='error' else None); pg.on('pageerror',lambda e: errs.append(str(e)))
        await pg.goto(base+'/#/studio',wait_until='networkidle'); t=time.time()
        await pg.click('#go')
        await pg.wait_for_selector('#sec-0',timeout=90000); await pg.wait_for_timeout(4000)
        await pg.screenshot(path='shots/studio-mid.png',full_page=True)
        await pg.wait_for_selector('#doc .doc h2',timeout=420000)
        await pg.wait_for_timeout(1000)
        print('seconds',round(time.time()-t)); await pg.screenshot(path='shots/studio-done.png',full_page=True); print(errs)
        await b.close()
asyncio.run(main())
