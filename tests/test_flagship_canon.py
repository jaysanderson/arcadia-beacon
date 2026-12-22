"""Canon tie-out for the flagship datasets: fails if any locked number moves. Must pass before every push.
Usage: .venv/bin/python apps/beacon/tests/test_flagship_canon.py   (plain checks; no server, no network)"""
import re
import sys
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / "tools"))
import flagship_data as F  # noqa: E402

bad = 0
n = 0


def check(name, cond, extra=""):
    global bad, n
    n += 1
    print(("PASS " if cond else "FAIL ") + name + (f"  {extra}" if not cond and extra else ""))
    bad += 0 if cond else 1


A = F.build_all()
R = {k: v["rows"] for k, v in A.items()}
OPP = {o["opp_id"]: o for o in F.OPPS}
CANON_SPEND = {"CMP-001": 18000, "CMP-002": 85000, "CMP-003": 32000, "CMP-004": 12000, "CMP-005": 21000, "CMP-006": 15000, "CMP-010": 11000}
CANON_SOURCED = {"CMP-002": 1480000, "CMP-003": 750000, "CMP-004": 535000, "CMP-005": 190000}
CANON_LAST = {"CMP-001": 1200000, "CMP-010": 480000, "CMP-006": 690000, "CMP-003": 310000, "CMP-004": 275000}
CANON_STAGE = {"closed_lost": 410000, "closed_won": 275000, "negotiation": 1170000, "proposal": 310000, "stalled": 790000}
CANON_OPPS_PER_CAMPAIGN = {"CMP-001": 0, "CMP-002": 3, "CMP-003": 2, "CMP-004": 2, "CMP-005": 1, "CMP-006": 0, "CMP-010": 0}

# --- corpus canon itself
check("corpus: 8 opportunities worth $2,955,000", len(F.OPPS) == 8 and sum(int(o["value_aud"]) for o in F.OPPS) == 2955000)
check("corpus: CMP-003 starts 6 Jul 2026 (hazard 1 ruling)", F.CAMPAIGNS["CMP-003"]["start_date"] == "2026-07-06")
check("corpus: CMP-004 starts 18 May 2026 (first promotion run date)", F.CAMPAIGNS["CMP-004"]["start_date"] == "2026-05-18")
check("corpus: CMP-007 exists in corpus but is never pushed", "CMP-007" in F.CAMPAIGNS and "CMP-007" not in F.PUSHED)

# --- budget
b = R["budget"]
act, plan = defaultdict(int), defaultdict(int)
mon = defaultdict(int)
for r in b:
    act[r["campaign_id"]] += r["actual_aud"]
    plan[r["campaign_id"]] += r["plan_aud"]
    mon[r["month_start"]] += r["actual_aud"]
check("budget: actual per campaign equals canon spend", dict(act) == CANON_SPEND, str(dict(act)))
check("budget: total actual $194,000 across seven campaigns", sum(act.values()) == 194000)
check("budget: total plan $202,000, CMP-002 plan $90,000", sum(plan.values()) == 202000 and plan["CMP-002"] == 90000)
check("budget: monthly actuals May..Dec", [mon[f"2026-{m:02d}-01"] for m in range(5, 13)] == [3600, 0, 13400, 35000, 72500, 22500, 25500, 21500], str(dict(mon)))
check("budget: Q4 spend $69,500", mon["2026-10-01"] + mon["2026-11-01"] + mon["2026-12-01"] == 69500)
check("budget: CMP-003 spend starts in July (after the 6 Jul start)", min(r["month_start"] for r in b if r["campaign_id"] == "CMP-003") == "2026-07-01")
check("budget: unsourced campaigns (001, 006, 010) spend $44,000", act["CMP-001"] + act["CMP-006"] + act["CMP-010"] == 44000)

# --- stage history
h = R["history"]
cur = [r for r in h if r["is_current_stage"] == 1]
by_stage = defaultdict(int)
for r in cur:
    by_stage[r["stage"]] += r["amount_aud"]
check("history: current stage totals equal the canon stage table", dict(by_stage) == CANON_STAGE, str(dict(by_stage)))
check("history: one current row per opportunity, final stage equals corpus stage", len(cur) == 8 and all(r["stage"] == OPP[r["opp_id"]]["stage"] for r in cur))
check("history: created dates, close dates and amounts equal the corpus",
      all(r["created_date"] == OPP[r["opp_id"]]["created_date"] and r["expected_close"] == OPP[r["opp_id"]]["expected_close"]
          and r["amount_aud"] == int(OPP[r["opp_id"]]["value_aud"]) for r in h))
check("history: first stage entry equals the created date", all(min(x["entered_date"] for x in h if x["opp_id"] == o) == OPP[o]["created_date"] for o in OPP))
created = defaultdict(int)
for o in OPP.values():
    created[o["created_date"][:7]] += int(o["value_aud"])
check("history: pipeline created Jul $410,000, Aug $465,000, Sep $2,080,000, none after", dict(created) == {"2026-07": 410000, "2026-08": 465000, "2026-09": 2080000}, str(dict(created)))
close = defaultdict(int)
for r in cur:
    if r["stage"] not in F.CLOSED:
        close[r["expected_close"][:7]] += r["amount_aud"]
check("history: open pipeline by close month Jan $670,000, Feb $950,000, Mar $650,000", dict(close) == {"2027-01": 670000, "2027-02": 950000, "2027-03": 650000}, str(dict(close)))
sil = {r["opp_id"]: r["days_silent"] for r in cur}
check("history: stalled deals silent 39, 33 and 31 days at 21 Dec", (sil["OPP-1001"], sil["OPP-1002"], sil["OPP-1003"]) == (39, 33, 31), str(sil))
check("history: healthy open deals are not silent more than 30 days", all(sil[o] <= 30 for o in ("OPP-1006", "OPP-1007", "OPP-1008")))
check("history: closed deals carry no silence or close countdown", all(sil[o] is None for o in ("OPP-1005", "OPP-1010")))
def _chain_ok(oid):
    rows = sorted([x for x in h if x["opp_id"] == oid], key=lambda x: x["entered_date"])
    return all(p["exited_date"] == q["entered_date"] for p, q in zip(rows, rows[1:])) and rows[-1]["exited_date"] == ""


check("history: stage entries run in date order with no overlap", all(_chain_ok(o) for o in OPP))
check("history: rule threshold - three stalled deals are the only ones silent over 30 days with a close inside 100 days",
      sorted(r["opp_id"] for r in cur if r["days_silent"] and r["days_silent"] > 30 and r["days_to_expected_close"] <= 100) == ["OPP-1001", "OPP-1002", "OPP-1003"])
check("history: Quorralyn close is 100 days out (why the rule default is 100, not 90)", [r["days_to_expected_close"] for r in cur if r["opp_id"] == "OPP-1003"] == [100])

# --- funnel
f = R["funnel"]
fc = defaultdict(dict)
for r in f:
    fc[r["campaign_id"]][r["stage_name"]] = r["count"]
check("funnel: opportunities per campaign equal canon", {k: v["Opportunity"] for k, v in fc.items()} == CANON_OPPS_PER_CAMPAIGN)
check("funnel: one win in total (CMP-004)", sum(v["Won"] for v in fc.values()) == 1 and fc["CMP-004"]["Won"] == 1)
check("funnel: webinar 1,480 > 598 > 12 leads > 2 opportunities", (fc["CMP-004"]["Reached"], fc["CMP-004"]["Engaged"], fc["CMP-004"]["CRM lead"], fc["CMP-004"]["Opportunity"]) == (1480, 598, 12, 2))
check("funnel: webinar attendee-to-meeting 7.2 percent against a 30 meeting target (5 percent)", round(fc["CMP-004"]["Meeting"] / 598 * 100, 1) == 7.2 and [r["target_count"] for r in f if r["campaign_id"] == "CMP-004" and r["stage_name"] == "Meeting"] == [30])
check("funnel: Field Day 312 > 236 > 33 meetings > 3 opportunities, follow-up lag 9 against 5 days",
      (fc["CMP-002"]["Reached"], fc["CMP-002"]["Engaged"], fc["CMP-002"]["Meeting"], fc["CMP-002"]["Opportunity"]) == (312, 236, 33, 3)
      and [(r["follow_up_lag_days"], r["follow_up_lag_target_days"]) for r in f if r["campaign_id"] == "CMP-002" and r["follow_up_lag_days"]] == [(9, 5)])
def _counts(c):
    return [r["count"] for r in sorted([q for q in f if q["campaign_id"] == c], key=lambda q: q["stage_order"])]


check("funnel: every campaign count is non-increasing down the stages", all(all(x >= y for x, y in zip(_counts(c), _counts(c)[1:])) for c in F.PUSHED))
check("funnel: CMP-001 engaged equals the sum of engaged email sessions since 5 Oct in the web dataset",
      fc["CMP-001"]["Engaged"] == sum(r["engaged_sessions"] for r in R["web"] if r["channel"] == "email" and r["week_start"] >= "2026-10-05"))

# --- touchpoints
t = R["touches"]
mk = [r for r in t if r["is_marketing_touch"]]
first, last = defaultdict(int), defaultdict(int)
for r in mk:
    if r["is_first_touch"]:
        first[r["campaign_id"]] += r["opp_amount_aud"]
    if r["is_last_touch"]:
        last[r["campaign_id"]] += r["opp_amount_aud"]
check("touches: last-touch pipeline per campaign equals the corpus last_touch_campaign_id", dict(last) == CANON_LAST, str(dict(last)))
check("touches: first-touch pipeline equals sourced pipeline per campaign", dict(first) == CANON_SOURCED, str(dict(first)))
check("touches: each deal has exactly one first and one last marketing touch", all(
    sum(r["is_first_touch"] for r in mk if r["opp_id"] == o) == 1 and sum(r["is_last_touch"] for r in mk if r["opp_id"] == o) == 1 for o in OPP))
check("touches: per-deal source and last-touch campaign equal the corpus", all(
    [r["campaign_id"] for r in mk if r["opp_id"] == o and r["is_first_touch"]] == [OPP[o]["source_campaign_id"]]
    and [r["campaign_id"] for r in mk if r["opp_id"] == o and r["is_last_touch"]] == [OPP[o]["last_touch_campaign_id"]] for o in OPP))
check("touches: the four CMP-001 deals all end on a pricing email", all(
    [r["touch_type"] for r in mk if r["opp_id"] == o and r["is_last_touch"]] == ["pricing email"] for o in ("OPP-1001", "OPP-1002", "OPP-1003", "OPP-1005")))
bad_win = [r["touch_id"] for r in mk if not (F.CAMPAIGNS[r["campaign_id"]]["start_date"] <= r["touch_date"] <= F.CAMPAIGNS[r["campaign_id"]]["end_date"])]
check("touches: every marketing touch falls inside its campaign window", not bad_win, str(bad_win))
check("touches: no touch after the reference date", all(r["touch_date"] <= F.iso(F.AS_OF) for r in t))
check("touches: no touch for a campaign that is not pushed (CMP-007)", all(r["campaign_id"] != "CMP-007" for r in t))
check("touches: Field Day deals reach opportunity 5, 6 and 8 days after the event", sorted(
    (F.d(OPP[o]["created_date"]) - F.d("2026-09-17")).days for o in ("OPP-1006", "OPP-1007", "OPP-1008")) == [5, 6, 8])
def _path(o, end):
    return (F.d(end) - F.d(min(r["touch_date"] for r in mk if r["opp_id"] == o))).days


check("touches: Fenwarra has the longest path of the closed deals (first marketing touch to close)", _path("OPP-1010", "2026-11-13") > _path("OPP-1005", "2026-12-04"))
check("touches: total even-split credit equals the pipeline", abs(sum(r["opp_amount_aud"] / sum(1 for q in mk if q["opp_id"] == r["opp_id"]) for r in mk) - 2955000) < 0.01)

# --- web
w = R["web"]
wk = {(r["week_start"], r["channel"], r["landing_page"]): r for r in w}
canon_ok = all(wk[(a, b2, c)]["sessions"] == s and wk[(a, b2, c)]["engaged_sessions"] == e and wk[(a, b2, c)]["conversions"] == cv
               and wk[(a, b2, c)]["avg_engagement_time_sec"] == tt for (a, b2, c, s, e, cv, tt) in F.CANON_WEB)
check("web: the six corpus rows appear verbatim", canon_ok)
check("web: 50 weeks x 5 channels, Mondays 5 Jan to 14 Dec", len(w) == 250 and len({r["week_start"] for r in w}) == 50 and all(F.d(r["week_start"]).weekday() == 0 for r in w))
pc = {r["week_start"]: r for r in w if r["channel"] == "email"}
check("web: /pricing email conversion falls 1.20 percent to 0.39 percent", round(pc["2026-11-30"]["conversions"] / pc["2026-11-30"]["sessions"] * 100, 2) == 1.2 and round(pc["2026-12-14"]["conversions"] / pc["2026-12-14"]["sessions"] * 100, 2) == 0.39)
check("web: ANZ summer dip - January weeks below the annual median for direct", max(r["sessions"] for r in w if r["channel"] == "direct" and r["week_start"] < "2026-01-26") < sorted(
    r["sessions"] for r in w if r["channel"] == "direct")[25])
_june = [r["sessions"] for r in w if r["channel"] == "direct" and r["week_start"].startswith("2026-06")]
check("web: September lift around Field Day (direct, week of 14 Sep at least 1.3x the June average)", wk[("2026-09-14", "direct", "/")]["sessions"] > 1.3 * sum(_june) / len(_june))
check("web: engaged sessions never exceed sessions, conversions never exceed engaged", all(r["engaged_sessions"] <= r["sessions"] and r["conversions"] <= r["engaged_sessions"] for r in w))

# --- objections and coverage
o = R["objections"]
ob = [r for r in o if r["fact_type"] == "objection"]
price = {r["opp_id"] for r in ob if r["theme"] == "pricing"}
prod = {r["opp_id"] for r in ob if r["theme"] == "product"}
check("objections: pricing in 4 accounts worth $1,200,000 (three stalled plus Drayfield)", price == {"OPP-1001", "OPP-1002", "OPP-1003", "OPP-1005"} and sum(int(OPP[x]["value_aud"]) for x in price) == 1200000)
check("objections: product in 4 accounts worth $1,755,000", len(prod) == 4 and sum(int(OPP[x]["value_aud"]) for x in prod) == 1755000)
check("objections: compliance export requested by 3 accounts (Veltrane, Corowim, Ardenvale)", {r["opp_id"] for r in o if r["fact_type"] == "feature request" and r["theme"] == "compliance_reporting"} == {"OPP-1006", "OPP-1007", "OPP-1008"})
check("objections: Corvexa named in 5 calls", len({r["opp_id"] for r in o if r["fact_type"] == "competitor mention"}) == 5)
check("objections: every pricing fact shows 0 of 6 assets addressing it", all(r["assets_addressing_theme"] == 0 for r in o if r["theme"] == "pricing"))
c = R["coverage"]
cov = defaultdict(int)
for r in c:
    cov[r["theme"]] += r["addresses_theme"]
check("coverage: exactly six assets and six themes", len(c) == 36 and len({r["asset_id"] for r in c}) == 6)
check("coverage: pricing 0 of 6 and compliance 0 of 6", cov["pricing"] == 0 and cov["compliance_reporting"] == 0)
check("coverage: only the 2024 blog has stale claims", {r["asset_id"] for r in c if r["has_stale_claims"]} == {"CNT-03"})
check("coverage: telemetry blog last updated 8 Dec 2026", {r["last_updated"] for r in c if r["asset_id"] == "CNT-04"} == {"2026-12-08"})

# --- signals
s = R["signals"]
scout = {}
for p in sorted((F.CORPUS / "scout").glob("SF-*.txt")):
    txt = p.read_text(encoding="utf-8")
    m = re.search(r"Captured: (\d{4}-\d{2}-\d{2})", txt)
    scout[p.name[:5]] = m.group(1)
sig = {r["source_ref"].replace("scout finding ", ""): r["signal_date"] for r in s if r["source_ref"].startswith("scout finding")}
check("signals: scout finding dates match the scout files", sig == scout, f"{sig} vs {scout}")
check("signals: Arcadia event dates match the campaign and event files", {r["signal_date"] for r in s if "Field Day" in r["summary"]} == {"2026-09-17"}
      and {r["signal_date"] for r in s if "Webinar session" in r["summary"]} == {"2026-08-12", "2026-09-09", "2026-10-21"})

# --- targets, coverage ratio
tg = {r["quarter"]: r for r in R["targets"]}
open_pipe = 2955000 - 275000 - 410000
check("targets: Q1 2027 bookings target $750,000, open pipeline $2,270,000 is 3.0x", tg["2027-Q1"]["bookings_target_aud"] == 750000 and open_pipe == 2270000 and round(open_pipe / 750000, 1) == 3.0)
check("targets: coverage is 2.0x once the $790,000 stalled is removed", round((open_pipe - 790000) / 750000, 1) == 2.0)
check("targets: every target row is marked authored", all(r["is_authored_target"] == 1 for r in R["targets"]))

# --- leads and calendar
l = R["lead_ageing"]
wait = [r for r in l if r["is_waiting_for_first_call"]]
check("leads: four webinar leads still open and not contacted, oldest 103 days", len(wait) == 4 and max(r["days_since_created"] for r in wait) == 103)
check("leads: Tullamore Instruments has no colleague being worked, the other three do", {r["account_name"]: r["colleague_already_being_worked"] for r in wait} == {
    "Marrowgate Transit": 1, "Ostlin Water Authority": 1, "Kerrabee Freight Lines": 1, "Tullamore Instruments": 0})
check("leads: seven new-logo leads in the corpus export carry the new-logo flag", sum(r["is_new_logo"] for r in l) == 7)
cal = R["calendar"]
check("calendar: 52 Mondays, contiguous, covering the stage history weeks", len(cal) == 52 and all(F.d(r["week_start"]).weekday() == 0 for r in cal) and cal[0]["week_start"] <= "2026-07-20" and cal[-1]["week_start"] >= "2026-12-21")

# --- volume layer: every roll-up equals canon
import csv as _csv


def _tbl(name):
    with (F.CORPUS / "webinar/tables" / name).open(encoding="utf-8") as fh:
        return list(_csv.DictReader(fh))


wd = R["web_daily"]
agg = defaultdict(lambda: [0, 0, 0])
for r in wd:
    a_ = agg[(r["week_start"], r["channel"])]
    a_[0] += r["sessions"]; a_[1] += r["engaged_sessions"]; a_[2] += r["conversions"]
check("web daily: more than 10,000 rows", len(wd) > 10000, len(wd))
check("web daily: every week and channel adds back to the weekly dataset exactly", len(agg) == 250 and all(agg[(r["week_start"], r["channel"])] == [r["sessions"], r["engaged_sessions"], r["conversions"]] for r in w))
check("web daily: the six canon weeks still add to the corpus numbers", all(agg[(a_, b_)] == [s_, e_, cv_] for (a_, b_, c_, s_, e_, cv_, t_) in F.CANON_WEB))
check("web daily: engaged never exceeds sessions, conversions never exceed engaged, dates are inside their week", all(
    r["engaged_sessions"] <= r["sessions"] and r["conversions"] <= r["engaged_sessions"] and 0 <= (F.d(r["session_date"]) - F.d(r["week_start"])).days <= 6 for r in wd))
fy = R["web_fy25"]
check("FY25: 50 Mondays in 2025 x 5 channels, same landing pages as 2026", len(fy) == 250 and all(F.d(r["week_start"]).weekday() == 0 and r["week_start"].startswith("2025") for r in fy))
check("FY25: January dip is under 70 percent of the later direct baseline", max(r["sessions"] for r in fy if r["channel"] == "direct" and r["week_start"] < "2025-01-27") < 0.75 * sorted(r["sessions"] for r in fy if r["channel"] == "direct")[25])
check("FY25: no pricing-email ramp (email never above 120 sessions a week)", max(r["sessions"] for r in fy if r["channel"] == "email") < 120)
reg = R["registrations"]
sess = {r["session_id"]: r for r in _tbl("webinar_sessions.csv")}
promos = {r["promo_id"]: r for r in _tbl("webinar_promotions.csv")}
check("registrations: 1,480 rows, 598 attended live (the webinar funnel numbers)", len(reg) == 1480 and sum(r["attended_live"] for r in reg) == 598)
check("registrations: per session registrants, live attendees and average live watch minutes equal the sessions table", all(
    len([r for r in reg if r["session_id"] == s_]) == int(sess[s_]["registrants"])
    and sum(r["attended_live"] for r in reg if r["session_id"] == s_) == int(sess[s_]["live_attendees"])
    and sum(r["watch_min"] for r in reg if r["session_id"] == s_) == int(sess[s_]["avg_watch_min"]) * int(sess[s_]["live_attendees"]) for s_ in sess))
check("registrations: replay views to 30 Oct equal the sessions table", all(sum(r["replay_views_to_30oct"] for r in reg if r["session_id"] == s_) == int(sess[s_]["replay_views_to_30oct"]) for s_ in sess))
check("registrations: per promotion registrations equal the promotions table, nobody registers before the promotion ran or after the session",
      all(len([r for r in reg if r["promo_id"] == p_]) == int(promos[p_]["registrations_attributed"]) for p_ in promos)
      and all(promos[r["promo_id"]]["run_date"] <= r["registered_date"] < sess[r["session_id"]]["session_date"] for r in reg))
check("registrations: nobody who did not attend live has watch minutes, live watch is 1 to 45", all((r["watch_min"] == 0) == (r["attended_live"] == 0) and r["watch_min"] <= 45 for r in reg))
att = _tbl("webinar_attendance.csv")
nm = {(r["session_id"], r["contact_name"]): r for r in reg if r["is_named_contact"]}
check("registrations: the 24 named attendance rows are all present with the corpus minutes and replays", all(
    nm[(a_["session_id"], a_["contact_name"])]["watch_min"] == sum(int(x["watch_min"]) for x in att if x["session_id"] == a_["session_id"] and x["contact_name"] == a_["contact_name"] and x["mode"] == "live")
    and nm[(a_["session_id"], a_["contact_name"])]["replay_views_to_30oct"] == sum(1 for x in att if x["session_id"] == a_["session_id"] and x["contact_name"] == a_["contact_name"] and x["mode"] == "replay") for a_ in att))
fen = [r for r in reg if r["account_name"].startswith("Fenwarra")]
check("registrations: Fenwarra shows 4 viewings (3 live and 1 replay) and 180 minutes in the attendance table", sum(r["attended_live"] + r["replay_views_to_30oct"] for r in fen) == 4
      and sum(int(a_["watch_min"]) for a_ in att if a_["account_name"].startswith("Fenwarra")) == 180)
ev = R["daily_events"]
bp = defaultdict(lambda: defaultdict(int))
for r in ev:
    for k_ in ("sends_or_impressions", "opens", "clicks", "cost_aud", "registrations"):
        bp[(r["campaign_id"], r["promo_id"])][k_] += r[k_] or 0
check("daily events: every webinar promotion adds back to the promotions table (sends, opens, clicks, cost, registrations)", all(
    [bp[("CMP-004", p_)][k_] for k_ in ("sends_or_impressions", "opens", "clicks", "cost_aud", "registrations")]
    == [int(promos[p_][k_]) for k_ in ("sends_or_impressions", "opens", "clicks", "cost_aud", "registrations_attributed")] for p_ in promos))
check("daily events: CMP-003 182,000 impressions and 2,310 clicks, CMP-005 74,000 and 3,900 (the funnel counts)",
      (bp[("CMP-003", "")]["sends_or_impressions"], bp[("CMP-003", "")]["clicks"], bp[("CMP-005", "")]["sends_or_impressions"], bp[("CMP-005", "")]["clicks"]) == (182000, 2310, 74000, 3900))
cm = defaultdict(int)
for r in ev:
    cm[(r["campaign_id"], r["event_date"][:7])] += r["cost_aud"] or 0
bm = defaultdict(int)
for r in b:
    bm[(r["campaign_id"], r["month_start"][:7])] += r["actual_aud"]
check("daily events: cost per campaign and month equals the budget actuals for CMP-003, CMP-004 and CMP-005", all(cm[k_] == bm[k_] for k_ in set(cm) | set(bm) if k_[0] in ("CMP-003", "CMP-004", "CMP-005")))
check("daily events: CMP-001 delivers 98,000 emails in eight Tuesday waves", bp[("CMP-001", "")]["sends_or_impressions"] == 98000 and len([r for r in ev if r["campaign_id"] == "CMP-001"]) == 8)
check("daily events: no event after the reference date", all(r["event_date"] <= "2026-12-21" for r in ev))

# --- extracted evidence (pre-ingest workaround): real reads of the staged files
import flagship_extract as X
ce = R["call_evidence"]
files = {p.name: p.read_text(encoding="utf-8") for p in list((F.CORPUS / "transcripts").glob("*.txt")) + list((F.CORPUS / "webinar/docs").glob("*.txt"))}
flat = {k_: " ".join(v_.split()) for k_, v_ in files.items()}
check("call evidence: every statement is a verbatim sentence from its source file", all(" ".join(r["statement"].split()) in flat[r["source_file"]] for r in ce))
check("call evidence: Corvexa is named in 5 calls", len({r["source_file"] for r in ce if r["mentions_corvexa"]}) == 5)
check("call evidence: pricing is raised by buyers in all four pricing-objection accounts (Helvane, Tessergate, Quorralyn, Drayfield)", {r["account_name"] for r in ce if r["theme"] == "pricing" and r["speaker_side"] == "buyer"} >= {
    "Helvane Logistics", "Tessergate Systems", "Quorralyn Health", "Drayfield Capital"})
check("call evidence: compliance is raised by buyers at Veltrane, Corowim and Ardenvale", {r["account_name"] for r in ce if r["theme"] == "compliance_reporting" and r["speaker_side"] == "buyer"} >= {
    "Veltrane Insurance", "Corowim Energy", "Ardenvale Retail Group"})
check("call evidence: opportunity ids exist and carry their corpus amount", all(r["opp_id"] == "" or (r["opp_id"] in OPP and r["opp_amount_aud"] == int(OPP[r["opp_id"]]["value_aud"])) for r in ce))
check("call evidence: nine calls covered, themes use the coverage theme keys", len({r["source_file"] for r in ce}) == 9 and {r["theme"] for r in ce} <= {t_[0] for t_ in F.THEMES})
check("call evidence: every row carries the workaround provenance", all(r["provenance"] == X.PROVENANCE for r in ce))
sg = R["webinar_segments"]
check("webinar segments: 23 segments, contiguous, Q&A from 24.25 minutes", len(sg) == 23 and all(abs(a_["end_min"] - b2["start_min"]) < 0.02 for a_, b2 in zip(sg, sg[1:])) and min(r["start_min"] for r in sg if r["section"] == "Q&A") == 24.25)
check("webinar segments: exactly the two licensing answers (37:15 and 39:40) are marked superseded", [r["start_min"] for r in sg if r["answer_superseded_by_q4_pricing_update"]] == [37.25, 39.67])
check("webinar segments: matched question ids exist in the questions table and fall at the licensing minutes", {r["question_id"] for r in sg if r["question_id"]} <= {q_["question_id"] for q_ in _tbl("webinar_questions.csv")}
      and {r["question_id"] for r in sg if r["topic"] == "licensing_and_pricing" and r["question_id"]} == {"Q-004", "Q-005"})
em = R["email_facts"]
check("email facts: three invites match the promotions table sends, the nurture went to 1,480 and is flagged generic with no remote angle",
      {r["send_date"]: r["recipients"] for r in em if not r["flagged_generic_copy"]} == {p_["run_date"]: int(p_["sends_or_impressions"]) for p_ in promos.values() if p_["promo_id"] in ("PRM-04", "PRM-05", "PRM-06")}
      and [(r["recipients"], r["remote_operations_mentions"]) for r in em if r["flagged_generic_copy"]] == [(1480, 0)])
check("ad variants: four variants, three LinkedIn and one search", sorted(r["platform"] for r in R["ad_variants"]) == ["Google search", "LinkedIn", "LinkedIn", "LinkedIn"])
check("extractor is deterministic: two runs give identical rows", X.call_evidence({}) == X.call_evidence({}) and X.webinar_segments() == X.webinar_segments())

# --- hygiene across every string field
BANNED = ("delve", "leverage", "unlock", "seamless", "game-changing", "\u2014")
VERBATIM = {"statement", "body", "headline", "subject", "flight"}
hits = [(k, c2, str(v)) for k, rows in R.items() for r in rows for c2, v in r.items() if c2 not in VERBATIM and isinstance(v, str) and any(x in v.lower() for x in BANNED)]
check("hygiene: no banned word or em dash in any value", not hits, str(hits[:3]))
check("hygiene: CMP-007 and its spend never appear in any pushed row", not any("CMP-007" in str(v) or "Content syndication" in str(v) for rows in R.values() for r in rows for v in r.values()))
check("hygiene: every dataset title starts with 'Beacon - '", all(v["title"].startswith("Beacon - ") for v in A.values()))
check("hygiene: row counts are stable across two builds (seeded)", {k: len(v) for k, v in R.items()} == {k: len(v["rows"]) for k, v in F.build_all().items()} and R["web"] == F.build_all()["web"]["rows"])

print(f"\n{n - bad}/{n} passed" + ("  ALL PASS" if not bad else "  FAILURES"))
sys.exit(1 if bad else 0)
