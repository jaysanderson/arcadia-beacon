#!/usr/bin/env python3
"""Push the flagship datasets into Domo (REPLACE semantics) with real DATE and numeric column types.

  .venv/bin/python apps/beacon/tools/flagship_push.py --check            run the canon tie-out, then list what would be pushed
  .venv/bin/python apps/beacon/tools/flagship_push.py                    push all (runs the canon tie-out first; needs DOMO_CLIENT_ID/SECRET)
  .venv/bin/python apps/beacon/tools/flagship_push.py --only budget web  push some
The Domo client credentials stay in .env; Domo only ever receives rows. No model is called.
"""
from __future__ import annotations

import csv
import io
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import flagship_data as F  # noqa: E402
from flagship_meta import META  # noqa: E402

DATE_COLS = {"week_start", "week_end", "month_start", "quarter_start", "entered_date", "exited_date", "created_date", "expected_close",
             "last_customer_activity_date", "touch_date", "call_date", "signal_date", "last_updated", "as_of_date", "registered_date", "event_date", "send_date", "session_date"}


def load_env():
    p = HERE.parent / ".env"
    for line in p.read_text().splitlines():
        if "=" in line and not line.startswith("#"):
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip())


def coltype(name, values):
    if name in DATE_COLS:
        return "DATE"
    vs = [v for v in values if v is not None and v != ""]
    if vs and all(isinstance(v, int) and not isinstance(v, bool) for v in vs):
        return "LONG"
    if vs and all(isinstance(v, (int, float)) for v in vs):
        return "DOUBLE"
    return "STRING"


def meta_check(A):
    for k, v in A.items():
        cols = list(v["rows"][0].keys())
        mc = list(META[k]["cols"].keys())
        assert cols == mc, f"{k}: data columns {cols} != meta columns {mc}"


def push_one(domo, key, title, rows):
    from pydomo.datasets import Column, ColumnType, DataSetRequest, Schema
    cols = list(rows[0].keys())
    types = {c: coltype(c, [r[c] for r in rows]) for c in cols}
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    for r in rows:
        w.writerow(["" if r[c] is None else r[c] for c in cols])
    existing = [x for x in domo.ds_list(df_output=False) if x.get("name") == title]
    if existing:
        domo.datasets.data_import(existing[0]["id"], buf.getvalue(), "REPLACE")
        return f"replaced {title} ({existing[0]['id']}): {len(rows)} rows"
    req = DataSetRequest()
    req.name = title
    req.description = META[key]["desc"]
    req.schema = Schema([Column(getattr(ColumnType, types[c]), c) for c in cols])
    ds = domo.datasets.create(req)
    domo.datasets.data_import(ds["id"], buf.getvalue(), "REPLACE")
    return f"created {title} ({ds['id']}): {len(rows)} rows, types " + ",".join(f"{c}:{types[c]}" for c in cols[:4]) + "..."


def main() -> int:
    only = []
    if "--only" in sys.argv:
        only = sys.argv[sys.argv.index("--only") + 1:]
    r = subprocess.run([sys.executable, str(HERE.parent / "tests/test_flagship_canon.py")], capture_output=True, text=True)
    print(r.stdout.strip().splitlines()[-1])
    if r.returncode:
        print(r.stdout)
        print("Canon tie-out failed: nothing pushed.")
        return 1
    A = F.build_all()
    meta_check(A)
    keys = [k for k in A if not only or k in only]
    if "--check" in sys.argv:
        for k in keys:
            print(f'{k}: {len(A[k]["rows"])} rows  {A[k]["title"]}')
        return 0
    load_env()
    from pydomo import Domo
    domo = Domo(os.environ["DOMO_CLIENT_ID"], os.environ["DOMO_CLIENT_SECRET"], api_host=os.environ.get("DOMO_API_HOST", "api.domo.com"))
    for k in keys:
        print(push_one(domo, k, A[k]["title"], A[k]["rows"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
