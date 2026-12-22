"""Write flagship_ids.json (dataset key -> Domo dataset id) by matching titles. Ids are not secrets."""
import json, os, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import flagship_data as F  # noqa: E402
import flagship_push as P  # noqa: E402
P.load_env()
from pydomo import Domo  # noqa: E402
domo = Domo(os.environ["DOMO_CLIENT_ID"], os.environ["DOMO_CLIENT_SECRET"], api_host="api.domo.com")
have = {d["name"]: d["id"] for d in domo.ds_list(df_output=False)}
path = Path(__file__).resolve().parent / "flagship_ids.json"
ids = json.load(open(path)) if path.exists() else {}
ids.update({k: have[v["title"]] for k, v in F.build_all().items()})
json.dump(ids, open(path, "w"), indent=1)
print(json.dumps(ids, indent=1))
