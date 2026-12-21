"""Validate the five CSVs from tools/domo_push.py --csv against ground truths read straight from the platform.
Usage (env loaded): .venv/bin/python apps/beacon/tests/test_domo_push.py"""
import asyncio
import csv
import os
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
import pdp  # noqa: E402
from config import T  # noqa: E402

bad = 0


def check(name, cond, extra=""):
    global bad
    print(("PASS " if cond else "FAIL ") + name + (f"  {extra}" if not cond and extra else ""))
    bad += 0 if cond else 1


def rd(p):
    with open(p, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


out = tempfile.mkdtemp()
r = subprocess.run([sys.executable, str(HERE / "tools" / "domo_push.py"), "--csv", out], capture_output=True, text=True, env=os.environ)
check("--csv exits cleanly and writes fifteen files (six Beacon datasets and nine webinar tables)", r.returncode == 0 and len(list(Path(out).glob("*.csv"))) == 15, r.stderr[-300:])
D = {p.stem: rd(p) for p in Path(out).glob("*.csv")}


async def truth():
    return (await pdp.sql(f"SELECT COUNT(*) AS n FROM {T['web_analytics']}"))[0]["n"], (await pdp.sql(f"SELECT COUNT(*) AS n FROM {T['llm_visibility']}"))[0]["n"], \
        (await pdp.sql(f"SELECT COUNT(*) AS n, SUM(value_aud) AS v FROM {T['opportunities']}"))[0], (await pdp.sql(f"SELECT COUNT(*) AS n FROM {T['campaigns']}"))[0]["n"]


wk, vis, opp, camp = asyncio.run(truth())
check("weekly_traffic row count equals the table", len(D["weekly_traffic"]) == int(wk), f"{len(D['weekly_traffic'])} vs {wk}")
check("llm_visibility row count equals the table", len(D["llm_visibility"]) == int(vis))
check("campaign_pipeline has one row per campaign", len(D["campaign_pipeline"]) == int(camp))
check("opportunities_by_stage sums to every opportunity and its value", sum(int(x["opps"]) for x in D["opportunities_by_stage"]) == int(opp["n"]) and round(sum(float(x["value_aud"]) for x in D["opportunities_by_stage"])) == round(float(opp["v"])), str(opp))
check("opportunity ground truth: 8 opportunities, $2,955,000", int(opp["n"]) == 8 and round(float(opp["v"])) == 2955000)
top = max(D["campaign_pipeline"], key=lambda x: float(x["pipeline_per_dollar"] or 0))
check("campaign feed carries the 44.6x webinar row", top["campaign_id"] == "CMP-004" and float(top["pipeline_per_dollar"]) == 44.6, str(top))
check("campaign columns", list(D["campaign_pipeline"][0]) == ["campaign_id", "campaign_name", "campaign_type", "channel", "spend_aud", "opps", "pipeline_aud", "pipeline_per_dollar", "pipeline_status"])
f = D["insight_findings"]
check("findings: one row per finding, each with run id and timestamp", len(f) >= 1 and all(x["run_id"] and x["run_started"] and x["finding"] for x in f))
check("findings columns", list(f[0]) == ["run_id", "run_started", "rank", "finding", "confidence", "value_cited_aud", "recommended_action", "evidence_count"])
check("no internal columns leak into any CSV", not any(c.startswith("_") for rows in D.values() for c in rows[0]))
key = os.environ.get("PDP_NUA_KEY", "")
check("no platform key appears in any CSV", not key or all(key[-12:] not in p.read_text() for p in Path(out).glob("*.csv")))
env = {k: v for k, v in os.environ.items() if not k.startswith("DOMO_")}
env.update({"DOMO_CLIENT_ID": "", "DOMO_CLIENT_SECRET": ""})
r2 = subprocess.run([sys.executable, str(HERE / "tools" / "domo_push.py")], capture_output=True, text=True, env=env)
check("with no Domo credentials the script explains and exits cleanly", r2.returncode == 0 and "not set" in r2.stdout)
print("\nFAILED" if bad else "\nALL PASS", bad)
sys.exit(1 if bad else 0)
