import asyncio, json, sys
from cdp import session
import build as B
from dm import *
AGG=sys.argv[1] if len(sys.argv)>1 else "COUNTD"
DRY=len(sys.argv)>2 and sys.argv[2]=="dry"
NEW={
 "k_live":("L","Rows received by webhook","run_id","COUNT","Rows",B.INT,"Each push appends rows; a repeat push adds copies",None),
 "k_live_val":("L","Largest pipeline value cited by one finding","value_cited_aud","MAX","Value cited (AUD)",B.ABBR,"Unchanged by repeat pushes of the same run",None),
 "k_live_high":("L","Average pipeline value cited per finding","value_cited_aud","AVG","Average (AUD)",B.ABBR,"Unchanged by repeat pushes of the same run",None),
}
async def f(page, ctx):
    await page.goto(B.B+"/page/-1", wait_until="domcontentloaded"); await page.wait_for_timeout(2500)
    state=json.load(open("state.json")); pg="Beacon - Live insight feed"; pid=state["pages"][pg]; old=state["cards"][pg]
    newids={}
    for k,(ds,title,column,agg,alias,fmt,cap,flt) in NEW.items():
        sp=B.kpi(ds,title,column,agg,alias,fmt,cap,flt)
        d=card_def(sp["title"],sp["caption"],sp["ctype"],sp["cols"],filters=sp.get("filters"))
        d["subscriptions"]["big_number"]["columns"]=[{kk:v for kk,v in sp["cols"][0].items() if kk!="mapping"}]
        pv=await page.evaluate(JS_PREVIEW,[to_preview(d),DSID[ds]])
        print(k,pv[0],"exceptions" in pv[1])
        if pv[0]!=200 or "exceptions" in pv[1]: print(pv[1][:400]); return
        if DRY: continue
        res=await page.evaluate(JS_SAVE,[{"definition":d,"dataProvider":{"dataSourceId":DSID[ds]},"variables":True},pid])
        if res[0]!=200: print("FAIL",res); return
        newids[k]=res[1]
    if DRY: return
    lay=await page.evaluate("async(p)=>(await fetch('/api/content/v4/pages/'+p+'/layouts')).json()",pid)
    m={str(old[k]):str(v) for k,v in newids.items()}
    n=0
    for c in lay["content"]:
        if str(c.get("cardId")) in m:
            c["cardId"]=int(m[str(c["cardId"])]); c["cardUrn"]=m[str(c["cardUrn"])]; n+=1
    print("remapped",n)
    lid=lay["layoutId"]
    await page.evaluate("async(l)=>await fetch('/api/content/v4/pages/layouts/'+l+'/writelock',{method:'PUT'})",lid)
    r=await page.evaluate("async([l,b])=>{const r=await fetch('/api/content/v4/pages/layouts/'+l,{method:'PUT',headers:{'content-type':'application/json'},body:JSON.stringify(b)});return [r.status,(await r.text()).slice(0,200)]}",[lid,lay])
    await page.evaluate("async(l)=>await fetch('/api/content/v4/pages/layouts/'+l+'/writelock',{method:'DELETE'})",lid)
    print("layout",r)
    if r[0]==200:
        for k,v in newids.items():
            await page.evaluate("async(c)=>{await fetch('/api/content/v1/cards/'+c,{method:'DELETE'})}",old[k])
            state["allcards"]=[x for x in state["allcards"] if x!=old[k]]+[v]; old[k]=v
        json.dump(state,open("state.json","w"))
asyncio.run(session(f))
