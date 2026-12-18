"""Threads: one entity followed across the silos, assembled only from live graph (SPARQL) and SQL results.

Every edge returned to the client came back from a query that is recorded in the hop list. A hop that returns
nothing is reported as a gap with its meaning; a hop that errors is reported as an error. Nothing is inferred.
No model is called anywhere in this module.
"""
from __future__ import annotations

import asyncio
import re
from typing import Any, Awaitable, Callable

import docs
import pdp

PRE = "PREFIX pdp: <http://progress.com/pdp/>\nPREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>\n"
GRAPH, SQL = "knowledge graph", "SQL"
DOC_LABEL = re.compile(r"^(DEMO|LOSS|REF|SF|EVT|SNAP|WEB|DOC)-", re.I)
OPEN_NOT = ("closed_won", "closed_lost")
_SEM = asyncio.Semaphore(4)


def lit(s: str) -> str:
    return str(s).replace("\\", "\\\\").replace('"', '\\"')


def money(n: float) -> str:
    n = float(n or 0)
    if n >= 1e6:
        return "$" + f"{round(n / 1e4) / 100:.2f}".rstrip("0").rstrip(".") + "M"
    if n >= 1e3:
        return f"${round(n / 1e3)}k"
    return f"${round(n)}"


async def _sparql(q: str) -> list[dict[str, str]]:
    async with _SEM:
        r = await pdp.sparql(PRE + q)
    b = (r.get("results") or {}).get("bindings") if isinstance(r, dict) else None
    if b is None and isinstance(r, dict):
        b = r.get("bindings")
    return [{k: v.get("value", "") for k, v in row.items()} for row in (b or [])]


async def _sql(q: str) -> list[dict[str, Any]]:
    async with _SEM:
        return await pdp.sql(q)


_MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']


def _dm(d: Any) -> str:
    m = re.match(r'(\d{4})-(\d{2})-(\d{2})', str(d))
    return f'{int(m.group(3))} {_MON[int(m.group(2)) - 1]}' if m else str(d)


def _rid(uri: str) -> str:
    return uri.rsplit("/", 1)[-1]


class Thread:
    def __init__(self, etype: str, key: str, label: str, columns: list[tuple[str, str]], sub: str = "") -> None:
        self.meta = {"type": etype, "key": key, "label": label, "sub": sub}
        self.columns = [{"id": i, "title": t} for i, t in columns]
        self.nodes: dict[str, dict[str, Any]] = {}
        self.edges: list[dict[str, str]] = []
        self.hops: list[dict[str, Any]] = []
        self.entity_id = f"entity:{key}"
        self.node(self.entity_id, columns[0][0], "entity", label, sub=sub)

    def node(self, nid: str, col: str, kind: str, label: str, *, sub: str = "", ev: dict | None = None, value: float | None = None, gap: bool = False) -> dict[str, Any]:
        if nid not in self.nodes:
            self.nodes[nid] = {"id": nid, "col": col, "kind": kind, "label": label, "sub": sub, "ev": ev, "value": value, "gap": gap}
        return self.nodes[nid]

    def edge(self, a: str, b: str, engine: str) -> None:
        if a in self.nodes and b in self.nodes and not any(e["from"] == a and e["to"] == b for e in self.edges):
            self.edges.append({"from": a, "to": b, "engine": engine})

    def doc(self, col: str, filename: str, sub_override: str = "") -> str:
        c = docs.classify(filename)
        nid = f"doc:{filename}"
        self.node(nid, col, "doc", c["label"], sub=sub_override or (c.get("date") or ""), ev={"kind": "doc", "filename": filename, "label": c["label"]})
        return nid

    def opp(self, col: str, acct: str, stage: str, val: float) -> str:
        nid = f"opp:{acct}:{stage}:{int(val)}"
        st = stage.replace("_", " ").capitalize()
        self.node(nid, col, "opp", acct, sub=f"{st} - {money(val)}", value=val,
                  ev={"kind": "table", "table": "opportunities", "label": f"Opportunity - {acct}", "text": acct})
        self.nodes[nid]["stage"] = stage
        return nid

    def gap(self, col: str, nid: str, text: str, from_id: str) -> None:
        self.node(nid, col, "gap", text, sub="Nothing to open: this is the gap", gap=True)
        self.edge(from_id, nid, "gap")

    async def hop(self, label: str, engine: str, query: str, *, empty: str, runner: Callable[[], Awaitable[list]] | None = None) -> list:
        rec: dict[str, Any] = {"label": label, "engine": engine, "query": query.strip(), "rows": 0, "empty_meaning": empty, "error": None}
        self.hops.append(rec)
        try:
            rows = await (runner() if runner else (_sparql(query) if engine == GRAPH else _sql(query)))
        except Exception as e:  # noqa: BLE001
            rec["error"] = str(e)[:160]
            return []
        rec["rows"] = len(rows)
        return rows

    def out(self) -> dict[str, Any]:
        return {**self.meta, "columns": self.columns, "nodes": list(self.nodes.values()), "edges": self.edges, "hops": self.hops}


def rollup(t: Thread, *, content_hits: int | None, content_total: int, extra: list[str] | None = None) -> dict[str, Any]:
    opps = [n for n in t.nodes.values() if n["kind"] == "opp"]
    calls = [n for n in t.nodes.values() if n["kind"] == "doc" and n["col"] == "calls"]
    tot = sum(n["value"] or 0 for n in opps)
    lost = sum(n["value"] or 0 for n in opps if n["stage"] == "closed_lost")
    won = sum(n["value"] or 0 for n in opps if n["stage"] == "closed_won")
    stalled = sum(n["value"] or 0 for n in opps if n["stage"] not in OPEN_NOT)
    segs: list[str] = []
    if opps:
        segs.append(f"{money(tot)} touched")
        det = [f"{money(stalled)} still open" if stalled else "", f"{money(lost)} already lost" if lost else "", f"{money(won)} won" if won else ""]
        det = [d for d in det if d]
        if det:
            segs[-1] += " (" + ", ".join(det) + ")"
    if calls:
        segs.append(f"{len(calls)} call{'s' if len(calls) != 1 else ''} or review{'s' if len(calls) != 1 else ''} raise it")
    if content_hits is not None:
        segs.append(f"{content_hits} of {content_total} content pieces answer it")
    segs += extra or []
    return {"touched_aud": tot, "open_aud": stalled, "lost_aud": lost, "won_aud": won, "opps": len(opps), "calls": len(calls),
            "content_hits": content_hits, "content_total": content_total, "segments": segs}


# ---------- entity catalogue ----------

STARTERS = [
    {"key": "obj:pricing", "title": "Pricing objection", "type": "Objection theme", "blurb": "From the calls that raise it to the pipeline it touches and the content that should answer it."},
    {"key": "comp:Corvexa", "title": "Corvexa", "type": "Competitor", "blurb": "Every place the competitor appears across calls, signals, enablement and AI answers."},
    {"key": "req:compliance evidence export", "title": "Compliance evidence export", "type": "Feature request", "blurb": "The ask buyers keep making, the accounts behind it and what has been published."},
    {"key": "camp:CMP-002", "title": "Field Day Sydney", "type": "Campaign", "blurb": "From the event to the opportunities it sourced and the calls with those accounts."},
]


async def entities() -> dict[str, Any]:
    objs, reqs, comps, camps = await asyncio.gather(
        _sparql("SELECT DISTINCT ?v WHERE { ?d pdp:objection ?v }"),
        _sparql("SELECT DISTINCT ?v WHERE { ?d pdp:feature_request ?v }"),
        _sparql("SELECT DISTINCT ?v WHERE { { ?d pdp:competitor_mentioned ?v } UNION { ?d pdp:competitor_mentions ?v } }"),
        _sql("SELECT campaign_id, campaign_name FROM resources.marketingcampaign ORDER BY campaign_id"),
    )
    themes = sorted({r["v"].split(":")[0].strip().lower() for r in objs if ":" in r["v"] and r["v"].strip().lower() != "none"})
    asks = sorted({r["v"].split(":")[0].strip().lower() for r in reqs if r["v"].strip().lower() != "none"})
    names = sorted({re.split(r"[(,;]", r["v"])[0].strip() for r in comps if r["v"].strip().lower() != "none"})
    groups = [
        {"label": "Objection themes", "items": [{"key": f"obj:{t}", "label": f"{t.capitalize()} objection"} for t in themes]},
        {"label": "Feature requests", "items": [{"key": f"req:{a}", "label": a.capitalize()} for a in asks]},
        {"label": "Competitors", "items": [{"key": f"comp:{n}", "label": n} for n in names if n]},
        {"label": "Campaigns", "items": [{"key": f"camp:{c['campaign_id']}", "label": f"{c['campaign_name']} ({c['campaign_id']})"} for c in camps]},
    ]
    return {"starters": STARTERS, "groups": [g for g in groups if g["items"]]}


def valid(key: str, ent: dict[str, Any]) -> tuple[str, str, str] | None:
    for g in ent["groups"]:
        for it in g["items"]:
            if it["key"] == key:
                kind, val = key.split(":", 1)
                return kind, val, it["label"]
    return None


# ---------- builders ----------

async def _content_total(cat: dict[str, Any]) -> int:
    recs = {r["id"]: r for r in cat["by_id"].values()}
    return sum(1 for r in recs.values() if r.get("kind") in ("web", "enablement"))


async def build_theme(kind: str, val: str, label: str, cat: dict[str, Any]) -> tuple[Thread, dict[str, Any]]:
    pred = "objection" if kind == "obj" else "feature_request"
    word = "theme" if kind == "obj" else "ask"
    t = Thread(kind, f"{kind}:{val}", label, [("entity", "Thread"), ("calls", "Calls and reviews raising it"), ("pipeline", "Accounts and pipeline"), ("content", "Content that answers it"), ("signals", "Web and AI signals")],
               sub="Objection theme" if kind == "obj" else "Feature request")
    v = lit(val)
    q1 = f'SELECT ?l ?obj WHERE {{ ?d pdp:{pred} ?obj . FILTER(STRSTARTS(LCASE(?obj),"{v}")) . ?d rdfs:label ?l }} ORDER BY ?l'
    q2 = (f'SELECT ?l ?acct ?stage ?val WHERE {{ ?d pdp:{pred} ?obj . FILTER(STRSTARTS(LCASE(?obj),"{v}")) . ?d pdp:account_name ?acct . '
          f'?o pdp:account_name ?acct . ?o pdp:opp_stage ?stage . ?o pdp:opp_value_aud ?val . ?d rdfs:label ?l }} ORDER BY ?acct')
    if kind == "obj":
        q3 = f'SELECT ?l ?oa WHERE {{ ?c pdp:objections_addressed ?oa . FILTER(STRSTARTS(LCASE(?oa),"{v}")) . ?c rdfs:label ?l }}'
    else:
        first = lit(val.split()[0])
        q3 = f'SELECT ?l ?oa WHERE {{ ?c pdp:objections_addressed ?oa . FILTER(CONTAINS(LCASE(?oa),"{first}")) . ?c rdfs:label ?l }}'
    sql_q = None
    if kind == "obj" and val == "pricing":
        sql_q = "SELECT week_start, conversions FROM resources.weeklytrafficmetrics WHERE landing_page = '/pricing' ORDER BY week_start"
    elif kind == "req" and val.startswith("compliance"):
        sql_q = ("SELECT question_category, probe_date, SUM(CASE WHEN corvexa_cited = 'true' THEN 1 ELSE 0 END) AS corvexa, "
                 "SUM(CASE WHEN arcadia_cited = 'true' THEN 1 ELSE 0 END) AS arcadia FROM resources.questioninteraction "
                 "WHERE question_category = 'compliance_reporting' GROUP BY question_category, probe_date ORDER BY probe_date")
    r1, r2, r3, r4 = await asyncio.gather(
        t.hop(f"Calls and reviews that raise this {word}", GRAPH, q1, empty=f"No call or review raised this {word}."),
        t.hop("Those calls to their accounts and opportunities", GRAPH, q2, empty="None of those calls ties to an opportunity."),
        t.hop(f"Published content that says it answers this {word}", GRAPH, q3, empty="No published content states that it answers this. The absence is the gap."),
        t.hop("Web and AI-answer signal", SQL, sql_q, empty="No rows.") if sql_q else asyncio.sleep(0, result=None),
    )
    for r in r1:
        if DOC_LABEL.match(r["l"]):
            t.edge(t.entity_id, t.doc("calls", r["l"]), GRAPH)
    for r in r2:
        if not DOC_LABEL.match(r["l"]):
            continue
        d = t.doc("calls", r["l"])
        t.edge(t.entity_id, d, GRAPH)
        t.edge(d, t.opp("pipeline", r["acct"], r["stage"], float(r["val"])), GRAPH)
    hits = {r["l"] for r in r3 if DOC_LABEL.match(r["l"])}
    for l in sorted(hits):
        t.edge(t.entity_id, t.doc("content", l), GRAPH)
    if not hits and not t.hops[2]["error"]:
        t.gap("content", "gap:content", "No published content answers this", t.entity_id)
    if sql_q and r4 is not None:
        if r4 and kind == "obj":
            sub = "\n".join(f"{_dm(x['week_start'])}: {x['conversions']} conversions" for x in r4)
            t.node("sql:signal", "signals", "metric", "Pricing page conversions by week", sub=sub, ev={"kind": "table", "table": "web_analytics", "label": "Web analytics", "text": "/pricing"})
            t.edge(t.entity_id, "sql:signal", SQL)
        elif r4:
            sub = "\n".join(f"{_dm(x['probe_date'])}: Corvexa {x['corvexa']}, Arcadia {x['arcadia']}" for x in r4)
            t.node("sql:signal", "signals", "metric", "AI answers on compliance reporting", sub=sub, ev={"kind": "table", "table": "llm_visibility", "label": "AI answer probes", "text": "compliance_reporting"})
            t.edge(t.entity_id, "sql:signal", SQL)
    total = await _content_total(cat)
    ctx = {"content_hits": None if t.hops[2]["error"] else len(hits), "content_total": total}
    return t, ctx


async def build_competitor(name: str, cat: dict[str, Any]) -> tuple[Thread, dict[str, Any]]:
    t = Thread("comp", f"comp:{name}", name, [("entity", "Thread"), ("appears", "Where it appears"), ("pipeline", "Accounts and pipeline"), ("ai", "AI answers"), ("cited", "Content the AI cited")], sub="Competitor")
    v = lit(name)
    q1 = (f'SELECT ?l ?how WHERE {{ {{ ?d pdp:competitor_mentioned ?v . FILTER(STRSTARTS(?v,"{v}")) . BIND("call or market signal" AS ?how) }} '
          f'UNION {{ ?d pdp:competitor_mentions ?v . FILTER(CONTAINS(?v,"{v}")) . BIND("enablement content" AS ?how) }} '
          f'UNION {{ ?d pdp:corvexa_cited ?v . FILTER(STRSTARTS(?v,"true")) . BIND("LLM answer snapshot" AS ?how) }} . ?d rdfs:label ?l }} ORDER BY ?how ?l')
    if name.lower() != "corvexa":
        q1 = q1.replace('UNION { ?d pdp:corvexa_cited ?v . FILTER(STRSTARTS(?v,"true")) . BIND("LLM answer snapshot" AS ?how) }', "")
    q2 = "SELECT ?snap ?content WHERE { ?s pdp:cited_source ?u . ?c pdp:content_url ?u . ?s rdfs:label ?snap . ?c rdfs:label ?content }"
    q3 = (f'SELECT ?l ?acct ?stage ?val WHERE {{ ?d pdp:competitor_mentioned ?v . FILTER(STRSTARTS(?v,"{v}")) . ?d pdp:account_name ?acct . '
          f'?o pdp:account_name ?acct . ?o pdp:opp_stage ?stage . ?o pdp:opp_value_aud ?val . ?d rdfs:label ?l }} ORDER BY ?acct')
    q4 = ("SELECT question_category, probe_date, SUM(CASE WHEN corvexa_cited = 'true' THEN 1 ELSE 0 END) AS corvexa, "
          "SUM(CASE WHEN arcadia_cited = 'true' THEN 1 ELSE 0 END) AS arcadia FROM resources.questioninteraction GROUP BY question_category, probe_date ORDER BY question_category, probe_date")
    is_cv = name.lower() == "corvexa"
    r1, r2, r3, r4 = await asyncio.gather(
        t.hop(f"Every document that names {name}, across silos", GRAPH, q1, empty=f"No document names {name}."),
        t.hop("AI answer snapshots to the exact content they cited", GRAPH, q2, empty="No snapshot cites a content page."),
        t.hop(f"Accounts where {name} is in the deal, with pipeline", GRAPH, q3, empty=f"No opportunity account has a call that names {name}."),
        t.hop("AI answer citation share by category and probe date", SQL, q4, empty="No probe rows.") if is_cv else asyncio.sleep(0, result=None),
    )
    for r in r1:
        if not DOC_LABEL.match(r["l"]):
            continue
        if r["how"] == "LLM answer snapshot":
            t.edge(t.entity_id, t.doc("ai", r["l"]), GRAPH)
        else:
            t.edge(t.entity_id, t.doc("appears", r["l"], sub_override=("" if r["how"] == "call or market signal" else r["how"])), GRAPH)
    if is_cv:
        for r in r2:
            s = t.doc("ai", r["snap"])
            t.edge(s, t.doc("cited", r["content"]), GRAPH)
    for r in r3:
        if DOC_LABEL.match(r["l"]):
            d = t.doc("appears", r["l"])
            t.edge(t.entity_id, d, GRAPH)
            t.edge(d, t.opp("pipeline", r["acct"], r["stage"], float(r["val"])), GRAPH)
    extra = []
    if r4:
        cv = sum(int(x["corvexa"] or 0) for x in r4)
        ar = sum(int(x["arcadia"] or 0) for x in r4)
        t.node("sql:share", "ai", "metric", "Citations across all probes", sub=f"Corvexa {cv}, Arcadia {ar}", ev={"kind": "table", "table": "llm_visibility", "label": "AI answer probes", "text": "corvexa"})
        t.edge(t.entity_id, "sql:share", SQL)
        extra.append(f"{name} is cited in {cv} AI probe answers, Arcadia in {ar}")
    total = await _content_total(cat)
    return t, {"content_hits": None, "content_total": total, "extra": extra}


async def build_campaign(code: str, label: str, cat: dict[str, Any]) -> tuple[Thread, dict[str, Any]]:
    t = Thread("camp", f"camp:{code}", label, [("entity", "Thread"), ("event", "Event record"), ("pipeline", "Opportunities it sourced"), ("calls", "Calls and reviews with those accounts")], sub="Campaign")
    v = lit(code)
    q0 = f"SELECT campaign_id, campaign_name, campaign_type, channel, start_date, spend_aud FROM resources.marketingcampaign WHERE campaign_id = '{v}'"
    q1 = f'SELECT ?l ?v WHERE {{ ?d pdp:campaign_mentioned ?v . FILTER(CONTAINS(?v,"{v}")) . ?d rdfs:label ?l }}'
    q2 = (f'SELECT ?acct ?stage ?val WHERE {{ ?c pdp:campaign_code ?code . FILTER(?code = "{v}") . ?o pdp:source_campaign ?code . '
          f'?o pdp:account_name ?acct . ?o pdp:opp_value_aud ?val . ?o pdp:opp_stage ?stage }}')
    q3 = f'SELECT ?l ?acct WHERE {{ ?o pdp:source_campaign "{v}" . ?o pdp:account_name ?acct . ?d pdp:account_name ?acct . ?d rdfs:label ?l }}'
    r0, r1, r2, r3 = await asyncio.gather(
        t.hop("The campaign record", SQL, q0, empty="No campaign row."),
        t.hop("Event summary naming the campaign code", GRAPH, q1, empty="No event summary names this campaign code."),
        t.hop("Opportunities this campaign sourced", GRAPH, q2, empty="No opportunity is sourced by this campaign."),
        t.hop("Calls and reviews with those accounts", GRAPH, q3, empty="No call or review exists for those accounts."),
    )
    spend = 0.0
    if r0:
        c = r0[0]
        spend = float(c.get("spend_aud") or 0)
        t.nodes[t.entity_id]["sub"] = f"{str(c.get('campaign_type') or '').capitalize()} - spend {money(spend)}"
        t.nodes[t.entity_id]["ev"] = {"kind": "table", "table": "campaigns", "label": f"Campaign - {label}", "text": code}
    for r in r1:
        if DOC_LABEL.match(r["l"]):
            t.edge(t.entity_id, t.doc("event", r["l"]), GRAPH)
    opp_by_acct: dict[str, list[str]] = {}
    for r in r2:
        o = t.opp("pipeline", r["acct"], r["stage"], float(r["val"]))
        t.edge(t.entity_id, o, GRAPH)
        opp_by_acct.setdefault(r["acct"], []).append(o)
    for r in r3:
        if DOC_LABEL.match(r["l"]) and r["acct"] in opp_by_acct:
            d = t.doc("calls", r["l"])
            for o in opp_by_acct[r["acct"]]:
                t.edge(o, d, GRAPH)
    extra = []
    tot = sum(n["value"] or 0 for n in t.nodes.values() if n["kind"] == "opp")
    if spend and tot:
        extra.append(f"{money(spend)} spend sourced {money(tot)} of pipeline ({tot / spend:.1f}x)")
    return t, {"content_hits": None, "content_total": await _content_total(cat), "extra": extra}


# ---------- action line ----------

def card_for(cards: list[dict[str, Any]], words: list[str]) -> dict[str, Any] | None:
    for c in cards:
        blob = f"{c.get('finding', '')} {c.get('recommended_action', '')}".lower()
        if any(w and w in blob for w in words):
            return {"finding": c.get("finding"), "action": c.get("recommended_action"), "confidence": c.get("confidence")}
    return None


def words_for(kind: str, val: str, label: str) -> list[str]:
    if kind == "req":
        return [val]
    if kind == "camp":
        return [label.split(" (")[0].lower()]
    return [val.lower()]


async def assemble(key: str, ent: dict[str, Any], cat: dict[str, Any], get_cards: Callable[[], Awaitable[list]]) -> dict[str, Any] | None:
    v = valid(key, ent)
    if not v:
        return None
    kind, val, label = v
    t0 = asyncio.get_event_loop().time()
    if kind in ("obj", "req"):
        t, ctx = await build_theme(kind, val, label, cat)
    elif kind == "comp":
        t, ctx = await build_competitor(val, cat)
    else:
        t, ctx = await build_campaign(val, label, cat)
    roll = rollup(t, content_hits=ctx.get("content_hits"), content_total=ctx["content_total"], extra=ctx.get("extra"))
    if kind == "comp":
        calls = [n for n in t.nodes.values() if n["kind"] == "doc" and n["col"] == "appears"]
        roll["calls"] = len(calls)
        roll["segments"] = [s for s in roll["segments"] if "raise it" not in s]
        if calls:
            roll["segments"].insert(1 if roll["opps"] else 0, f"named in {len(calls)} calls, signals and pieces of content")
    if kind == "camp":
        roll["segments"] = [s for s in roll["segments"] if "raise it" not in s]
        n_calls = len([n for n in t.nodes.values() if n["kind"] == "doc" and n["col"] == "calls"])
        if n_calls:
            roll["segments"].append(f"{n_calls} call{'s' if n_calls != 1 else ''} or review{'s' if n_calls != 1 else ''} with those accounts")
    try:
        card = card_for(await get_cards(), words_for(kind, val, label))
    except Exception:  # noqa: BLE001
        card = None
    out = t.out()
    out["rollup"] = roll
    out["action"] = card
    out["computed_ms"] = int((asyncio.get_event_loop().time() - t0) * 1000)
    return out
