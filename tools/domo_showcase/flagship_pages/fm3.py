import asyncio, sys, json
from cdp import session
import fl
from fl import *
fl.IDS.update(ATT="be5abd00-0d59-4cec-a5ff-46a6ad5f8e41",C="dd030e1c-8d54-4a79-86fa-13dd899df6f3",V="01ce5c2b-7bd7-4fdc-8cac-5cd051a1711b",S="f476828c-3ed9-40f9-bea2-a914a1f7307a")
D="Derived in Magic ETL from datasets in this Beacon workspace (disclosed synthetic data, Arcadia Software is fictional). "
def EQ(col,val,typ="STRING"): return [{"leftField":col,"operator":"EQ","rightValue":{"value":val,"type":typ}}]
def flag(F,src,name,expr): return F.expr(src,name,[(name,expr,"LONG")])
def keep(F,src,label,flagname): return F._add("Filter",label,[src],filterList=EQ(flagname,"1","LONG"))

def flow_monthly():
    F=Flow("Beacon - Monthly spend and pipeline created (Magic ETL)",D+"Joins monthly spend to the pipeline created each month.","Beacon - Monthly spend and pipeline created",
      D+"One row per month of 2026: marketing spend (plan and actual, seven campaigns) and pipeline created, from the opportunity stage history. Pipeline created is $410,000 in July, $465,000 in August, $2,080,000 in September and $0 in October, November and December, while spend carried on ($69,500 in Q4). Months with no spend or no pipeline show zero.")
    cal=F.load("calendar","cal"); bu=F.load("budget","budget"); h=F.load("history","history")
    ck=F.expr(cal,"Month key",[("month_key","DATE_FORMAT(`week_start`,'%Y-%m')","STRING")])
    cg=F.group(ck,"Months",["month_key"],[("weeks","week_start","COUNT_ALL"),("month_first","month_start","MIN")])
    bk=F.expr(bu,"Budget month key",[("bk","DATE_FORMAT(`month_start`,'%Y-%m')","STRING")])
    bg=F.group(bk,"Spend by month",["bk"],[("spend_sum","actual_aud","SUM"),("plan_sum","plan_aud","SUM")])
    hc=F._add("Filter","Current rows",[h],filterList=EQ("is_current_stage","1","LONG"))
    hk=F.expr(hc,"Created month key",[("hk","DATE_FORMAT(`created_date`,'%Y-%m')","STRING")])
    hg=F.group(hk,"Created by month",["hk"],[("created_sum","amount_aud","SUM"),("created_n","opp_id","COUNT_ALL")])
    j1=F.join(cg,bg,["month_key"],["bk"],"LEFT OUTER"); j2=F.join(j1,hg,["month_key"],["hk"],"LEFT OUTER")
    e=F.expr(j2,"Fill zeros",[("spend_actual_aud","COALESCE(`spend_sum`,0)","LONG"),("spend_plan_aud","COALESCE(`plan_sum`,0)","LONG"),("pipeline_created_aud","COALESCE(`created_sum`,0)","LONG"),("opps_created","COALESCE(`created_n`,0)","LONG"),
        ("quarter","CONCAT(YEAR(`month_first`),'-Q',QUARTER(`month_first`))","STRING")])
    g=F.group(e,"Clean",["month_first","month_key","quarter"],[("spend_actual_aud","spend_actual_aud","SUM"),("spend_plan_aud","spend_plan_aud","SUM"),("pipeline_created_aud","pipeline_created_aud","SUM"),("opps_created","opps_created","SUM")])
    F.out(g); return F

def flow_coverage():
    F=Flow("Beacon - Pipeline coverage of the Q1 2027 target (Magic ETL)",D+"Divides open pipeline by the authored Q1 2027 bookings target.","Beacon - Pipeline coverage of the Q1 2027 target",
      D+"One row: open pipeline at 21 Dec 2026 ($2,270,000), the stalled part ($790,000), the authored Q1 2027 bookings target ($750,000, an authored synthetic figure, not an Arcadia plan), and coverage with and without the stalled deals (3.03x and 1.97x).")
    w=F.load("etl_weekly","weekly"); t=F.load("targets","targets")
    a=F._add("Filter","The 21 Dec snapshot",[w],filterList=EQ("week_start","2026-12-21"))
    b=F.expr(a,"Open and stalled",[("open_amt","CASE WHEN `stage` IN ('closed_won','closed_lost') THEN 0 ELSE `pipeline_aud` END","LONG"),("stalled_amt","CASE WHEN `stage`='stalled' THEN `pipeline_aud` ELSE 0 END","LONG"),("k1","1","LONG")])
    g=F.group(b,"Totals",["k1"],[("open_pipeline_aud","open_amt","SUM"),("stalled_aud","stalled_amt","SUM")])
    tq=F._add("Filter","Q1 2027",[t],filterList=EQ("quarter","2027-Q1"))
    tk=F.expr(tq,"Key",[("k2","1","LONG")])
    j=F.join(g,tk,["k1"],["k2"])
    e=F.expr(j,"Coverage",[("healthy_open_aud","`open_pipeline_aud` - `stalled_aud`","LONG"),("coverage_x","ROUND(`open_pipeline_aud` / `bookings_target_aud`,2)","DOUBLE"),("coverage_ex_stalled_x","ROUND((`open_pipeline_aud` - `stalled_aud`) / `bookings_target_aud`,2)","DOUBLE")])
    g2=F.group(e,"Clean",["quarter"],[("open_pipeline_aud","open_pipeline_aud","MAX"),("stalled_aud","stalled_aud","MAX"),("healthy_open_aud","healthy_open_aud","MAX"),("bookings_target_aud","bookings_target_aud","MAX"),("coverage_x","coverage_x","MAX"),("coverage_ex_stalled_x","coverage_ex_stalled_x","MAX")])
    F.out(g2); return F

def flow_risk():
    F=Flow("Beacon - Deals and the at-risk rule (Magic ETL)",D+"Applies a plain rule to each deal.","Beacon - Deals and the at-risk rule",
      D+"One row per opportunity with the rule applied: a deal is At risk when it is open, silent for more than 30 days and expected to close within 100 days. A rule, not a prediction or a score. Closed deals are labelled Closed. Days are counted at 21 Dec 2026.")
    h=F.load("history","history")
    c=F._add("Filter","Current rows",[h],filterList=EQ("is_current_stage","1","LONG"))
    e=F.expr(c,"Apply the rule",[("risk_label","CASE WHEN `stage` IN ('closed_won','closed_lost') THEN 'Closed' WHEN `days_silent` > 30 AND `days_to_expected_close` <= 100 THEN 'At risk' ELSE 'On track' END","STRING"),
        ("close_month","DATE_FORMAT(`expected_close`,'%Y-%m')","STRING"),("silent_days","COALESCE(`days_silent`,0)","LONG"),("days_to_close","COALESCE(`days_to_expected_close`,0)","LONG"),("deal_value_aud","`amount_aud`","LONG")])
    g=F.group(e,"Deals",["opp_id","account_name","opp_name","stage","risk_label","close_month","expected_close","objection_theme","competitor_in_deal","last_customer_activity_date"],[("amount_aud","deal_value_aud","SUM"),("days_silent","silent_days","MAX"),("days_to_expected_close","days_to_close","MAX")])
    F.out(g); return F

def flow_aligned():
    F=Flow("Beacon - Weekly web sessions FY25 against FY26 (Magic ETL)",D+"Stacks the 2026 and authored 2025 weekly sessions so a week lines up with the same week a year earlier.","Beacon - Weekly web sessions, FY25 against FY26 (aligned by week)",
      D+"Weekly web sessions for 2026 (corpus-anchored) and 2025 (authored prior year), one row per week per channel, with 2025 weeks moved forward 364 days into aligned_week so the same week of each year lines up. Year-on-year and seasonality views read this table.")
    a=F.load("web","web26"); b=F.load("web_fy25","web25")
    ea=F.expr(a,"FY26",[("fiscal_year","'FY26'","STRING"),("aligned_week","`week_start`","DATE")])
    eb=F.expr(b,"FY25",[("fiscal_year","'FY25'","STRING"),("aligned_week","DATE_ADD(`week_start`, INTERVAL 364 DAY)","DATE")])
    u=F._add("UnionAll","Append the years",[ea,eb],inputs=[ea,eb],schemaSource=ea,strict=False)
    F.out(u); return F

def flow_email():
    F=Flow("Beacon - Email copy and response (Magic ETL)",D+"Sets what each campaign email said beside how recipients responded.","Beacon - Email copy and response (invites and nurture)",
      D+"One row per campaign email: subject, length, how often the remote-estates angle is mentioned and how much generic platform copy it uses (read from the email files under the pre-ingest workaround), beside sends, opens and clicks from the daily events table and the open and click rates. The post-series nurture was flagged as generic copy and has no engagement data in the corpus, so its rates are blank.")
    em=F.load("email_facts","emails"); ev=F.load("daily_events","events")
    f1=F._add("Filter","Email sends",[ev],filterList=EQ("channel","email"))
    k=F.expr(f1,"Promo key",[("pk","`promo_id`","STRING")])
    f2=F._add("Filter","Webinar promotions",[k],filterList=[{"leftField":"pk","operator":"NE","rightValue":{"value":"","type":"STRING"}}])
    g=F.group(f2,"By promotion",["pk"],[("sent","sends_or_impressions","SUM"),("opened","opens","SUM"),("clicked","clicks","SUM"),("send_day","event_date","MIN")])
    j=F.join(em,g,["send_date"],["send_day"],"LEFT OUTER")
    e=F.expr(j,"Rates",[("open_rate_pct","ROUND(`opened` / `sent` * 100,1)","DOUBLE"),("click_rate_pct","ROUND(`clicked` / `sent` * 100,1)","DOUBLE")])
    F.out(e); return F


def M(c):
    x="`{c}`".format(c=c)
    mil="CAST(FLOOR(%s/1000000) AS INT)"%x
    th="CAST(FLOOR((%s-FLOOR(%s/1000000)*1000000)/1000) AS INT)"%(x,x)
    un="CAST(%s-FLOOR(%s/1000)*1000 AS INT)"%(x,x)
    ths="CAST(FLOOR(%s/1000) AS INT)"%x
    return ("CONCAT('$',CASE WHEN %s>=1000000 THEN CONCAT(%s,',',LPAD(%s,3,'0'),',',LPAD(%s,3,'0')) WHEN %s>=1000 THEN CONCAT(%s,',',LPAD(%s,3,'0')) ELSE CONCAT(CAST(%s AS INT),'') END)"%(x,mil,th,un,x,ths,un,x))
CH=["chain_id","link_order","evidence_kind","evidence_source","headline","value_label"]
def build_chain():
    F=Flow("Beacon - Cross-evidence chains (Magic ETL)",D+"Lines up, link by link, what buyers said, what the numbers show and what the content and the market looked like.","Beacon - Cross-evidence chains (words, numbers, documents and signals)",
      D+"One row per link in four chains: pricing, Corvexa, compliance export and webinar engagement. Each link carries its kind (words from calls, numbers from Salesforce, documents from the content inventory, market signal, webinar behaviour), the source and a value, all computed from the other Beacon tables. Co-occurrence only: a chain shows evidence that sits together, not that one link caused another. Words from calls and webinar content are under the pre-ingest workaround until the January 2027 ingest.")
    branches=[]
    def agg(src,fields,pre=None):
        s=F.expr(src,"Group key",[("k","'x'","STRING")]); return F.group(s,"Aggregate",["k"],fields)
    def link(a,chain,order,kind,source,headline_expr,val,label):
        e=F.expr(a,f"Link {chain} {order}",[("chain_id",f"'{chain}'","STRING"),("link_order",str(order),"LONG"),("evidence_kind",f"'{kind}'","STRING"),("evidence_source",f"'{source}'","STRING"),("headline",headline_expr,"STRING"),("value_label",label,"STRING"),("link_value",val,"DOUBLE")])
        g=F.group(e,f"Row {chain} {order}",CH,[("value","link_value","MAX")]); branches.append(g)
    de=F.load("etl_deal_evidence","deal evidence"); qs=F.load("etl_questions","questions"); sg=F.load("signals","signals"); ce=F.load("call_evidence","call evidence")
    vi=F.load("V","ai visibility"); ca=F.load("C","campaigns"); at=F.load("ATT","attendance"); hi=F.load("history","history"); rp=F.load("etl_replay","replay")
    DOL=None
    # pricing
    f=flag(F,de,"pricing_f","CASE WHEN `buyer_theme`='pricing' AND `buyer_statements` >= 3 THEN 1 ELSE 0 END"); pf=keep(F,f,"Pricing, three or more statements","pricing_f")
    pa=agg(pf,[("deals","deal_id","COUNT_ALL"),("pipe","pipeline_aud","SUM"),("assets","assets_answering","MAX"),("assets_total","assets_total","MAX")])
    link(pa,"pricing",1,"Words from sales calls","Call transcripts","'Buyers returned to pricing three or more times in the recorded calls'","`deals`","CONCAT(`deals`,' deals')")
    link(pa,"pricing",2,"Numbers from the CRM","Salesforce opportunities","'Pipeline in those deals: three stalled and one lost'","`pipe`",M("pipe"))
    link(pa,"pricing",3,"Documents","Content inventory","'Content pieces that answer pricing'","`assets`","CONCAT(`assets`,' of ',`assets_total`,' pieces')")
    qf=F._add("Filter","Pricing questions",[qs],filterList=EQ("content_theme","pricing"))
    qa=agg(qf,[("qn","questions","SUM"),("qassets","assets_answering","MAX"),("qtotal","assets_total","MAX")])
    link(qa,"pricing",4,"Words from the webinar","Webinar Q&A","'Licensing and pricing questions asked in the webinar series'","`qn`","CONCAT(`qn`,' questions, ',`qassets`,' of ',`qtotal`,' answer')")
    s11=F._add("Filter","SIG-11",[sg],filterList=EQ("signal_id","SIG-11")); sa=agg(s11,[("rel","relevance_to_open_pipeline_aud","MAX"),("sdate","signal_date","MAX"),("ssum","summary","MAX")])
    link(sa,"pricing",5,"Market signal","Competitor pricing page capture","'Corvexa moves its public pricing from per-seat tiers to a flat platform rate'","`rel`","CONCAT(`sdate`,': ',"+M("rel")+",' stalled total, not the pricing deal set')")
    # corvexa
    cf=F._add("Filter","Corvexa sentences",[ce],filterList=EQ("mentions_corvexa","1","LONG"))
    ck=F.expr(cf,"File key",[("fk","`source_file`","STRING")]); cg=F.group(ck,"By call",["fk"],[("sentences","evidence_id","COUNT_ALL")])
    ca1=agg(cg,[("calls","fk","COUNT_ALL")])
    link(ca1,"corvexa",1,"Words from sales calls","Call transcripts","'Calls in which Corvexa was named (of the nine recorded)'","`calls`","CONCAT(`calls`,' of 9 calls')")
    va=agg(vi,[("cited","corvexa_cited_flag","SUM"),("probes","buying_question","COUNT_ALL")])
    link(va,"corvexa",2,"AI answers","Buyer-question probes","'AI answers that cite Corvexa, in this sample of buyer questions'","`cited`","CONCAT(`cited`,' of ',`probes`,' answers')")
    cc=F._add("Filter","CMP-010",[ca],filterList=EQ("campaign_id","CMP-010")); cb=agg(cc,[("sp","spend_aud","SUM"),("pp","pipeline_aud","SUM")])
    link(cb,"corvexa",3,"Numbers from the CRM","Campaign table","'The competitive-response campaign: spend and the pipeline it sourced'","`pp`","CONCAT("+M("sp")+",' spent, ',"+M("pp")+",' sourced')")
    # compliance
    f=flag(F,de,"comp_f","CASE WHEN `buyer_theme`='compliance_reporting' AND `buyer_statements` >= 3 THEN 1 ELSE 0 END"); cf2=keep(F,f,"Compliance, three or more statements","comp_f")
    ma=agg(cf2,[("deals","deal_id","COUNT_ALL"),("pipe","pipeline_aud","SUM"),("assets","assets_answering","MAX"),("assets_total","assets_total","MAX")])
    link(ma,"compliance",1,"Words from sales calls","Call transcripts","'Buyers asked for a compliance evidence export three or more times'","`deals`","CONCAT(`deals`,' deals')")
    link(ma,"compliance",2,"Numbers from the CRM","Salesforce opportunities","'Pipeline in those deals, all still advancing'","`pipe`",M("pipe"))
    link(ma,"compliance",3,"Documents","Content inventory","'Content pieces that cover compliance reporting'","`assets`","CONCAT(`assets`,' of ',`assets_total`,' pieces')")
    s6=F._add("Filter","SIG-06",[sg],filterList=EQ("signal_id","SIG-06")); s6a=agg(s6,[("rel","relevance_to_open_pipeline_aud","MAX"),("sdate","signal_date","MAX"),("ssum","summary","MAX")])
    link(s6a,"compliance",4,"Market signal","Procurement survey","`ssum`","`rel`","CONCAT(`sdate`,', ',"+M("rel")+",' in view')")
    # webinar
    af=F._add("Filter","Fenwarra viewings",[at],filterList=EQ("account_name","Fenwarra Mining Services")); aa=agg(af,[("mins","watch_min","SUM"),("views","attendance_id","COUNT_ALL")])
    link(aa,"webinar",4,"Counterweight: webinar behaviour","Attendance table","'Counterweight: Fenwarra Mining Services heard the same answers and watched the series'","`mins`","CONCAT(`mins`,' minutes across ',`views`,' viewings')")
    hf=F._add("Filter","Current rows",[hi],filterList=EQ("is_current_stage","1","LONG")); hf2=F._add("Filter","Fenwarra deal",[hf],filterList=EQ("account_name","Fenwarra Mining Services"))
    ha=agg(hf2,[("amt","amount_aud","SUM")])
    link(ha,"webinar",5,"Counterweight: numbers from the CRM","Salesforce opportunities","'Fenwarra never visited the pricing page and closed won'","`amt`","CONCAT("+M("amt")+",' closed won')")
    rf=F.expr(rp,"Replay flags",[("visited","CASE WHEN `pricing_page_visits` > 0 THEN 1 ELSE 0 END","LONG"),("stall_val","CASE WHEN `stage`='stalled' AND `objection_theme_on_deal`='pricing' THEN `deal_value_aud` ELSE 0 END","LONG"),("stall_n","CASE WHEN `stage`='stalled' AND `objection_theme_on_deal`='pricing' THEN 1 ELSE 0 END","LONG")])
    ra=agg(rf,[("accts","acct","COUNT_ALL"),("vis","visited","SUM"),("sv","stall_val","SUM"),("sn","stall_n","SUM")])
    link(ra,"webinar",1,"Webinar behaviour","Replay watching and transcript","'Accounts whose session 1 replay covered the licensing answers later superseded'","`accts`","CONCAT(`accts`,' accounts')")
    link(ra,"webinar",2,"Webinar behaviour","Post-webinar activity","'Of those, accounts that then visited the pricing page'","`vis`","CONCAT(`vis`,' accounts')")
    link(ra,"webinar",3,"Numbers from the CRM","Salesforce opportunities","'Of those, accounts now stalled with a pricing objection, and their pipeline'","`sv`","CONCAT(`sn`,' deals, ',"+M("sv")+")")
    u=F._add("UnionAll","Append the links",branches,inputs=branches,schemaSource=branches[0],strict=False)
    F.out(u); return F

FLOWS=dict(monthly=flow_monthly,coverage=flow_coverage,risk=flow_risk,aligned=flow_aligned,email=flow_email,chain=build_chain)
async def f(page, ctx):
    await page.goto("https://jay-dev-1114535.domo.com/page/-1", wait_until="domcontentloaded"); await page.wait_for_timeout(2000)
    for nm,fn in FLOWS.items():
        if sys.argv[1:] and nm not in sys.argv[1:]: continue
        r=await page.evaluate(JS,[fn().body(),True]); print(nm, r[:3], (r[3][-420:] if len(r)>3 and r[2]!="SUCCESS" else ""), r[4] if len(r)>4 else "")
if __name__=="__main__": asyncio.run(session(f))
