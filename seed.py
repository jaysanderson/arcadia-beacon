"""Reset and verify the Beacon demo state in about 30 seconds.

  python seed.py --purge     remove generated QBR drafts, then verify
  python seed.py --check     verify only (no deletes)

The corpus, typed tables, agents and charts are owned by the platform project and never touched
here. Reads PDP_NUA_KEY etc. from .env. Board status (New / Accepted / Done) lives in each
visitor's browser, so there is nothing server-side to reset for it.
"""
import argparse
import asyncio
import sys
import time
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).parent / ".env")

import docs  # noqa: E402
import pdp  # noqa: E402
import studio  # noqa: E402
from config import AGENT_NAMES, T  # noqa: E402


async def main(purge: bool) -> int:
    t0 = time.time()
    problems: list[str] = []
    drafts = [d for d in await studio.list_docs() if d["ours"]]
    print(f"generated QBR drafts: {len(drafts)}")
    if purge:
        for d in drafts:
            await pdp.call("DELETE", f"{pdp.PROJ}/writing/{d['id']}")
            print("  removed draft", d["title"])
    cat = await docs.load(force=True)
    kinds: dict[str, int] = {}
    for r in {r["id"]: r for r in cat["by_id"].values()}.values():
        kinds[r["kind"]] = kinds.get(r["kind"], 0) + 1
    print("documents by kind:", dict(sorted(kinds.items())))
    for key in ("campaigns", "opportunities", "web_analytics", "llm_visibility"):
        try:
            n = (await pdp.sql(f"SELECT COUNT(*) AS n FROM {T[key]}"))[0]["n"]
            print(f"  {key}: {n} rows")
            if not n:
                problems.append(f"{key} has no rows")
        except pdp.PDPError as e:
            problems.append(f"{key} unreadable: {e.status}")
    names = {a["name"]: a for a in (await pdp.get_json(f"{pdp.PROJ}/agents"))["data"]}
    for role, name in AGENT_NAMES.items():
        a = names.get(name)
        if not a:
            problems.append(f"agent {name} missing")
        elif not any(m in (a["config"].get("model_id") or "") for m in ("flash", "mini", "haiku", "nano")):
            problems.append(f"agent {name} not on a cheap model: {a['config'].get('model_id')}")
    print(f"done in {time.time() - t0:.1f}s;", "OK" if not problems else "PROBLEMS: " + "; ".join(problems))
    return 1 if problems else 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--purge", action="store_true")
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    sys.exit(asyncio.run(main(a.purge)))
