"""Non-secret platform identifiers for the Beacon project, read from config.json (or BEACON_CONFIG).

Ids and table names are not secrets; the platform key is, and it lives only in the environment.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

_DEFAULT = {
    "tables": {
        "campaigns": "resources.campaigns",
        "opportunities": "resources.opportunities",
        "web_analytics": "resources.web_analytics",
        "llm_visibility": "resources.llm_visibility",
        "events": "resources.events",
        "event_attendance": "resources.event_attendance",
        "event_leads": "resources.event_leads",
    },
    "agents": {"insight": "marketing-insight", "chat": "marketing-chat"},
    "viz": {},
}


def load() -> dict:
    raw = os.environ.get("BEACON_CONFIG")
    if raw:
        cfg = json.loads(raw)
    else:
        p = Path(__file__).parent / "config.json"
        cfg = json.loads(p.read_text()) if p.exists() else {}
    out = json.loads(json.dumps(_DEFAULT))
    for k, v in cfg.items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k].update(v)
        else:
            out[k] = v
    return out


CFG = load()
T = CFG["tables"]
AGENT_NAMES = CFG["agents"]
VIZ = CFG["viz"]
