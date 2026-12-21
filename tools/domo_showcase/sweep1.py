import asyncio, json
from cdp import session
NOTE={"T:intro":"Note - Executive summary introduction","T:camp":"Note - Campaign performance introduction","T:pipe":"Note - Pipeline health introduction","T:vis":"Note - AI answer visibility introduction","T:live":"Note - Live insight feed introduction","T:w":"Note - Webinar deep dive introduction","w":"Note - Webinar deep dive introduction"}
async def f(page, ctx):
    await page.goto("https://jay-dev-1114535.domo.com/page/-1", wait_until="domcontentloaded"); await page.wait_for_timeout(2500)
    st=json.load(open("state.json"))
    for pg,cards in st["cards"].items():
        for k,cid in cards.items():
            if k.startswith("T:"):
                t=NOTE[k]
                r=await page.evaluate("""async([cid,t])=>{const m=(await (await fetch('/api/content/v1/cards?urns='+cid+'&parts=metadata')).json())[0].metadata;
                 const r=await fetch('/api/content/v1/cards/notebook/'+cid+'/update',{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify({id:cid,title:t,textHtml:m.textHtml||'',markup:m.markup,dynamicTextItems:{},dataFileIds:[],subscriptions:[],formulas:[]})});return r.status}""",[cid,t])
                print(pg,k,r)
    r=await page.evaluate("""async()=>{const o=[];const N={3:'Alert - Stalled pipeline above $500,000',7:'Alert - New insight findings pushed from Beacon'};
      for(const [i,n] of Object.entries(N)){const a=await (await fetch('/api/social/v4/alerts/'+i)).json();const r=await fetch('/api/social/v4/alerts/'+i,{method:'PUT',headers:{'content-type':'application/json'},body:JSON.stringify({...a,name:n})});o.push([i,r.status])}return o}""")
    print(r)
asyncio.run(session(f))
