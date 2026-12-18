"""Screenshot helper: python scripts/shoot.py <base-url> <route> <out.png> [--mobile] [--wait-sel SEL] [--click SEL] [--full]"""
import sys, asyncio
from playwright.async_api import async_playwright

async def main():
    a = sys.argv[1:]
    base, route, out = a[0], a[1], a[2]
    mobile = '--mobile' in a
    sel = a[a.index('--wait-sel') + 1] if '--wait-sel' in a else None
    click = a[a.index('--click') + 1] if '--click' in a else None
    full = '--full' in a
    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx = await b.new_context(viewport={'width': 390, 'height': 844} if mobile else {'width': 1440, 'height': 900}, is_mobile=mobile, device_scale_factor=2 if not mobile else 3)
        pg = await ctx.new_page()
        errs = []
        pg.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.on('response', lambda r: errs.append(f'{r.status} {r.url}') if r.status >= 400 else None)
        await pg.goto(base + '/#/' + route, wait_until='networkidle')
        if sel:
            await pg.wait_for_selector(sel, timeout=60000)
        if click:
            await pg.click(click)
            await pg.wait_for_timeout(1500)
        await pg.wait_for_timeout(800)
        await pg.screenshot(path=out, full_page=full)
        print('errors:', errs)
        await b.close()
asyncio.run(main())
