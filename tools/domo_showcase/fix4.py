import asyncio, json
from cdp import session
import build as B
import fix1_lib as L
def ed(lay):
    c=lay["content"]; byk={x["contentKey"]:x for x in c}
    order=[0,1,2,3,4,5,6,7,8,9,10,11,15,12,13,14]
    lay["content"]=[byk[k] for k in order]
    std={t["contentKey"]:t for t in lay["standard"]["template"]}
    cm={t["contentKey"]:t for t in lay["compact"]["template"]}
    for k,(y,h) in {11:(66,26),15:(92,5),12:(97,18),13:(115,5),14:(120,30)}.items():
        std[k].update(x=0,y=y,width=60,height=h)
    cm[15]=B.tpl(15,0,0,12,3,"HEADER") if 15 not in cm else cm[15]
    ys=0; out=[]
    for k in order:
        t=cm[k]; t["y"]=ys; ys+=t["height"]; out.append(t)
    lay["compact"]["template"]=out
    lay["standard"]["template"]=[std[k] for k in order]
async def f(page,ctx):
    await page.goto(B.B+"/page/-1", wait_until="domcontentloaded"); await page.wait_for_timeout(2000)
    print((await L.relayout(page,1925145299,[],{},ed))[0])
asyncio.run(session(f))
