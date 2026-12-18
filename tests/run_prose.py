"""Prose fixtures for the client label cleaner, run in a real browser against a running Beacon (default: local :8794).
Usage: .venv/bin/python apps/beacon/tests/run_prose.py [base_url]"""
import asyncio
import json
import sys
from pathlib import Path

from playwright.async_api import async_playwright

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8794"
FIX = json.loads((Path(__file__).parent / "fixtures_prose.json").read_text())


async def main() -> int:
    bad = 0
    async with async_playwright() as p:
        b = await p.chromium.launch()
        pg = await b.new_page()
        await pg.goto(BASE + "/")
        await pg.wait_for_timeout(2500)
        outs = await pg.evaluate(
            """async (raws) => { const m = await import('/static/js/labels.js'); await m.labelsReady(); return raws.map((t) => m.clean(t)); }""",
            [f["raw"] for f in FIX],
        )
        for f, out in zip(FIX, outs):
            ok = all(a not in out for a in f["absent"]) and all(x in out for x in f["present"])
            print(("PASS " if ok else "FAIL ") + f["name"] + ("" if ok else "  -> " + out))
            bad += 0 if ok else 1
        await b.close()
    print("\nFAILED" if bad else "\nALL PASS", bad)
    return 1 if bad else 0


sys.exit(asyncio.run(main()))
