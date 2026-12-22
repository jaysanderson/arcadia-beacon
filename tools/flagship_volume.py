"""Volume layer for the flagship Beacon datasets: finer-grain telemetry that rolls up exactly to the locked canon totals.

Every generator here is seeded and every roll-up is asserted against canon in tests/test_flagship_canon.py. The deal story
(8 opportunities, $2,955,000) is untouched: small deals, big telemetry.
"""
from __future__ import annotations

import csv
import random
from datetime import date, timedelta

import flagship_data as F
from flagship_data import AS_OF, CAMPAIGNS, SEED, d, iso


def alloc(total: int, weights: list[float], caps: list[int], rnd: random.Random, noise: float = 0.35) -> list[int]:
    """Split an integer total across cells in proportion to noisy weights, never above a cell's cap, summing exactly."""
    n = len(weights)
    w = [max(1e-9, x * rnd.uniform(1 - noise, 1 + noise)) for x in weights]
    out = [0] * n
    remaining = total
    active = [i for i in range(n) if caps[i] > 0]
    while remaining > 0 and active:
        sw = sum(w[i] for i in active)
        share = {i: remaining * w[i] / sw for i in active}
        taken = 0
        for i in active:
            b = min(caps[i] - out[i], int(share[i]))
            out[i] += b
            taken += b
        remaining -= taken
        if remaining > 0:
            order = sorted(active, key=lambda i: -(share[i] - int(share[i]) + rnd.random() * 1e-6))
            for i in order:
                if remaining == 0:
                    break
                if out[i] < caps[i]:
                    out[i] += 1
                    remaining -= 1
        active = [i for i in active if out[i] < caps[i]]
    if remaining:
        raise ValueError("caps too small to hold the total")
    return out


DOW = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
DAY_W = {"email": [0.6, 2.2, 1.4, 0.8, 0.5, 0.25, 0.15]}
DAY_W_DEFAULT = [1.15, 1.2, 1.2, 1.15, 1.0, 0.18, 0.12]
DEVICE_W = {"email": [0.70, 0.27, 0.03], "paid social": [0.38, 0.58, 0.04]}
DEVICE_W_DEFAULT = [0.60, 0.36, 0.04]
VISITOR_W = {"email": [0.25, 0.75], "organic search": [0.78, 0.22], "paid social": [0.7, 0.3], "paid search": [0.66, 0.34], "direct": [0.38, 0.62]}


def web_daily(web: list[dict], year_offset: int = 0, tag: int = 0) -> list[dict]:
    """Weekly channel rows -> day x device x visitor type x daypart rows that sum back to the weekly numbers exactly."""
    rnd = random.Random(SEED + 61 + tag)
    rows = []
    for wr in web:
        wk = d(wr["week_start"])
        ch = wr["channel"]
        cells = [(di, dev, vt, dp) for di in range(7) for dev in range(3) for vt in range(2) for dp in range(2)]
        wts = []
        for di, dev, vt, dp in cells:
            dw = DAY_W.get(ch, DAY_W_DEFAULT)[di]
            wts.append(dw * DEVICE_W.get(ch, DEVICE_W_DEFAULT)[dev] * VISITOR_W[ch][vt] * (0.72 if dp == 0 else 0.28))
        s = alloc(wr["sessions"], wts, [10**9] * len(cells), rnd)
        e = alloc(wr["engaged_sessions"], [x + 0.001 for x in s], s, rnd, 0.2)
        c = alloc(wr["conversions"], [x + 0.001 for x in e], e, rnd, 0.3)
        for (di, dev, vt, dp), si, ei, ci in zip(cells, s, e, c):
            if si == 0:
                continue
            rows.append({"session_date": iso(wk + timedelta(days=di)), "week_start": wr["week_start"], "day_of_week": DOW[di], "channel": ch,
                         "session_campaign": wr["session_campaign"], "landing_page": wr["landing_page"],
                         "device": ["desktop", "mobile", "tablet"][dev], "visitor_type": ["new", "returning"][vt],
                         "daypart": ["business hours", "out of hours"][dp], "sessions": si, "engaged_sessions": ei, "conversions": ci})
    return rows


FY25_BASE = {"email": 82, "organic search": 168, "paid social": 52, "paid search": 112, "direct": 655}


def web_fy25() -> list[dict]:
    """Authored prior-year weekly sessions (2025): same shape and seasonality, no Field Day lift, no pricing email, no telemetry blog launch."""
    rnd = random.Random(SEED + 25)
    rows = []
    for wk in F.mondays(date(2025, 1, 6), date(2025, 12, 15)):
        summer = 0.62 if wk < date(2025, 1, 27) else (0.86 if wk >= date(2025, 12, 15) else 1.0)
        for ch, (lp, camp) in F.CHANNELS.items():
            noise = rnd.uniform(0.93, 1.07)
            base = FY25_BASE[ch] * summer * noise
            if ch == "organic search":
                base *= 1 + 0.35 * ((wk - date(2025, 1, 6)).days / 330)
            if ch == "paid social" and date(2025, 9, 8) <= wk <= date(2025, 10, 6):
                base *= 1.6
            if ch == "direct" and date(2025, 9, 15) <= wk <= date(2025, 9, 29):
                base *= 1.2
            s = round(base)
            rate = {"email": 0.011, "organic search": 0.018, "paid social": 0.022, "paid search": 0.03, "direct": 0.012}[ch]
            eng = {"email": 0.62, "organic search": 0.57, "paid social": 0.5, "paid search": 0.65, "direct": 0.55}[ch]
            t = round({"email": 70, "organic search": 84, "paid social": 58, "paid search": 64, "direct": 79}[ch] * noise)
            rows.append({"week_start": iso(wk), "channel": ch, "session_campaign": camp, "landing_page": lp, "sessions": s,
                         "engaged_sessions": round(s * eng), "conversions": round(s * rate), "avg_engagement_time_sec": t})
    return rows


# ------------------------------------------------------------------ webinar registrations (row level, 1,480 registrations)
def _csv(path):
    with (F.CORPUS / path).open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


INDUSTRIES = ["Mining", "Utilities", "Logistics", "Transport", "Insurance", "Healthcare", "Retail", "Manufacturing", "Public sector", "Financial services"]
SENIORITY = ["Practitioner", "Manager", "Director or above"]


def webinar_registrations() -> list[dict]:
    rnd = random.Random(SEED + 71)
    sessions = {r["session_id"]: r for r in _csv("webinar/tables/webinar_sessions.csv")}
    promos = {r["promo_id"]: r for r in _csv("webinar/tables/webinar_promotions.csv")}
    att = _csv("webinar/tables/webinar_attendance.csv")
    sids = list(sessions)
    sdate = {s: d(sessions[s]["session_date"]) for s in sids}
    cap = {s: int(sessions[s]["registrants"]) for s in sids}
    regs_per_promo = {p: int(r["registrations_attributed"]) for p, r in promos.items() if int(r["registrations_attributed"]) > 0}
    # promo x session matrix; the most constrained promo (run after session 1) goes first
    order = sorted(regs_per_promo, key=lambda p: sum(1 for s in sids if d(promos[p]["run_date"]) <= sdate[s]))
    left = dict(cap)
    matrix = {}
    for p in order:
        allowed = [s for s in sids if d(promos[p]["run_date"]) <= sdate[s]]
        if p == order[-1]:
            row = [left[s] if s in allowed else 0 for s in sids]
        else:
            row = alloc(regs_per_promo[p], [left[s] if s in allowed else 0 for s in sids], [left[s] if s in allowed else 0 for s in sids], rnd, 0.15)
        matrix[p] = dict(zip(sids, row))
        for s, v in matrix[p].items():
            left[s] -= v
    assert all(v == 0 for v in left.values()) and all(sum(matrix[p].values()) == regs_per_promo[p] for p in matrix)
    # people: named contacts from the attendance table take one registration in their session
    named = {}
    for a in att:
        named.setdefault((a["session_id"], a["contact_name"]), a)
    abm_accounts = {r["account_name"] for r in _csv("webinar/tables/abm_target_accounts.csv")}
    recs = []
    for (sid, nm), a in sorted(named.items()):
        pref = ["PRM-02", "PRM-03"] if a["account_name"] in abm_accounts else ["PRM-04", "PRM-05", "PRM-06", "PRM-09"]
        if sid == "WBN-S1":
            pref = [p for p in pref if p != "PRM-06"]
        pick = next((p for p in pref if p in matrix and matrix[p][sid] > 0), None) or next(p for p in matrix if matrix[p][sid] > 0)
        matrix[pick][sid] -= 1
        recs.append({"session_id": sid, "promo_id": pick, "contact_name": nm, "account_name": a["account_name"], "named": 1})
    for p in matrix:
        for sid, n in matrix[p].items():
            for _ in range(n):
                recs.append({"session_id": sid, "promo_id": p, "contact_name": "", "account_name": "", "named": 0})
    rows = []
    for sid in sids:
        group = [r for r in recs if r["session_id"] == sid]
        rnd.shuffle(group)
        group.sort(key=lambda r: -r["named"])
        live_target = int(sessions[sid]["live_attendees"])
        avg = int(sessions[sid]["avg_watch_min"])
        named_live = {(a["contact_name"]): int(a["watch_min"]) for a in att if a["session_id"] == sid and a["mode"] == "live"}
        named_replays = {a["contact_name"] for a in att if a["session_id"] == sid and a["mode"] == "replay"}
        anon = [r for r in group if not r["named"]]
        need = live_target - len(named_live)
        w = [(3.0 if promos[r["promo_id"]]["source_type"].startswith("abm") else 1.4 if "email" in promos[r["promo_id"]]["source_type"] else 1.0) for r in anon]
        pick = set()
        pool = list(range(len(anon)))
        while len(pick) < need:
            i = rnd.choices(pool, weights=[w[j] for j in pool])[0]
            pick.add(i)
            pool.remove(i)
        anon_minutes_total = avg * live_target - sum(named_live.values())
        a_list = sorted(pick)
        base = 3
        extra = alloc(anon_minutes_total - base * len(a_list), [1.0] * len(a_list), [45 - base] * len(a_list), rnd, 0.9)
        minutes = {i: base + x for i, x in zip(a_list, extra)}
        replay_total = int(sessions[sid]["replay_views_to_30oct"])
        named_rep_n = len(named_replays)
        # replay views: every named replayer gets one; the rest of the total is spread over all registrations (attendees view less)
        remaining = replay_total - named_rep_n
        wts = [0.5 if (r["named"] and r["contact_name"] in named_live) or (not r["named"] and anon.index(r) in pick) else 1.0 for r in group]
        caps = [0 if r["named"] else 3 for r in group]
        extra_views = alloc(remaining, wts, caps, rnd, 0.5)
        for r, ev in zip(group, extra_views):
            r["replay_views"] = ev + (1 if r["contact_name"] in named_replays else 0)
        for r in group:
            if r["named"]:
                live = r["contact_name"] in named_live
                r["attended_live"] = 1 if live else 0
                r["watch_min"] = named_live.get(r["contact_name"], 0)
            else:
                i = anon.index(r)
                r["attended_live"] = 1 if i in pick else 0
                r["watch_min"] = minutes.get(i, 0)
        rows.extend(group)
    # registration dates: sends/flight days after a promo's run date, up to the day before the session
    for r in rows:
        p = promos[r["promo_id"]]
        run = d(p["run_date"])
        last = sdate[r["session_id"]] - timedelta(days=1)
        if p["source_type"] in ("abm_linkedin", "linkedin_ads", "google_search_ads", "organic_direct"):
            span = max(0, (min(last, run + timedelta(days=(75 if p["source_type"] == "abm_linkedin" else 80))) - run).days)
            off = min(span, int(rnd.triangular(0, span, span * 0.35)))
        else:
            span = max(0, (last - run).days)
            off = min(span, int(rnd.expovariate(1 / 2.2)))
        r["registered_date"] = iso(run + timedelta(days=off))
    rows.sort(key=lambda r: (r["session_id"], r["registered_date"], r["promo_id"], -r["named"], r["contact_name"]))
    out = []
    for i, r in enumerate(rows, 1):
        p = promos[r["promo_id"]]
        abm = 1 if p["source_type"].startswith("abm") or r["account_name"] in abm_accounts else (1 if rnd.random() < 0.06 else 0)
        out.append({"registration_id": f"REG-{i:04d}", "session_id": r["session_id"], "registered_date": r["registered_date"],
                    "promo_id": r["promo_id"], "promo_source_type": p["source_type"], "industry": rnd.choice(INDUSTRIES),
                    "seniority": rnd.choices(SENIORITY, [0.52, 0.33, 0.15])[0], "is_abm_target": abm,
                    "is_named_contact": r["named"], "contact_name": r["contact_name"], "account_name": r["account_name"],
                    "attended_live": r["attended_live"], "watch_min": r["watch_min"], "replay_views_to_30oct": r["replay_views"],
                    "as_of_date": iso(AS_OF)})
    return out


# ------------------------------------------------------------------ daily delivery and response events
FLIGHTS = {  # promo -> (first day, last day) for ad flights and other multi-day promotions
    "PRM-01": (date(2026, 5, 18), date(2026, 7, 27)),
    "PRM-07": (date(2026, 7, 28), date(2026, 10, 20)),
    "PRM-08": (date(2026, 7, 28), date(2026, 10, 20)),
    "PRM-10": (date(2026, 7, 28), date(2026, 10, 20)),
}
EMAIL_TAIL = 7  # opens and clicks arrive over the week after a send


def daily_events(regs: list[dict]) -> list[dict]:
    rnd = random.Random(SEED + 81)
    promos = _csv("webinar/tables/webinar_promotions.csv")
    reg_by = {}
    for r in regs:
        reg_by[(r["promo_id"], r["registered_date"])] = reg_by.get((r["promo_id"], r["registered_date"]), 0) + 1
    rows = []

    def add(day, cid, promo, channel, name, sends, opens, clicks, cost, regs_n):
        rows.append({"event_date": iso(day), "campaign_id": cid, "promo_id": promo, "channel": channel, "activity": name,
                     "sends_or_impressions": sends, "opens": opens, "clicks": clicks, "cost_aud": cost, "registrations": regs_n})

    for p in promos:
        pid = p["promo_id"]
        run = d(p["run_date"])
        n_send, n_open, n_click, cost = (int(p[k]) for k in ("sends_or_impressions", "opens", "clicks", "cost_aud"))
        if pid in FLIGHTS:
            a, b = FLIGHTS[pid]
            days = [a + timedelta(days=i) for i in range((b - a).days + 1)]
            w = [1.0 + 0.4 * (1 if x.weekday() < 5 else -0.7) for x in days]
            imp = alloc(n_send, w, [10**9] * len(days), rnd, 0.3)
            clk = alloc(n_click, [x + 0.01 for x in imp], imp if n_send else [10**9] * len(days), rnd, 0.3)
        else:
            days = [run + timedelta(days=i) for i in range(EMAIL_TAIL)]
            imp = [n_send] + [0] * (EMAIL_TAIL - 1)
            decay = [1.0, 0.45, 0.2, 0.1, 0.06, 0.03, 0.02]
            opn = alloc(n_open, decay, [10**9] * EMAIL_TAIL, rnd, 0.1) if n_open else [0] * EMAIL_TAIL
            clk = alloc(n_click, decay, [10**9] * EMAIL_TAIL, rnd, 0.1) if n_click else [0] * EMAIL_TAIL
        if pid in FLIGHTS:
            opn = [0] * len(days)
        extra_reg_days = sorted({k[1] for k in reg_by if k[0] == pid} - {iso(x) for x in days})
        for i, day in enumerate(days):
            rg = reg_by.get((pid, iso(day)), 0)
            c = cost if i == 0 else 0
            if imp[i] or opn[i] or clk[i] or rg or c:
                add(day, "CMP-004", pid, p["source_type"], p["name"], imp[i], opn[i], clk[i], c, rg)
        for ds in extra_reg_days:
            add(d(ds), "CMP-004", pid, p["source_type"], p["name"], 0, 0, 0, 0, reg_by[(pid, ds)])
    # paid campaigns: daily impressions, clicks and cost that sum to the funnel totals and to the monthly budget actuals
    for cid, channel, imps, clicks in (("CMP-003", "linkedin_ads", 182000, 2310), ("CMP-005", "google_search_ads", 74000, 3900)):
        c = CAMPAIGNS[cid]
        a, b = d(c["start_date"]), min(d(c["end_date"]), AS_OF)
        days = [a + timedelta(days=i) for i in range((b - a).days + 1)]
        w = [1.0 + (0.35 if x.weekday() < 5 else -0.6) for x in days]
        im = alloc(imps, w, [10**9] * len(days), rnd, 0.3)
        cl = alloc(clicks, [x + 0.01 for x in im], im, rnd, 0.3)
        cost = [0] * len(days)
        for m in range(1, 13):
            idx = [i for i, x in enumerate(days) if x.month == m]
            act = F.BUDGET[cid].get(m, (0, 0))[1] if idx else 0
            if idx and act:
                part = alloc(act, [w[i] for i in idx], [10**9] * len(idx), rnd, 0.2)
                for i, v in zip(idx, part):
                    cost[i] = v
        for x, i_, c_, k_ in zip(days, im, cl, cost):
            add(x, cid, "", channel, c["campaign_name"], i_, 0, c_, k_, 0)
    # CMP-001 pricing email: eight Tuesday waves that deliver the 98,000 emails
    for i in range(8):
        add(date(2026, 10, 6) + timedelta(days=7 * i), "CMP-001", "", "email", F.CNAME["CMP-001"], F.CMP001_REACHED // 8, None, None, 0, 0)
    rows.sort(key=lambda r: (r["event_date"], r["campaign_id"], r["promo_id"]))
    for r in rows:
        r["as_of_date"] = iso(AS_OF)
    return rows


def build_volume(base: dict) -> dict:
    web = base["web"]["rows"]
    web25 = web_fy25()
    regs = webinar_registrations()
    return {
        "web_daily": {"title": "Beacon - Daily web sessions by channel, device and visitor type (2026)", "rows": web_daily(web)},
        "web_fy25": {"title": "Beacon - Weekly web sessions by channel (FY25 prior year, authored)", "rows": web25},
        "registrations": {"title": "Beacon - Webinar registrations and attendance (one row per registration)", "rows": regs},
        "daily_events": {"title": "Beacon - Daily campaign delivery and response events", "rows": daily_events(regs)},
    }
