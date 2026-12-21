import asyncio
async def box(loc):
    b=await loc.bounding_box(); return b["x"]+b["width"]/2, b["y"]+b["height"]/2
async def drag(page, sx, sy, ex, ey):
    await page.mouse.move(sx,sy); await page.mouse.down(); await page.mouse.move((sx+ex)//2,(sy+ey)//2,steps=8); await page.mouse.move(ex,ey,steps=8); await page.mouse.up(); await page.wait_for_timeout(1500)
async def start(page):
    await page.set_viewport_size({"width":1600,"height":1000})
    await page.goto("https://jay-dev-1114535.domo.com/datacenter/dataflows/new/graph?type=ETL", wait_until="domcontentloaded"); await page.wait_for_timeout(14000)
    for t in ("Discard","Cancel"):
        pass
    # close banner, intro dialog, toast, checklist if present
    for sel in ['[aria-label="Close"]','[aria-label="Close dialog"]']:
        for e in await page.locator(sel).all():
            try: await e.click(timeout=800)
            except Exception: pass
    try: await page.mouse.click(1534,29)
    except Exception: pass
    await page.wait_for_timeout(1200)
async def tile(page,label,ex,ey):
    x,y=await box(page.get_by_text(label,exact=True).first); await drag(page,x,y-25,ex,ey)
