import asyncio, json
from cdp import session
D="Everything behind the Beacon marketing-intelligence demo on Domo and Progress Data Platform: the Beacon datasets, the authored synthetic webinar and Salesforce-shaped tables, the Magic ETL dataflow, six dashboards, alerts and the live webhook feed. Arcadia Software is a fictional demo company and all data is synthetic."
async def f(page, ctx):
    await page.goto("https://jay-dev-1114535.domo.com/workspaces/0fc1f4c0-aa22-48c7-8c29-6eeacec23433", wait_until="domcontentloaded"); await page.wait_for_timeout(4000)
    w=await page.evaluate("async()=>(await fetch('/api/nav/v1/workspaces/0fc1f4c0-aa22-48c7-8c29-6eeacec23433')).json()")
    print(json.dumps(w)[:500])
    w["description"]=D
    r=await page.evaluate("async(b)=>{const r=await fetch('/api/nav/v1/workspaces/0fc1f4c0-aa22-48c7-8c29-6eeacec23433',{method:'PUT',headers:{'content-type':'application/json'},body:JSON.stringify(b)});return [r.status,(await r.text()).slice(0,200)]}",w)
    print(r)
    await page.reload(); await page.wait_for_timeout(4000)
    await page.screenshot(path="ws5.png")
asyncio.run(session(f))
