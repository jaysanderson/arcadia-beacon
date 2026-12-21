import asyncio, json
from cdp import session
import build as B
from dm import *
def flt(c,vals): return [{"column":c,"operand":"IN","values":vals,"not":False,"dataType":"STRING","filterType":"text"}]
SPEC={
 "k_pipeline":B.kpi("OPP","All Salesforce pipeline","Amount","SUM","Pipeline (AUD)",B.USDFULL,"Eight opportunities in the Salesforce-shaped synthetic export"),
 "k_stalled":B.kpi("OPP","Stalled pipeline in Salesforce","Amount","SUM","Stalled (AUD)",B.ABBR,"Three opportunities flagged stalled in Status_Note__c",flt("Status_Note__c",["stalled"])),
}
async def f(page, ctx):
    await page.goto(B.B+"/page/-1", wait_until="domcontentloaded"); await page.wait_for_timeout(2500)
    st=json.load(open("state.json")); pg="Beacon - Executive summary"; pid=st["pages"][pg]; old=st["cards"][pg]
    al=await page.evaluate("async()=>(await (await fetch('/api/social/v4/alerts')).json()).map(a=>[a.id,a.cardId||(a.card&&a.card.id)])")
    print("alerts",al)
    if any(str(a[1]) in (str(old["k_pipeline"]),str(old["k_stalled"])) for a in al): print("ALERT BOUND, abort"); return
    new={}
    for k,sp in {"k_pipeline":SPEC["k_pipeline"]}.items():
        d=card_def(sp["title"],sp.get("caption",""),sp["ctype"],sp["cols"],group=None,order=None,filters=sp.get("filters"),big=None)
        d["subscriptions"]["big_number"]["columns"]=[{kk:v for kk,v in sp["cols"][0].items() if kk!="mapping"}]
        pv=await page.evaluate(JS_PREVIEW,[to_preview(d),DSID[sp["ds"]]])
        print(k,"preview",pv[0],pv[1][:260] if "exceptions" in pv[1] else "ok")
        if pv[0]!=200 or "exceptions" in pv[1]: return
        res=await page.evaluate(JS_SAVE,[{"definition":d,"dataProvider":{"dataSourceId":DSID[sp["ds"]]},"variables":True},pid])
        print(k,res); new[k]=res[1]
    lay=await page.evaluate("async(p)=>(await fetch('/api/content/v4/pages/'+p+'/layouts')).json()",pid)
    m={old[k]:new[k] for k in new}
    for c in lay["content"]:
        if c.get("cardId") in m: c["cardId"]=m[c["cardId"]]; c["cardUrn"]=str(c["cardId"])
    keep=set(new.values())
    lay["content"]=lay["content"][:15]
    lay["content"]=[c for c in lay["content"]]
    for k in("standard","compact"): lay[k]["template"]=[t for t in lay[k]["template"] if not t.get("virtual")]
    print("content",len(lay["content"]))
    lid=lay["layoutId"]
    await page.evaluate("async(l)=>await fetch('/api/content/v4/pages/layouts/'+l+'/writelock',{method:'PUT'})",lid)
    r=await page.evaluate("async([l,b])=>{const r=await fetch('/api/content/v4/pages/layouts/'+l,{method:'PUT',headers:{'content-type':'application/json'},body:JSON.stringify(b)});return [r.status,(await r.text()).slice(0,200)]}",[lid,lay])
    await page.evaluate("async(l)=>await fetch('/api/content/v4/pages/layouts/'+l+'/writelock',{method:'DELETE'})",lid)
    print(r)
    if r[0]==200:
        for k in new:
            await page.evaluate("async(c)=>{await fetch('/api/content/v1/cards/'+c,{method:'DELETE'})}",old[k])
            st["allcards"]=[x for x in st["allcards"] if x!=old[k]]+[new[k]]; old[k]=new[k]
        json.dump(st,open("state.json","w"),indent=1)
asyncio.run(session(f))
