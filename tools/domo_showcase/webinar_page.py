import asyncio, json, sys
from cdp import session
import build as B
from dm import *
from xlib import make
INT=B.INT; ABM_=B.ABBR
def flt(c,vals): return [{"column":c,"operand":"IN","values":vals,"not":False,"dataType":"STRING","filterType":"text"}]
K=B.kpi
CARDS={
 "k_w_reg":K("SES","Registrations","registrants","SUM","Registrations",{"type":"number","format":"#,###"},"Three sessions, 12 Aug to 21 Oct 2026"),
 "k_w_live":K("SES","Attended live","live_attendees","SUM","Live attendees",INT,"Across the three sessions"),
 "k_w_cost":K("PRO","Promotion cost","cost_aud","SUM","Promotion cost (AUD)",ABM_,"ABM lead-up, email, ads and sponsorship"),
 "k_w_leads":K("LEAD","Leads in Salesforce","Id","COUNT","Leads",INT,"Every lead has the source Webinar"),
 "k_w_newlogo":K("LEAD","New-logo leads","Id","COUNT","New-logo leads",INT,"Companies that were not customers before",flt("New_Logo__c",["true"])),
 "k_w_opp":K("OPP","Webinar pipeline","Amount","SUM","Pipeline (AUD)",ABM_,"Two opportunities in Salesforce, campaign CMP-004",flt("CampaignId",["7018d000000WbNr"])),
 "c_w_promo":dict(ds="PRO",title="Which promotions brought registrations",ctype="badge_horiz_stackedbar",cols=[col("name","ITEM"),col("registrations_attributed","VALUE","SUM","Registrations")],group=["name"],order=[{"column":"registrations_attributed","aggregation":"SUM","order":"DESCENDING"}],caption="Registrations attributed to each promotion, from the ABM lead-up in May to the September push."),
 "c_w_watch":dict(ds="ATT",title="How long each account watched",ctype="badge_horiz_stackedbar",cols=[col("account_name","ITEM"),col("watch_min","VALUE","SUM","Minutes watched")],group=["account_name"],order=[{"column":"watch_min","aggregation":"SUM","order":"DESCENDING"}],caption="Total minutes watched by people from each account, live and replay."),
 "c_w_theme":dict(ds="QUE",title="What attendees asked about",ctype="badge_horiz_stackedbar",cols=[col("theme","ITEM"),col("question_id","VALUE","COUNT","Questions")],group=["theme"],order=[{"column":"question_id","aggregation":"COUNT","order":"DESCENDING"}],caption="Question themes across all three sessions."),
 "c_w_post":dict(ds="POST",title="What accounts did after the webinar",ctype="badge_horiz_stackedbar",cols=[col("activity_type","ITEM"),col("activity_id","VALUE","COUNT","Actions")],group=["activity_type"],order=[{"column":"activity_id","aggregation":"COUNT","order":"DESCENDING"}],caption="Follow-up actions: downloads, demo requests, calls and pricing page visits."),
 "c_w_logo":dict(ds="LEAD",title="Leads from new customers and existing customers",ctype="badge_donut",cols=[col("New_Logo__c","ITEM"),col("Id","VALUE","COUNT","Leads")],group=["New_Logo__c"],caption="true means a brand-new customer (a new logo); false means an existing account."),
 "c_w_leadstat":dict(ds="LEAD",title="Where each lead stands in Salesforce",ctype="badge_donut",cols=[col("Status","ITEM"),col("Id","VALUE","COUNT","Leads")],group=["Status"],caption="Lead status as Salesforce records it."),
 "c_w_opp":dict(ds="OPP",title="Pipeline in Salesforce, by account",ctype="badge_horiz_stackedbar",cols=[col("AccountName","ITEM"),col("Amount","VALUE","SUM","Amount (AUD)")],group=["AccountName"],order=[{"column":"Amount","aggregation":"SUM","order":"DESCENDING"}],caption="Eight opportunities worth $2,955,000. Helvane and Fenwarra came from the webinar campaign."),
 "c_w_oppstage":dict(ds="OPP",title="Pipeline in Salesforce, by stage",ctype="badge_horiz_stackedbar",cols=[col("StageName","ITEM"),col("Amount","VALUE","SUM","Amount (AUD)")],group=["StageName"],order=[{"column":"Amount","aggregation":"SUM","order":"DESCENDING"}],caption="Salesforce stage names, exactly as the export carries them."),
 "t_w_sess":dict(ds="SES",title="The three sessions of the launch series",ctype="badge_basic_table",cols=[col("session_date","VALUE"),col("title","VALUE"),col("registrants","VALUE"),col("live_attendees","VALUE"),col("avg_watch_min","VALUE"),col("replay_views_to_30oct","VALUE")],order=[{"column":"session_date","order":"ASCENDING"}],big=dict(columns=[col("registrants",None,"SUM","Registrations")]),caption="Registrants, live attendees, average minutes watched and replay views to 30 October."),
 "t_w_abm":dict(ds="ABM",title="The target accounts chosen before the launch",ctype="badge_basic_table",cols=[col("account_name","VALUE"),col("selected_date","VALUE"),col("tier","VALUE"),col("selection_signal","VALUE")],order=[{"column":"selected_date","order":"ASCENDING"}],big=dict(columns=[col("abm_id",None,"COUNT","Target accounts")]),caption="Fourteen accounts, each with the date and signal that put it on the list."),
 "t_w_q":dict(ds="QUE",title="The live questions, in the order they were asked",ctype="badge_basic_table",cols=[col("session_id","VALUE"),col("ts_min","VALUE"),col("theme","VALUE"),col("question_text","VALUE")],order=[{"column":"session_id","order":"ASCENDING"},{"column":"ts_min","order":"ASCENDING"}],big=dict(columns=[col("question_id",None,"COUNT","Questions")]),caption="Twenty-two questions with the theme each belongs to."),
}

LAB={"session_date":"Session date","title":"Session","registrants":"Registrations","live_attendees":"Attended live","avg_watch_min":"Average minutes watched","replay_views_to_30oct":"Replay views to 30 Oct","account_name":"Account","selected_date":"Date selected","tier":"Tier","selection_signal":"Why it was chosen","session_id":"Session","ts_min":"Minutes in","theme":"Theme","question_text":"Question"}
for _k,_v in CARDS.items():
    if _v.get("ctype")=="badge_basic_table":
        for _c in _v["cols"]:
            if _c["column"] in LAB: _c["alias"]=LAB[_c["column"]]
TEXTS={"w":["The Arcadia Edge Telemetry launch webinar ran as three sessions, 12 Aug to 21 Oct 2026, after months of account-based marketing. This page follows it from the target list to Salesforce pipeline. The webinar campaign (CMP-004) cost $12,000 and sourced two opportunities worth $535,000, a return of 44.6 dollars per dollar.",
  "This is an authored synthetic demo corpus, staged for Progress Data Platform ingest at the January 2027 reset; the Salesforce tables are disclosed synthetic exports. Arcadia Software is a fictional demo company."]}
row=B.row
ROWS=[
 row(5,("H:Webinar deep dive: from target list to Salesforce pipeline",60)),
 row(9,("T:w",60)),
 row(14,("k_w_reg",10),("k_w_live",10),("k_w_cost",10),("k_w_leads",10),("k_w_newlogo",10),("k_w_opp",10)),
 row(5,("H:1. Who we chose to target, before launch",60)),
 row(32,("t_w_abm",60)),
 row(5,("H:2. Months of promotion",60)),
 row(30,("c_w_promo",60)),
 row(14,("t_w_sess",60)),
 row(5,("H:3. Launch day: who watched and what they asked",60)),
 row(30,("c_w_watch",30),("c_w_theme",30)),
 row(32,("t_w_q",60)),
 row(5,("H:4. After the webinar: follow-up and new customers",60)),
 row(30,("c_w_post",30),("c_w_logo",30)),
 row(5,("H:5. Pipeline in Salesforce",60)),
 row(30,("c_w_leadstat",24),("c_w_opp",36)),
 row(30,("c_w_oppstage",60)),
]
async def f(page,ctx):
    await page.goto(B.B+"/page/-1", wait_until="domcontentloaded"); await page.wait_for_timeout(2000)
    st=json.load(open("state.json")); n="Beacon - Webinar deep dive (launch series)"
    if n in st["pages"]:
        await page.evaluate("async(p)=>{await fetch('/api/content/v1/pages/'+p,{method:'DELETE'})}",st["pages"][n])
        for c in st["cards"].get(n,{}).values():
            await page.evaluate("async(c)=>{await fetch('/api/content/v1/cards/'+c,{method:'DELETE'})}",c)
            st["allcards"]=[x for x in st["allcards"] if x!=c]
        del st["pages"][n]; st["cards"].pop(n,None); json.dump(st,open("state.json","w"),indent=1)
    await make(page,"Beacon - Webinar deep dive (launch series)",ROWS,CARDS,TEXTS)
asyncio.run(session(f))
