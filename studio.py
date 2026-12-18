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
    "(4) content gaps: which published enablement and web documents do or do not answer the objections raised in the calls, and the actions that follow."
)
STEERING = (
    "Plain Australian English, no em dashes. Exactly four top-level sections, no sub-sections. Each section under 120 words. "
    "HARD GROUNDING RULES: use ONLY facts, numbers, account names, campaign names and content titles that appear in the retrieved "
    "project passages. The only companies that exist are Arcadia Software, its competitor Corvexa, and the customer accounts present "
    "in the project data. NEVER introduce an example company, person, statistic or anecdote from outside the retrieved passages - "
    "no illustrative, hypothetical or 'such as' names from general knowledge. If the retrieved passages do not support a point, "
    "write 'the data does not cover this' rather than inventing. Every named account, campaign or document must be traceable to a cited source. "
    "CITATION FORMAT: after every sentence that states a fact, cite it inline exactly as [resource-<id>, chunk_id: <n>] using the id and chunk "
    "of the retrieved passage it came from. Never use numbered footnotes, '(1)' style markers, a References list, or a bracketed title or label as a citation."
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


MIN_SOURCES = 4
_BRACKET_LABEL = re.compile(r"\[(?!resource-)[^\[\]\n]{2,80}\](?!\()")
_RES_TOKEN = re.compile(r"resource-[0-9a-f]{8,32}")


def defects(md: str, known: set[str]) -> list[str]:
    """Reasons a piece of drafted markdown cannot be shown as a cited document."""
    out: list[str] = []
    if re.search(r"^#{1,3}\s*References\b", md, re.M | re.I):
        out.append("citations were left as a plain numbered list that does not link to any project document")
    labels = _BRACKET_LABEL.findall(md)
    if labels:
        out.append(f"{len(labels)} citation marker(s) are plain bracketed text, for example {labels[0][:40]}")
    if re.search(r"no evidence available", md, re.I):
        out.append("a section reads 'No evidence available' because retrieval found nothing to ground it")
    unknown = [r for r in _RES_TOKEN.findall(md) if r not in known]
    if unknown:
        out.append(f"{len(unknown)} citation(s) point at nothing in the project")
    return out


_SRC_TOKEN = re.compile(r"\[source:\s*([^\]]*?),\s*chunk_id:\s*(\d+)\]")


def rescue_sources(md: str, citations: list[str], known: set[str]) -> str:
    """The platform lists each section's citations separately. When the text names a source only by an unresolved label,
    the chunk number plus that list identifies the document, including when the model mangled the path (suffix match)."""
    by_chunk: dict[str, set[str]] = {}
    for c in citations or []:
        m = re.search(r"\?chunk=(\d+)", c)
        if not m:
            continue
        hit = _RES_TOKEN.search(c)
        rid = hit.group(0) if hit and hit.group(0) in known else None
        if not rid:
            tail = re.findall(r"[0-9a-f]{8,}", c.split("?")[0].rsplit("/", 1)[-1])
            if tail:
                cand = [k for k in known if len(tail[-1]) >= 10 and k.endswith(tail[-1][-10:])]
                rid = cand[0] if len(cand) == 1 else None
        if rid:
            by_chunk.setdefault(m.group(1), set()).add(rid)

    def fix(m: re.Match[str]) -> str:
        ids = by_chunk.get(m.group(2), set())
        return f"[{next(iter(ids))}, chunk_id: {m.group(2)}]" if len(ids) == 1 else m.group(0)

    return _SRC_TOKEN.sub(fix, md)


def apply_rescue(md: str, sec_cites: list[list[str]], known: set[str]) -> str:
    parts = re.split(r"(?m)^(?=## )", md)
    if len(parts) == len(sec_cites) + 1:
        return parts[0] + "".join(rescue_sources(p, c, known) for p, c in zip(parts[1:], sec_cites))
    return rescue_sources(md, [c for cs in sec_cites for c in cs], known)


def validate_doc(md: str, known: set[str], expect_sections: int) -> list[str]:
    found = defects(md, known)
    heads = len(re.findall(r"^##\s+\S", md, re.M))
    if heads < expect_sections:
        found = found + [f"only {heads} of {expect_sections} planned sections are in the document"]
    srcs = {r for r in _RES_TOKEN.findall(md) if r in known}
    if len(srcs) < MIN_SOURCES:
        found = found + [f"only {len(srcs)} distinct source document(s) are cited (at least {MIN_SOURCES} are expected)"]
    return found


async def review_findings(wid: str, rid: str) -> list[dict[str, str]]:
    rv = await pdp.get_json(f"{pdp.PROJ}/writing/{wid}/reviews/{rid}")
    return [
        {"section": c.get("section_title") or "", "type": c.get("issue_type") or "", "importance": c.get("importance") or "",
         "note": (c.get("description") or "")[:240]}
        for c in rv.get("proposed_changes", [])
    ]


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

        top: list[dict] = []
        for attempt in (1, 2, 3):
            _ev(job, step="outline", status="running", note="Platform is planning the sections" if attempt == 1 else "The plan stalled or came back short, asking the platform to plan again")
            sections: list[dict] = []
            reasoning = 0
            try:
                async for e in pdp.sse("POST", f"{W}/{wid}:outline", body={}, timeout=120):
                    if e.get("type") == "reasoning":
                        reasoning += 1
                        if reasoning % 3 == 1:
                            _ev(job, step="outline", status="running", note="Planning", reasoning=(e.get("text") or "")[:160].replace("*", ""))
                    elif e.get("type") == "outline_section":
                        sections.append(e["section"])
            except pdp.PDPError as err:
                if attempt == 3 or err.status not in (502, 504):
                    raise
                continue
            top = [x for x in sections if not x.get("parent_section_id")][:MAX_SECTIONS]
            if len(top) >= MAX_SECTIONS:
                break
        if len(top) < MAX_SECTIONS:
            raise pdp.PDPError(502, f"The platform planned only {len(top)} of {MAX_SECTIONS} sections after three tries, so no draft was written")
        for x in top:
            _ev(job, step="outline", status="section", title=x.get("title"), purpose=x.get("purpose"), must_answer=x.get("must_answer", []))
        _ev(job, step="outline", status="done", note=f"{len(top)} sections planned", count=len(top))

        for x in top:
            if re.search(r"objection|buyer", x.get("title") or "", re.I):
                x["purpose"] = (x.get("purpose") or "").rstrip(". ") + ". Cite each fact inline as [resource-<id>, chunk_id: <n>] from the call transcripts and loss reviews; no footnote numbers or bracketed labels."
            if re.search(r"content|gap|action|recommend", x.get("title") or "", re.I):
                x["purpose"] = ("Name the published web pages, blog posts and enablement documents that do or do not answer the buyer objections "
                                "raised in the call transcripts (pricing, compliance evidence export), and state the follow-up actions.")
                x["must_answer"] = [
                    "Which published web or enablement documents address the pricing objection, and which are silent on it?",
                    "Which documents mention compliance evidence export, and what do the call transcripts say buyers need?",
                ]
        await pdp.post_json(f"{W}/{wid}:apply-outline", {"sections": top}, timeout=30)
        doc = await pdp.get_json(f"{W}/{wid}")
        secs = [s for s in doc.get("sections", []) if not s.get("parent_section_id")][:MAX_SECTIONS]
        _ev(job, step="apply", status="done", note="Outline applied to the document")

        cat = await docs.load()
        known = set(cat["by_id"])
        job["section_defects"] = {}
        sec_cites: list[list[str]] = []
        for i, s in enumerate(secs):
            sid = s["id"]
            _ev(job, step="write", status="start", idx=i, total=len(secs), title=s["title"])
            md_clean, n_cit, why = "", 0, []
            for attempt in (1, 2, 3):
                raw = ""
                try:
                    async for e in pdp.sse("POST", f"{W}/{wid}/sections/{sid}:generate", body={"search_limit": (8, 12, 16)[attempt - 1]}, timeout=120):
                        if e.get("type") == "text":
                            raw += e.get("text", "")
                            _ev(job, step="write", status="text", idx=i, full=sanitise(raw, partial=True))
                except pdp.PDPError as err:
                    if attempt == 3 or err.status not in (502, 504):
                        raise
                    _ev(job, step="write", status="start", idx=i, total=len(secs), title=s["title"])
                    continue
                full = await pdp.get_json(f"{W}/{wid}/sections/{sid}")
                n_cit = len(full.get("citations", []))
                md_clean = rescue_sources(await canon(full.get("content_markdown", "")), full.get("citations", []), known)
                why = defects(md_clean, known)
                if n_cit == 0 or not _RES_TOKEN.search(md_clean):
                    why = why + ["the section cites no project documents"]
                if not why:
                    break
                if attempt < 3:
                    _ev(job, step="write", status="start", idx=i, total=len(secs), title=s["title"], note="Section failed its checks; writing it once more")
            sec_cites.append(list(full.get("citations", [])) if md_clean else [])
            if why:
                job["section_defects"][s["title"]] = why
            _ev(
                job, step="write", status="done", idx=i, total=len(secs), title=s["title"],
                markdown=md_clean, n_citations=n_cit, defects=why,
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
        findings = await review_findings(wid, rv["id"])
        job["review"] = findings
        _ev(job, step="review", status="done", note=f"Review complete, {len(findings)} suggestion(s) from the platform", issues=len(findings))

        _ev(job, step="build", status="running", note="Assembling the document")
        b = await pdp.post_json(f"{W}/{wid}/builds", {}, timeout=30)
        await _poll(f"{W}/{wid}/builds/{b['id']}", {"complete", "failed", "error"}, tries=30)
        r = await pdp.call("POST", f"{W}/{wid}/builds/{b['id']}:export", params={"format": "markdown"}, timeout=60)
        job["export"] = apply_rescue(await canon(r.text), sec_cites, known)
        job["build_id"] = b["id"]
        _ev(job, step="build", status="done", note="Built and exported as markdown", chars=len(r.text))
        problems = validate_doc(job["export"], known, len(secs))
        for t, w in job["section_defects"].items():
            problems += [f"{t}: {x}" for x in w if f"{t}: {x}" not in problems]
        job["validation"] = {"ok": not problems, "problems": problems, "review": findings}
        job["status"] = "done" if not problems else "attention"
        _ev(job, step="finish", status="done" if not problems else "attention", markdown=job["export"], validation=job["validation"])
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


_check_cache: dict[tuple[str, str], dict[str, Any]] = {}


async def check_doc(wid: str, updated: str = "") -> dict[str, Any]:
    key = (wid, updated)
    if key in _check_cache:
        return _check_cache[key]
    try:
        md = await export_doc(wid)
        cat = await docs.load()
        problems = validate_doc(md, set(cat["by_id"]), MAX_SECTIONS)
    except pdp.PDPError as e:
        problems = [f"could not be read: {e.status}"]
    res = {"ok": not problems, "problems": problems}
    _check_cache[key] = res
    return res


async def list_docs() -> list[dict[str, Any]]:
    docs_ = (await pdp.get_json(f"{pdp.PROJ}/writing")).get("data", [])
    out = [
        {
            "id": d["id"], "title": d["title"], "model_id": d.get("model_id"),
            "updated": d.get("updated_datetime"), "status": d.get("status"),
            "ours": d["title"].startswith(TITLE_PREFIX),
        }
        for d in docs_
        if d.get("status") == "finished"
    ]
    out.sort(key=lambda x: x["updated"] or "", reverse=True)
    checks = await asyncio.gather(*[check_doc(x["id"], x["updated"] or "") for x in out[:6]], return_exceptions=True)
    for x, c in zip(out[:6], checks):
        x["check"] = c if isinstance(c, dict) else {"ok": False, "problems": ["check failed"]}
    return out


async def export_doc(wid: str) -> str:
    builds = await pdp.get_json(f"{pdp.PROJ}/writing/{wid}/builds")
    done = [b for b in builds if b.get("status") == "complete"]
    if not done:
        raise pdp.PDPError(404, "This document has no completed build to export")
    r = await pdp.call(
        "POST", f"{pdp.PROJ}/writing/{wid}/builds/{done[-1]['id']}:export", params={"format": "markdown"}, timeout=60
    )
    return await canon(r.text)
