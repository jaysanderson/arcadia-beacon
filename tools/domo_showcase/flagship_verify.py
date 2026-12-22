"""Read the pushed flagship datasets back out of Domo with SQL and compare with canon. Prints PASS/FAIL per check."""
import asyncio, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from cdp import session
IDS = json.load(open(Path(__file__).resolve().parent / "flagship_ids.json"))
bad = 0
def check(n, c, x=""):
    global bad
    print(("PASS " if c else "FAIL ")+n+("" if c else "  "+str(x))); bad += 0 if c else 1
async def f(page, ctx):
    await page.goto("https://jay-dev-1114535.domo.com/page/-1", wait_until="domcontentloaded"); await page.wait_for_timeout(2500)
    async def q(key, sql):
        r = await page.evaluate("""async([ds,sql])=>{const r=await fetch('/api/query/v1/execute/'+ds,{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify({sql})});const j=await r.json();return [r.status,j.rows||j,(j.columns||[])]}""", [IDS[key], sql])
        if r[0] != 200: print("QUERY FAIL", key, sql, r[1]); return []
        return r[1]
    async def types(key):
        return await page.evaluate("async(ds)=>{const j=await (await fetch('/api/query/v1/datasources/'+ds+'/wrangle')).json();return Object.fromEntries(j.columns.map(c=>[c.name,c.type]))}", IDS[key])
    for k in IDS:
        n = (await q(k, "select count(*) from table"))
        print(k, "rows", n)
    h = {r[0]: r[1] for r in await q("history", "select stage, sum(amount_aud) from table where is_current_stage=1 group by stage")}
    check("Domo history: stage totals equal canon", h == {"closed_lost":410000,"closed_won":275000,"negotiation":1170000,"proposal":310000,"stalled":790000}, h)
    check("Domo budget: total actual 194000, plan 202000", (await q("budget","select sum(actual_aud), sum(plan_aud) from table"))[0] == [194000, 202000])
    lt = {r[0]: r[1] for r in await q("touches", "select campaign_id, sum(opp_amount_aud) from table where is_last_touch=1 group by campaign_id")}
    check("Domo touches: last-touch pipeline equals canon", lt == {"CMP-001":1200000,"CMP-010":480000,"CMP-006":690000,"CMP-003":310000,"CMP-004":275000}, lt)
    ft = {r[0]: r[1] for r in await q("touches", "select campaign_id, sum(opp_amount_aud) from table where is_first_touch=1 group by campaign_id")}
    check("Domo touches: first-touch pipeline equals sourced canon", ft == {"CMP-002":1480000,"CMP-003":750000,"CMP-004":535000,"CMP-005":190000}, ft)
    w = await q("web", "select week_start, channel, sessions, conversions from table where week_start >= '2026-11-30' and (landing_page='/pricing' or landing_page='/blog/remote-site-telemetry') order by channel, week_start")
    check("Domo web: canon rows present", len(w) == 6 and [r[2] for r in w] == [1840,2150,2310,310,560,840], w)
    check("Domo web: 250 rows over 50 weeks", (await q("web", "select count(*), count(distinct week_start) from table"))[0] == [250, 50])
    ob = await q("objections", "select theme, count(distinct opp_id), sum(opp_amount_aud) from table where fact_type='objection' group by theme")
    check("Domo objections: pricing 4 accounts, product 4 accounts", sorted(map(tuple,ob)) == [("pricing",4,1200000),("product",4,1755000)], ob)
    ty = await types("history"); ty2 = await types("web"); ty3 = await types("touches")
    check("Domo types: dates are DATE, amounts are LONG", ty["entered_date"]=="DATE" and ty2["week_start"]=="DATE" and ty3["touch_date"]=="DATE" and ty["amount_aud"]=="LONG", (ty["entered_date"],ty2["week_start"],ty["amount_aud"]))
    ld = await q("lead_ageing", "select count(*), max(days_since_created) from table where is_waiting_for_first_call=1")
    check("Domo leads: 4 waiting, oldest 103 days", ld[0] == [4, 103], ld)
    print("FAILURES" if bad else "ALL PASS")
asyncio.run(session(f))
