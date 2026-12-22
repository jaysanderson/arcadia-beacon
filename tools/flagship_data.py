#!/usr/bin/env python3
"""Seeded generators for the Beacon flagship Domo suite (nine story datasets, a lead-ageing view and a date spine).

Every row is synthetic and disclosed. Rows that extend the existing corpus are built to tie out to canon (see
tests/test_flagship_canon.py, which must pass before any push). Reference date for every "days since" column is
21 Dec 2026, stored as the column as_of_date, never computed from the clock, so a reset reproduces identical rows.

  .venv/bin/python apps/beacon/tools/flagship_data.py --csv [DIR]   write every dataset as a CSV
"""
from __future__ import annotations

import csv
import random
import sys
from datetime import date, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
CORPUS = HERE.parents[2] / "content/research/marketing-intelligence-studio-2026-12-18/build/corpus"
AS_OF = date(2026, 12, 21)
SEED = 20261222
FICT = "Arcadia Software is a fictional demo company and every row is synthetic. "
AUTH = "Authored synthetic demo data, staged for Progress Data Platform ingest at the January 2027 reset; not a live platform read today. "


def d(s: str) -> date:
    return date.fromisoformat(s)


def iso(x) -> str:
    return x.isoformat() if x else ""


def read(name: str) -> list[dict]:
    with (CORPUS / name).open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


CAMPAIGNS = {r["campaign_id"]: r for r in read("campaigns.csv")}
OPPS = read("opportunities.csv")
PUSHED = ["CMP-001", "CMP-002", "CMP-003", "CMP-004", "CMP-005", "CMP-006", "CMP-010"]  # CMP-007 is deliberately not pushed
CNAME = {k: CAMPAIGNS[k]["campaign_name"] for k in PUSHED}
CTYPE = {k: CAMPAIGNS[k]["campaign_type"] for k in PUSHED}


def mondays(start: date, end: date):
    x = start
    while x <= end:
        yield x
        x += timedelta(days=7)


# ---------------------------------------------------------------- 1. budget plan and actual
# (plan, actual) by campaign and month number. Actuals sum to canon spend per campaign and to the monthly totals in the
# blueprint; CMP-004 months come from the run dates and costs of the webinar promotions table.
BUDGET = {
    "CMP-001": {10: (9000, 9000), 11: (9000, 9000)},
    "CMP-002": {8: (27000, 25500), 9: (63000, 59500)},
    "CMP-003": {7: (3500, 3000), 8: (5000, 4500), 9: (8000, 8000), 10: (8000, 8000), 11: (5000, 4000), 12: (5500, 4500)},
    "CMP-004": {5: (3600, 3600), 7: (6900, 6900), 8: (1500, 1500)},
    "CMP-005": {m: (3500, 3500) for m in range(7, 13)},
    "CMP-006": {9: (1500, 1500), 10: (2000, 2000), 11: (9000, 9000), 12: (2500, 2500)},
    "CMP-010": {12: (11000, 11000)},
}


def budget_rows() -> list[dict]:
    rows = []
    for m in range(5, 13):
        for cid in PUSHED:
            if m in BUDGET[cid]:
                plan, act = BUDGET[cid][m]
                rows.append({"month_start": iso(date(2026, m, 1)), "campaign_id": cid, "campaign_name": CNAME[cid],
                             "campaign_type": CTYPE[cid], "plan_aud": plan, "actual_aud": act, "as_of_date": iso(AS_OF)})
    return rows


# ---------------------------------------------------------------- 5. weekly web sessions
EMAIL_PRICING = {  # /pricing sessions from the Q4 pricing email: campaign ramp from 6 Oct; the last three weeks are canon
    "2026-10-05": 650, "2026-10-12": 980, "2026-10-19": 1150, "2026-10-26": 1320, "2026-11-02": 1480, "2026-11-09": 1590,
    "2026-11-16": 1700, "2026-11-23": 1780, "2026-11-30": 1840, "2026-12-07": 2150, "2026-12-14": 2310,
}
CANON_WEB = [  # (week, channel, landing_page, sessions, engaged, conversions, avg_engagement_time_sec): the six corpus rows verbatim
    ("2026-11-30", "email", "/pricing", 1840, 1210, 22, 74), ("2026-12-07", "email", "/pricing", 2150, 1290, 14, 61),
    ("2026-12-14", "email", "/pricing", 2310, 1240, 9, 52),
    ("2026-11-30", "organic search", "/blog/remote-site-telemetry", 310, 180, 6, 88),
    ("2026-12-07", "organic search", "/blog/remote-site-telemetry", 560, 390, 15, 131),
    ("2026-12-14", "organic search", "/blog/remote-site-telemetry", 840, 620, 27, 142),
]
CHANNELS = {  # channel -> (landing page, session_campaign)
    "email": ("/pricing", "q4-pricing-update"),
    "organic search": ("/blog/remote-site-telemetry", "(organic)"),
    "paid social": ("/webinars/platform-observability", "abm-enterprise-ops"),
    "paid search": ("/platform", "search-brand-defence"),
    "direct": ("/", "(direct)"),
}


def web_rows() -> list[dict]:
    rnd = random.Random(SEED + 5)
    canon = {(w, c, lp): (s, e, cv, t) for (w, c, lp, s, e, cv, t) in CANON_WEB}
    rows = []
    for wk in mondays(date(2026, 1, 5), date(2026, 12, 14)):
        w = iso(wk)
        summer = 0.62 if wk < date(2026, 1, 26) else (0.86 if wk >= date(2026, 12, 14) else 1.0)
        for ch, (lp, camp) in CHANNELS.items():
            key = (w, ch, lp)
            if key in canon:
                s, e, cv, t = canon[key]
            else:
                noise = rnd.uniform(0.93, 1.07)
                if ch == "email":
                    s = EMAIL_PRICING.get(w) or round(95 * summer * noise)
                    rate = 0.0135 if w >= "2026-10-05" else 0.011
                    if w >= "2026-10-05":
                        rate = 0.0152 - 0.00035 * ((wk - date(2026, 10, 5)).days // 7)
                    cv = round(s * rate)
                    e = round(s * (0.62 if w < "2026-10-05" else 0.60))
                    t = round(70 * noise)
                elif ch == "organic search":
                    grow = 1 + 0.55 * ((wk - date(2026, 1, 5)).days / 330)
                    s = round(185 * grow * summer * noise)
                    cv = round(s * 0.019)
                    e = round(s * 0.58)
                    t = round(86 * noise)
                elif ch == "paid social":
                    lift = 1.0
                    if date(2026, 7, 6) <= wk <= date(2026, 10, 26):
                        lift = 2.4
                    if date(2026, 9, 7) <= wk <= date(2026, 9, 21):
                        lift = 3.6  # Field Day week
                    base = 55 if wk < date(2026, 7, 6) else 70
                    s = round(base * lift * summer * noise)
                    cv = round(s * 0.024)
                    e = round(s * 0.5)
                    t = round(58 * noise)
                elif ch == "paid search":
                    base = 120 if wk < date(2026, 7, 1) else 210
                    s = round(base * summer * noise)
                    cv = round(s * 0.031)
                    e = round(s * 0.66)
                    t = round(64 * noise)
                else:
                    lift = 1.55 if date(2026, 9, 14) <= wk <= date(2026, 9, 28) else 1.0
                    s = round(690 * lift * summer * noise)
                    cv = round(s * 0.012)
                    e = round(s * 0.55)
                    t = round(79 * noise)
            rows.append({"week_start": w, "channel": ch, "session_campaign": camp, "landing_page": lp, "sessions": s,
                         "engaged_sessions": e, "conversions": cv, "avg_engagement_time_sec": t})
    return rows


# ---------------------------------------------------------------- 2. funnel by stage
STAGES = ["Reached", "Engaged", "Meeting", "CRM lead", "Opportunity", "Won"]
FUNNEL = {  # counts per stage, in STAGES order, with a per-campaign stage definition
    "CMP-004": ([1480, 598, 43, 12, 2, 1], ["Registrations across the three sessions", "Attended a session live", "Attendee-to-meeting conversion (7.2 percent)",
                                             "Leads created in Salesforce", "Opportunities sourced", "Closed won"]),
    "CMP-002": ([312, 236, 33, 4, 3, 0], ["Registered for Field Day", "Attended on the day", "Meetings held on the day (38 booked)",
                                          "Event leads in the CRM", "Opportunities sourced", "Closed won"]),
    "CMP-001": (None, ["Emails delivered across the nurture series", "Engaged sessions on /pricing from the email", "Pricing conversations requested",
                       "New leads created", "Opportunities sourced", "Closed won"]),
    "CMP-003": ([182000, 2310, 38, 19, 2, 0], ["LinkedIn impressions to named accounts", "Ad and gated-content clicks", "Meetings requested",
                                               "Leads created in Salesforce", "Opportunities sourced", "Closed won"]),
    "CMP-005": ([74000, 3900, 96, 41, 1, 0], ["Search impressions on brand and category terms", "Clicks", "Demo or contact requests",
                                              "Leads created in Salesforce", "Opportunities sourced", "Closed won"]),
    "CMP-006": ([410, 96, 11, 4, 0, 0], ["Integrator contacts invited", "Responded or attended", "Joint meetings held",
                                         "Leads created in Salesforce", "Opportunities sourced", "Closed won"]),
    "CMP-010": ([38, 14, 6, 2, 0, 0], ["Open deals with Corvexa in them contacted", "Opened or replied", "Meetings held",
                                       "Leads created in Salesforce", "Opportunities sourced", "Closed won"]),
}
CMP001_REACHED = 98000
CMP001_TAIL = [21, 0, 0, 0, 0]  # pricing conversations requested; no new leads, opportunities or wins


def funnel_rows(web: list[dict]) -> list[dict]:
    email_engaged = sum(r["engaged_sessions"] for r in web if r["channel"] == "email" and r["week_start"] >= "2026-10-05")
    rows = []
    for cid in PUSHED:
        counts, defs = FUNNEL[cid]
        if counts is None:
            counts = [CMP001_REACHED, email_engaged] + CMP001_TAIL[:4]
        for i, st in enumerate(STAGES):
            r = {"campaign_id": cid, "campaign_name": CNAME[cid], "stage_order": i + 1, "stage_name": st, "count": counts[i],
                 "stage_definition": defs[i], "target_count": None, "follow_up_lag_days": None, "follow_up_lag_target_days": None}
            if cid == "CMP-004" and st == "Meeting":
                r["target_count"] = 30  # 5 percent of 598 live attendees
            if cid == "CMP-002" and st == "CRM lead":
                r["follow_up_lag_days"], r["follow_up_lag_target_days"] = 9, 5
            rows.append(r)
    return rows


# ---------------------------------------------------------------- 3. opportunity stage history
# opp -> (account, created, expected_close, ordered stage entries, last customer activity (date, type), objection, competitor)
HIST = {
    "OPP-1001": [("qualified", "2026-09-02"), ("proposal", "2026-09-16"), ("negotiation", "2026-10-14"), ("stalled", "2026-11-26")],
    "OPP-1002": [("qualified", "2026-08-19"), ("proposal", "2026-09-09"), ("negotiation", "2026-10-07"), ("stalled", "2026-12-02")],
    "OPP-1003": [("qualified", "2026-09-24"), ("proposal", "2026-10-14"), ("negotiation", "2026-10-28"), ("stalled", "2026-12-04")],
    "OPP-1005": [("qualified", "2026-07-28"), ("proposal", "2026-08-25"), ("negotiation", "2026-09-22"), ("closed_lost", "2026-12-04")],
    "OPP-1006": [("qualified", "2026-09-22"), ("proposal", "2026-10-01"), ("negotiation", "2026-11-10")],
    "OPP-1007": [("qualified", "2026-09-23"), ("proposal", "2026-10-08"), ("negotiation", "2026-11-24")],
    "OPP-1008": [("qualified", "2026-09-25"), ("proposal", "2026-11-03")],
    "OPP-1010": [("qualified", "2026-08-05"), ("proposal", "2026-08-26"), ("negotiation", "2026-10-07"), ("closed_won", "2026-11-13")],
}
LAST_ACTIVITY = {  # the three stalled deals use the recorded call dates; healthy open deals have later CRM activity (authored)
    "OPP-1001": ("2026-11-12", "recorded call"), "OPP-1002": ("2026-11-18", "recorded call"), "OPP-1003": ("2026-11-20", "recorded call"),
    "OPP-1005": ("2026-12-04", "recorded call"), "OPP-1006": ("2026-12-16", "proposal review call"),
    "OPP-1007": ("2026-12-17", "technical call"), "OPP-1008": ("2026-12-11", "commercial call"), "OPP-1010": ("2026-12-02", "reference call"),
}
OBJECTION = {"OPP-1001": "pricing", "OPP-1002": "pricing", "OPP-1003": "pricing", "OPP-1005": "pricing", "OPP-1006": "product",
             "OPP-1007": "product", "OPP-1008": "product", "OPP-1010": "product"}
COMPETITOR = {"OPP-1001": "Corvexa", "OPP-1002": "Corvexa", "OPP-1003": "Corvexa", "OPP-1005": "Corvexa", "OPP-1006": "Corvexa",
              "OPP-1007": "none", "OPP-1008": "none", "OPP-1010": "none"}
CLOSED = {"closed_won", "closed_lost"}


def history_rows() -> list[dict]:
    rows = []
    for o in OPPS:
        oid = o["opp_id"]
        path = HIST[oid]
        last_act = d(LAST_ACTIVITY[oid][0])
        final = path[-1][0]
        for i, (stage, ent) in enumerate(path):
            nxt = path[i + 1][1] if i + 1 < len(path) else None
            cur = nxt is None
            is_closed = final in CLOSED
            rows.append({
                "opp_id": oid, "account_name": o["account_name"], "opp_name": o["opp_name"], "stage": stage, "entered_date": ent,
                "exited_date": nxt or "", "is_current_stage": 1 if cur else 0, "amount_aud": int(o["value_aud"]),
                "created_date": o["created_date"], "expected_close": o["expected_close"],
                "last_customer_activity_date": iso(last_act), "last_activity_type": LAST_ACTIVITY[oid][1],
                "days_silent": None if is_closed else (AS_OF - last_act).days,
                "days_to_expected_close": None if is_closed else (d(o["expected_close"]) - AS_OF).days,
                "source_campaign_id": o["source_campaign_id"], "objection_theme": OBJECTION[oid],
                "competitor_in_deal": COMPETITOR[oid], "as_of_date": iso(AS_OF),
            })
    return rows


# ---------------------------------------------------------------- 4. touchpoints on the path to pipeline
# (opp, date, campaign, channel, touch_type); None campaign = a sales call (not a marketing touch).
M = True
TOUCHES = [
    # Fenwarra: longest path, first touch in the May ABM flight, webinar-sourced, won 13 Nov
    ("OPP-1010", "2026-05-18", "CMP-004", "linkedin", "ad click"), ("OPP-1010", "2026-06-03", "CMP-004", "email", "email"),
    ("OPP-1010", "2026-06-24", "CMP-004", "linkedin", "ad click"), ("OPP-1010", "2026-07-08", "CMP-004", "email", "email"),
    ("OPP-1010", "2026-07-28", "CMP-004", "linkedin", "ad click"), ("OPP-1010", "2026-07-29", "CMP-004", "email", "email"),
    ("OPP-1010", "2026-08-06", "CMP-004", "email", "email"), ("OPP-1010", "2026-08-12", "CMP-004", "webinar", "webinar"),
    ("OPP-1010", "2026-08-15", None, "call", "technical evaluation call"), ("OPP-1010", "2026-09-22", "CMP-004", "email", "email"),
    ("OPP-1010", "2026-10-14", "CMP-004", "email", "email"), ("OPP-1010", "2026-12-02", None, "call", "reference call"),
    # Helvane: webinar-sourced, then the pricing email was the last marketing touch
    ("OPP-1001", "2026-06-03", "CMP-004", "email", "email"), ("OPP-1001", "2026-07-08", "CMP-004", "email", "email"),
    ("OPP-1001", "2026-07-28", "CMP-004", "linkedin", "ad click"), ("OPP-1001", "2026-07-29", "CMP-004", "email", "email"),
    ("OPP-1001", "2026-08-12", "CMP-004", "webinar", "webinar"), ("OPP-1001", "2026-08-29", None, "call", "demo request follow-up"),
    ("OPP-1001", "2026-09-09", "CMP-004", "webinar", "webinar"), ("OPP-1001", "2026-10-06", "CMP-001", "email", "email"),
    ("OPP-1001", "2026-10-20", "CMP-001", "email", "pricing email"), ("OPP-1001", "2026-11-12", None, "call", "commercial call"),
    # Tessergate: search-sourced, one webinar session, the pricing email last
    ("OPP-1002", "2026-07-21", "CMP-005", "search", "ad click"), ("OPP-1002", "2026-07-30", "CMP-005", "search", "ad click"),
    ("OPP-1002", "2026-08-05", "CMP-005", "search", "ad click"), ("OPP-1002", "2026-08-12", "CMP-005", "search", "ad click"),
    ("OPP-1002", "2026-08-18", "CMP-005", "search", "ad click"), ("OPP-1002", "2026-09-09", "CMP-004", "webinar", "webinar"),
    ("OPP-1002", "2026-10-14", "CMP-001", "email", "pricing email"), ("OPP-1002", "2026-11-18", None, "call", "commercial review call"),
    # Quorralyn: LinkedIn ABM sourced, the pricing email last
    ("OPP-1003", "2026-07-15", "CMP-003", "linkedin", "ad click"), ("OPP-1003", "2026-07-29", "CMP-003", "linkedin", "ad click"),
    ("OPP-1003", "2026-08-12", "CMP-003", "linkedin", "ad click"), ("OPP-1003", "2026-08-26", "CMP-003", "linkedin", "ad click"),
    ("OPP-1003", "2026-09-08", "CMP-003", "linkedin", "content download"), ("OPP-1003", "2026-09-19", "CMP-003", "linkedin", "ad click"),
    ("OPP-1003", "2026-10-06", "CMP-001", "email", "email"), ("OPP-1003", "2026-10-21", "CMP-001", "email", "pricing email"),
    ("OPP-1003", "2026-11-20", None, "call", "executive demo debrief"),
    # Drayfield: LinkedIn ABM sourced, lost to Corvexa on commercial structure
    ("OPP-1005", "2026-07-15", "CMP-003", "linkedin", "ad click"), ("OPP-1005", "2026-07-27", "CMP-003", "linkedin", "ad click"),
    ("OPP-1005", "2026-08-10", "CMP-003", "linkedin", "content download"), ("OPP-1005", "2026-08-24", "CMP-003", "linkedin", "ad click"),
    ("OPP-1005", "2026-09-02", "CMP-003", "linkedin", "ad click"), ("OPP-1005", "2026-09-21", "CMP-003", "linkedin", "ad click"),
    ("OPP-1005", "2026-10-12", "CMP-001", "email", "pricing email"), ("OPP-1005", "2026-12-04", None, "call", "loss debrief"),
    # Veltrane: Field Day sourced, the competitive-response outreach last
    ("OPP-1006", "2026-09-17", "CMP-002", "event", "event"), ("OPP-1006", "2026-10-15", "CMP-003", "linkedin", "ad click"),
    ("OPP-1006", "2026-11-10", None, "call", "solution demo"), ("OPP-1006", "2026-12-14", "CMP-010", "email", "email"),
    ("OPP-1006", "2026-12-16", None, "call", "proposal review call"),
    # Corowim: Field Day sourced, partner roundtable last
    ("OPP-1007", "2026-09-17", "CMP-002", "event", "event"), ("OPP-1007", "2026-10-01", "CMP-003", "linkedin", "ad click"),
    ("OPP-1007", "2026-11-06", "CMP-006", "partner", "partner event"), ("OPP-1007", "2026-11-14", None, "call", "technical workshop"),
    ("OPP-1007", "2026-12-17", None, "call", "technical call"),
    # Ardenvale: Field Day sourced, one webinar session, LinkedIn ABM last
    ("OPP-1008", "2026-09-17", "CMP-002", "event", "event"), ("OPP-1008", "2026-10-21", "CMP-004", "webinar", "webinar"),
    ("OPP-1008", "2026-11-18", "CMP-003", "linkedin", "ad click"), ("OPP-1008", "2026-11-24", None, "call", "solution demo"),
    ("OPP-1008", "2026-12-11", None, "call", "commercial call"),
]


def touch_rows() -> list[dict]:
    opp = {o["opp_id"]: o for o in OPPS}
    rows, n = [], 0
    for oid in [o["opp_id"] for o in OPPS]:
        ts = sorted([t for t in TOUCHES if t[0] == oid], key=lambda t: t[1])
        mk = [t for t in ts if t[2]]
        first, last = (mk[0], mk[-1]) if mk else (None, None)
        for i, t in enumerate(ts):
            n += 1
            rows.append({
                "touch_id": f"TCH-{n:03d}", "opp_id": oid, "account_name": opp[oid]["account_name"], "touch_date": t[1],
                "touch_order": i + 1, "campaign_id": t[2] or "", "campaign_name": CNAME.get(t[2], "Sales conversation"),
                "channel": t[3], "touch_type": t[4], "is_marketing_touch": 1 if t[2] else 0,
                "is_first_touch": 1 if t is first else 0, "is_last_touch": 1 if t is last else 0,
                "opp_amount_aud": int(opp[oid]["value_aud"]), "as_of_date": iso(AS_OF),
            })
    return rows


# ---------------------------------------------------------------- 6. sales call objections and requests
CALLS = [  # opp, call date (the recorded transcripts), account
    ("OPP-1006", "2026-11-10", "Veltrane Insurance"), ("OPP-1001", "2026-11-12", "Helvane Logistics"),
    ("OPP-1007", "2026-11-14", "Corowim Energy"), ("OPP-1002", "2026-11-18", "Tessergate Systems"),
    ("OPP-1003", "2026-11-20", "Quorralyn Health"), ("OPP-1008", "2026-11-24", "Ardenvale Retail Group"),
    ("OPP-1010", "2026-12-02", "Fenwarra Mining Services"), ("OPP-1005", "2026-12-04", "Drayfield Capital"),
]
# (opp, fact_type, theme, fact_value) read from the eight transcripts
FACTS = [
    ("OPP-1001", "objection", "pricing", "per-seat licensing is out of reach for 340 depot supervisors; Corvexa quoted a flat platform rate"),
    ("OPP-1002", "objection", "pricing", "new per-seat bands move the account up a tier; five-year total about forty percent above Corvexa's flat quote"),
    ("OPP-1003", "objection", "pricing", "clinical staff reclassified as full seats under the October update; 1,900 clinicians"),
    ("OPP-1005", "objection", "pricing", "tightened per-seat definitions collide with plans to double the analyst bench; lost on commercial structure"),
    ("OPP-1006", "objection", "product", "no automated compliance evidence export; regulator packs are assembled by hand"),
    ("OPP-1007", "objection", "product", "no scheduled, regulator-ready evidence export for quarterly compliance reporting"),
    ("OPP-1008", "objection", "product", "no packaged evidence export for internal audit and payment-partner requirements"),
    ("OPP-1010", "objection", "product", "mobile console behind the desktop experience (raised as a warning on a reference call)"),
    ("OPP-1006", "feature request", "compliance_reporting", "automated, scheduled compliance evidence export"),
    ("OPP-1007", "feature request", "compliance_reporting", "automated, scheduled compliance evidence export"),
    ("OPP-1008", "feature request", "compliance_reporting", "automated, scheduled compliance evidence export"),
    ("OPP-1001", "feature request", "pricing", "concurrent-usage or capped enterprise pricing model"),
    ("OPP-1003", "feature request", "pricing", "seats defined by concurrent clinical sessions"),
    ("OPP-1001", "competitor mention", "platform_comparison", "Corvexa"), ("OPP-1002", "competitor mention", "platform_comparison", "Corvexa"),
    ("OPP-1003", "competitor mention", "platform_comparison", "Corvexa"), ("OPP-1005", "competitor mention", "platform_comparison", "Corvexa"),
    ("OPP-1006", "competitor mention", "platform_comparison", "Corvexa"),
]


def objection_rows(coverage: list[dict]) -> list[dict]:
    cov = {}
    for r in coverage:
        cov[r["theme"]] = cov.get(r["theme"], 0) + r["addresses_theme"]
    opp = {o["opp_id"]: o for o in OPPS}
    call = {c[0]: c for c in CALLS}
    rows = []
    for oid, ftype, theme, val in FACTS:
        c = call[oid]
        # an objection of the "product" family is addressed by content on the compliance theme; pricing by the pricing theme
        key = "compliance_reporting" if theme == "product" else theme
        rows.append({"call_date": c[1], "account_name": c[2], "opp_id": oid, "fact_type": ftype, "theme": theme, "fact_value": val,
                     "opp_amount_aud": int(opp[oid]["value_aud"]), "assets_addressing_theme": cov.get(key, 0), "assets_total": 6,
                     "as_of_date": iso(AS_OF)})
    return rows


# ---------------------------------------------------------------- 7. content coverage by buyer theme
ASSETS = [  # id, name, type, last updated, stale claims, themes addressed (read from the six inventory documents)
    ("CNT-01", "Competing with Corvexa (battle card)", "internal battle card", "2026-08-14", 0,
     {"platform_comparison": "names Corvexa and how to win on depth", "implementation_speed": "references go live in weeks",
      "reference_stories": "cites the Fenwarra result"}),
    ("CNT-02", "Arcadia Platform overview (one-pager)", "one-pager", "2026-09-10", 0,
     {"remote_operations": "remote-site telemetry", "implementation_speed": "reference customers go live in weeks",
      "reference_stories": "cites the Fenwarra result"}),
    ("CNT-03", "Five observability trends for 2024 (blog)", "blog post", "2024-02-12", 1,
     {"remote_operations": "trend 4 names edge and remote sites"}),
    ("CNT-04", "Telemetry from remote sites (blog, refreshed)", "blog post", "2026-12-08", 0,
     {"remote_operations": "what works when the link drops", "reference_stories": "describes the Fenwarra architecture"}),
    ("CNT-05", "Arcadia Platform pricing (web page)", "web page", "2026-10-06", 0,
     {"implementation_speed": "has an implementation question"}),
    ("CNT-06", "Platform observability webinar series (landing page)", "web page", "2026-08-01", 0, {}),
]
THEMES = [("pricing", "Pricing structure"), ("compliance_reporting", "Compliance reporting"), ("platform_comparison", "Platform comparison"),
          ("remote_operations", "Remote operations"), ("implementation_speed", "Implementation speed"), ("reference_stories", "Reference stories")]


def coverage_rows() -> list[dict]:
    rows = []
    for aid, name, typ, upd, stale, themes in ASSETS:
        for key, label in THEMES:
            rows.append({"asset_id": aid, "asset_name": name, "asset_type": typ, "theme": key, "theme_label": label,
                         "addresses_theme": 1 if key in themes else 0, "evidence_note": themes.get(key, "does not address this theme"),
                         "last_updated": upd, "has_stale_claims": stale, "as_of_date": iso(AS_OF)})
    return rows


# ---------------------------------------------------------------- 8. market and competitor signals timeline
SIGNALS = [
    ("2026-08-12", "Arcadia activity", "Arcadia", "Webinar session 1 runs (telemetry foundations)", "campaign file CMP-004", 0),
    ("2026-09-09", "Arcadia activity", "Arcadia", "Webinar session 2 runs (correlation in practice)", "campaign file CMP-004", 0),
    ("2026-09-17", "Arcadia activity", "Arcadia", "Field Day Sydney: 236 attend, three opportunities follow", "event summary EVT-01", 1480000),
    ("2026-10-06", "Arcadia activity", "Arcadia", "Q4 pricing update: per-seat definitions tightened and the pricing email begins", "pricing page and campaign CMP-001", 790000),
    ("2026-10-21", "Arcadia activity", "Arcadia", "Webinar session 3 runs (dashboards to decisions)", "campaign file CMP-004", 0),
    ("2026-11-21", "market signal", "ANZ enterprise buyers", "Procurement survey: 61 percent now require audit evidence export in RFPs (38 percent in 2025)", "scout finding SF-04", 1480000),
    ("2026-11-27", "analyst mention", "Corvexa", "Year-end analyst note names Corvexa the one to watch and Arcadia a capability leader with a complexity problem at the commercial layer", "scout finding SF-02", 0),
    ("2026-12-02", "competitor launch", "Corvexa", "Corvexa Fabric 3.0 announced with scheduled compliance evidence packs (claims unvalidated)", "scout finding SF-03", 1480000),
    ("2026-12-04", "Arcadia activity", "Arcadia", "Drayfield Capital closes lost on commercial structure", "loss debrief", 0),
    ("2026-12-08", "Arcadia activity", "Arcadia", "Remote-site telemetry blog refreshed", "content inventory", 0),
    ("2026-12-09", "competitor pricing", "Corvexa", "Corvexa public pricing page moves from per-seat tiers to a flat platform rate (previous capture on 11 Nov showed per-seat)", "scout finding SF-01", 790000),
    ("2026-12-11", "Arcadia activity", "Arcadia", "Competitive response campaign begins", "campaign file CMP-010", 480000),
    ("2026-12-15", "competitor hiring", "Corvexa", "Corvexa opens eight ANZ go-to-market roles in five weeks", "scout finding SF-05", 0),
]
SIGNAL_BASIS = {
    "2026-09-17": "pipeline sourced by Field Day (three opportunities)",
    "2026-10-06": "stalled pipeline in deals that raised pricing (three deals)",
    "2026-11-21": "open pipeline in deals that asked for compliance evidence export (three deals)",
    "2026-12-02": "open pipeline in deals that asked for compliance evidence export (three deals)",
    "2026-12-09": "stalled pipeline in deals that raised pricing (three deals)",
    "2026-12-11": "open pipeline in a deal where Corvexa was named and the response campaign now targets (Veltrane)",
}


def signal_rows() -> list[dict]:
    rows = []
    for i, (dt, typ, subj, summ, src, rel) in enumerate(SIGNALS):
        rows.append({"signal_id": f"SIG-{i + 1:02d}", "signal_date": dt, "signal_type": typ, "subject": subj, "summary": summ,
                     "source_ref": src, "relevance_to_open_pipeline_aud": rel,
                     "relevance_basis": SIGNAL_BASIS.get(dt, "not linked to a dollar figure") if rel else "not linked to a dollar figure",
                     "as_of_date": iso(AS_OF)})
    return rows


# ---------------------------------------------------------------- 9. quarterly targets (authored)
def target_rows() -> list[dict]:
    q = [("2026-Q3", "2026-07-01", 1200000, 400000), ("2026-Q4", "2026-10-01", 1800000, 600000),
         ("2027-Q1", "2027-01-01", 2250000, 750000), ("2027-Q2", "2027-04-01", 2700000, 900000)]
    return [{"quarter": a, "quarter_start": b, "pipeline_target_aud": c, "bookings_target_aud": e,
             "note": "Authored target for the demo; not an Arcadia plan figure", "is_authored_target": 1, "as_of_date": iso(AS_OF)}
            for (a, b, c, e) in q]


# ---------------------------------------------------------------- 10. calendar weeks
def calendar_rows() -> list[dict]:
    rows = []
    for wk in mondays(date(2026, 1, 5), date(2026, 12, 28)):
        q = (wk.month - 1) // 3 + 1
        rows.append({"week_start": iso(wk), "week_end": iso(wk + timedelta(days=6)), "month_start": iso(wk.replace(day=1)), "quarter": f"{wk.year}-Q{q}"})
    return rows


# ---------------------------------------------------------------- 11. webinar lead ageing (derived from the Salesforce leads export)
def lead_ageing_rows() -> list[dict]:
    leads = read("webinar/tables/sfdc_leads.csv")
    by_co = {}
    for l in leads:
        by_co.setdefault(l["Company"], []).append(l)
    rows = []
    for l in leads:
        contacted = l["Status"] != "Open - Not Contacted"
        others = [x for x in by_co[l["Company"]] if x is not l and x["Status"] == "Working - Contacted"]
        rows.append({"lead_id": l["Id"], "lead_name": f'{l["FirstName"]} {l["LastName"]}', "title": l["Title"], "account_name": l["Company"],
                     "status": l["Status"], "is_new_logo": 1 if l["New_Logo__c"] == "true" else 0, "created_date": l["CreatedDate"],
                     "days_since_created": (AS_OF - d(l["CreatedDate"])).days, "is_waiting_for_first_call": 0 if contacted else 1,
                     "colleague_already_being_worked": 1 if others else 0, "as_of_date": iso(AS_OF)})
    return rows


# ---------------------------------------------------------------- registry
def build_all() -> dict:
    web = web_rows()
    cov = coverage_rows()
    out = {
        "budget": ("Beacon - Marketing budget plan and actual (by campaign and month)", budget_rows()),
        "funnel": ("Beacon - Campaign funnel by stage (one row per campaign per stage)", funnel_rows(web)),
        "history": ("Beacon - Opportunity stage history (one row per opportunity per stage entry)", history_rows()),
        "touches": ("Beacon - Touchpoints on the path to pipeline (one row per touch per deal)", touch_rows()),
        "web": ("Beacon - Weekly web sessions by channel (2026)", web),
        "objections": ("Beacon - Sales call objections and requests (one row per fact per call)", objection_rows(cov)),
        "coverage": ("Beacon - Content coverage by buyer theme (one row per asset per theme)", cov),
        "signals": ("Beacon - Market and competitor signals timeline", signal_rows()),
        "targets": ("Beacon - Quarterly pipeline and bookings targets", target_rows()),
        "calendar": ("Beacon - Calendar weeks (date spine)", calendar_rows()),
        "lead_ageing": ("Beacon - Webinar lead ageing (days since created at 21 Dec 2026)", lead_ageing_rows()),
    }
    base = {k: {"title": t, "rows": r} for k, (t, r) in out.items()}
    import flagship_extract as X
    import flagship_volume as V
    opp_amt = {o["opp_id"]: int(o["value_aud"]) for o in OPPS}
    base.update(V.build_volume(base))
    base["call_evidence"] = {"title": "Beacon - Call evidence (statements extracted from sales call transcripts)", "rows": X.call_evidence(opp_amt)}
    base["webinar_segments"] = {"title": "Beacon - Webinar session content (transcript segments by topic)", "rows": X.webinar_segments()}
    base["email_facts"] = {"title": "Beacon - Marketing email facts (read from the campaign emails)", "rows": X.email_facts()}
    base["ad_variants"] = {"title": "Beacon - Ad copy variants (read from the webinar ad copy set)", "rows": X.ad_variants()}
    return base


def write_csv(rows: list[dict], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    cols = list(rows[0].keys())
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        for r in rows:
            w.writerow({k: ("" if r.get(k) is None else r.get(k)) for k in cols})


if __name__ == "__main__":
    if "--csv" in sys.argv:
        i = sys.argv.index("--csv")
        out = Path(sys.argv[i + 1]) if len(sys.argv) > i + 1 else HERE / "out" / "flagship"
        for k, v in build_all().items():
            write_csv(v["rows"], out / f"{k}.csv")
            print(f'{k}: {len(v["rows"])} rows -> {out / (k + ".csv")}')
    else:
        for k, v in build_all().items():
            print(f'{k}: {len(v["rows"])} rows  {v["title"]}')
