"""Beacon - marketing intelligence studio. FastAPI proxy over the Progress Data Platform API.

The platform key lives server-side only (PDP_NUA_KEY). The browser talks to this app's own
/api routes; every panel is a real platform call, with a timeout and a visible failure state.
"""
from __future__ import annotations

import asyncio
import json
import os
import re
import time
from pathlib import Path
from typing import Any, AsyncIterator

from dotenv import load_dotenv

load_dotenv(Path(__file__).parent / ".env")

import httpx  # noqa: E402
from fastapi import FastAPI, HTTPException, Request  # noqa: E402
from fastapi.responses import FileResponse, JSONResponse, PlainTextResponse, Response, StreamingResponse  # noqa: E402
from fastapi.staticfiles import StaticFiles  # noqa: E402

import clean  # noqa: E402
import docs  # noqa: E402
import meter  # noqa: E402
import pdp  # noqa: E402
import feeds  # noqa: E402
import studio  # noqa: E402
import threads  # noqa: E402
from config import AGENT_NAMES, T, VIZ  # noqa: E402

ROOT = Path(__file__).parent
STATIC = ROOT / "static"

app = FastAPI(title="Beacon", docs_url=None, redoc_url=None, openapi_url=None)


# ---------- errors ----------

@app.exception_handler(pdp.PDPError)
async def _pdp_error(_: Request, e: pdp.PDPError) -> JSONResponse:
    status = e.status if e.status in (400, 404, 409, 422, 429, 504) else 502
    return JSONResponse({"error": e.detail, "upstream_status": e.status}, status_code=status)


@app.exception_handler(HTTPException)
async def _http(_: Request, e: HTTPException) -> JSONResponse:
    return JSONResponse({"error": e.detail}, status_code=e.status_code)


@app.exception_handler(meter.BudgetExceeded)
async def _budget(_: Request, e: meter.BudgetExceeded) -> JSONResponse:
    return JSONResponse({"error": str(e), "budget": e.cls}, status_code=429, headers={"Retry-After": str(e.retry_in)})


def _sse(obj: dict[str, Any]) -> bytes:
    return f"data: {json.dumps(obj, default=str)}\n\n".encode()


def _stream(gen: AsyncIterator[bytes]) -> StreamingResponse:
    return StreamingResponse(gen, media_type="text/event-stream", headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"})


# ---------- catalogue ----------

async def _cat() -> dict[str, Any]:
    return await docs.load()


feeds.make_routes(app, lambda: board())


@app.get("/api/health")
async def health() -> dict[str, Any]:
    t0 = time.time()
    cat = await _cat()
    n = len({r["id"] for r in cat["by_id"].values()})
    return {"ok": True, "documents": n, "ms": int((time.time() - t0) * 1000), "model": pdp.PIN_MODEL}


@app.get("/api/catalogue")
async def catalogue() -> list[dict[str, Any]]:
    cat = await _cat()
    return sorted(
        ({"id": r["id"], "filename": r["filename"], "label": r["label"], "kind": r["kind"], "date": r["date"]} for r in cat["by_id"].values()),
        key=lambda r: (r["kind"], r["date"] or "", r["filename"]),
    )


async def _rows(table_key: str, extra: str = "", limit: int = 100) -> list[dict[str, Any]]:
    return await pdp.sql(f"SELECT * FROM {T[table_key]} {extra} LIMIT {limit}")


def _num(v: Any) -> float:
    try:
        return float(v)
    except (TypeError, ValueError):
        return 0.0


# ---------- evidence ----------

_STOP = set("the and for that with this from have are was were what which when where about into than then them they their there been will would could should".split())
_chunk_cache: dict[str, list[dict[str, Any]]] = {}


async def _chunks(rec: dict[str, Any]) -> list[dict[str, Any]]:
    rid = rec["id"]
    if rid in _chunk_cache:
        return _chunk_cache[rid]
    out = []
    async for e in pdp.sse("GET", f"{docs.dpath(rec['dataset_id'], rid)}/chunks", timeout=40):
        if "chunk_id" in e:
            out.append({"chunk_id": e["chunk_id"], "text": docs.tidy(e.get("text") or "")})
    _chunk_cache[rid] = out
    return out


def _pick(chunks: list[dict[str, Any]], q: str, n: int = 3) -> list[dict[str, Any]]:
    words = [w for w in re.findall(r"[a-z0-9\-]{4,}", (q or "").lower()) if w not in _STOP]
    if not words:
        return chunks[:n]
    scored = sorted(
        ((sum(c["text"].lower().count(w) for w in set(words)), -i, c) for i, c in enumerate(chunks)), reverse=True
    )
    best = [c for s, _, c in scored if s > 0][:n]
    return sorted(best, key=lambda c: c["chunk_id"]) if best else chunks[:n]


@app.get("/api/evidence/doc")
async def evidence_doc(name: str, q: str = "") -> dict[str, Any]:
    cat = await _cat()
    rec = docs.find(cat, name[:200])
    if not rec:
        raise HTTPException(404, "That document is not in the project")
    ch, facts = await asyncio.gather(
        _chunks(rec),
        pdp.sql(f"SELECT fact_name, fact_value FROM datasets.extracted_facts WHERE resource_id = '{rec['id']}' ORDER BY fact_name"),
    )
    return {
        "id": rec["id"], "label": rec["label"], "kind": rec["kind"], "date": rec["date"],
        "passages": [{"chunk_id": c["chunk_id"], "text": c["text"][:1200]} for c in _pick(ch, q)],
        "chunk_count": len(ch), "facts": facts,
    }


_TABLE_KEYS = ["campaigns", "opportunities", "web_analytics", "llm_visibility", "events", "event_attendance", "event_leads"]


@app.get("/api/evidence/table")
async def evidence_table(table: str, ref: str = "") -> dict[str, Any]:
    if table not in _TABLE_KEYS:
        raise HTTPException(404, "Unknown table")
    rows = await _rows(table, limit=100)
    toks = [t for t in re.findall(r"[A-Za-z0-9_\-]{4,}", ref.lower()) if t not in (table, "rows", "row", "table")]
    hit = [r for r in rows if toks and all(any(t in str(v).lower() for v in r.values()) for t in toks)]
    if not hit and toks:
        hit = [r for r in rows if any(t in str(v).lower() for t in toks for v in r.values())]
    use = [{k: v for k, v in r.items() if not k.startswith("_")} for r in (hit or rows)]
    return {"table": table, "rows": use[:25], "matched": bool(hit), "total": len(rows), "ref": ref[:200]}


# ---------- action board ----------

_MONEY = re.compile(r"(?:\$\s?|\bAUD\s?)(\d[\d,]*(?:\.\d+)?)\s?([kKmM]\b)?|(\d[\d,]*(?:\.\d+)?)\s?([kKmM])?\s?AUD\b")
_TOK = re.compile(r"\b(?:DEMO|LOSS|REF|SF|EVT|SNAP|WEB|DOC)-[A-Za-z0-9\-_.]+", re.I)


_RATIO_AFTER = re.compile(r"\s*(?:x\b|times\b|per\b|:\s?1\b|for every\b|return\b|ROI\b|ratio\b|back\b)", re.I)


def _value_aud(text: str) -> float:
    best = 0.0
    for m in _MONEY.finditer(text or ""):
        num, suf = (m.group(1), m.group(2)) if m.group(1) else (m.group(3), m.group(4))
        if _RATIO_AFTER.match((text or "")[m.end():]):
            continue
        v = float(num.replace(",", ""))
        v *= {"k": 1e3, "m": 1e6}.get((suf or "").lower(), 1)
        if v < 10:
            continue
        best = max(best, v)
    return best


def parse_insights(text: str | None) -> list[dict[str, Any]] | None:
    if not text:
        return None
    t = re.sub(r"```(?:json)?", "", text).strip()
    a, b = t.find("["), t.rfind("]")
    if a < 0 or b < a:
        return None
    try:
        arr = json.loads(t[a:b + 1])
    except json.JSONDecodeError:
        return None
    return [x for x in arr if isinstance(x, dict) and x.get("finding")]


_TABLE_LABEL = {
    "campaigns": "Campaign spend and pipeline", "opportunities": "Sales opportunities", "web_analytics": "Web analytics by week",
    "llm_visibility": "AI answer probes", "events": "Events", "event_attendance": "Event attendance", "event_leads": "Event leads",
}
_Q_PREFIX = re.compile(r"^\s*Q\d+\b\s*(?:\([^)]*\))?\s*[-:]?\s*", re.I)
_URLISH = re.compile(r"\b[a-z0-9\-]+(?:\.[a-z0-9\-]+)+/([a-z0-9\-/_]+)", re.I)


def resolve_evidence(cat: dict[str, Any], s: Any) -> list[dict[str, Any]]:
    text = str(s)
    out: list[dict[str, Any]] = []
    seen: set[str] = set()
    for tok in _TOK.findall(text):
        rec = docs.find(cat, tok.rstrip(".,;)")) or next(
            (r for k, r in cat["by_name"].items() if k.startswith(tok.lower().rstrip(".,;)"))), None
        )
        if rec and rec["id"] not in seen:
            seen.add(rec["id"])
            out.append({"kind": "doc", "id": rec["id"], "label": rec["label"], "filename": rec["filename"], "dockind": rec["kind"], "text": text})
    if not out:
        m = _URLISH.search(text)
        if m:
            slug = m.group(1).strip("/").split("/")[-1].lower()
            rec = next((r for k, r in cat["by_name"].items() if slug and slug in k and r["kind"] in ("web", "enablement")), None)
            if rec:
                out.append({"kind": "doc", "id": rec["id"], "label": rec["label"], "filename": rec["filename"], "dockind": rec["kind"], "text": text})
    low = text.lower().replace(" ", "_")
    for key in _TABLE_KEYS:
        if key in low or T.get(key, "~").split(".")[-1] in low:
            out.append({"kind": "table", "table": key, "label": _TABLE_LABEL.get(key, key.replace("_", " ")), "text": text})
            break
    if not out:
        guess = ("campaigns" if re.search(r"\bCMP-\d+", text) else "opportunities" if re.search(r"\bOPP-\d+", text)
                 else "llm_visibility" if re.search(r"assistant_[ab]", text) else "web_analytics" if re.search(r"sessions|landing_page|conversions", text) else None)
        if guess:
            out.append({"kind": "table", "table": guess, "label": _TABLE_LABEL[guess], "text": text})
    if not out:
        note = _Q_PREFIX.sub("", text).strip()
        out.append({"kind": "note", "label": note[:140] or "Computed from the project's structured data", "text": note})
    return out


_AGENT_BY_ROLE: dict[str, str] = {}


async def _agent_id(role: str) -> str | None:
    name = AGENT_NAMES[role]
    for a in await _agents():
        if a["name"] == name:
            return a["id"]
    return None


async def _cards_for_run(aid: str, run_id: str, cat: dict[str, Any]) -> dict[str, Any] | None:
    run = _condense(await pdp.get_json(f"{pdp.PROJ}/agents/{aid}/runs/{run_id}"))
    arr = parse_insights(run.get("final"))
    if arr is None:
        return None
    cards = []
    for i, r in enumerate(arr):
        v = max(_value_aud(str(r.get("value_rationale", ""))), _value_aud(str(r.get("finding", ""))))
        ev = [e for item in (r.get("evidence") or []) for e in resolve_evidence(cat, item)]
        _seen: set[str] = set()
        ev = [e for e in ev if not ((k := e.get("id") or e.get("table") or e["label"]) in _seen or _seen.add(k))]
        cards.append({
            "key": f"{run_id[:8]}-{i}", "finding": r.get("finding"), "evidence": ev,
            "recommended_action": r.get("recommended_action"), "value_rationale": r.get("value_rationale"),
            "confidence": str(r.get("confidence", "")).lower(), "value_aud": v,
        })
    cw = {"high": 3, "medium": 2, "low": 1}
    cards.sort(key=lambda c: (cw.get(c["confidence"], 0) >= 2, c["value_aud"], cw.get(c["confidence"], 0)), reverse=True)
    return {
        "insights": clean.scrub_any(cards), "state": "ok", "agent_id": aid,
        "run": {"id": run_id, "started": run["started"], "finished": run["finished"], "usage": run["usage"], "steps": len(run["steps"])},
    }


async def _board_for_run(run_id: str) -> dict[str, Any] | None:
    aid = await _agent_id("insight")
    return await _cards_for_run(aid, run_id, await _cat()) if aid else None


@app.get("/api/board")
async def board() -> dict[str, Any]:
    aid = await _agent_id("insight")
    if not aid:
        return {"insights": [], "run": None, "state": "no-agent"}
    lst = await pdp.get_json(f"{pdp.PROJ}/agents/{aid}/runs")
    runs = sorted(lst.get("data", []), key=lambda x: x.get("started_datetime", ""), reverse=True)
    cat = await _cat()
    for x in runs[:6]:
        if x.get("status") != "succeeded":
            continue
        got = await _cards_for_run(aid, x["id"], cat)
        if got is not None:
            return got
    return {"insights": [], "run": None, "state": "no-run", "agent_id": aid}


_ent_cache: tuple[float, dict[str, Any]] | None = None
_cards_cache: tuple[float, list] | None = None


async def _entities() -> dict[str, Any]:
    global _ent_cache
    if _ent_cache and time.time() - _ent_cache[0] < 300:
        return _ent_cache[1]
    e = await threads.entities()
    _ent_cache = (time.time(), e)
    return e


async def _cards() -> list:
    global _cards_cache
    if _cards_cache and time.time() - _cards_cache[0] < 120:
        return _cards_cache[1]
    b = await board()
    _cards_cache = (time.time(), b.get("insights") or [])
    return _cards_cache[1]


@app.get("/api/threads/entities")
async def threads_entities() -> dict[str, Any]:
    return await _entities()


@app.get("/api/thread")
async def thread(key: str) -> dict[str, Any]:
    out = await threads.assemble(key[:120], await _entities(), await _cat(), _cards)
    if out is None:
        raise HTTPException(404, "Unknown thread entity")
    return clean.scrub_any(out)


INSIGHT_PROMPT_FMT = "Today is {d}. Produce this week's insight records now."


# ---------- pipeline and analytics ----------

@app.get("/api/pipeline")
async def pipeline() -> dict[str, Any]:
    camp, opps, ga = await asyncio.gather(
        pdp.sql(
            f"SELECT c.campaign_id, c.campaign_name, c.campaign_type, c.channel, c.spend_aud, COUNT(o.opp_id) AS opps, "
            f"SUM(o.value_aud) AS pipeline_aud FROM {T['campaigns']} c LEFT JOIN {T['opportunities']} o "
            f"ON o.source_campaign_id = c.campaign_id GROUP BY c.campaign_id, c.campaign_name, c.campaign_type, c.channel, c.spend_aud"
        ),
        _rows("opportunities"),
        _rows("web_analytics", "ORDER BY week_start"),
    )
    try:
        n_events = (await pdp.sql(f"SELECT COUNT(*) AS n FROM {T['events']}"))[0]["n"]
    except (pdp.PDPError, IndexError, KeyError):
        n_events = 0
    for c in camp:
        sp, pl = _num(c.get("spend_aud")), _num(c.get("pipeline_aud"))
        c["ratio"] = round(pl / sp, 1) if sp else None
    by_stage: dict[str, dict[str, float]] = {}
    for o in opps:
        s = by_stage.setdefault(str(o.get("stage")), {"n": 0, "value": 0.0})
        s["n"] += 1
        s["value"] += _num(o.get("value_aud"))
    cat = await _cat()
    ev_docs = [r for r in {r["id"]: r for r in cat["by_id"].values()}.values() if r["kind"] == "event"]
    return {
        "campaigns": camp, "opportunities": opps, "analytics": ga, "by_stage": by_stage,
        "events": {"loaded": bool(_num(n_events)), "summaries": [{"filename": r["filename"], "label": r["label"]} for r in ev_docs]},
    }


@app.get("/api/charts")
async def charts() -> list[dict[str, Any]]:
    async def one(key: str, vid: str) -> dict[str, Any]:
        spec = await pdp.get_json(f"{pdp.PROJ}/visualizations/{vid}.json", timeout=40)
        enc = spec.get("encoding", {})
        mark = spec.get("mark", {})
        return {
            "key": key, "title": spec.get("title") or key,
            "mark": mark.get("type") if isinstance(mark, dict) else mark,
            "x": (enc.get("x") or {}).get("field"), "y": (enc.get("y") or {}).get("field"),
            "color": (enc.get("color") or {}).get("field"), "theta": (enc.get("theta") or {}).get("field"),
            "values": (spec.get("data") or {}).get("values", []),
        }

    res = await asyncio.gather(*(one(k, v) for k, v in VIZ.items()), return_exceptions=True)
    return [r if isinstance(r, dict) else {"key": k, "error": str(r)} for (k, _), r in zip(VIZ.items(), res)]


@app.get("/api/charts/{key}.svg")
async def chart_svg(key: str) -> Response:
    vid = VIZ.get(key)
    if not vid:
        raise HTTPException(404, "Unknown chart")
    r = await pdp.call("GET", f"{pdp.PROJ}/visualizations/{vid}.svg", timeout=40)
    return Response(r.content, media_type="image/svg+xml", headers={"Cache-Control": "no-store"})


# ---------- cited answers ----------

@app.post("/api/answer")
async def answer(request: Request) -> StreamingResponse:
    body = await request.json()
    query = (body.get("query") or "").strip()
    if not query or len(query) > 400:
        raise HTTPException(400, "Ask a question of 1 to 400 characters")
    meter.take("answer")
    cat = await _cat()
    census = bool(re.search(r"\b(which|every|all|each|list|how many|what are)\b", query, re.I))
    tuning = {"result_limit": 12, "max_per_resource": 1} if census else {"result_limit": 6}

    async def gen() -> AsyncIterator[bytes]:
        t0 = time.time()
        yield _sse({"type": "start", "model": pdp.PIN_MODEL})
        raw = ""
        try:
            async for e in pdp.sse(
                "POST", f"{pdp.PROJ}/ask",
                body={"query": query, "model": pdp.PIN_MODEL, "stream": True, **tuning}, timeout=90,
            ):
                t = e.get("type")
                if t == "answer":
                    raw += e.get("text", "")
                    yield _sse({"type": "delta", "full": clean.scrub(raw, partial=True)})
                elif t == "sources":
                    r = e.get("response") or {}
                    answer_text, remap = clean.scrub_mapped(r.get("answer") or "")
                    srcs = []
                    for i, s in enumerate(r.get("sources", [])):
                        srcs.append({
                            "n": i + 1, "resource_id": s.get("resource_id"), "chunk_id": s.get("chunk_id"),
                            "text": docs.tidy(s.get("text") or "")[:1400], "spans": [[remap(int(x)) for x in sp] for sp in (s.get("citations") or []) if isinstance(sp, (list, tuple))],
                            "rerank": s.get("rerank_score"), **docs.brief(cat, s.get("resource_id", "")),
                        })
                    echo = r.get("model")
                    yield _sse({
                        "type": "sources", "answer": answer_text, "sources": srcs, "model_echo": echo,
                        "model_ok": echo in (None, pdp.PIN_MODEL), "ms": int((time.time() - t0) * 1000),
                    })
                elif t == "done":
                    yield _sse({"type": "done"})
        except pdp.PDPError as err:
            yield _sse({"type": "error", "error": f"{err.status}: {err.detail}"[:300]})

    return _stream(gen())


# ---------- journeys ----------

def _dstr(v: Any) -> str | None:
    m = re.match(r"^(\d{4}-\d{2}-\d{2})", str(v or ""))
    return m.group(1) if m else None


@app.get("/api/journey/accounts")
async def journey_accounts() -> list[dict[str, Any]]:
    rows = await _rows("opportunities")
    return [
        {"account": o.get("account_name"), "stage": o.get("stage"), "value_aud": _num(o.get("value_aud")), "opp_id": o.get("opp_id")}
        for o in sorted(rows, key=lambda o: -_num(o.get("value_aud")))
    ]


def _safe_name(v: str) -> str:
    return re.sub(r"[^A-Za-z0-9 &.,'\-]", "", v)[:80]


@app.get("/api/journey")
async def journey(account: str) -> dict[str, Any]:
    acct = _safe_name(account)
    if not acct:
        raise HTTPException(400, "Choose an account")
    q = acct.replace("'", "''")
    cat = await _cat()
    opps, camps, facts = await asyncio.gather(
        _rows("opportunities", f"WHERE account_name = '{q}'"),
        _rows("campaigns"),
        pdp.sql(
            "SELECT a.resource_id AS rid, f.fact_name, f.fact_value FROM datasets.extracted_facts a "
            "JOIN datasets.extracted_facts f ON f.resource_id = a.resource_id "
            f"WHERE a.fact_name = 'account_name' AND a.fact_value = '{q}'"
        ),
    )
    cm = {c["campaign_id"]: c for c in camps}
    ev: list[dict[str, Any]] = []
    for o in opps:
        for field, role in (("source_campaign_id", "Sourced by"), ("last_touch_campaign_id", "Last touch")):
            c = cm.get(o.get(field))
            if c:
                d = _dstr(c.get("start_date" if field == "source_campaign_id" else "end_date"))
                ev.append({"date": d, "kind": "campaign", "title": f"{role} campaign: {c['campaign_name']}",
                           "detail": f"{c.get('campaign_type', '')} - {c.get('channel', '')}".strip(" -"), "ref": {"table": "campaigns", "ref": c["campaign_id"]}})
        ev.append({"date": _dstr(o.get("created_date")), "kind": "opp", "title": f"Opportunity created: {o.get('opp_name')}",
                   "detail": f"{str(o.get('stage')).replace('_', ' ').capitalize()} - ${_num(o.get('value_aud')):,.0f} AUD", "ref": {"table": "opportunities", "ref": o.get("opp_id")}})
        if o.get("expected_close"):
            ev.append({"date": _dstr(o.get("expected_close")), "kind": "opp", "title": "Expected close", "detail": str(o.get("stage")).replace("_", " ").capitalize(), "ref": {"table": "opportunities", "ref": o.get("opp_id")}})
    byr: dict[str, dict[str, str]] = {}
    for f in facts:
        byr.setdefault(f["rid"], {})[f["fact_name"]] = f["fact_value"]
    for rid, fs in byr.items():
        rec = cat["by_id"].get(rid)
        if not rec:
            continue
        bits = []
        if fs.get("objection") and not str(fs["objection"]).lower().startswith("none"):
            bits.append(f"Objection: {fs['objection']}")
        if fs.get("competitor_mentioned") and str(fs["competitor_mentioned"]).lower() != "none":
            bits.append(f"Competitor: {fs['competitor_mentioned']}")
        if fs.get("next_step"):
            bits.append(f"Next step: {fs['next_step']}")
        ev.append({"date": rec["date"] or _dstr(fs.get("source_date")), "kind": "call" if rec["kind"] != "event" else "event",
                   "title": rec["label"], "detail": " | ".join(bits), "ref": {"doc": rec["filename"]}})
    ev = [e for e in ev if e["date"]]
    ev.sort(key=lambda e: e["date"])
    sparql = (
        'PREFIX pdp: <http://progress.com/pdp/>\n'
        f'SELECT ?res ?objection ?competitor WHERE {{\n  ?res pdp:account_name "{acct}" .\n'
        '  OPTIONAL { ?res pdp:objection ?objection }\n  OPTIONAL { ?res pdp:competitor_mentioned ?competitor }\n}'
    )
    graph = []
    try:
        res = await pdp.sparql(sparql)
        for b in res.get("results", {}).get("bindings", []):
            f = _flat(b)
            rid = (f.get("res") or "").rsplit("/", 1)[-1]
            rec = cat["by_id"].get(rid)
            graph.append({"document": rec["label"] if rec else rid[-8:], "objection": f.get("objection"), "competitor": f.get("competitor")})
    except pdp.PDPError as e:
        graph = [{"error": f"{e.status}"}]
    return {"account": acct, "events": ev, "opportunities": opps, "sparql": sparql, "graph": graph,
            "attendance_note": None}


def _flat(b: dict[str, Any]) -> dict[str, Any]:
    return {k: v.get("value") for k, v in b.items()}


# ---------- signals ----------

@app.get("/api/signals")
async def signals() -> dict[str, Any]:
    cat = await _cat()
    recs = {r["id"]: r for r in cat["by_id"].values() if r["kind"] == "scout"}
    if not recs:
        return {"items": []}
    ids = ",".join(f"'{i}'" for i in recs)
    facts = await pdp.sql(f"SELECT resource_id AS rid, fact_name, fact_value FROM datasets.extracted_facts WHERE resource_id IN ({ids})")
    byr: dict[str, dict[str, str]] = {}
    for f in facts:
        byr.setdefault(f["rid"], {})[f["fact_name"]] = f["fact_value"]
    items = []
    for rid, rec in recs.items():
        ch = await _chunks(rec)
        fs = byr.get(rid, {})
        items.append({
            "filename": rec["filename"], "label": rec["label"], "signal_type": fs.get("signal_type"),
            "date": _dstr(fs.get("source_date")), "competitor": fs.get("competitor_mentioned"),
            "feature": fs.get("feature_request"), "excerpt": (ch[0]["text"] if ch else "")[:600],
        })
    items.sort(key=lambda i: i["date"] or "", reverse=True)
    return {"items": items}


# ---------- LLM visibility ----------

@app.get("/api/visibility")
async def visibility() -> dict[str, Any]:
    rows = await _rows("llm_visibility", "ORDER BY probe_date")
    cats: dict[str, dict[str, Any]] = {}
    for r in rows:
        c = cats.setdefault(str(r.get("question_category")), {"category": r.get("question_category"), "probes": 0, "arcadia": 0, "corvexa": 0, "by_date": {}})
        a = str(r.get("arcadia_cited")).lower().startswith("true")
        v = str(r.get("corvexa_cited")).lower().startswith("true")
        c["probes"] += 1
        c["arcadia"] += a
        c["corvexa"] += v
        d = c["by_date"].setdefault(str(r.get("probe_date"))[:10], {"date": str(r.get("probe_date"))[:10], "probes": 0, "arcadia": 0, "corvexa": 0})
        d["probes"] += 1
        d["arcadia"] += a
        d["corvexa"] += v
    out = []
    for c in cats.values():
        c["by_date"] = sorted(c["by_date"].values(), key=lambda d: d["date"])
        out.append(c)
    cat = await _cat()
    snaps = [r for r in {r["id"]: r for r in cat["by_id"].values()}.values() if r["kind"] == "snapshot"]
    content = [r for r in {r["id"]: r for r in cat["by_id"].values()}.values() if r["kind"] in ("web", "enablement")]
    cfacts = {}
    if content:
        ids = ",".join(f"'{r['id']}'" for r in content)
        for f in await pdp.sql(f"SELECT resource_id AS rid, fact_name, fact_value FROM datasets.extracted_facts WHERE resource_id IN ({ids}) AND fact_name IN ('content_url','last_updated')"):
            cfacts.setdefault(f["rid"], {})[f["fact_name"]] = f["fact_value"]
    return {
        "categories": out, "rows": rows,
        "snapshots": [{"filename": r["filename"], "label": r["label"], "date": r["date"]} for r in sorted(snaps, key=lambda r: r["date"] or "")],
        "content": [{"filename": r["filename"], "label": r["label"], **cfacts.get(r["id"], {})} for r in content],
    }


# ---------- message gap ----------

_THEME = re.compile(r"^[a-z]+")


def _theme(v: Any) -> str:
    m = _THEME.match(str(v or "").strip().lower())
    return m.group(0) if m else "other"


@app.get("/api/gap")
async def gap() -> dict[str, Any]:
    cat = await _cat()
    uniq = {r["id"]: r for r in cat["by_id"].values()}
    facts = await pdp.sql(
        "SELECT resource_id AS rid, fact_name, fact_value FROM datasets.extracted_facts WHERE fact_name IN "
        "('objection','sentiment','next_step','account_name','competitor_mentioned','objections_addressed','topics_covered','content_url','last_updated')"
    )
    byr: dict[str, dict[str, str]] = {}
    for f in facts:
        byr.setdefault(f["rid"], {})[f["fact_name"]] = f["fact_value"]
    calls = [r for r in uniq.values() if r["kind"] in ("demo", "loss", "reference")]
    content = [r for r in uniq.values() if r["kind"] in ("web", "enablement")]
    themes: dict[str, dict[str, Any]] = {}
    for r in calls:
        fs = byr.get(r["id"], {})
        ob = fs.get("objection")
        if not ob or str(ob).lower().startswith("none"):
            continue
        t = themes.setdefault(_theme(ob), {"theme": _theme(ob), "calls": [], "content": []})
        t["calls"].append({
            "filename": r["filename"], "label": r["label"], "objection": ob, "account": fs.get("account_name"),
            "sentiment": fs.get("sentiment"), "next_step": fs.get("next_step"), "competitor": fs.get("competitor_mentioned"),
        })
    for t in themes.values():
        for r in content:
            fs = byr.get(r["id"], {})
            oa = str(fs.get("objections_addressed") or "")
            t["content"].append({"filename": r["filename"], "label": r["label"], "addresses": _theme(oa) == t["theme"] and not oa.lower().startswith("none"),
                                 "objections_addressed": oa, "topics": fs.get("topics_covered"), "updated": fs.get("last_updated")})
        t["calls_n"] = len(t["calls"])
        t["content_n"] = sum(1 for c in t["content"] if c["addresses"])
    out = sorted(themes.values(), key=lambda t: -t["calls_n"])
    return {"themes": out, "content_total": len(content), "calls_total": len(calls)}


# ---------- agents ----------

_CRON = re.compile(r"^(\d+) (\d+) \* \* (\d)$")
_DAYS = ["Sundays", "Mondays", "Tuesdays", "Wednesdays", "Thursdays", "Fridays", "Saturdays"]


def _cron_text(c: str | None) -> str | None:
    if not c:
        return None
    m = _CRON.match(c.strip())
    if m:
        return f"{_DAYS[int(m.group(3)) % 7]} at {int(m.group(2)):02d}:{int(m.group(1)):02d} UTC"
    return c


async def _agents() -> list[dict[str, Any]]:
    j = await pdp.get_json(f"{pdp.PROJ}/agents")
    out = []
    for a in j.get("data", []):
        if a.get("built_in") or a["name"] not in AGENT_NAMES.values():
            continue
        cfg = a.get("config", {})
        out.append({
            "id": a["id"], "name": a["name"], "description": a.get("description"), "type": cfg.get("type"),
            "schedule": cfg.get("schedule"), "schedule_text": _cron_text(cfg.get("schedule")),
            "enabled": cfg.get("enabled"), "model_id": cfg.get("model_id"), "tools": cfg.get("enabled_tools"),
            "system_prompt": cfg.get("system_prompt"), "created": a.get("created_datetime"),
            "fixed_prompt": a["name"] == AGENT_NAMES["insight"],
        })
    return out


@app.get("/api/agents")
async def agents() -> dict[str, Any]:
    ags = await _agents()

    async def runs(a: dict) -> list[dict]:
        try:
            r = await pdp.get_json(f"{pdp.PROJ}/agents/{a['id']}/runs")
        except pdp.PDPError:
            return []
        return [
            {"id": x["id"], "agent_id": a["id"], "agent": a["name"], "status": x["status"], "started": x["started_datetime"],
             "finished": x.get("finished_datetime"), "trigger": x.get("trigger"), "title": x.get("title")}
            for x in r.get("data", [])[:8]
        ]

    rr = await asyncio.gather(*(runs(a) for a in ags))
    allruns = sorted([x for r in rr for x in r], key=lambda x: x["started"], reverse=True)[:12]
    return {"agents": ags, "runs": allruns, "price_per_token": pdp.NUCLIA_TOKEN_PRICE_USD}


@app.post("/api/agents/{agent_id}/fire")
async def fire(agent_id: str, request: Request) -> dict[str, Any]:
    ags = {a["id"]: a for a in await _agents()}
    a = ags.get(agent_id)
    if not a:
        raise HTTPException(404, "Unknown agent")
    if not any(m in (a["model_id"] or "") for m in ("flash-lite", "flash", "mini", "haiku")):
        raise HTTPException(409, f"Refusing to run: agent model is {a['model_id']!r}, not a pinned cheap-tier model")
    body = await request.json() if request.headers.get("content-length") not in (None, "0") else {}
    if a["fixed_prompt"]:
        prompt = INSIGHT_PROMPT_FMT.format(d=time.strftime("%Y-%m-%d", time.gmtime()))
    else:
        prompt = (body.get("prompt") or "").strip()
        if not prompt or len(prompt) > 400:
            raise HTTPException(400, "Give the agent a task of 1 to 400 characters")
    meter.take("agent")
    r = await pdp.post_json(f"{pdp.PROJ}/agents/{agent_id}/test", {"prompt": prompt}, timeout=30)
    if a["fixed_prompt"] and feeds.webhook_url():
        asyncio.create_task(feeds.push_when_done(r["id"], agent_id, _board_for_run))
    return {"run_id": r["id"], "agent_id": agent_id, "status": r.get("status"), "model": a["model_id"]}


def _condense(run: dict[str, Any]) -> dict[str, Any]:
    spans = sorted((run.get("trace") or {}).get("spans", []), key=lambda s: s.get("started_datetime", ""))
    t0 = None
    steps: list[dict[str, Any]] = []
    final_text = None
    for s in spans:
        ts = s.get("started_datetime")
        t0 = t0 or ts
        evs = [e.get("event_type") for e in s.get("events", [])]
        dur = None
        if s.get("finished_datetime") and ts:
            try:
                from datetime import datetime
                f = datetime.fromisoformat(s["finished_datetime"].rstrip("Z"))
                b = datetime.fromisoformat(ts.rstrip("Z"))
                dur = round((f - b).total_seconds(), 1)
            except ValueError:
                dur = None
        off = None
        if t0 and ts:
            from datetime import datetime
            off = round((datetime.fromisoformat(ts.rstrip("Z")) - datetime.fromisoformat(t0.rstrip("Z"))).total_seconds(), 1)
        step: dict[str, Any] = {"events": evs, "at": off, "seconds": dur, "model": s.get("model")}
        for m in s.get("messages", []):
            for part in m.get("content", []) if isinstance(m.get("content"), list) else []:
                pt = part.get("type")
                if pt == "reasoning":
                    step["reasoning"] = (part.get("text") or "")[:500]
                elif pt == "tool_call":
                    step["tool"] = part.get("name")
                    step["tool_args"] = json.dumps(part.get("arguments"))[:600]
                elif pt == "text" and m.get("role") == "assistant":
                    step["text"] = part.get("text")
                    final_text = part.get("text")
        kind = "llm" if any(e and e.startswith("llm.") for e in evs) else "tool" if any(e and e.startswith("tool.") for e in evs) else "turn" if any(e and e.startswith("turn.") for e in evs) else "message"
        step["kind"] = kind
        steps.append(step)
    u = run.get("usage") or {}
    nt = (u.get("nuclia_input_tokens") or 0) + (u.get("nuclia_output_tokens") or 0)
    return {
        "id": run["id"], "status": run["status"], "error": run.get("error"), "steps": steps, "final": final_text,
        "usage": {
            "input_tokens": u.get("model_input_tokens"), "output_tokens": u.get("model_output_tokens"),
            "platform_tokens": round(nt, 3), "estimated_usd": round(nt * pdp.NUCLIA_TOKEN_PRICE_USD, 4),
        },
        "started": run.get("started_datetime"), "finished": run.get("finished_datetime"),
    }


@app.get("/api/agents/{agent_id}/runs/{run_id}")
async def agent_run(agent_id: str, run_id: str) -> dict[str, Any]:
    if not re.match(r"^[0-9a-f]{32}$", run_id) or not re.match(r"^[0-9a-f]{32}$", agent_id):
        raise HTTPException(404, "Unknown run")
    run = await pdp.get_json(f"{pdp.PROJ}/agents/{agent_id}/runs/{run_id}")
    return clean.scrub_any(_condense(run))


# ---------- writing studio ----------

@app.post("/api/studio/start")
async def studio_start() -> dict[str, Any]:
    running = studio.JOBS.get(studio._running or "")
    if running and running["status"] == "running":
        return {"job": running["id"], "resumed": True}
    meter.take("studio")
    job = studio.start()
    return {"job": job["id"], "resumed": False}


@app.get("/api/studio/jobs/{jid}")
async def studio_events(jid: str, request: Request, after: int = -1) -> StreamingResponse:
    job = studio.JOBS.get(jid)
    if not job:
        raise HTTPException(404, "Unknown job")

    async def gen() -> AsyncIterator[bytes]:
        i = after + 1
        idle = 0.0
        while True:
            if await request.is_disconnected():
                return
            if i < len(job["events"]):
                yield _sse(job["events"][i])
                i += 1
                idle = 0.0
                continue
            if job["status"] != "running":
                yield _sse({"step": "end", "status": job["status"]})
                return
            await asyncio.sleep(0.4)
            idle += 0.4
            if idle > 15:
                yield b": keepalive\n\n"
                idle = 0.0

    return _stream(gen())


@app.get("/api/studio/docs")
async def studio_docs() -> list[dict[str, Any]]:
    return await studio.list_docs()


@app.get("/api/studio/docs/{wid}/check")
async def studio_check(wid: str) -> dict[str, Any]:
    md = await studio.export_doc(wid)
    cat = await docs.load()
    heads = len(re.findall(r"^##\s+\S", md, re.M))
    problems = studio.validate_doc(md, set(cat["by_id"]), studio.MAX_SECTIONS)
    return {"ok": not problems, "problems": problems, "sections": heads}


@app.get("/api/studio/docs/{wid}/export")
async def studio_export(wid: str) -> PlainTextResponse:
    if not re.match(r"^[0-9a-f-]{36}$", wid):
        raise HTTPException(404, "Unknown document")
    return PlainTextResponse(await studio.export_doc(wid), media_type="text/markdown; charset=utf-8")



# ---------- governance ----------

_ACTION = {
    ("chat", "chat"): "Asked a cited question",
    ("project", "create"): "Project created",
    ("project", "update"): "Project settings changed",
    ("project", "sharing_changed"): "Project access changed",
    ("dataset", "create"): "Dataset created",
}


@app.get("/api/governance")
async def governance() -> dict[str, Any]:
    act, prin, cfg = await asyncio.gather(
        pdp.get_json(f"{pdp.BASE}/activity", params={"project_id": pdp.PROJECT_ID, "limit": 60}),
        pdp.get_json(f"{pdp.PROJ}/access/principals"),
        pdp.call("GET", f"{pdp.PROJ}/config"),
    )

    def who(uid: str | None) -> dict[str, str]:
        if uid == pdp.KEY_PRINCIPAL:
            return {"label": "Service key (API)", "kind": "API key"}
        return {"label": "Project owner", "kind": "User"}

    events = []
    for e in act.get("data", []):
        md = e.get("metadata") or {}
        detail = md.get("query") or md.get("title") or md.get("name") or ""
        events.append({
            "id": e["id"], "at": e["created_datetime"], "who": who(e.get("user_id")),
            "action": _ACTION.get((e["object_type"], e["action"])) or f"{e['object_type'].replace('_', ' ').capitalize()} {e['action'].replace('_', ' ')}",
            "object_type": e["object_type"], "message": e.get("message"), "detail": str(detail)[:200],
        })
    pins: list[dict[str, Any]] = []
    for doc in pdp.parse_multi_json(cfg.text):
        content = doc.get("content") or {}
        for name, s in (content.get("agent_settings") or {}).items():
            pins.append({"agent": name, "model_id": (s or {}).get("model_id")})
    principals = [
        {"kind": "API key" if p["type"] == "nua_key" else "User", "role": p["role"],
         "label": "Service key (API)" if p["id"] == pdp.KEY_PRINCIPAL else "Project owner"}
        for p in prin.get("data", [])
    ]
    return {"events": events, "principals": principals, "pins": pins, "pin": pdp.PIN_MODEL, "meter": meter.snapshot(), "feeds": feeds.status()}


# ---------- reveal (live MCP tools/list) ----------

_mcp_cache: tuple[float, dict] | None = None


async def _mcp() -> dict[str, Any]:
    global _mcp_cache
    if _mcp_cache and time.time() - _mcp_cache[0] < 600:
        return _mcp_cache[1]
    url = f"{pdp.PROJ}/agents/mcp/serve"
    h = {"Accept": "application/json, text/event-stream", "Content-Type": "application/json"}
    c = pdp.client()

    def unwrap(r: httpx.Response) -> dict:
        t = r.text
        if "data:" in t and not t.lstrip().startswith("{"):
            for ln in t.splitlines():
                if ln.startswith("data:"):
                    return json.loads(ln[5:])
        return r.json()

    init = await c.post(url, headers=h, timeout=30, json={
        "jsonrpc": "2.0", "id": 1, "method": "initialize",
        "params": {"protocolVersion": "2025-03-26", "capabilities": {}, "clientInfo": {"name": "beacon", "version": "1.0"}}})
    if init.status_code >= 400:
        raise pdp.PDPError(init.status_code, init.text[:200], url)
    sid = init.headers.get("mcp-session-id")
    h2 = dict(h, **({"Mcp-Session-Id": sid} if sid else {}))
    await c.post(url, headers=h2, timeout=30, json={"jsonrpc": "2.0", "method": "notifications/initialized"})
    tl = await c.post(url, headers=h2, timeout=30, json={"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
    if tl.status_code >= 400:
        raise pdp.PDPError(tl.status_code, tl.text[:200], url)
    info = unwrap(init)["result"]
    tools = unwrap(tl)["result"]["tools"]
    out = {
        "server": info.get("serverInfo", {}), "protocol": info.get("protocolVersion"),
        "tools": [{"name": t["name"], "description": (t.get("description") or "").replace("MarkLogic SQL", "SQL")[:260],
                   "params": list((t.get("inputSchema") or {}).get("properties", {}).keys())} for t in tools],
        "fetched_at": time.strftime("%H:%M:%S UTC", time.gmtime()),
    }
    _mcp_cache = (time.time(), out)
    return out


@app.get("/api/reveal")
async def reveal() -> dict[str, Any]:
    try:
        mcp = await _mcp()
        mcp_err = None
    except pdp.PDPError as e:
        mcp, mcp_err = None, f"{e.status}: {e.detail}"
    return {"mcp": mcp, "mcp_error": mcp_err, "meter": meter.snapshot(), "model": pdp.PIN_MODEL}



# ---------- static ----------

app.mount("/static", StaticFiles(directory=STATIC), name="static")


@app.get("/")
async def index() -> FileResponse:
    return FileResponse(STATIC / "index.html", headers={"Cache-Control": "no-store"})


@app.get("/{path:path}")
async def spa(path: str) -> FileResponse:
    if path.startswith("api/"):
        raise HTTPException(404, "Not found")
    return FileResponse(STATIC / "index.html", headers={"Cache-Control": "no-store"})
