import asyncio, json, os, sys
from cdp import session
import dm
from dm import *
import build as B0
from build import item, tpl, slate, html, kpi, USDFULL, ABBR, INT, NUM1
STATE="flagship_state.json"
IDS=json.load(open("/Users/jsanders/Claude/ARAG-PMK-1/apps/beacon/tools/domo_showcase/flagship_ids.json"))
for k,v in IDS.items(): dm.DSID[k]=v
DSID=dm.DSID
FICT=B0.FICT
HDR={"evidence_kind":"Evidence","evidence_source":"Source","headline":"What it shows","value_label":"What it's worth","days_to_expected_close":"Days to close","days_silent":"Days silent","colleague_already_being_worked":"Colleague on the account","account_name":"Account","amount_aud":"Amount (AUD)","expected_close":"Expected close","objection_theme":"Objection","competitor_in_deal":"Competitor","risk_label":"Rule result","stage":"Stage","email_id":"Email","subject":"Subject","word_count":"Words","remote_operations_mentions":"Remote-estates mentions","generic_platform_phrases":"Generic phrases","open_rate_pct":"Open rate (%)","click_rate_pct":"Click rate (%)","lead_name":"Lead","status":"Status","days_since_created":"Days since created","signal_date":"Date","signal_type":"Type","subject_":"Subject","summary":"What happened","relevance_to_open_pipeline_aud":"Pipeline in view (AUD)"}
def vc(c): return col(c,"VALUE",None,HDR.get(c))
def eq(c,vals,typ="STRING"): return [{"column":c,"operand":"IN","values":vals,"not":False,"dataType":typ,"filterType":"text"}]
def chain(cid,title,cap):
    return dict(ds="etl_chain",title=title,ctype="badge_basic_table",cols=[vc("evidence_kind"),vc("evidence_source"),vc("headline"),vc("value_label")],filters=eq("chain_id",[cid]),order=[{"column":"link_order","order":"ASCENDING"}],big=dict(columns=[col("value",None,"MAX","Largest figure",INT)]),caption=cap)
def credit(model,title):
    return dict(ds="etl_credit",title=title,ctype="badge_horiz_bar",cols=[col("campaign_name","ITEM"),col("pipeline_credit_aud","VALUE","SUM","Pipeline credit (AUD)")],group=["campaign_name"],filters=eq("attribution_model",[model]),order=[{"column":"pipeline_credit_aud","aggregation":"SUM","order":"DESCENDING"}],caption="")
def tbl(ds,title,cols,order=None,filters=None,big=None):
    return dict(ds=ds,title=title,ctype="badge_basic_table",cols=[vc(c) for c in cols],order=order,filters=filters,big=big or dict(columns=[col(cols[-1],None,"COUNT","Rows",INT)]),caption="")
C={}
# ---- CMO
C["cmo_chain_pricing"]=chain("pricing","Four buyers raised pricing on calls, $1,200,000 sits in those deals, no content answers it, and Corvexa moved to a flat rate","")
C["cmo_k_total"]=kpi("S","Pipeline, all stages","value_aud","SUM","Pipeline (AUD)",USDFULL,"Eight opportunities, five stages")
C["cmo_k_stalled"]=kpi("S","Stalled pipeline","value_aud","SUM","Stalled (AUD)",USDFULL,"Three deals that stopped moving",B0.stage_filter("stalled"))
C["cmo_k_cov"]=kpi("etl_coverage","Q1 2027 coverage by open pipeline","coverage_x","MAX","Coverage (x)",{"type":"number","format":"#.##"},"Against an authored $750,000 target")
C["cmo_k_cov2"]=kpi("etl_coverage","Coverage without the stalled deals","coverage_ex_stalled_x","MAX","Coverage (x)",{"type":"number","format":"#.##"},"Authored target, synthetic")
C["cmo_created"]=dict(ds="etl_monthly",title="Pipeline created: $2,080,000 in September, none since",ctype="badge_vert_multibar",cols=[col("month_key","ITEM"),col("pipeline_created_aud","VALUE","SUM","Pipeline created (AUD)")],group=["month_key"],order=[{"column":"month_key","order":"ASCENDING"}],caption="")
C["cmo_spend"]=dict(ds="etl_monthly",title="Spend carried on: $69,500 across October to December with no pipeline created",ctype="badge_vert_multibar",cols=[col("month_key","ITEM"),col("spend_actual_aud","VALUE","SUM","Spend (AUD)")],group=["month_key"],order=[{"column":"month_key","order":"ASCENDING"}],caption="")
C["cmo_a1"]=credit("First touch","First touch credit by campaign")
C["cmo_a2"]=credit("Last touch","Last touch credit by campaign")
C["cmo_a3"]=credit("Even split","Even split credit by campaign")
C["cmo_chain_corvexa"]=chain("corvexa","Corvexa on calls, in AI answers and against our response campaign","")
C["cmo_vis"]=dict(ds="X",title="Who AI answers cite, by buyer topic: Corvexa leads on compliance and comparison",ctype="badge_vert_multibar",cols=[col("question_category","ITEM"),col("cited","VALUE","SUM","Answers citing the vendor"),col("vendor","SERIES")],group=["question_category","vendor"],big=dict(columns=[col("cited",None,"SUM","Citations")]),caption="")
C["cmo_risk"]=tbl("etl_risk","Deals at risk by the rule: silent more than 30 days and closing within 100 days",["account_name","amount_aud","days_silent","days_to_expected_close","expected_close","objection_theme","competitor_in_deal"],order=[{"column":"amount_aud","order":"DESCENDING"}],filters=eq("risk_label",["At risk"]),big=dict(columns=[col("amount_aud",None,"SUM","At-risk pipeline (AUD)",ABBR)]))
# ---- Demand
C["dg_chain_web"]=chain("webinar","Five accounts heard licensing answers we later replaced, three visited /pricing afterwards, two are stalled on pricing ($530,000)","")
C["dg_ppd"]=dict(ds="C",title="Pipeline per $1 spent: the webinar returns 44.6x, three campaigns return nothing",ctype="badge_horiz_bar",cols=[col("campaign_name","ITEM"),col("pipeline_per_dollar","VALUE","SUM","Pipeline per $1")],group=["campaign_name"],order=B0.CAMP_ORDER,caption="")
C["dg_yoy"]=dict(ds="etl_aligned",title="Weekly web sessions, FY26 against FY25, aligned week by week",ctype="badge_trendline",cols=[col("aligned_week","ITEM"),col("sessions","VALUE","SUM","Sessions"),col("fiscal_year","SERIES")],group=["aligned_week","fiscal_year"],order=[{"column":"aligned_week","order":"ASCENDING"}],big=dict(columns=[col("sessions",None,"SUM","Sessions")]),caption="")
C["dg_f_web"]=dict(ds="funnel",title="Webinar series funnel: 598 engaged, 12 reached the CRM, 1 deal won",ctype="badge_horiz_bar",cols=[col("stage_name","ITEM"),col("count","VALUE","SUM","People")],group=["stage_name","stage_order"],filters=eq("campaign_id",["CMP-004"]),order=[{"column":"stage_order","order":"ASCENDING"}],caption="")
C["dg_f_fd"]=dict(ds="funnel",title="Field Day Sydney funnel: 236 engaged, 4 reached the CRM, 3 opportunities",ctype="badge_horiz_bar",cols=[col("stage_name","ITEM"),col("count","VALUE","SUM","People")],group=["stage_name","stage_order"],filters=eq("campaign_id",["CMP-002"]),order=[{"column":"stage_order","order":"ASCENDING"}],caption="")
C["dg_email"]=tbl("etl_email","Invite open rates fell 27.5%, 23.7%, 21.9% while remote-estates mentions fell 2, 1, 0 (co-occurrence only; copy read under the pre-ingest workaround)",["email_id","subject","word_count","remote_operations_mentions","generic_platform_phrases","open_rate_pct","click_rate_pct"],order=[{"column":"email_id","order":"ASCENDING"}],big=dict(columns=[col("word_count",None,"SUM","Words",INT)]))
C["dg_heat"]=dict(ds="coverage",title="Content coverage by buyer theme and asset: pricing and compliance have none",ctype="badge_heatmap",cols=[col("theme_label","ITEM"),col("asset_name","SERIES"),col("addresses_theme","VALUE","SUM","Addresses theme")],group=["theme_label","asset_name"],caption="")
C["dg_q"]=dict(ds="etl_questions",title="Questions asked in the webinar series, by theme: 12 of 22 match no content theme",ctype="badge_horiz_bar",cols=[col("content_theme","ITEM"),col("questions","VALUE","SUM","Questions")],group=["content_theme"],order=[{"column":"questions","aggregation":"SUM","order":"DESCENDING"}],caption="")
C["dg_leads"]=tbl("lead_ageing","Four new-logo webinar leads have had no first call, the oldest 103 days",["lead_name","account_name","status","days_since_created","colleague_already_being_worked"],order=[{"column":"days_since_created","order":"DESCENDING"}],filters=eq("status",["Open - Not Contacted"]))
# ---- Sales
C["sa_k_risk"]=kpi("etl_risk","Pipeline at risk by the rule","amount_aud","SUM","At risk (AUD)",USDFULL,"Rule: silent more than 30 days, closing within 100 days",eq("risk_label",["At risk"]))
C["sa_k_leads"]=kpi("lead_ageing","New-logo leads waiting for a first call","lead_id","COUNT","Leads",INT,"Status Open - Not Contacted, oldest 103 days",eq("status",["Open - Not Contacted"]))
C["sa_chain_comp"]=chain("compliance","Three deals asked for the compliance export, $1,480,000 is still advancing, and we have no content on it","")
C["sa_obj"]=dict(ds="etl_risk",title="Pipeline by objection: pricing $1,200,000, product $1,755,000",ctype="badge_horiz_bar",cols=[col("objection_theme","ITEM"),col("amount_aud","VALUE","SUM","Pipeline (AUD)")],group=["objection_theme"],order=[{"column":"amount_aud","aggregation":"SUM","order":"DESCENDING"}],caption="")
C["sa_silent"]=dict(ds="etl_risk",title="Days since the customer last engaged, by deal (rule: silent more than 30 days)",ctype="badge_horiz_bar",cols=[col("account_name","ITEM"),col("days_silent","VALUE","MAX","Days silent")],group=["account_name"],order=[{"column":"days_silent","aggregation":"MAX","order":"DESCENDING"}],caption="")
C["sa_weekly"]=dict(ds="etl_weekly",title="Pipeline by stage, week by week, to 21 December",ctype="badge_vert_stackedbar",cols=[col("week_start","ITEM"),col("pipeline_aud","VALUE","SUM","Pipeline (AUD)"),col("stage","SERIES")],group=["week_start","stage"],order=[{"column":"week_start","order":"ASCENDING"}],big=dict(columns=[col("pipeline_aud",None,"SUM","Pipeline (AUD)")]),caption="")
C["sa_signals"]=tbl("signals","What changed in the market while deals went quiet",["signal_date","signal_type","summary","relevance_to_open_pipeline_aud"],order=[{"column":"signal_date","order":"ASCENDING"}],big=dict(columns=[col("relevance_to_open_pipeline_aud",None,"MAX","Largest pipeline in view (AUD)",ABBR)]))
C["sa_risk"]=tbl("etl_risk","Every deal and the rule applied: At risk, On track or Closed",["account_name","stage","risk_label","amount_aud","days_silent","days_to_expected_close","objection_theme","competitor_in_deal"],order=[{"column":"amount_aud","order":"DESCENDING"}],big=dict(columns=[col("amount_aud",None,"SUM","Pipeline (AUD)",ABBR)]))

XC=lambda a,b:["Cross-evidence: "+a+" Co-occurrence, not cause: these items sit together in one governed project, and the table does not claim one produced the other.",b]
T={
 "cmo_intro":["One page: where the pipeline came from, whether it is covered, and what is at risk. Beacon reads sales calls, documents, Salesforce, web traffic and AI answers in one governed project, so the first card sets words from calls beside numbers from the CRM.",FICT],
 "cmo_x":XC("words from sales calls and webinar questions (call and webinar content derived from the staged corpus under a pre-ingest workaround until the January 2027 ingest) beside numbers from Salesforce, the content inventory and a competitor pricing signal.","Sources named in each row."),
 "cmo_a":["The three attribution models credit the same $2,955,000 differently, which is why they sit side by side. First touch rewards the campaign that found the buyer, last touch the one that closed the loop, even split shares it. The competitive-response campaign sourced $0 yet is last touch on $1,200,000.",FICT],
 "dg_intro":["Where each dollar worked, where the funnel leaks, and what is waiting on us. The first card follows webinar replay behaviour through the pricing page to the CRM.",FICT],
 "dg_x":XC("webinar transcript and replay watching (derived from the staged corpus under a pre-ingest workaround) beside pricing page visits and Salesforce deal values.","Replay viewers heard two licensing answers that the Q4 pricing update superseded."),
 "sa_intro":["Which deals to rescue, why, and what marketing owes them. Rule-based flags, not predictions: a deal is at risk when it is open, silent more than 30 days and expected to close within 100 days.",FICT],
 "sa_x":XC("buyer statements from sales calls (derived from the staged corpus under a pre-ingest workaround) beside Salesforce pipeline, the content inventory and a procurement survey signal.","Deals are advancing in spite of us, not because of our content."),
}

RULE=" Evidence rule: a theme counts for a deal when it has 3 or more buyer statements on it."
T["cmo_x"]=["Cross-evidence: words from sales calls and webinar questions (call and webinar content derived from the staged corpus under a pre-ingest workaround until the January 2027 ingest) beside numbers from Salesforce, the content inventory and a competitor pricing signal. Co-occurrence, not cause: these items sit together in one governed project, and the table does not claim one produced the other."+RULE,"Sources are named in each row. The $1,200,000 is pricing-objection pipeline across four deals (Helvane, Drayfield, Quorralyn, Tessergate). The $1,755,000 product-objection pipeline in the objection chart includes the won Fenwarra deal and is a different set from the $1,480,000 compliance-export deals."]
T["cmo_a"]=["The three attribution models credit the same $2,955,000 differently, which is why they sit side by side. First touch rewards the campaign that found the buyer, last touch the one that closed the loop, even split shares it. The competitive-response campaign sourced $0 yet is last touch on $1,200,000.","Do not confuse figures: Field Day Sydney sourced $1,480,000 of pipeline (17 Sep), a separate fact from the $1,480,000 of compliance-export deals on the Sales page.",FICT]
T["dg_x"]=["Cross-evidence, and what happened rather than why: five accounts replayed session 1 and heard two licensing answers that the Q4 pricing update superseded. Three of them (Tessergate, Quorralyn, Kerrabee) then visited /pricing. Two (Tessergate $190,000 and Quorralyn $340,000, $530,000 in all) are stalled with a pricing objection. Fenwarra, the counterweight, heard the same answers, never visited /pricing and closed won ($275,000), so hearing the answers does not mean a deal stalls. This shows co-occurrence in a small sample; it does not show that the replay caused a stall.","Webinar transcript and replay watching are derived from the staged corpus under a pre-ingest workaround until the January 2027 ingest. The $530,000 is a different figure from the $535,000 the webinar series sourced in pipeline (Field Day is separate again).",FICT]
T["sa_x"]=["Cross-evidence: buyer statements from sales calls (derived from the staged corpus under a pre-ingest workaround) beside Salesforce pipeline, the content inventory and a procurement survey signal. Co-occurrence, not cause: these items sit together in one governed project, and the table does not claim one produced the other."+RULE,"The $1,480,000 is the open value of Corowim, Veltrane and Ardenvale, all advancing, and is unrelated to the $1,480,000 Field Day sourced on 17 Sep. Three deals are advancing while the content gap stands: none of our six assets covers what they asked for. The $1,755,000 product-objection pipeline in the objection chart includes the won Fenwarra deal and is a different set."]
PAGES={
 "Beacon - CMO command view":[
  (5,[("H:CMO command view: where the pipeline came from, and what is at risk",60)]),
  (8,[("T:cmo_intro",60)]),
  (5,[("H:What do calls, documents and the CRM say together?",60)]),
  (20,[("cmo_chain_pricing",60)]),
  (11,[("T:cmo_x",60)]),
  (14,[("cmo_k_total",15),("cmo_k_stalled",15),("cmo_k_cov",15),("cmo_k_cov2",15)]),
  (5,[("H:Where did the pipeline come from?",60)]),
  (30,[("cmo_created",30),("cmo_spend",30)]),
  (30,[("cmo_a1",20),("cmo_a2",20),("cmo_a3",20)]),
  (9,[("T:cmo_a",60)]),
  (5,[("H:Who owns the answer, and what is at risk?",60)]),
  (16,[("cmo_chain_corvexa",60)]),
  (30,[("cmo_vis",30),("sa_obj",30)]),
  (22,[("cmo_risk",60)]),
 ],
 "Beacon - Demand generation workbench":[
  (5,[("H:Demand generation workbench: which campaign to fund, fix or stop",60)]),
  (8,[("T:dg_intro",60)]),
  (5,[("H:What happened to the people who watched?",60)]),
  (20,[("dg_chain_web",60)]),
  (15,[("T:dg_x",60)]),
  (5,[("H:Where did each dollar work?",60)]),
  (30,[("dg_ppd",30),("dg_yoy",30)]),
  (30,[("dg_f_web",30),("dg_f_fd",30)]),
  (5,[("H:What did we say, and what is waiting on us?",60)]),
  (14,[("dg_email",60)]),
  (32,[("dg_heat",30),("dg_q",30)]),
  (18,[("dg_leads",60)]),
 ],
 "Beacon - Sales alignment: pipeline at risk":[
  (5,[("H:Sales alignment: which deals to rescue, and what marketing owes them",60)]),
  (8,[("T:sa_intro",60)]),
  (5,[("H:What are buyers asking that we cannot answer?",60)]),
  (18,[("sa_chain_comp",60)]),
  (11,[("T:sa_x",60)]),
  (14,[("sa_k_risk",30),("sa_k_leads",30)]),
  (5,[("H:Which deals have gone quiet?",60)]),
  (30,[("sa_obj",30),("sa_silent",30)]),
  (22,[("sa_risk",60)]),
  (5,[("H:What changed while they did?",60)]),
  (28,[("sa_weekly",60)]),
  (34,[("sa_signals",60)]),
 ],
}
def kind(k): return "T" if k.startswith("T:") else ("H" if k.startswith("H:") else "C")
async def build(page, only=None):
    await page.goto("https://jay-dev-1114535.domo.com/page/-1", wait_until="domcontentloaded"); await page.wait_for_timeout(2500)
    state=json.load(open(STATE)) if os.path.exists(STATE) else {"pages":{},"allcards":[]}
    for nm,pid in list(state["pages"].items()):
        if only and nm not in only: continue
        await page.evaluate("async(p)=>{await fetch('/api/content/v1/pages/'+p,{method:'DELETE'})}",pid); state["pages"].pop(nm)
    keep=[]
    for c in state["allcards"]:
        if only and c["page"] not in only: keep.append(c); continue
        await page.evaluate("async(c)=>{await fetch('/api/content/v1/cards/'+c,{method:'DELETE'})}",c["id"])
    state["allcards"]=keep
    for pname,rows in PAGES.items():
        if only and pname not in only: continue
        pid=await page.evaluate("""async(t)=>{const r=await fetch('/api/content/v1/pages',{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify({title:t,type:'page',locked:false,owners:[{id:1759078660,type:'USER'}]})});return (await r.json()).pageId}""",pname)
        state["pages"][pname]=pid; made={}
        for h,items in rows:
            for k,w in items:
                if kind(k)=="H": continue
                if kind(k)=="T":
                    paras=T[k[2:]]
                    cid=await page.evaluate("""async([pid,t])=>{const r=await fetch('/api/content/v1/cards/notebook',{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify({text:'',title:t,encoding:'html',dataFileIds:[],pageId:pid,markup:'',version:'v3'})});const j=await r.json();return j.id||j.cardId||j.urn||JSON.stringify(j).slice(0,200)}""",[pid,"Note"])
                    await page.evaluate("""async([c,h,m])=>{const r=await fetch('/api/content/v1/cards/notebook/'+c+'/update',{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify({id:c,textHtml:h,markup:m,dynamicTextItems:{},dataFileIds:[],subscriptions:[],formulas:[]})});return r.status}""",[cid,html(paras),slate(paras)])
                    made[k]=cid; state["allcards"].append({"id":cid,"page":pname}); continue
                sp=C[k]
                d=card_def(sp["title"],sp.get("caption",""),sp["ctype"],sp["cols"],group=sp.get("group"),order=sp.get("order"),filters=sp.get("filters"),big=sp.get("big"))
                if sp.get("kind")=="kpi": d["subscriptions"]["big_number"]["columns"]=[{kk:v for kk,v in sp["cols"][0].items() if kk!="mapping"}]
                res=await page.evaluate(JS_SAVE,[{"definition":d,"dataProvider":{"dataSourceId":DSID[sp["ds"]]},"variables":True},pid])
                if res[0]!=200: print("CARD FAIL",k,res); continue
                made[k]=res[1]; state["allcards"].append({"id":res[1],"page":pname})
        await page.evaluate("async(p)=>{await fetch('/api/content/v4/pages/'+p+'/layouts/convert/flowToLayout',{method:'POST'})}",pid)
        lay=await page.evaluate("async(p)=>(await fetch('/api/content/v4/pages/'+p+'/layouts')).json()",pid)
        content=[];std=[];cmp=[];y=0;cy=0;ck=0;nid=1
        for h,items in rows:
            x=0
            for k,w in items:
                kd=kind(k)
                if kd=="H":
                    content.append(item(nid,ck,"HEADER",text=k[2:])); std.append(tpl(ck,x,y,w,h,"HEADER")); cmp.append(tpl(ck,0,cy,12,3,"HEADER")); cy+=3
                elif k in made:
                    cid=made[k]; kp=k.split("_")[1].startswith("k") and k.startswith(("cmo_k","dg_k","sa_k"))
                    if kd=="T": content.append(item(nid,ck,"CARD",cardId=int(cid),cardUrn=str(cid),hideTitle=True,hideWrench=True,showMoreContent=False,chartStyles=False,editInAppViewer=False)); cmp.append(tpl(ck,0,cy,12,8,"CARD")); cy+=8
                    else:
                        content.append(item(nid,ck,"CARD",cardId=int(cid),cardUrn=str(cid),hideDescription=(not kp),hideSummary=(not kp),summaryNumberOnly=kp,showMoreContent=False,chartStyles=False,hasSummary=False))
                        hh=7 if kp else max(10,h//3); cmp.append(tpl(ck,0,cy,12,hh,"CARD")); cy+=hh
                    std.append(tpl(ck,x,y,w,h,"CARD"))
                else: continue
                x+=w; ck+=1; nid+=1
            y+=h
        lay["content"]=content; lay["standard"]["template"]=std; lay["compact"]["template"]=cmp
        res=await page.evaluate("""async([l,g])=>{await fetch('/api/content/v4/pages/layouts/'+l+'/writelock',{method:'PUT'});
          const r=await fetch('/api/content/v4/pages/layouts/'+l,{method:'PUT',headers:{'content-type':'application/json'},body:JSON.stringify(g)});const t=await r.text();
          await fetch('/api/content/v4/pages/layouts/'+l+'/writelock',{method:'DELETE'});return [r.status,t.slice(0,200)]}""",[lay["layoutId"],lay])
        print(pname,pid,"layout",res[0],"cards",len(made))
    json.dump(state,open(STATE,"w"),indent=1)
if __name__=="__main__":
    asyncio.run(session(lambda p,c: build(p,sys.argv[1:] or None)))
