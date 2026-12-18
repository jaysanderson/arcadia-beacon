"""Thin, honest client for the Progress Data Platform API.

Everything the app shows comes through this module. The key never leaves the server.
Every call has a timeout, and failures surface as PDPError with the real status and body
excerpt so the UI can render an honest failure state (never a fake one).
"""
from __future__ import annotations

import base64
import json
import os
import time
from typing import Any, AsyncIterator

import httpx

ZONE_HOST = os.environ.get("PDP_ZONE_HOST", "aws-us-east-2-1.dp.progress.cloud")
ACCOUNT_ID = os.environ.get("PDP_ACCOUNT_ID", "86d1adc8-64ef-499b-86d6-72e9fd684ab0")
PROJECT_ID = os.environ.get("PDP_PROJECT_ID", "")
if not PROJECT_ID:
    raise RuntimeError("PDP_PROJECT_ID is not set (the Marketing Intelligence - Arcadia project id)")

# Cost safety: the cheapest capable tier. Every generative call pins this and reads the echo back.
PIN_MODEL = os.environ.get("PIN_MODEL", "gemini-2.5-flash-lite")
_CHEAP_MARKERS = ("flash-lite", "flash", "mini", "haiku", "nano")
if not any(m in PIN_MODEL for m in _CHEAP_MARKERS):
    raise RuntimeError(f"PIN_MODEL {PIN_MODEL!r} is not a cheap-tier model; refusing to start")
PIN_REASONING = "low"

# Published per-token price used only to cost agent runs (read from billing on 18 Dec 2026).
NUCLIA_TOKEN_PRICE_USD = float(os.environ.get("NUCLIA_TOKEN_PRICE_USD", "0.005"))

BASE = f"https://{ZONE_HOST}/api/v1/dataplatform/{ACCOUNT_ID}"
PROJ = f"{BASE}/projects/{PROJECT_ID}"


class PDPError(Exception):
    def __init__(self, status: int, detail: str, path: str = ""):
        super().__init__(f"{status} {detail[:200]}")
        self.status = status
        self.detail = detail
        self.path = path


def _load_key() -> str:
    raw = os.environ.get("PDP_NUA_KEY", "").strip().strip('"').strip("'")
    if not raw:
        raise RuntimeError("PDP_NUA_KEY is not set (put it in the app's .env or as a Fly secret)")
    jwt = raw if raw.startswith("ey") else raw[raw.find("ey"):]
    parts = jwt.split(".")
    if len(jwt) < 1000 or len(parts) != 3 or any(c.isspace() for c in jwt):
        raise RuntimeError("PDP_NUA_KEY does not look like a NUA key JWT")
    claims = json.loads(base64.urlsafe_b64decode(parts[1] + "=" * (-len(parts[1]) % 4)))
    if ZONE_HOST.split(".")[0] not in claims.get("iss", ""):
        raise RuntimeError("PDP_NUA_KEY was minted for a different zone")
    if claims.get("exp", 1 << 60) < time.time() + 86400:
        raise RuntimeError("PDP_NUA_KEY expires within 24 hours")
    return jwt


_JWT = _load_key()
KEY_PRINCIPAL = json.loads(
    base64.urlsafe_b64decode(_JWT.split(".")[1] + "=" * (-len(_JWT.split(".")[1]) % 4))
).get("sub", "")
HEADERS = {"Authorization": f"Bearer {_JWT}"}

_client: httpx.AsyncClient | None = None


def client() -> httpx.AsyncClient:
    global _client
    if _client is None:
        _client = httpx.AsyncClient(
            headers=HEADERS,
            timeout=httpx.Timeout(30.0, connect=10.0),
            limits=httpx.Limits(max_connections=40),
        )
    return _client


def _detail(r: httpx.Response) -> str:
    try:
        j = r.json()
        return j.get("detail") if isinstance(j, dict) and isinstance(j.get("detail"), str) else json.dumps(j)[:400]
    except Exception:
        return r.text[:400]


async def call(method: str, url: str, *, timeout: float = 30.0, **kw: Any) -> httpx.Response:
    try:
        r = await client().request(method, url, timeout=timeout, **kw)
    except httpx.TimeoutException:
        raise PDPError(504, f"The platform did not answer within {int(timeout)} seconds", url)
    except httpx.HTTPError as e:
        raise PDPError(502, f"Could not reach the platform ({type(e).__name__})", url)
    if r.status_code >= 400:
        raise PDPError(r.status_code, _detail(r), url)
    return r


async def get_json(url: str, *, timeout: float = 30.0, **kw: Any) -> Any:
    return (await call("GET", url, timeout=timeout, **kw)).json()


async def post_json(url: str, body: Any, *, timeout: float = 60.0, **kw: Any) -> Any:
    r = await call("POST", url, timeout=timeout, json=body, **kw)
    return r.json() if r.content else {}


async def patch_json(url: str, body: Any, *, timeout: float = 30.0) -> Any:
    r = await call("PATCH", url, timeout=timeout, json=body)
    return r.json() if r.content else {}


async def sql(query: str, *, timeout: float = 45.0) -> list[dict[str, Any]]:
    """Read-only catalog SQL. Column keys come back fully qualified; strip to the last segment."""
    j = await post_json(f"{PROJ}/catalog/sql", {"sql": query}, timeout=timeout)
    return [{k.split(".")[-1]: v for k, v in row.items()} for row in j.get("rows", [])]


async def sparql(query: str, *, timeout: float = 45.0) -> dict[str, Any]:
    j = await post_json(f"{PROJ}/catalog/sparql", {"sparql": query}, timeout=timeout)
    return j.get("result", {})


async def sse(method: str, url: str, *, body: Any = None, timeout: float = 120.0) -> AsyncIterator[dict[str, Any]]:
    """Yield parsed `data: {...}` events from an SSE response. Raises PDPError on a non-2xx start."""
    try:
        async with client().stream(method, url, json=body, timeout=httpx.Timeout(timeout, connect=10.0)) as r:
            if r.status_code >= 400:
                await r.aread()
                raise PDPError(r.status_code, _detail(r), url)
            async for line in r.aiter_lines():
                if not line.startswith("data:"):
                    continue
                payload = line[5:].strip()
                if not payload or payload == "[DONE]":
                    if payload == "[DONE]":
                        yield {"type": "done"}
                    continue
                try:
                    yield json.loads(payload)
                except json.JSONDecodeError:
                    continue
    except httpx.TimeoutException:
        raise PDPError(504, f"The platform stream stalled for more than {int(timeout)} seconds", url)
    except httpx.HTTPError as e:
        raise PDPError(502, f"The platform stream dropped ({type(e).__name__})", url)


def parse_multi_json(text: str) -> list[dict[str, Any]]:
    dec, i, out = json.JSONDecoder(), 0, []
    while i < len(text):
        while i < len(text) and text[i].isspace():
            i += 1
        if i >= len(text):
            break
        obj, i = dec.raw_decode(text, i)
        out.append(obj)
    return out
