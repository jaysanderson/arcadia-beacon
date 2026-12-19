"""BI feed and webhook checks. Feeds run against live catalog SQL through the real app; the webhook fires at a local sink.
Usage (env loaded): .venv/bin/python apps/beacon/tests/test_feeds.py"""
import asyncio
import base64
import hashlib
import hmac
import json
import os
import sys
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from fastapi.testclient import TestClient  # noqa: E402

import app as beacon  # noqa: E402
import feeds  # noqa: E402

bad = 0


def check(name, cond, extra=""):
    global bad
    print(("PASS " if cond else "FAIL ") + name + (f"  {extra}" if not cond and extra else ""))
    bad += 0 if cond else 1


TOKEN = feeds.token()
KEY = os.environ.get("PDP_NUA_KEY", "")
_cm = TestClient(beacon.app)
c = _cm.__enter__()
H = {"Authorization": f"Bearer {TOKEN}"}

check("feed credential is configured for the test", len(TOKEN) >= 20)
idx = c.get("/api/feeds").json()
check("index lists five feeds with columns and engines", len(idx["feeds"]) == 5 and all(f["engine"] and f["columns"] for f in idx["feeds"]))
check("index never carries the token or the platform key", TOKEN not in json.dumps(idx) and (not KEY or KEY[-12:] not in json.dumps(idx)))
check("no credential is refused", c.get("/api/feeds/campaign_pipeline.json").status_code == 401)
check("wrong credential is refused", c.get("/api/feeds/campaign_pipeline.json", headers={"Authorization": "Bearer nope"}).status_code == 401)
check("unknown feed is 404", c.get("/api/feeds/secrets.json", headers=H).status_code == 404)

for name in feeds.FEEDS:
    r = c.get(f"/api/feeds/{name}.json", headers=H)
    j = r.json() if r.status_code == 200 else {}
    check(f"{name}.json: 200 with rows", r.status_code == 200 and j.get("row_count", 0) > 0 and len(j["rows"]) == j["row_count"], str(r.status_code))
    check(f"{name}.json: no platform key or internal columns", (not KEY or KEY[-12:] not in r.text) and not any(k.startswith("_") for k in (j.get("rows") or [{}])[0]))
    rc = c.get(f"/api/feeds/{name}.csv", headers=H)
    lines = rc.text.strip().splitlines()
    check(f"{name}.csv: header plus rows", rc.status_code == 200 and len(lines) == j.get("row_count", -1) + 1 and rc.headers["content-type"].startswith("text/csv"))

basic = {"Authorization": "Basic " + base64.b64encode(f"domo:{TOKEN}".encode()).decode()}
check("HTTP Basic with the token as password works", c.get("/api/feeds/opportunities_by_stage.json", headers=basic).status_code == 200)
cp = c.get("/api/feeds/campaign_pipeline.json", headers=H).json()["rows"]
top = max(cp, key=lambda r: r["pipeline_per_dollar"] or 0)
check("campaign feed carries the 44.6x row", top["pipeline_per_dollar"] == 44.6, str(top))
fi = c.get("/api/feeds/insight_findings.json", headers=H).json()["rows"]
check("insight feed has one row per finding with run id and timestamp", all(r["run_id"] and r["run_started"] and r["finding"] for r in fi))

old = feeds.RATE
feeds.RATE = (3, 60)
feeds._hits.clear()
codes = [c.get("/api/feeds/opportunities_by_stage.json", headers=H).status_code for _ in range(5)]
check("rate limit returns 429 after the cap", codes[:3] == [200, 200, 200] and 429 in codes[3:], str(codes))
feeds.RATE = old
feeds._hits.clear()
os.environ["FEED_TOKEN"] = ""
check("with no credential configured the feeds are disabled (503)", c.get("/api/feeds/opportunities_by_stage.json", headers=H).status_code == 503)
os.environ["FEED_TOKEN"] = TOKEN

# ---- webhook against a local sink
got = []


class Sink(BaseHTTPRequestHandler):
    def do_POST(self):
        body = self.rfile.read(int(self.headers["content-length"]))
        got.append((self.headers.get("X-Hub-Signature"), body))
        self.send_response(200)
        self.end_headers()

    def log_message(self, *a):
        pass


srv = HTTPServer(("127.0.0.1", 0), Sink)
threading.Thread(target=srv.serve_forever, daemon=True).start()
check("push status reads not configured before a URL is set", feeds.status()["configured"] is False)
os.environ["DOMO_WEBHOOK_URL"] = ""
r0 = asyncio.run(feeds.push_rows(fi))
check("nothing fires when no URL is configured", r0["pushed"] == 0 and got == [])
os.environ["DOMO_WEBHOOK_URL"] = f"http://127.0.0.1:{srv.server_port}/hook/secrettoken"
os.environ["DOMO_WEBHOOK_SECRET"] = "test-secret"
r1 = asyncio.run(feeds.push_rows(fi))
check("each finding is posted as one JSON row", r1["pushed"] == len(fi) == len(got) and len(fi) > 0, str(r1))
check("every post carries a valid HMAC signature", all(s == "sha256=" + hmac.new(b"test-secret", b, hashlib.sha256).hexdigest() for s, b in got))
check("negative control: a wrong secret does not verify", not any(s == "sha256=" + hmac.new(b"other", b, hashlib.sha256).hexdigest() for s, b in got))
row = json.loads(got[0][1])
check("pushed row is flat and carries run id, value and push time", all(k in row for k in ("run_id", "finding", "value_cited_aud", "pushed_at")) and not any(isinstance(v, (dict, list)) for v in row.values()))
r2 = asyncio.run(feeds.push_rows(fi))
check("the same run is not pushed twice", r2["pushed"] == 0 and len(got) == len(fi))
st = feeds.status()
check("status reports configured, host only (never the full address)", st["configured"] and st["host"].startswith("127.0.0.1") and "secrettoken" not in json.dumps(st) and st["last_push_rows"] == len(fi))
srv.shutdown()
_cm.__exit__(None, None, None)
print("\nFAILED" if bad else "\nALL PASS", bad)
sys.exit(1 if bad else 0)
