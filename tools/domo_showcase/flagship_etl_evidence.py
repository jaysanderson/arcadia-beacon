import asyncio, sys, json
from cdp import session
import etl_flow_lib as fl
from etl_flow_lib import *
fl.IDS.update(ATT="be5abd00-0d59-4cec-a5ff-46a6ad5f8e41",POST="51443cd3-d50f-4f50-ae91-c0cc4fc9cae1",QUE="bd88a635-2b53-404b-aad4-2366722dce7f")
D="Derived in Magic ETL from datasets in this Beacon workspace (disclosed synthetic data, Arcadia Software is fictional). "
def EQ(col,val,typ="STRING"): return [{"leftField":col,"operator":"EQ","rightValue":{"value":val,"type":typ}}]
def flow3():
    F=Flow("Beacon - Deal evidence by buyer theme (Magic ETL)", D+"Joins what buyers said on recorded calls to the deal's stage and value and to how many content assets answer that theme.",
      "Beacon - Deal evidence by buyer theme (words, pipeline and content coverage)",
      D+"One row per deal per buyer theme: the number of buyer statements on that theme (read from the call transcripts by keyword rule), the deal's current stage and value, Corvexa mentions, and how many of the six content assets answer the theme. A deal appears once for every theme it raised, so sum pipeline only within one theme. Co-occurrence only: a statement on a theme is not proof the theme caused the deal's stage. The call-evidence source is under the pre-ingest workaround until the January 2027 ingest.")
    ce=F.load("call_evidence","call evidence"); h=F.load("history","stage history"); cv=F.load("coverage","coverage")
    b=F._add("Filter","Buyer statements only",[ce],filterList=EQ("speaker_side","buyer"))
    k=F.expr(b,"Deal and theme keys",[("deal_id","`opp_id`","STRING"),("buyer_theme","`theme`","STRING")])
    k2=F._add("Filter","Calls tied to a deal",[k],filterList=[{"leftField":"deal_id","operator":"NE","rightValue":{"value":"","type":"STRING"}}])
    g1=F.group(k2,"Statements by deal and theme",["deal_id","buyer_theme"],[("buyer_statements","evidence_id","COUNT_ALL"),("corvexa_mentions","mentions_corvexa","SUM")])
    hc=F._add("Filter","Current stage",[h],filterList=[{"leftField":"is_current_stage","operator":"EQ","rightValue":{"value":"1","type":"LONG"}}])
    hg=F.group(hc,"Deal now",["opp_id","account_name","stage"],[("pipeline_aud","amount_aud","SUM")])
    j1=F.join(g1,hg,["deal_id"],["opp_id"])
    ck=F.expr(cv,"Coverage theme key",[("coverage_theme","`theme`","STRING")])
    cg=F.group(ck,"Assets answering the theme",["coverage_theme"],[("assets_answering","addresses_theme","SUM"),("assets_total","asset_id","COUNT_ALL")])
    j2=F.join(j1,cg,["buyer_theme"],["coverage_theme"])
    F.out(j2); return F
def flow4():
    F=Flow("Beacon - Webinar questions by theme with answering content (Magic ETL)", D+"Counts what webinar attendees asked, by theme, beside how many content assets answer that theme.",
      "Beacon - Webinar questions by theme (with the content that answers them)",
      D+"One row per question theme: questions asked across the three sessions, how many were not answered live, and how many of the six content assets answer the matching theme. Question themes licensing_read_only and pricing_per_seat map to the pricing theme, remote_telemetry to remote operations, deployment to implementation speed and integration to platform comparison; the rest have no matching content theme and show no coverage figure.")
    q=F.load("QUE","questions"); cv=F.load("coverage","coverage")
    m=F.expr(q,"Match to content theme",[("content_theme","CASE WHEN `theme` IN ('licensing_read_only','pricing_per_seat') THEN 'pricing' WHEN `theme`='remote_telemetry' THEN 'remote_operations' WHEN `theme`='deployment' THEN 'implementation_speed' WHEN `theme`='integration' THEN 'platform_comparison' ELSE 'no matching content theme' END","STRING"),
        ("not_answered_live","CASE WHEN `answered_live`='False' THEN 1 ELSE 0 END","LONG")])
    g=F.group(m,"Questions by theme",["theme","content_theme"],[("questions","question_id","COUNT_ALL"),("not_answered_live_count","not_answered_live","SUM")])
    ck=F.expr(cv,"Coverage theme key",[("coverage_theme","`theme`","STRING")])
    cg=F.group(ck,"Assets answering the theme",["coverage_theme"],[("assets_answering","addresses_theme","SUM"),("assets_total","asset_id","COUNT_ALL")])
    j=F.join(g,cg,["content_theme"],["coverage_theme"],"LEFT OUTER")
    F.out(j); return F
def flow5():
    F=Flow("Beacon - Replay viewers, superseded answers and pricing visits (Magic ETL)", D+"Finds who replayed the part of session 1 that held the licensing answers later superseded by the Q4 pricing update, who then visited the pricing page, and what their deal looks like.",
      "Beacon - Superseded licensing answers heard on replay, pricing page visits and deal",
      D+"One row per account that replayed session 1: how many superseded licensing answers its replay window covered (segment times from the session transcript, replay join and leave minutes from the attendance table), pricing page visits after the series, and the account's current deal stage and value where it has one. Co-occurrence only: hearing an answer is not shown to cause a stall. The transcript source is under the pre-ingest workaround until the January 2027 ingest.")
    att=F.load("ATT","attendance"); sg=F.load("webinar_segments","segments"); pw=F.load("POST","post-webinar activity"); h=F.load("history","history")
    r=F._add("Filter","Session 1 replays",[att],filterList=EQ("mode","replay"))
    r1=F._add("Filter","Session 1 only",[r],filterList=EQ("session_id","WBN-S1"))
    r2=F.const(r1,"k1","1")
    s=F._add("Filter","Superseded answers",[sg],filterList=[{"leftField":"answer_superseded_by_q4_pricing_update","operator":"EQ","rightValue":{"value":"1","type":"LONG"}}])
    s2=F.const(s,"k2","1")
    x=F.join(r2,s2,["k1"],["k2"])
    hd=F.expr(x,"Did the replay window cover the answer",[("heard","CASE WHEN `join_min` <= `start_min` AND `leave_min` >= `start_min` THEN 1 ELSE 0 END","LONG"),("acct","`account_name`","STRING")])
    hf=F._add("Filter","Heard it",[hd],filterList=[{"leftField":"heard","operator":"EQ","rightValue":{"value":"1","type":"LONG"}}])
    g1=F.group(hf,"By account",["acct"],[("superseded_answers_heard","heard","SUM"),("replay_viewers","contact_name","COUNT_ALL")])
    pf=F._add("Filter","Pricing page visits",[pw],filterList=EQ("activity_type","pricing_page_visit"))
    pk=F.expr(pf,"Account key",[("pricing_acct","`account_name`","STRING")])
    g2=F.group(pk,"Visits by account",["pricing_acct"],[("pricing_page_visits","activity_id","COUNT_ALL"),("last_pricing_visit","activity_date","MAX")])
    j1=F.join(g1,g2,["acct"],["pricing_acct"],"LEFT OUTER")
    hc=F._add("Filter","Current stage",[h],filterList=[{"leftField":"is_current_stage","operator":"EQ","rightValue":{"value":"1","type":"LONG"}}])
    hg=F.group(hc,"Deal now",["account_name","stage"],[("deal_value_aud","amount_aud","SUM"),("objection_theme_on_deal","objection_theme","MAX")])
    j2=F.join(j1,hg,["acct"],["account_name"],"LEFT OUTER")
    F.out(j2); return F
async def f(page, ctx):
    await page.goto("https://jay-dev-1114535.domo.com/page/-1", wait_until="domcontentloaded"); await page.wait_for_timeout(2000)
    for fn in (flow3,flow4,flow5):
        if sys.argv[1:] and fn.__name__ not in sys.argv[1:]: continue
        print(fn.__name__, await page.evaluate(JS,[fn().body(),True]))
if __name__=="__main__": asyncio.run(session(f))
