#!/usr/bin/env python3
"""Push Beacon's five datasets into Domo (or write them as CSVs).

Reads the PDP project over unmetered catalog SQL plus the latest insight-agent record (a read, not a re-run), flattens five
datasets and either writes local CSVs (--csv) or pushes them to Domo with REPLACE semantics (pydomo, Streams underneath).
The platform key stays in .env; Domo only ever receives rows. No model is called.

  .venv/bin/python apps/beacon/tools/domo_push.py --csv [DIR]        write the five CSVs (no Domo credentials needed)
  .venv/bin/python apps/beacon/tools/domo_push.py                    push all five (needs DOMO_CLIENT_ID / DOMO_CLIENT_SECRET)
  .venv/bin/python apps/beacon/tools/domo_push.py --only findings    push one dataset
  .venv/bin/python apps/beacon/tools/domo_push.py --watch            re-push the findings whenever a new insight run succeeds
Requirements for the push: pip install -r tools/requirements.txt
"""
from __future__ import annotations

import argparse
import asyncio
import csv
import os
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

import app as beacon  # noqa: E402  (loads .env, builds the PDP helpers; no server is started)
import pdp  # noqa: E402
from config import T  # noqa: E402

LIMIT = 100  # the catalog SQL rejects a larger LIMIT
NAMES = {
    "campaign_pipeline": "Beacon - Campaign spend and pipeline (one row per campaign)",
    "opportunities_by_stage": "Beacon - Pipeline by sales stage (opportunity rollup)",
    "weekly_traffic": "Beacon - Weekly web traffic (by campaign tag and landing page)",
    "insight_findings": "Beacon - Insight agent findings (ranked, latest run)",
    "llm_visibility": "Beacon - AI answer visibility (one row per buyer-question probe)",
    "llm_citations": "Beacon - AI citations by vendor (one row per probe and vendor)",
}

# Webinar layer: authored synthetic corpus read from local CSVs (not PDP reads until the January 2027 ingest).
WEBINAR_DIR = Path(os.environ.get("WEBINAR_TABLES_DIR", HERE.parents[2] / "content/research/marketing-intelligence-studio-2026-12-18/build/corpus/webinar/tables"))
STAGED = ("Authored synthetic demo corpus (Arcadia Software is a fictional company), staged for Progress Data Platform ingest at the "
          "January 2027 quota reset. Not a live Progress Data Platform read today.")
SFDC = ("Salesforce-shaped export with exact Salesforce field names; disclosed synthetic data. In production this table arrives through "
        "Domo's Salesforce connector. ")
WEBINAR = {
    "webinar_sessions": ("Beacon - Webinar sessions (launch series, three sessions)",
                         "One row per session of the Arcadia Edge Telemetry launch webinar series: registrants, live attendees, average watch time and replay views. " + STAGED),
    "webinar_attendance": ("Beacon - Webinar attendance (person-level, launch series)",
                           "One row per person per viewing: live or replay, join and leave minute, minutes watched. " + STAGED),
    "webinar_promotions": ("Beacon - Webinar promotion sources (ABM, email and ads, with cost and registrations)",
                           "One row per promotion: audience, sends or impressions, opens, clicks, cost in AUD and registrations attributed. Cost sums to the $12,000 campaign spend. " + STAGED),
    "abm_target_accounts": ("Beacon - ABM target accounts (selected before the launch webinar)",
                            "The account-based marketing target list with the date, tier and signal that led to each account being chosen. " + STAGED),
    "webinar_questions": ("Beacon - Webinar live questions (with themes)",
                          "Questions asked during the three sessions, with the minute asked, a theme tag and whether it was answered live. " + STAGED),
    "post_webinar_activity": ("Beacon - Post-webinar activity (downloads, demo requests and calls)",
                              "What accounts did after the sessions: content downloads, demo requests, booked calls, pricing page visits and replay shares. " + STAGED),
    "sfdc_leads": ("Salesforce - Leads (Arcadia, synthetic export)", SFDC + "One row per lead from the webinar, with the new-logo flag and any converted opportunity. " + STAGED),
    "sfdc_campaign_members": ("Salesforce - Campaign members (Arcadia, synthetic export)", SFDC + "Members of the Platform observability webinar campaign (CMP-004) and whether each was sent, responded or attended. " + STAGED),
    "sfdc_opportunities": ("Salesforce - Opportunities (Arcadia, synthetic export)", SFDC + "The eight opportunities behind the $2,955,000 pipeline, with stage, amount, close date and source campaign. " + STAGED),
}
for _k, (_t, _d) in WEBINAR.items():
    NAMES[_k] = _t


def _clean(rows):
    return [{k: v for k, v in r.items() if not k.startswith("_")} for r in rows]


async def dataset(name: str) -> list[dict]:
    if name in WEBINAR:
        with (WEBINAR_DIR / f"{name}.csv").open(newline="", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        for col in (rows[0].keys() if rows else []):
            vals = [r[col] for r in rows]
            for cast in (int, float):
                try:
                    conv = [cast(v) for v in vals]
                except ValueError:
                    continue
                for r, v in zip(rows, conv):
                    r[col] = v
                break
        return rows
    if name == "campaign_pipeline":
        rows = await pdp.sql(
            f"SELECT c.campaign_id, c.campaign_name, c.campaign_type, c.channel, c.spend_aud, COUNT(o.opp_id) AS opps, "
            f"SUM(o.value_aud) AS pipeline_aud FROM {T['campaigns']} c LEFT JOIN {T['opportunities']} o "
            f"ON o.source_campaign_id = c.campaign_id GROUP BY c.campaign_id, c.campaign_name, c.campaign_type, c.channel, c.spend_aud "
            f"ORDER BY c.campaign_id LIMIT {LIMIT}"
        )
        for r in rows:
            sp, pl = float(r.get("spend_aud") or 0), float(r.get("pipeline_aud") or 0)
            r["pipeline_aud"] = pl
            r["pipeline_per_dollar"] = round(pl / sp, 1) if sp else 0.0
            r["pipeline_status"] = "Sourced pipeline" if pl > 0 else "No pipeline sourced"
        return rows
    if name == "opportunities_by_stage":
        return await pdp.sql(f"SELECT stage, COUNT(*) AS opps, SUM(value_aud) AS value_aud FROM {T['opportunities']} GROUP BY stage ORDER BY stage LIMIT {LIMIT}")
    if name == "weekly_traffic":
        return _clean(await pdp.sql(f"SELECT * FROM {T['web_analytics']} ORDER BY week_start LIMIT {LIMIT}"))
    if name == "llm_visibility":
        rows = _clean(await pdp.sql(f"SELECT * FROM {T['llm_visibility']} ORDER BY probe_date LIMIT {LIMIT}"))
        for r in rows:  # 1/0 twins of the boolean columns so Domo can sum them into citation counts
            for k in ("arcadia_cited", "corvexa_cited"):
                r[k + "_flag"] = 1 if str(r.get(k)).lower() == "true" else 0
        return rows
    if name == "llm_citations":
        out = []
        for r in await dataset("llm_visibility"):
            for vendor, key in (("Arcadia", "arcadia_cited_flag"), ("Corvexa", "corvexa_cited_flag")):
                out.append({"probe_date": r.get("probe_date"), "question_category": r.get("question_category"),
                            "llm_name": r.get("llm_name"), "vendor": vendor, "cited": r.get(key)})
        return out
    if name == "insight_findings":
        b = await beacon.board()
        run = b.get("run") or {}
        return [{
            "run_id": run.get("id"), "run_started": run.get("started"), "rank": i + 1, "finding": c.get("finding"),
            "confidence": c.get("confidence"), "value_cited_aud": c.get("value_aud"),
            "recommended_action": c.get("recommended_action"), "evidence_count": len(c.get("evidence") or []),
        } for i, c in enumerate(b.get("insights") or [])]
    raise SystemExit(f"unknown dataset {name}")


def write_csv(name: str, rows: list[dict], outdir: Path) -> Path:
    outdir.mkdir(parents=True, exist_ok=True)
    cols = list(rows[0].keys()) if rows else []
    p = outdir / f"{name}.csv"
    with p.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        for r in rows:
            w.writerow({k: ("" if r.get(k) is None else r.get(k)) for k in cols})
    return p


def explain_no_creds() -> None:
    print("Domo credentials are not set, so nothing was pushed (nothing else changes).\n"
          "To push: create an API client on developer.domo.com, put DOMO_CLIENT_ID and DOMO_CLIENT_SECRET in apps/beacon/.env,\n"
          "and run `pip install -r tools/requirements.txt`. To inspect or hand-upload the same data now, run again with --csv.")


def push(name: str, rows: list[dict]) -> str:
    import pandas as pd
    from pydomo import Domo

    domo = Domo(os.environ["DOMO_CLIENT_ID"], os.environ["DOMO_CLIENT_SECRET"], api_host=os.environ.get("DOMO_API_HOST", "api.domo.com"))
    title = NAMES[name]
    df = pd.DataFrame(rows)
    existing = [d for d in domo.ds_list(df_output=False) if d.get("name") == title]
    if existing:
        domo.ds_update(existing[0]["id"], df)
        return f"updated (replaced) {title}: {len(df)} rows"
    desc = WEBINAR[name][1] if name in WEBINAR else "Beacon demo dataset, refreshed from the Progress Data Platform by tools/domo_push.py"
    ds = domo.ds_create(df, title, desc)
    return f"created {title} ({ds}): {len(df)} rows"


async def run(args: argparse.Namespace) -> int:
    names = [n for n in NAMES if not args.only or n in args.only or any(o in n for o in args.only)]
    if not names:
        print("No dataset matches --only. Choices:", ", ".join(NAMES))
        return 2
    if not args.csv_dir and not (os.environ.get("DOMO_CLIENT_ID") and os.environ.get("DOMO_CLIENT_SECRET")):
        explain_no_creds()
        return 0
    for n in names:
        rows = await dataset(n)
        if args.csv_dir is not None:
            print(f"wrote {write_csv(n, rows, Path(args.csv_dir))}  ({len(rows)} rows)")
        else:
            print(push(n, rows))
    return 0


async def watch(args: argparse.Namespace) -> int:
    if not (os.environ.get("DOMO_CLIENT_ID") and os.environ.get("DOMO_CLIENT_SECRET")):
        explain_no_creds()
        return 0
    seen = None
    print("Watching for new insight runs (unmetered reads every 60 s). Ctrl-C to stop.")
    while True:
        b = await beacon.board()
        rid = (b.get("run") or {}).get("id")
        if rid and rid != seen:
            print(time.strftime("%H:%M:%S"), "new run", rid[:8], "->", push("insight_findings", await dataset("insight_findings")))
            seen = rid
        await asyncio.sleep(60)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--csv", dest="csv_dir", nargs="?", const=str(HERE / "out"), default=None, metavar="DIR", help="write CSVs instead of pushing")
    ap.add_argument("--only", nargs="+", help="dataset names (or fragments) to include")
    ap.add_argument("--watch", action="store_true", help="re-push the findings dataset when a new insight run succeeds")
    args = ap.parse_args()
    return asyncio.run(watch(args) if args.watch else run(args))


if __name__ == "__main__":
    sys.exit(main())
