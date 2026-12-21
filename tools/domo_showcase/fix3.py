import asyncio, json
from cdp import session
import build as B
from dm import *
import fix1_lib as L
async def swap(page,st,pg,specs,edit=None):
    pid=st["pages"][pg]; old=st["cards"][pg]
    news={k:await L.mk(page,pid,sp) for k,sp in specs.items()}
    print(pg,(await L.relayout(page,pid,list(news.values()),{old[k]:news[k] for k in news},edit))[0])
    for k in news:
        await page.evaluate("async(c)=>{await fetch('/api/content/v1/cards/'+c,{method:'DELETE'})}",old[k])
        st["allcards"]=[x for x in st["allcards"] if x!=old[k]]+[news[k]]; old[k]=news[k]
    json.dump(st,open("state.json","w"),indent=1)
def vis():
    sp=L.spec_vis(); sp["title"]="Who the AI answer cites, by buyer topic (this sample of five questions)"; return sp
def fnd(k,cap):
    sp=L.spec_find(k,cap); sp["title"]="Ranked findings from the 18 Dec 2026 run"; return sp
def ex_edit(lay):
    c=lay["content"]; k=[x["contentKey"] for x in c]
    std={t["contentKey"]:t for t in lay["standard"]["template"]}
    cmp_={t["contentKey"]:t for t in lay["compact"]["template"]}
    std[k[13]]["height"]=18; std[k[14]]["y"]=std[k[13]]["y"]+18; std[k[15]]["y"]=std[k[14]]["y"]+5
async def f(page,ctx):
    await page.goto(B.B+"/page/-1", wait_until="domcontentloaded"); await page.wait_for_timeout(2500)
    st=json.load(open("state.json"))
    await swap(page,st,"Beacon - Pipeline health",{"t_find":fnd("t_find","Six ranked findings from the agent run of 18 Dec 2026, each with its recommended action.")})
    await swap(page,st,"Beacon - AI answer visibility",{"c_vis":vis()})
    await swap(page,st,"Beacon - Executive summary",{"t_find_s":fnd("t_find_s","Six ranked findings from the agent run of 18 Dec 2026, across all the data it read."),"c_vis":vis()},ex_edit)
asyncio.run(session(f))
