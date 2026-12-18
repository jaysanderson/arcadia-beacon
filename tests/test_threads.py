"""Thread assembler checks. Part 1 is offline (rollup arithmetic, honest gap rule). Part 2 runs every starter live and
asserts structural invariants plus two controls: 'product' has content that answers it, 'pricing' has none.
Usage (env loaded): .venv/bin/python apps/beacon/tests/test_threads.py"""
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import docs  # noqa: E402
import threads as T  # noqa: E402

bad = 0


def check(name, cond, extra=""):
    global bad
    print(("PASS " if cond else "FAIL ") + name + (f"  {extra}" if not cond and extra else ""))
    bad += 0 if cond else 1


# ---- offline
t = T.Thread("obj", "obj:x", "X", [("entity", "Thread"), ("calls", "Calls"), ("pipeline", "Pipeline")])
d1 = t.doc("calls", "DEMO-2026-11-12-helvane-logistics.txt")
d2 = t.doc("calls", "DEMO-2026-11-18-tessergate-systems.txt")
t.edge(t.entity_id, d1, T.GRAPH)
t.edge(t.entity_id, d2, T.GRAPH)
t.edge(d1, t.opp("pipeline", "Helvane Logistics", "stalled", 260000), T.GRAPH)
t.edge(d2, t.opp("pipeline", "Quorralyn", "closed_lost", 410000), T.GRAPH)
t.edge("doc:missing", d1, T.GRAPH)
r = T.rollup(t, content_hits=0, content_total=6)
check("rollup sums touched", r["touched_aud"] == 670000, str(r))
check("rollup splits open and lost", r["open_aud"] == 260000 and r["lost_aud"] == 410000)
check("rollup states 0 of 6", "0 of 6 content pieces answer it" in r["segments"])
check("edge to an unknown node is dropped (no invented edges)", len(t.edges) == 4)
check("money rounds half up", T.money(1755000) == "$1.76M" and T.money(1200000) == "$1.2M" and T.money(790000) == "$790k")
check("literal escaping", T.lit('a"b\\c') == 'a\\"b\\\\c')
neg = T.Thread("obj", "obj:y", "Y", [("entity", "Thread"), ("calls", "Calls")])
neg.edge(neg.entity_id, "doc:nothing", T.GRAPH)
check("negative control: an edge to nothing is refused", neg.edges == [])


async def failing():
    async def boom():
        raise RuntimeError("platform down")
    ft = T.Thread("obj", "obj:z", "Z", [("entity", "Thread"), ("calls", "Calls")])
    rows = await ft.hop("Calls", T.GRAPH, "SELECT 1", empty="none", runner=boom)
    check("failed hop is recorded as an error and draws nothing", rows == [] and ft.hops[0]["error"] and len(ft.nodes) == 1)


asyncio.run(failing())
check("date helper", T._dm("2026-11-30") == "30 Nov")


async def live():
    cat = await docs.load()
    ent = await T.entities()
    check("entity picker has all four groups", {g["label"] for g in ent["groups"]} >= {"Objection themes", "Feature requests", "Competitors", "Campaigns"})
    check("unknown entity is refused", T.valid("obj:'; DROP", ent) is None)

    async def cards():
        return []

    for s in ent["starters"]:
        out = await T.assemble(s["key"], ent, cat, cards)
        ids = {n["id"] for n in out["nodes"]}
        cols = {c["id"] for c in out["columns"]}
        check(f"{s['key']}: edges only join real nodes", all(e["from"] in ids and e["to"] in ids for e in out["edges"]))
        check(f"{s['key']}: nodes sit in declared columns", all(n["col"] in cols for n in out["nodes"]))
        check(f"{s['key']}: no hop errored", all(not h["error"] for h in out["hops"]), str([h["error"] for h in out["hops"]]))
        check(f"{s['key']}: every hop names its engine", all(h["engine"] in (T.GRAPH, T.SQL) for h in out["hops"]))
        check(f"{s['key']}: every node is joined to at least one edge", all(any(n["id"] in (e["from"], e["to"]) for e in out["edges"]) for n in out["nodes"] if n["kind"] != "entity"))
        check(f"{s['key']}: opp nodes carry a platform value", all((n["value"] or 0) > 0 for n in out["nodes"] if n["kind"] == "opp"))
        if s["key"] == "obj:pricing":
            check("pricing: content hop is an honest gap", out["rollup"]["content_hits"] == 0 and any(n["gap"] for n in out["nodes"]))
            check("pricing: 4 calls, $1.2M touched", out["rollup"]["calls"] == 4 and out["rollup"]["touched_aud"] == 1200000, str(out["rollup"]))
    pr = await T.assemble("obj:product", ent, cat, cards)
    check("positive control: product has content that answers it", pr["rollup"]["content_hits"] >= 1 and not any(n["gap"] for n in pr["nodes"]), str(pr["rollup"]))


asyncio.run(live())
print("\nFAILED" if bad else "\nALL PASS", bad)
sys.exit(1 if bad else 0)
