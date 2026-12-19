"""BI feeds for Beacon: authenticated pull feeds (catalog SQL, unmetered) and an optional push webhook.

The PDP key never leaves the server. Feeds use their own revocable credential (FEED_TOKEN). The webhook does nothing
until DOMO_WEBHOOK_URL is configured. No model is called anywhere in this module.
"""
from __future__ import annotations

import asyncio
import csv
import hashlib
import hmac
import io
import json
import os
import secrets
import time
from collections import deque
from typing import Any, Awaitable, Callable
from urllib.parse import urlparse

import httpx
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import JSONResponse, Response

import pdp
from config import T

router = APIRouter()
MAX_ROWS = 100
RATE = (60, 60)
_hits: dict[str, deque[float]] = {}

FEEDS: dict[str, dict[str, Any]] = {
    "campaign_pipeline": {
        "about": "Campaign spend against the pipeline it sourced, one row per campaign (the return-on-spend table).",
        "columns": ["campaign_id", "campaign_name", "campaign_type", "channel", "spend_aud", "opps", "pipeline_aud", "pipeline_per_dollar"],
        "engine": "SQL",
    },
    "weekly_traffic": {
        "about": "Weekly web analytics by landing page (sessions and conversions).",
        "columns": None,
        "engine": "SQL",
    },
    "opportunities_by_stage": {
        "about": "Opportunities rolled up by stage.",
        "columns": ["stage", "opps", "value_aud"],
        "engine": "SQL",
    },
    "insight_findings": {
        "about": "The latest insight-agent run, flattened to one row per finding.",
        "columns": ["run_id", "run_started", "rank", "finding", "confidence", "value_cited_aud", "recommended_action", "evidence_count"],
        "engine": "insight agent record (read, not re-run)",
    },
    "llm_visibility": {
        "about": "AI-assistant answer probes: who each assistant cited for each buying question.",
        "columns": None,
        "engine": "SQL",
    },
}


def token() -> str:
    return os.environ.get("FEED_TOKEN", "").strip()


def _check_auth(request: Request) -> str:
    t = token()
    if not t:
        raise HTTPException(503, "BI feeds are not enabled on this deployment (no feed credential is configured)")
    h = request.headers.get("authorization", "")
    given = ""
    if h.lower().startswith("bearer "):
        given = h[7:].strip()
    elif h.lower().startswith("basic "):
        import base64
        try:
            given = base64.b64decode(h[6:]).decode().split(":", 1)[1]
        except Exception:  # noqa: BLE001
            given = ""
    if not given or not hmac.compare_digest(given.encode(), t.encode()):
        raise HTTPException(401, "A valid feed credential is required (Authorization: Bearer <token>, or HTTP Basic with the token as the password)")
    now = time.time()
    q = _hits.setdefault("feed", deque())
    while q and now - q[0] > RATE[1]:
        q.popleft()
    if len(q) >= RATE[0]:
        raise HTTPException(429, f"Feed rate limit: {RATE[0]} requests per {RATE[1]} seconds")
    q.append(now)
    return "ok"


def _clean(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [{k: v for k, v in r.items() if not k.startswith("_")} for r in rows]


async def build(name: str, board: Callable[[], Awaitable[dict[str, Any]]]) -> list[dict[str, Any]]:
    if name == "campaign_pipeline":
        rows = await pdp.sql(
            f"SELECT c.campaign_id, c.campaign_name, c.campaign_type, c.channel, c.spend_aud, COUNT(o.opp_id) AS opps, "
            f"SUM(o.value_aud) AS pipeline_aud FROM {T['campaigns']} c LEFT JOIN {T['opportunities']} o "
            f"ON o.source_campaign_id = c.campaign_id GROUP BY c.campaign_id, c.campaign_name, c.campaign_type, c.channel, c.spend_aud "
            f"ORDER BY c.campaign_id LIMIT {MAX_ROWS}"
        )
        for r in rows:
            try:
                sp, pl = float(r.get("spend_aud") or 0), float(r.get("pipeline_aud") or 0)
            except (TypeError, ValueError):
                sp = pl = 0.0
            r["pipeline_per_dollar"] = round(pl / sp, 1) if sp else None
        return rows
    if name == "weekly_traffic":
        return _clean(await pdp.sql(f"SELECT * FROM {T['web_analytics']} ORDER BY week_start LIMIT {MAX_ROWS}"))
    if name == "opportunities_by_stage":
        return await pdp.sql(f"SELECT stage, COUNT(*) AS opps, SUM(value_aud) AS value_aud FROM {T['opportunities']} GROUP BY stage ORDER BY stage LIMIT {MAX_ROWS}")
    if name == "llm_visibility":
        return _clean(await pdp.sql(f"SELECT * FROM {T['llm_visibility']} ORDER BY probe_date LIMIT {MAX_ROWS}"))
    if name == "insight_findings":
        return findings_rows(await board())
    raise HTTPException(404, "Unknown feed")


def findings_rows(b: dict[str, Any]) -> list[dict[str, Any]]:
    run = b.get("run") or {}
    out = []
    for i, c in enumerate(b.get("insights") or []):
        out.append({
            "run_id": run.get("id"), "run_started": run.get("started"), "rank": i + 1, "finding": c.get("finding"),
            "confidence": c.get("confidence"), "value_cited_aud": c.get("value_aud"),
            "recommended_action": c.get("recommended_action"), "evidence_count": len(c.get("evidence") or []),
        })
    return out


def _csv(rows: list[dict[str, Any]], columns: list[str] | None) -> str:
    cols = columns or (list(rows[0].keys()) if rows else [])
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=cols, extrasaction="ignore")
    w.writeheader()
    for r in rows:
        w.writerow({k: ("" if r.get(k) is None else r.get(k)) for k in cols})
    return buf.getvalue()


def make_routes(app: Any, board: Callable[[], Awaitable[dict[str, Any]]]) -> None:
    @app.get("/api/feeds")
    async def feeds_index() -> dict[str, Any]:
        return {
            "auth": "Authorization: Bearer <feed token>, or HTTP Basic with any username and the feed token as the password. Not the platform key.",
            "enabled": bool(token()),
            "formats": ["json", "csv"],
            "limits": f"{MAX_ROWS} rows per feed, {RATE[0]} requests per {RATE[1]} seconds. Reads are unmetered (catalog SQL, no model).",
            "feeds": [{"name": n, "about": f["about"], "columns": f["columns"] or "all columns of the typed table", "engine": f["engine"],
                       "json": f"/api/feeds/{n}.json", "csv": f"/api/feeds/{n}.csv"} for n, f in FEEDS.items()],
            "push": status(),
        }

    @app.get("/api/feeds/status")
    async def feeds_status() -> dict[str, Any]:
        return status()

    @app.get("/api/feeds/{name}.{fmt}")
    async def feed(name: str, fmt: str, request: Request) -> Response:
        if name not in FEEDS or fmt not in ("json", "csv"):
            raise HTTPException(404, "Unknown feed")
        _check_auth(request)
        rows = await build(name, board)
        cols = FEEDS[name]["columns"] or (list(rows[0].keys()) if rows else [])
        if fmt == "csv":
            return Response(_csv(rows, cols), media_type="text/csv", headers={"Cache-Control": "no-store", "Content-Disposition": f'inline; filename="{name}.csv"'})
        return JSONResponse({"feed": name, "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "row_count": len(rows), "columns": cols, "rows": rows},
                            headers={"Cache-Control": "no-store"})

    @app.post("/api/feeds/push-latest")
    async def push_latest(request: Request) -> dict[str, Any]:
        _check_auth(request)
        if not webhook_url():
            raise HTTPException(409, "Domo push is not configured (no webhook URL is set)")
        return await push_rows(findings_rows(await board()))


# ---------- push webhook ----------

_push: dict[str, Any] = {"last_at": None, "last_run": None, "last_count": 0, "last_error": None, "pushed_runs": []}


def webhook_url() -> str:
    return os.environ.get("DOMO_WEBHOOK_URL", "").strip()


def status() -> dict[str, Any]:
    u = webhook_url()
    host = urlparse(u).netloc if u else None
    return {
        "configured": bool(u), "host": host, "signed": bool(os.environ.get("DOMO_WEBHOOK_SECRET", "").strip()) if u else None,
        "last_push_at": _push["last_at"], "last_push_rows": _push["last_count"], "last_run_id": _push["last_run"], "last_error": _push["last_error"],
        "feeds_enabled": bool(token()),
    }


def sign(body: bytes) -> str | None:
    s = os.environ.get("DOMO_WEBHOOK_SECRET", "").strip()
    return "sha256=" + hmac.new(s.encode(), body, hashlib.sha256).hexdigest() if s else None


async def push_rows(rows: list[dict[str, Any]]) -> dict[str, Any]:
    url = webhook_url()
    if not url:
        return {"pushed": 0, "skipped": "not configured"}
    if not rows:
        return {"pushed": 0, "skipped": "no findings"}
    run_id = rows[0].get("run_id")
    if run_id and run_id in _push["pushed_runs"]:
        return {"pushed": 0, "skipped": "this run was already pushed"}
    sent, err = 0, None
    async with httpx.AsyncClient(timeout=15) as c:
        for r in rows:
            row = {**r, "pushed_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "source": "beacon"}
            body = json.dumps(row, default=str).encode()
            h = {"Content-Type": "application/json"}
            sg = sign(body)
            if sg:
                h["X-Hub-Signature"] = sg
            try:
                resp = await c.post(url, content=body, headers=h)
                if resp.status_code >= 400:
                    err = f"HTTP {resp.status_code}"
                    break
                sent += 1
            except httpx.HTTPError as e:
                err = type(e).__name__
                break
    _push.update(last_at=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), last_count=sent, last_run=run_id, last_error=err)
    if sent and not err and run_id:
        _push["pushed_runs"] = (_push["pushed_runs"] + [run_id])[-20:]
    return {"pushed": sent, "error": err}


async def push_when_done(run_id: str, agent_id: str, board_for_run: Callable[[str], Awaitable[dict[str, Any] | None]]) -> None:
    """After an insight run is fired through Beacon, wait for it to finish (unmetered reads) and push its findings."""
    if not webhook_url():
        return
    for _ in range(100):
        await asyncio.sleep(6)
        try:
            r = await pdp.get_json(f"{pdp.PROJ}/agents/{agent_id}/runs/{run_id}")
        except Exception:  # noqa: BLE001
            continue
        if r.get("status") in ("succeeded", "failed", "error", "cancelled"):
            if r.get("status") == "succeeded":
                b = await board_for_run(run_id)
                if b:
                    await push_rows(findings_rows(b))
            return
    _push["last_error"] = "run did not finish within 10 minutes; nothing pushed"


def mint() -> str:
    return secrets.token_urlsafe(32)
