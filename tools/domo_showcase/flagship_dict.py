"""Set column descriptions (wrangle) and the AI Dictionary for the flagship datasets, then read both back.
Runs inside the signed-in Domo browser session (CDP); needs flagship_ids.json written by flagship_ids.py."""
import asyncio, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from flagship_meta import META  # noqa: E402
import flagship_data as F  # noqa: E402
from cdp import session  # noqa: E402

IDS = json.load(open(Path(__file__).resolve().parent / "flagship_ids.json"))
A = F.build_all()


async def f(page, ctx):
    await page.goto("https://jay-dev-1114535.domo.com/page/-1", wait_until="domcontentloaded"); await page.wait_for_timeout(2500)
    only = sys.argv[1:]
    for key, ds in IDS.items():
        if only and key not in only: continue
        m = META[key]
        payload = {"name": (A[key]["title"] if key in A else m["title"]), "desc": m["desc"], "cols": {c: [v[0], v[1]] for c, v in m["cols"].items()}}
        r = await page.evaluate("""async([ds,m])=>{
          const w=await (await fetch('/api/query/v1/datasources/'+ds+'/wrangle')).json();
          const cols=w.columns.map(c=>({...c,description:(m.cols[c.name]||[c.description||''])[0]}));
          const p=await fetch('/api/query/v1/datasources/'+ds+'/wrangle',{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify({...w,columns:cols})});
          const dict={datasetId:ds,id:null,name:m.name+' dictionary',description:m.desc,columns:cols.map(c=>({name:c.name,description:(m.cols[c.name]||['',[]])[0],synonyms:(m.cols[c.name]||['',[]])[1]||[],subType:null,agentEnabled:true,sampleValues:[]}))};
          let a=await fetch('/api/ai/readiness/v1/data-dictionary/dataset/'+ds,{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify(dict)});
          let st=['POST',a.status];
          if(a.status==409){const ex=(await (await fetch('/api/ai/readiness/v1/data-dictionary/dataset/'+ds)).json())[0].dataDictionary;dict.id=ex.id;
            a=await fetch('/api/ai/readiness/v1/data-dictionary/dataset/'+ds,{method:'PUT',headers:{'content-type':'application/json'},body:JSON.stringify(dict)});st=['PUT',a.status]}
          const w2=await (await fetch('/api/query/v1/datasources/'+ds+'/wrangle')).json();
          const d2=(await (await fetch('/api/ai/readiness/v1/data-dictionary/dataset/'+ds)).json())[0].dataDictionary;
          return [p.status,st,w2.columns.filter(c=>c.description).length+'/'+w2.columns.length,d2.columns.filter(c=>c.description).length+'/'+d2.columns.length,d2.columns.filter(c=>(c.synonyms||[]).length).length]}""", [ds, payload])
        print(key, r)
asyncio.run(session(f))
