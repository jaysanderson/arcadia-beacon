"""Writing studio: drives the platform's Assisted Writing pipeline and reports honest progress.

Pipeline (every step is a real platform call): create document -> pin model -> outline (SSE)
-> apply outline -> generate each section (SSE, streamed to the browser) -> review -> build -> export.
The document's own model_id defaults to a premium tier on creation, so it is PATCHed to the
pinned cheap model and READ BACK before any metered step runs; if the read-back differs the job aborts.
"""
from __future__ import annotations

import asyncio
import re
import time
import uuid
from datetime import datetime
from typing import Any

import clean
import docs
import pdp

MAX_SECTIONS = 4
TOPIC = (
    "Quarterly business review of Arcadia Software's Q4 2026 marketing, in exactly four sections scoped to what the project's "
    "documents say: (1) buyer objections raised in demo and loss calls, from the call transcripts; "
    "(2) field event return and pipeline, from the event summary document; "
    "(3) AI assistant visibility, Arcadia versus its competitor Corvexa, from the answer snapshot documents; "
    "(4) content gaps and recommended actions for next quarter, from the content documents."
)
STEERING = (
    "Plain Australian English, no em dashes. Exactly four top-level sections, no sub-sections. Each section under 120 words. "
    "HARD GROUNDING RULES: use ONLY facts, numbers, account names, campaign names and content titles that appear in the retrieved "
    "project passages. The only companies that exist are Arcadia Software, its competitor Corvexa, and the customer accounts present "
    "in the project data. NEVER introduce an example company, person, statistic or anecdote from outside the retrieved passages - "
    "no illustrative, hypothetical or 'such as' names from general knowledge. If the retrieved passages do not support a point, "
    "write 'the data does not cover this' rather than inventing. Every named account, campaign or document must be traceable to a cited source."
)
TITLE_PREFIX = "Beacon QBR draft"

JOBS: dict[str, dict[str, Any]] = {}
_running: str | None = None


def sanitise(text: str, partial: bool = False) -> str:
    """Every platform path is removed or turned into a [resource-id] token; the browser never receives platform URL structure."""
    return clean.scrub(clean.pre(text), tokens=True, partial=partial)


async def canon(markdown: str) -> str:
    """One canonical citation form: reference-style markers resolve to [resource-id] tokens, or fall back to plain text."""
    cat = await docs.load()
    files = {clean._norm(re.sub(r"\.txt$", "", r["filename"], flags=re.I)): r["id"] for r in cat["by_id"].values()}
    out = clean.canon_doc(sanitise(markdown), files)
    return drop_unknown(out, set(cat["by_id"]))


_ITEM = re.compile(r"\s*(resource-[0-9a-f]{8,32})(?:\s*,?\s*chunk_id:?\s*\d+)?\s*,?")


def drop_unknown(text: str, known: set[str]) -> str:
    """A model sometimes cites a dataset id as if it were a resource. Citations that resolve to nothing in the project are removed."""
    def fix(m: re.Match[str]) -> str:
        inner = m.group(1)
        if not _ITEM.match(inner):
            return m.group(0)
        kept = [it.group(0).strip().rstrip(",") for it in _ITEM.finditer(inner) if it.group(1) in known]
        return f"[{', '.join(kept)}]" if kept else ""
    return re.sub(r"\[((?:\s*resource-[0-9a-f]{8,32}(?:\s*,?\s*chunk_id:?\s*\d+)?\s*,?)+)\]", fix, text)


def _ev(job: dict, **kw: Any) -> None:
    kw["t"] = round(time.time() - job["t0"], 1)
    kw["n"] = len(job["events"])
    job["events"].append(kw)


async def _poll(url: str, done: set[str], tries: int = 45) -> dict[str, Any]:
    last: dict[str, Any] = {}
    for _ in range(tries):
        last = await pdp.get_json(url)
        if last.get("status") in done:
            return last
        await asyncio.sleep(2)
    raise pdp.PDPError(504, "The platform did not finish this step in the time allowed", url)


async def _run(job: dict) -> None:
    global _running
    W = f"{pdp.PROJ}/writing"
    try:
        title = f"{TITLE_PREFIX} - {datetime.utcnow():%d %b %H:%M} UTC"
        doc = await pdp.post_json(W, {"title": title, "topic": TOPIC, "steering_prompt": STEERING}, timeout=30)
        wid = doc["id"]
        job["doc_id"] = wid
        _ev(job, step="create", status="done", note="Writing document created", model_default=doc.get("model_id"))

        patched = await pdp.patch_json(
            f"{W}/{wid}", {"model_id": pdp.PIN_MODEL, "reasoning_effort": pdp.PIN_REASONING}
        )
        back = (await pdp.get_json(f"{W}/{wid}")).get("model_id")
        if back != pdp.PIN_MODEL or patched.get("model_id") != pdp.PIN_MODEL:
            raise pdp.PDPError(409, f"Model pin did not hold (document reads {back}); stopped before any metered step")
        job["model"] = back
        _ev(job, step="pin", status="done", note=f"Model pinned and read back: {back}", model=back)

        _ev(job, step="outline", status="running", note="Platform is planning the sections")
        sections: list[dict] = []
        reasoning = 0
        async for e in pdp.sse("POST", f"{W}/{wid}:outline", body={}, timeout=120):
            if e.get("type") == "reasoning":
                reasoning += 1
                if reasoning % 3 == 1:
                    _ev(job, step="outline", status="running", note="Planning", reasoning=(e.get("text") or "")[:160].replace("*", ""))
            elif e.get("type") == "outline_section":
                s = e["section"]
                sections.append(s)
                _ev(job, step="outline", status="section", title=s.get("title"), purpose=s.get("purpose"), must_answer=s.get("must_answer", []))
        if not sections:
            raise pdp.PDPError(502, "The platform returned an empty outline")
        top = [s for s in sections if not s.get("parent_section_id")][:MAX_SECTIONS]
        _ev(job, step="outline", status="done", note=f"{len(top)} sections planned", count=len(top))

        await pdp.post_json(f"{W}/{wid}:apply-outline", {"sections": top}, timeout=30)
        doc = await pdp.get_json(f"{W}/{wid}")
        secs = [s for s in doc.get("sections", []) if not s.get("parent_section_id")][:MAX_SECTIONS]
        _ev(job, step="apply", status="done", note="Outline applied to the document")

        for i, s in enumerate(secs):
            sid = s["id"]
            _ev(job, step="write", status="start", idx=i, total=len(secs), title=s["title"])
            raw = ""
            for attempt in (1, 2):
                raw = ""
                try:
                    async for e in pdp.sse("POST", f"{W}/{wid}/sections/{sid}:generate", body={"search_limit": 8}, timeout=120):
                        if e.get("type") == "text":
                            raw += e.get("text", "")
                            _ev(job, step="write", status="text", idx=i, full=sanitise(raw, partial=True))
                    break
                except pdp.PDPError as err:
                    if attempt == 2 or err.status not in (502, 504):
                        raise
                    _ev(job, step="write", status="start", idx=i, total=len(secs), title=s["title"])
            full = await pdp.get_json(f"{W}/{wid}/sections/{sid}")
            _ev(
                job, step="write", status="done", idx=i, total=len(secs), title=s["title"],
                markdown=await canon(full.get("content_markdown", "")), n_citations=len(full.get("citations", [])),
            )

        _ev(job, step="review", status="running", note="Platform is reviewing for consistency and duplication (usually three to six minutes)")
        rv = await pdp.post_json(
            f"{W}/{wid}/reviews", {"model_id": pdp.PIN_MODEL, "reasoning_effort": pdp.PIN_REASONING}, timeout=30
        )
        if (rv.get("settings") or {}).get("model_id") != pdp.PIN_MODEL:
            raise pdp.PDPError(409, "Review model pin did not hold; stopped")
        rv = await _poll(f"{W}/{wid}/reviews/{rv['id']}", {"complete", "failed", "error"}, tries=200)
        if rv.get("status") != "complete":
            raise pdp.PDPError(502, f"Review ended as {rv.get('status')}: {rv.get('error')}")
        _ev(job, step="review", status="done", note=f"Review complete, {rv.get('issue_count', 0)} issue(s) flagged", issues=rv.get("issue_count", 0))

        _ev(job, step="build", status="running", note="Assembling the document")
        b = await pdp.post_json(f"{W}/{wid}/builds", {}, timeout=30)
        await _poll(f"{W}/{wid}/builds/{b['id']}", {"complete", "failed", "error"}, tries=30)
        r = await pdp.call("POST", f"{W}/{wid}/builds/{b['id']}:export", params={"format": "markdown"}, timeout=60)
        job["export"] = await canon(r.text)
        job["build_id"] = b["id"]
        _ev(job, step="build", status="done", note="Built and exported as markdown", chars=len(r.text))
        job["status"] = "done"
        _ev(job, step="finish", status="done", markdown=job["export"])
    except pdp.PDPError as e:
        job["status"] = "failed"
        job["error"] = f"{e.status}: {e.detail}"[:400]
        _ev(job, step="error", status="failed", note=job["error"])
    except Exception as e:  # noqa: BLE001 - surfaced honestly to the UI
        job["status"] = "failed"
        job["error"] = f"{type(e).__name__}: {e}"[:400]
        _ev(job, step="error", status="failed", note=job["error"])
    finally:
        _running = None


def start() -> dict[str, Any]:
    global _running
    if _running and JOBS.get(_running, {}).get("status") == "running":
        return JOBS[_running]
    jid = uuid.uuid4().hex[:10]
    job = {"id": jid, "status": "running", "events": [], "t0": time.time(), "model": None}
    JOBS[jid] = job
    _running = jid
    for old in list(JOBS)[:-6]:
        JOBS.pop(old, None)
    asyncio.get_event_loop().create_task(_run(job))
    return job


def safe_md_to_blocks(md: str) -> str:
    return re.sub(r"\r\n?", "\n", md)


async def list_docs() -> list[dict[str, Any]]:
    docs_ = (await pdp.get_json(f"{pdp.PROJ}/writing")).get("data", [])
    return [
        {
            "id": d["id"], "title": d["title"], "model_id": d.get("model_id"),
            "updated": d.get("updated_datetime"), "status": d.get("status"),
            "ours": d["title"].startswith(TITLE_PREFIX),
        }
        for d in docs_
        if d.get("status") == "finished"
    ]


async def export_doc(wid: str) -> str:
    builds = await pdp.get_json(f"{pdp.PROJ}/writing/{wid}/builds")
    done = [b for b in builds if b.get("status") == "complete"]
    if not done:
        raise pdp.PDPError(404, "This document has no completed build to export")
    r = await pdp.call(
        "POST", f"{pdp.PROJ}/writing/{wid}/builds/{done[-1]['id']}:export", params={"format": "markdown"}, timeout=60
    )
    return await canon(r.text)
