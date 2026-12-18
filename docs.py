"""Resource catalogue for the Arcadia project: friendly labels for every document the platform holds.

The platform stores filenames like DEMO-2026-11-10-veltrane-insurance.txt. The app never shows
those to a reader; it shows the label built here. The mapping is read live from the catalog
(datasets.resources), so nothing here is a second source of truth about what exists.
"""
from __future__ import annotations

import re
import time
from datetime import date
from typing import Any

import pdp

_MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
_KEEP = {"corvexa": "Corvexa", "arcadia": "Arcadia", "llm": "LLM", "sf": "SF", "ga": "GA"}


def _title(slug: str) -> str:
    return " ".join(_KEEP.get(w, w.capitalize()) for w in slug.replace("_", "-").split("-") if w)


def _dmy(y: str, m: str, d: str) -> str:
    return f"{int(d)} {_MONTHS[int(m) - 1]}"


KINDS = {
    "demo": "Demo call", "loss": "Loss review", "reference": "Reference call", "scout": "Scout finding",
    "event": "Event summary", "web": "Web page", "enablement": "Enablement", "snapshot": "LLM answer snapshot",
}


def classify(filename: str) -> dict[str, Any]:
    stem = re.sub(r"\.txt$", "", filename, flags=re.I)
    m = re.match(r"^(DEMO|LOSS|REF)-(\d{4})-(\d{2})-(\d{2})-(.+)$", stem)
    if m:
        kind = {"DEMO": "demo", "LOSS": "loss", "REF": "reference"}[m.group(1)]
        return {"kind": kind, "date": f"{m.group(2)}-{m.group(3)}-{m.group(4)}",
                "label": f"{KINDS[kind]} - {_title(m.group(5))} ({_dmy(m.group(2), m.group(3), m.group(4))})"}
    m = re.match(r"^SF-(\d+)-(.+)$", stem)
    if m:
        return {"kind": "scout", "date": None, "label": f"Scout finding SF-{m.group(1)} - {_title(m.group(2))}"}
    m = re.match(r"^EVT-(\d{4})-(\d{2})-(\d{2})-(.+)$", stem)
    if m:
        return {"kind": "event", "date": f"{m.group(1)}-{m.group(2)}-{m.group(3)}",
                "label": f"Event summary - {_title(m.group(4))} ({_dmy(m.group(1), m.group(2), m.group(3))})"}
    m = re.match(r"^SNAP-(\d{4})-(\d{2})-(\d{2})-(.+)$", stem)
    if m:
        who = _title(m.group(4)).replace("Assistant A", "assistant A").replace("Assistant B", "assistant B")
        return {"kind": "snapshot", "date": f"{m.group(1)}-{m.group(2)}-{m.group(3)}",
                "label": f"LLM answer snapshot - {who} ({_dmy(m.group(1), m.group(2), m.group(3))})"}
    m = re.match(r"^WEB-(.+)$", stem)
    if m:
        return {"kind": "web", "date": None, "label": f"Web - {_title(m.group(1))}"}
    m = re.match(r"^DOC-(.+)$", stem)
    if m:
        return {"kind": "enablement", "date": None, "label": f"Enablement - {_title(m.group(1))}"}
    return {"kind": "other", "date": None, "label": _title(stem)}


_cache: dict[str, Any] = {"at": 0.0, "by_name": {}, "by_id": {}}


async def load(force: bool = False) -> dict[str, Any]:
    if not force and time.time() - _cache["at"] < 30 and _cache["by_name"]:
        return _cache
    rows = await pdp.sql("SELECT id, filename, dataset_id FROM datasets.resources")
    by_name, by_id = {}, {}
    for r in rows:
        c = classify(r["filename"])
        rec = {"id": r["id"], "filename": r["filename"], "dataset_id": r["dataset_id"], **c}
        by_name[r["filename"].lower()] = rec
        by_name[re.sub(r"\.txt$", "", r["filename"], flags=re.I).lower()] = rec
        by_id[r["id"]] = rec
    _cache.update(at=time.time(), by_name=by_name, by_id=by_id)
    return _cache


def find(cat: dict[str, Any], name: str) -> dict[str, Any] | None:
    n = (name or "").strip().strip("[]").lower()
    return cat["by_name"].get(n) or cat["by_name"].get(re.sub(r"\.txt$", "", n))


def brief(cat: dict[str, Any], rid: str) -> dict[str, Any]:
    r = cat["by_id"].get(rid)
    if not r:
        return {"id": rid, "title": "Document", "ref": "", "filename": rid, "kind": "other"}
    return {"id": rid, "title": r["label"], "ref": KINDS.get(r["kind"], ""), "filename": r["filename"], "kind": r["kind"]}


def dpath(dataset_id: str, rid: str) -> str:
    return f"{pdp.PROJ}/datasets/{dataset_id}/resources/{rid}"
