import os, sys, httpx
sys.path.insert(0,"/private/tmp/claude-502/s/896286380805/scratchpad/domo")
import importlib.util
src=open("/private/tmp/claude-502/s/896286380805/scratchpad/domo/meta.py").read().split("async def f")[0]
ns={}
exec(src.replace("from cdp import session",""),ns)
D=ns["D"]
t=httpx.post("https://api.domo.com/oauth/token",params={"grant_type":"client_credentials","scope":"data"},auth=(os.environ["DOMO_CLIENT_ID"],os.environ["DOMO_CLIENT_SECRET"])).json()["access_token"]
H={"Authorization":"Bearer "+t}
for i,m in D.items():
    if not m: continue
    r=httpx.put(f"https://api.domo.com/v1/datasets/{i}",headers=H,json={"name":m["name"],"description":m["desc"]})
    print(m["name"],r.status_code)
g=httpx.get("https://api.domo.com/v1/datasets/d89ea2fc-b6e5-4099-b6a4-2c59a2650b33",headers=H).json()
print([c["name"]+":"+c["type"] for c in g["schema"]["columns"]])
