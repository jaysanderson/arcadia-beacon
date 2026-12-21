import asyncio, sys
from playwright.async_api import async_playwright
async def session(fn):
    async with async_playwright() as p:
        b = await p.chromium.connect_over_cdp("http://127.0.0.1:9333")
        ctx = b.contexts[0]
        page = await ctx.new_page()
        try:
            return await fn(page, ctx)
        finally:
            await page.close()
