import asyncio, sys, json
from cdp import session
from etl_flow_lib import *
D="Derived in Magic ETL from the authored synthetic datasets in this Beacon workspace (disclosed synthetic data, Arcadia Software is fictional). "
def flowA():
    F=Flow("Beacon - Weekly pipeline snapshot by stage (Magic ETL)", D+"Joins opportunity stage history to the calendar spine so every week shows how much pipeline sat in each stage on that Monday.",
           "Beacon - Weekly pipeline snapshot by stage", D+"One row per week (Monday) per stage: the pipeline value and the number of opportunities in that stage on that Monday, from the first opportunity (week of 3 Aug 2026) to 21 Dec 2026. At 21 Dec it equals the Salesforce export stage table: stalled $790,000, negotiation $1,170,000, proposal $310,000, closed won $275,000, closed lost $410,000. Rebuilt by running the Magic ETL flow of the same name.")
    h=F.load("history","Beacon - Opportunity stage history (one row per opportunity per stage entry)"); c=F.load("calendar","Beacon - Calendar weeks (date spine)")
    h2=F.const(h,"k1","1"); c2=F.const(c,"k2","1")
    j=F.join(h2,c2,["k1"],["k2"])
    e=F.expr(j,"In this stage on that Monday",[("in_stage","CASE WHEN `entered_date` <= `week_start` AND (`exited_date` IS NULL OR `exited_date` > `week_start`) AND `week_start` <= '2026-12-21' THEN 1 ELSE 0 END","LONG")])
    fl=F._add("Filter","Keep the stage each deal was in",[e],filterList=[{"leftField":"in_stage","operator":"EQ","rightValue":{"value":"1","type":"LONG"}}])
    g=F.group(fl,"Total by week and stage",["week_start","stage"],[("pipeline_aud","amount_aud","SUM"),("deals","opp_id","COUNT_ALL")])
    F.out(g); return F
def flowB():
    F=Flow("Beacon - Pipeline credit by attribution model (Magic ETL)", D+"Credits each opportunity's value to campaigns three ways - first touch, last touch and an even split across every marketing touch - so the three views can be compared side by side.",
           "Beacon - Pipeline credit by attribution model", D+"One row per campaign per attribution model (First touch, Last touch, Even split): pipeline credited in AUD and the touches credited. Last touch totals equal the Salesforce export last-touch campaign pipeline (CMP-001 $1,200,000; CMP-006 $690,000; CMP-010 $480,000; CMP-003 $310,000; CMP-004 $275,000). Attribution models are simplifications; this is not a statement of what caused a deal to close. Rebuilt by running the Magic ETL flow of the same name.")
    t=F.load("touches","Beacon - Touchpoints on the path to pipeline (one row per touch per deal)")
    mk=F._add("Filter","Marketing touches only",[t],filterList=[{"leftField":"is_marketing_touch","operator":"EQ","rightValue":{"value":"1","type":"LONG"}}])
    GR=["campaign_id","campaign_name","attribution_model"]; FL=[("pipeline_credit_aud","credit","SUM"),("touches_credited","touch_id","COUNT_ALL")]
    def branch(flag,label):
        f1=F._add("Filter",label+" rows",[mk],filterList=[{"leftField":flag,"operator":"EQ","rightValue":{"value":"1","type":"LONG"}}])
        e1=F.expr(f1,label+" credit",[("attribution_model",f"'{label}'","STRING"),("credit","`opp_amount_aud`","DOUBLE")])
        return F.group(e1,label+" by campaign",GR,FL)
    b1=branch("is_first_touch","First touch"); b2=branch("is_last_touch","Last touch")
    k=F.expr(mk,"Deal key",[("opp_key_l","`opp_id`","STRING")])
    kr=F.expr(mk,"Deal key for count",[("grp_key","`opp_id`","STRING")])
    n=F.group(kr,"Marketing touches per deal",["grp_key"],[("n_touches","touch_id","COUNT_ALL")])
    j=F.join(k,n,["opp_key_l"],["grp_key"])
    e3=F.expr(j,"Even split credit",[("attribution_model","'Even split'","STRING"),("credit","`opp_amount_aud` / `n_touches`","DOUBLE")])
    b3=F.group(e3,"Even split by campaign",GR,FL)
    u=F._add("UnionAll","Append the three models",[b1,b2,b3],inputs=[b1,b2,b3],schemaSource=b1,strict=False)
    F.out(u); return F
async def f(page, ctx):
    await page.goto("https://jay-dev-1114535.domo.com/page/-1", wait_until="domcontentloaded"); await page.wait_for_timeout(2000)
    for mk_ in (flowA,flowB):
        if sys.argv[1:] and mk_.__name__ not in sys.argv[1:]: continue
        print(mk_.__name__, await page.evaluate(JS,[mk_().body(),True]))
asyncio.run(session(f))
