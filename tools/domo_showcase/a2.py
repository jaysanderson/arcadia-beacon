import asyncio, json
from cdp import session
import build as B
from dm import *
LAB={"campaign_id":"Campaign ID","campaign_name":"Campaign","campaign_type":"Type","spend_aud":"Spend (AUD)","opps":"Opportunities","pipeline_aud":"Pipeline (AUD)","pipeline_per_dollar":"Pipeline per $1 spent","rank":"Rank","finding":"Finding","value_cited_aud":"Value cited (AUD)","confidence":"Confidence","recommended_action":"Recommended action","probe_date":"Probe date","buying_question":"Buyer question","llm_name":"AI assistant","arcadia_cited":"Arcadia cited","corvexa_cited":"Corvexa cited","cited_domain":"Domain cited","pushed_at":"Pushed at"}
TARGETS=[("Beacon - Campaign performance","t_camp"),("Beacon - Executive summary","t_find_s"),("Beacon - Pipeline health","t_find"),("Beacon - AI answer visibility","t_vis"),("Beacon - Live insight feed","t_live")]
async def f(page, ctx):
    await page.goto(B.B+"/page/-1", wait_until="domcontentloaded"); await page.wait_for_timeout(2500)
    st=json.load(open("state.json"))
    for pg,k in TARGETS:
        sp=B.CARDS[k]; pid=st["pages"][pg]; old=st["cards"][pg][k]
        cols=[dict(c) for c in sp["cols"]]
        for c in cols:
            if c["column"] in LAB: c["alias"]=LAB[c["column"]]
        d=card_def(sp["title"],sp.get("caption",""),sp["ctype"],cols,group=sp.get("group"),order=sp.get("order"),filters=sp.get("filters"),big=sp.get("big"))
        pv=await page.evaluate(JS_PREVIEW,[to_preview(d),DSID[sp["ds"]]])
        if pv[0]!=200 or "exceptions" in pv[1]: print("PREVIEW FAIL",k,pv[1][:200]); continue
        res=await page.evaluate(JS_SAVE,[{"definition":d,"dataProvider":{"dataSourceId":DSID[sp["ds"]]},"variables":True},pid])
        if res[0]!=200: print("SAVE FAIL",k,res[:2]); continue
        new=res[1]
        lay=await page.evaluate("async(p)=>(await fetch('/api/content/v4/pages/'+p+'/layouts')).json()",pid)
        lay["content"]=[c for c in lay["content"] if not (c.get("cardId")==int(new) or (c.get("type")=="HEADER" and c.get("text")=="Appendix"))]
        for c in lay["content"]:
            if c.get("cardId")==int(old): c["cardId"]=int(new); c["cardUrn"]=str(new)
        for kk in("standard","compact"): lay[kk]["template"]=[t for t in lay[kk]["template"] if not t.get("virtual")]
        lid=lay["layoutId"]
        await page.evaluate("async(l)=>await fetch('/api/content/v4/pages/layouts/'+l+'/writelock',{method:'PUT'})",lid)
        r=await page.evaluate("async([l,b])=>{const r=await fetch('/api/content/v4/pages/layouts/'+l,{method:'PUT',headers:{'content-type':'application/json'},body:JSON.stringify(b)});return [r.status,(await r.text()).slice(0,200)]}",[lid,lay])
        await page.evaluate("async(l)=>await fetch('/api/content/v4/pages/layouts/'+l+'/writelock',{method:'DELETE'})",lid)
        print(pg,k,r[0],len(lay["content"]))
        if r[0]==200:
            await page.evaluate("async(c)=>{await fetch('/api/content/v1/cards/'+c,{method:'DELETE'})}",old)
            st["allcards"]=[x for x in st["allcards"] if x!=old]+[new]; st["cards"][pg][k]=new
            json.dump(st,open("state.json","w"),indent=1)
asyncio.run(session(f))
