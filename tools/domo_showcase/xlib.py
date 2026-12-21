import json, os
import build as B
from dm import *
STATE="state.json"
async def make(page, pname, rows, cards, texts):
    """Create one NEW page with cards and a layout. Never deletes anything."""
    await page.goto(B.B+"/page/-1", wait_until="domcontentloaded"); await page.wait_for_timeout(2000)
    state=json.load(open(STATE))
    pid=await page.evaluate("""async(t)=>{const r=await fetch('/api/content/v1/pages',{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify({title:t,type:'page',locked:false,owners:[{id:1759078660,type:'USER'}]})});return (await r.json()).pageId}""",pname)
    state["pages"][pname]=pid; made={}
    for h,items in rows:
        for k,w in items:
            if k.startswith("H:"): continue
            if k.startswith("T:"):
                paras=texts[k[2:]]
                cid=await page.evaluate("""async([pid,t])=>{const r=await fetch('/api/content/v1/cards/notebook',{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify({text:'',title:t,encoding:'html',dataFileIds:[],pageId:pid,markup:'',version:'v3'})});return (await r.json()).id}""",[pid,k[2:]])
                await page.evaluate("""async([c,h,m])=>{const r=await fetch('/api/content/v1/cards/notebook/'+c+'/update',{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify({id:c,textHtml:h,markup:m,dynamicTextItems:{},dataFileIds:[],subscriptions:[],formulas:[]})});return r.status}""",[cid,B.html(paras),B.slate(paras)])
                made[k]=cid; state["allcards"].append(cid); continue
            sp=cards[k]
            d=card_def(sp["title"],sp.get("caption",""),sp["ctype"],sp["cols"],group=sp.get("group"),order=sp.get("order"),filters=sp.get("filters"),big=sp.get("big"))
            if sp.get("kind")=="kpi":
                d["subscriptions"]["big_number"]["columns"]=[{kk:v for kk,v in sp["cols"][0].items() if kk!="mapping"}]
            pv=await page.evaluate(JS_PREVIEW,[to_preview(d),DSID[sp["ds"]]])
            if pv[0]!=200 or "exceptions" in pv[1]: print("PREVIEW FAIL",k,pv[1][:300]); continue
            res=await page.evaluate(JS_SAVE,[{"definition":d,"dataProvider":{"dataSourceId":DSID[sp["ds"]]},"variables":True},pid])
            if res[0]!=200: print("CARD FAIL",k,res); continue
            made[k]=res[1]; state["allcards"].append(res[1])
    await page.evaluate("async(p)=>{await fetch('/api/content/v4/pages/'+p+'/layouts/convert/flowToLayout',{method:'POST'})}",pid)
    lay=await page.evaluate("async(p)=>(await fetch('/api/content/v4/pages/'+p+'/layouts')).json()",pid)
    content=[];std=[];cmp=[];y=0;cy=0;ck=0;nid=1
    for h,items in rows:
        x=0
        for k,w in items:
            if k.startswith("H:"):
                content.append(B.item(nid,ck,"HEADER",text=k[2:])); std.append(B.tpl(ck,x,y,w,h,"HEADER")); cmp.append(B.tpl(ck,0,cy,12,3,"HEADER")); cy+=3
            elif k in made:
                cid=made[k]; kp=k.startswith("k_"); tx=k.startswith("T:")
                if tx: content.append(B.item(nid,ck,"CARD",cardId=int(cid),cardUrn=str(cid),hideTitle=True,hideWrench=True,showMoreContent=False,chartStyles=False,editInAppViewer=False))
                else: content.append(B.item(nid,ck,"CARD",cardId=int(cid),cardUrn=str(cid),hideDescription=(not kp),hideSummary=(not kp),summaryNumberOnly=kp,showMoreContent=False,chartStyles=False,hasSummary=False))
                std.append(B.tpl(ck,x,y,w,h,"CARD"))
                if kp: cmp.append(B.tpl(ck,0,cy,12,7,"CARD")); cy+=7
                elif tx: cmp.append(B.tpl(ck,0,cy,12,8,"CARD")); cy+=8
                else: cmp.append(B.tpl(ck,0,cy,12,max(10,h//3),"CARD")); cy+=max(10,h//3)
            x+=w; ck+=1; nid+=1
        y+=h
    lay["content"]=content; lay["standard"]["template"]=std; lay["compact"]["template"]=cmp
    lid=lay["layoutId"]
    res=await page.evaluate("""async([l,g])=>{await fetch('/api/content/v4/pages/layouts/'+l+'/writelock',{method:'PUT'});
      const r=await fetch('/api/content/v4/pages/layouts/'+l,{method:'PUT',headers:{'content-type':'application/json'},body:JSON.stringify(g)});const t=await r.text();
      await fetch('/api/content/v4/pages/layouts/'+l+'/writelock',{method:'DELETE'});return [r.status,t.slice(0,200)]}""",[lid,lay])
    print(pname,pid,"layout",res[0],"cards",len(made))
    state["cards"][pname]=made
    json.dump(state,open(STATE,"w"),indent=1)
    return pid
