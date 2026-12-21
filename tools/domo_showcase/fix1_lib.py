import asyncio, json
from cdp import session
import build as B
from dm import *
LABS={"rank":"Rank","finding":"Finding","value_cited_aud":"Value cited (AUD)","confidence":"Confidence","recommended_action":"Recommended action"}
TITLE_F="What the insight agent found, overall"
def spec_find(k,cap):
    sp=dict(B.CARDS[k]); sp["title"]=TITLE_F; sp["caption"]=cap
    sp["cols"]=[dict(c) for c in sp["cols"]]
    for c in sp["cols"]:
        if c["column"] in LABS: c["alias"]=LABS[c["column"]]
    return sp
def spec_vis():
    sp=dict(B.CARDS["c_vis"]); sp["caption"]="In this sample of five buyer questions, Corvexa leads on compliance reporting and platform comparison and Arcadia leads on remote operations."
    return sp
def flt(c,vals): return [{"column":c,"operand":"IN","values":vals,"not":False,"dataType":"STRING","filterType":"text"}]
SP_STALL=B.kpi("OPP","Stalled pipeline in Salesforce","Amount","SUM","Stalled (AUD)",B.ABBR,"Three opportunities marked stalled in Salesforce",flt("Status_Note__c",["stalled"]))
SP_STALL["kind"]="kpi"
def spec_wq():
    sp=dict(json.loads(json.dumps(B.CARDS.get("t_w_q") or {}))) if False else None
async def mk(page,pid,sp):
    d=card_def(sp["title"],sp.get("caption",""),sp["ctype"],sp["cols"],group=sp.get("group"),order=sp.get("order"),filters=sp.get("filters"),big=sp.get("big"))
    if sp.get("kind")=="kpi":
        d["subscriptions"]["big_number"]["columns"]=[{kk:v for kk,v in sp["cols"][0].items() if kk!="mapping"}]
    pv=await page.evaluate(JS_PREVIEW,[to_preview(d),DSID[sp["ds"]]])
    if pv[0]!=200 or "exceptions" in pv[1]: raise Exception("PREVIEW "+pv[1][:300])
    res=await page.evaluate(JS_SAVE,[{"definition":d,"dataProvider":{"dataSourceId":DSID[sp["ds"]]},"variables":True},pid])
    if res[0]!=200: raise Exception("SAVE "+str(res)[:300])
    return res[1]
async def relayout(page,pid,newids,remap,edit):
    lay=await page.evaluate("async(p)=>(await fetch('/api/content/v4/pages/'+p+'/layouts')).json()",pid)
    ids=set(int(x) for x in newids)
    lay["content"]=[c for c in lay["content"] if not (c.get("cardId") in ids or (c.get("type")=="HEADER" and c.get("text")=="Appendix"))]
    for c in lay["content"]:
        if c.get("cardId") in remap: c["cardId"]=int(remap[c["cardId"]]); c["cardUrn"]=str(c["cardId"])
    for kk in("standard","compact"): lay[kk]["template"]=[t for t in lay[kk]["template"] if not t.get("virtual")]
    if edit: edit(lay)
    lid=lay["layoutId"]
    await page.evaluate("async(l)=>await fetch('/api/content/v4/pages/layouts/'+l+'/writelock',{method:'PUT'})",lid)
    r=await page.evaluate("async([l,b])=>{const r=await fetch('/api/content/v4/pages/layouts/'+l,{method:'PUT',headers:{'content-type':'application/json'},body:JSON.stringify(b)});return [r.status,(await r.text()).slice(0,300)]}",[lid,lay])
    await page.evaluate("async(l)=>await fetch('/api/content/v4/pages/layouts/'+l+'/writelock',{method:'DELETE'})",lid)
    return r
def exec_edit(lay):
    c=lay["content"]
    # indices: 11 c_stage, 12 t_find_s, 13 header, 14 c_vis
    nk=max(x["contentKey"] for x in c)+1; nid=max(x["id"] for x in c)+1
    hdr=B.item(nid,nk,"HEADER",text=TITLE_F)
    c.insert(12,hdr)
    ck={x["contentKey"]:x for x in c}
    std={t["contentKey"]:t for t in lay["standard"]["template"]}
    cmp_={t["contentKey"]:t for t in lay["compact"]["template"]}
    k=[x["contentKey"] for x in c]
    y0=std[k[11]]["y"]
    std[k[11]].update(x=0,width=60,height=26)
    std[nk]=B.tpl(nk,0,y0+26,60,5,"HEADER")
    std[k[13]].update(x=0,y=y0+31,width=60,height=32)  # t_find_s
    std[k[14]].update(y=y0+63)
    std[k[15]].update(y=y0+68)
    cmp_[nk]=B.tpl(nk,0,0,12,3,"HEADER")
    ys=0
    out=[]
    for kk in k:
        t=cmp_[kk]; t["y"]=ys; ys+=t["height"]; out.append(t)
    lay["standard"]["template"]=[std[kk] for kk in k]
    lay["compact"]["template"]=out
