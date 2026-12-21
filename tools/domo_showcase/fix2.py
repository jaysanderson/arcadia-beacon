import asyncio, json
from cdp import session
import build as B
from dm import *
import fix1_lib as L
sp=dict(ds="QUE",title="The live questions, in the order they were asked",ctype="badge_basic_table",cols=[col("session_id","VALUE",None,"Session"),col("ts_min","VALUE",None,"Minute"),col("theme","VALUE",None,"Theme"),col("question_text","VALUE",None,"Question")],order=[{"column":"session_id","order":"ASCENDING"},{"column":"ts_min","order":"ASCENDING"}],big=dict(columns=[col("question_id",None,"COUNT","Questions")]),caption="Twenty-two questions with the theme each belongs to, and the minute of the session each was asked.")
async def f(page,ctx):
    await page.goto(B.B+"/page/-1", wait_until="domcontentloaded"); await page.wait_for_timeout(2500)
    st=json.load(open("state.json")); pg="Beacon - Webinar deep dive (launch series)"; pid=st["pages"][pg]; old=st["cards"][pg]
    n=await L.mk(page,pid,sp)
    print(await L.relayout(page,pid,[n],{old["t_w_q"]:n},None))
    await page.evaluate("async(c)=>{await fetch('/api/content/v1/cards/'+c,{method:'DELETE'})}",old["t_w_q"])
    st["allcards"]=[x for x in st["allcards"] if x!=old["t_w_q"]]+[n]; old["t_w_q"]=n; json.dump(st,open("state.json","w"),indent=1)
asyncio.run(session(f))
