import asyncio, json, os, sys, copy
from cdp import session
from dm import *
STATE="state.json"
B="https://jay-dev-1114535.domo.com"
FICT="Arcadia Software is a fictional demo company; all data is synthetic."

def desc_kpi(s): return s
CAMP_ORDER=[{"column":"pipeline_per_dollar","aggregation":"SUM","order":"DESCENDING"}]

def kpi(ds,title,column,agg,alias,fmt,caption,filters=None):
    return dict(ds=ds,title=title,ctype="badge_singlevalue",cols=[col(column,"VALUE",agg,alias,fmt)],caption=caption,filters=filters,kind="kpi")
def stage_filter(s): return [{"column":"stage","operand":"IN","values":[s],"not":False,"dataType":"STRING","filterType":"text"}]
USD="$#.##A"; ABBR={"type":"currency","format":"$#,###"}; NUM1={"type":"number","format":"#.#"}; INT={"type":"number","format":"#"}; USDFULL={"type":"currency","format":"$#,###"}
CALC="calculation_b3ac0001-0000-4000-8000-00000000c001"
CALC_F={"dsUpdated":[],"dsDeleted":[],"card":[{"id":CALC,"name":"Pipeline status","formula":"CASE WHEN `pipeline_aud` > 0 THEN 'Sourced pipeline' ELSE 'No pipeline sourced' END","status":"VALID","persistedOnDataSource":False,"isAggregatable":False}]}

CARDS={
 "k_best":kpi("C","Best return per marketing dollar","pipeline_per_dollar","MAX","Dollars of pipeline per $1 spent",NUM1,"Platform observability webinar: $12K spend, $535K pipeline"),
 "k_pipeline":kpi("C","Pipeline sourced by campaigns","pipeline_aud","SUM","Pipeline (AUD)",ABBR,"Seven campaigns, $194K of spend"),
 "k_spend":kpi("C","Campaign spend","spend_aud","SUM","Spend (AUD)",ABBR,"Across seven campaigns"),
 "k_stalled":kpi("S","Stalled pipeline","value_aud","SUM","Stalled (AUD)",ABBR,"Three opportunities that stopped moving",stage_filter("stalled")),
 "k_total":kpi("S","Total pipeline, all stages","value_aud","SUM","Pipeline (AUD)",USDFULL,"Eight opportunities across five stages"),
 "k_won":kpi("S","Closed won","value_aud","SUM","Won (AUD)",ABBR,"One opportunity",stage_filter("closed_won")),
 "k_corvexa":kpi("V","AI answers citing Corvexa","corvexa_cited_flag","SUM","Answers",INT,"Of five probed buyer questions"),
 "k_arcadia":kpi("V","AI answers citing Arcadia","arcadia_cited_flag","SUM","Answers",INT,"Of five probed buyer questions"),
 "k_probes":kpi("V","Buyer questions probed","buying_question","COUNT","Probes",INT,"Across two AI answer assistants"),
 "k_sessions":kpi("W","Web sessions","sessions","SUM","Sessions",{"type":"number","format":"#,###"},"Three weeks, two sources"),
 "k_conv":kpi("W","Conversions","conversions","SUM","Conversions",INT,"Conversion events on the site"),
 "k_live":kpi("L","Findings received by webhook","run_id","COUNT","Rows",INT,"Pushed by Beacon, HMAC-signed"),
 "k_live_val":kpi("L","Pipeline value the findings cite","value_cited_aud","SUM","Value cited (AUD)",ABBR,"Sum across the findings received"),
 "k_live_high":kpi("L","High-confidence findings","run_id","COUNT","Findings",INT,"Where the agent reports high confidence",[{"column":"confidence","operand":"IN","values":["high"],"not":False,"dataType":"STRING","filterType":"text"}]),
 "c_ppd":dict(ds="C",title="Pipeline per $1 spent, by campaign",ctype="badge_horiz_stackedbar",cols=[col("campaign_name","ITEM"),col("pipeline_per_dollar","VALUE","SUM","Pipeline per $1")],group=["campaign_name"],order=CAMP_ORDER,caption="Dollars of pipeline for each dollar spent. The webinar returns 44.6x; the biggest-spend event returns 17.4x."),
 "c_sp":dict(ds="C",title="Pipeline sourced, by campaign",ctype="badge_vert_stackedbar",cols=[col("campaign_name","ITEM"),col("pipeline_aud","VALUE","SUM","Pipeline (AUD)")],group=["campaign_name"],order=[{"column":"pipeline_aud","aggregation":"SUM","order":"DESCENDING"}],caption="Field Day Sydney sourced $1.48M on $85K of spend. The webinar sourced $535K on $12K."),
 "c_spend":dict(ds="C",title="Spend, by campaign",ctype="badge_vert_stackedbar",cols=[col("campaign_name","ITEM"),col("spend_aud","VALUE","SUM","Spend (AUD)")],group=["campaign_name"],order=[{"column":"spend_aud","aggregation":"SUM","order":"DESCENDING"}],caption="The in-person event took the largest share of the $194K."),
 "c_status":dict(ds="C",title="Spend that sourced pipeline, and spend that did not",ctype="badge_donut",cols=[col("pipeline_status","ITEM"),col("spend_aud","VALUE","SUM","Spend")],group=["pipeline_status"],caption="Campaigns split by whether they sourced any pipeline. $44K of spend produced none."),
 "c_type":dict(ds="C",title="Spend by campaign type",ctype="badge_donut",cols=[col("campaign_type","ITEM"),col("spend_aud","VALUE","SUM","Spend")],group=["campaign_type"],caption="Where the $194K went."),
 "t_camp":dict(ds="C",title="Every campaign: spend, opportunities, pipeline and return",ctype="badge_basic_table",cols=[col("campaign_id","VALUE"),col("campaign_name","VALUE"),col("campaign_type","VALUE"),col("spend_aud","VALUE"),col("opps","VALUE"),col("pipeline_aud","VALUE"),col("pipeline_per_dollar","VALUE")],order=[{"column":"pipeline_per_dollar","order":"DESCENDING"}],big=dict(columns=[col("pipeline_aud",None,"SUM","Pipeline (AUD)",ABBR)]),caption="One row per campaign, best return first."),
 "c_stage":dict(ds="S",title="Pipeline by stage",ctype="badge_horiz_stackedbar",cols=[col("stage","ITEM"),col("value_aud","VALUE","SUM","Pipeline (AUD)")],group=["stage"],order=[{"column":"value_aud","aggregation":"SUM","order":"DESCENDING"}],caption="Dollar value in each sales stage. Stalled is $790K."),
 "c_stage_opps":dict(ds="S",title="Opportunities by stage",ctype="badge_donut",cols=[col("stage","ITEM"),col("opps","VALUE","SUM","Opportunities")],group=["stage"],caption="Eight opportunities in total."),
 "t_find_s":dict(ds="F",title="What the insight agent found",ctype="badge_basic_table",cols=[col("rank","VALUE"),col("finding","VALUE"),col("value_cited_aud","VALUE")],order=[{"column":"rank","order":"ASCENDING"}],big=dict(columns=[col("value_cited_aud",None,"SUM","Total value cited (AUD)",ABBR)]),caption="Six ranked findings from the agent run of 18 Dec 2026."),
 "t_find":dict(ds="F",title="What the insight agent found",ctype="badge_basic_table",cols=[col("rank","VALUE"),col("finding","VALUE"),col("confidence","VALUE"),col("value_cited_aud","VALUE"),col("recommended_action","VALUE")],order=[{"column":"rank","order":"ASCENDING"}],big=dict(columns=[col("value_cited_aud",None,"SUM","Total value cited (AUD)",ABBR)]),caption="Six ranked findings from the agent run of 18 Dec 2026, each with its recommended action."),
 "c_vis":dict(ds="X",title="Who the AI answer cites, by buyer topic",ctype="badge_vert_multibar",cols=[col("question_category","ITEM"),col("cited","VALUE","SUM","Answers citing the vendor"),col("vendor","SERIES")],group=["question_category","vendor"],big=dict(columns=[col("cited",None,"SUM","Citations")]),caption="Corvexa leads on compliance reporting and platform comparison. Arcadia leads on remote operations."),
 "c_vis_dom":dict(ds="V",title="Source domains the answers cite",ctype="badge_horiz_stackedbar",cols=[col("cited_domain","ITEM"),col("mention_order","VALUE","COUNT","Answers")],group=["cited_domain"],caption="Which web pages AI assistants quote."),
 "t_vis":dict(ds="V",title="Every probe: question, assistant and who was cited",ctype="badge_basic_table",cols=[col("probe_date","VALUE"),col("buying_question","VALUE"),col("llm_name","VALUE"),col("arcadia_cited","VALUE"),col("corvexa_cited","VALUE"),col("cited_domain","VALUE")],order=[{"column":"probe_date","order":"ASCENDING"}],big=dict(columns=[col("arcadia_cited_flag",None,"SUM","Arcadia citations")]),caption="Five probes across two assistants."),
 "c_week":dict(ds="W",title="Weekly web sessions by campaign tag",ctype="badge_vert_stackedbar",cols=[col("week_start","ITEM"),col("sessions","VALUE","SUM","Sessions"),col("session_campaign","SERIES")],group=["session_campaign","week_start"],big=dict(columns=[col("sessions",None,"SUM","Sessions")]),caption="The pricing-update email drives the most traffic."),
 "c_conv":dict(ds="W",title="Conversions by landing page",ctype="badge_horiz_stackedbar",cols=[col("landing_page","ITEM"),col("conversions","VALUE","SUM","Conversions")],group=["landing_page"],order=[{"column":"conversions","aggregation":"SUM","order":"DESCENDING"}],caption="The blog post converts better than the pricing page."),
 "c_sess":dict(ds="W",title="Sessions by landing page",ctype="badge_horiz_stackedbar",cols=[col("landing_page","ITEM"),col("sessions","VALUE","SUM","Sessions")],group=["landing_page"],order=[{"column":"sessions","aggregation":"SUM","order":"DESCENDING"}],caption="The pricing page draws the most visits."),
 "t_live":dict(ds="L",title="Findings as they arrive from Beacon",ctype="badge_basic_table",cols=[col("pushed_at","VALUE"),col("rank","VALUE"),col("finding","VALUE"),col("value_cited_aud","VALUE")],order=[{"column":"rank","order":"ASCENDING"}],big=dict(columns=[col("value_cited_aud",None,"SUM","Total value cited (AUD)",ABBR)]),caption="Each row was pushed by webhook when the insight agent run completed."),
}

# page plans: rows of (cardkey | "H:text" | "T:text", width) ; row height
def row(h,*items): return (h,list(items))
PAGES={
 "Beacon - Executive summary":[
  row(5,("H:Marketing Intelligence for Arcadia Software: the story in one page",60)),
  row(7,("T:intro",60)),
  row(14,("k_best",12),("k_pipeline",12),("k_stalled",12),("k_corvexa",12),("k_arcadia",12)),
  row(5,("H:Where marketing money works",60)),
  row(30,("c_ppd",30),("c_sp",30)),
  row(5,("H:Where deals stall",60)),
  row(30,("c_stage",22),("t_find_s",38)),
  row(5,("H:Who owns the AI answer",60)),
  row(30,("c_vis",60)),
 ],
 "Beacon - Campaign performance":[
  row(5,("H:Campaign performance: what each dollar bought",60)),
  row(7,("T:camp",60)),
  row(14,("k_spend",15),("k_pipeline",15),("k_best",15),("k_sessions",15)),
  row(30,("c_ppd",30),("c_sp",30)),
  row(30,("c_spend",30),("c_status",30)),
  row(30,("c_type",30),("c_conv",30)),
  row(5,("H:Every campaign",60)),
  row(30,("t_camp",60)),
  row(5,("H:What happens on the website",60)),
  row(30,("c_week",36),("c_sess",24)),
 ],
 "Beacon - Pipeline health":[
  row(5,("H:Pipeline health: where the money sits and where it stops",60)),
  row(7,("T:pipe",60)),
  row(14,("k_total",15),("k_stalled",15),("k_won",15),("k_conv",15)),
  row(30,("c_stage",30),("c_stage_opps",30)),
  row(5,("H:What the insight agent says about it",60)),
  row(32,("t_find",60)),
 ],
 "Beacon - AI answer visibility":[
  row(5,("H:AI answer visibility: who the assistants cite",60)),
  row(7,("T:vis",60)),
  row(14,("k_arcadia",20),("k_corvexa",20),("k_probes",20)),
  row(30,("c_vis",60)),
  row(5,("H:Every probe",60)),
  row(32,("t_vis",60)),
 ],
 "Beacon - Live insight feed":[
  row(5,("H:Live insight feed: findings pushed from Beacon by webhook",60)),
  row(7,("T:live",60)),
  row(14,("k_live",20),("k_live_val",20),("k_live_high",20)),
  row(32,("t_live",60)),
 ],
}
TEXTS={
 "intro":["Beacon reads campaign spend, sales calls, opportunities, web traffic and AI answer visibility together, and an insight agent writes down what matters. This dashboard is the summary.",
          "Arcadia Software is a fictional demo company and every number is synthetic. Findings come from the agent run of 18 Dec 2026."],
 "camp":["The webinar returned 44.6 dollars of pipeline per dollar spent. The in-person event took seven times the spend for 17.4. Three campaigns, $44K of spend, sourced nothing.",FICT],
 "pipe":["Eight opportunities worth $2,955,000 sit across five stages. Three are stalled, worth $790,000. The insight agent also found four accounts with $1,200,000 in pipeline citing pricing as a recurring objection, and no content piece that addresses it.",FICT],
 "vis":["Five buyer-style questions were put to two AI answer assistants. Corvexa, the competitor, was cited in three of the five answers and Arcadia in two.",FICT],
 "live":["Beacon pushes each finding here by signed webhook when an insight agent run completes. Rows append, so pushing the same run twice adds a second copy: filter on run_id.",FICT],
}

def slate(paras):
    nodes=[]
    for t in paras:
        nodes.append({"object":"block","type":"p","data":{},"nodes":[{"object":"text","leaves":[{"object":"leaf","text":t,"marks":[]}]}]})
    return json.dumps({"object":"value","document":{"object":"document","data":{},"nodes":nodes}})
def html(paras):
    return "<div style='white-space: pre-wrap'>"+"".join(f"<div>{p}</div>" for p in paras)+"</div>"

BASE=dict(compactInteractionDefault=True,hideTitle=False,hideDescription=True,hideSummary=False,summaryNumberOnly=False,hideTimeframe=False,hideFooter=True,hideWrench=False,hideMargins=False,hasSummary=False,fitToFrame=False,hideBorder=False,acceptFilters=True,acceptDateFilter=True,acceptSegments=True)
def item(i,key,kind,**kw):
    d=dict(BASE); d.update(id=i,contentKey=key); d.update(kw); d["type"]=kind
    return d
def tpl(k,x,y,w,h,t): return dict(contentKey=k,x=x,y=y,width=w,height=h,type=t,virtual=False,virtualAppendix=False,children=[])

async def build(page, only=None):
    await page.goto(B+"/page/-1", wait_until="domcontentloaded"); await page.wait_for_timeout(2500)
    state=json.load(open(STATE)) if os.path.exists(STATE) else {"pages":{},"cards":{}}
    # teardown of previous build
    for pid in list(state["pages"].values()):
        await page.evaluate("async(p)=>{await fetch('/api/content/v1/pages/'+p,{method:'DELETE'})}",pid)
    for cid in state.get("allcards",[]):
        await page.evaluate("async(c)=>{await fetch('/api/content/v1/cards/'+c,{method:'DELETE'})}",cid)
    state={"pages":{},"cards":{},"allcards":[]}
    for pname,rows in PAGES.items():
        if only and pname not in only: continue
        r=await page.evaluate("""async(t)=>{const r=await fetch('/api/content/v1/pages',{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify({title:t,type:'page',locked:false,owners:[{id:1759078660,type:'USER'}]})});return (await r.json()).pageId}""",pname)
        state["pages"][pname]=r; pid=r
        made={}  # key -> card id
        for h,items in rows:
            for k,w in items:
                if k.startswith("H:"): continue
                if k.startswith("T:"):
                    tk=k[2:]; paras=TEXTS[tk]
                    cid=await page.evaluate("""async([pid,t])=>{const r=await fetch('/api/content/v1/cards/notebook',{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify({text:'',title:t,encoding:'html',dataFileIds:[],pageId:pid,markup:'',version:'v3'})});const j=await r.json();return j.id||j.cardId||j.urn||JSON.stringify(j).slice(0,200)}""",[pid,"Note: "+tk])
                    await page.evaluate("""async([c,h,m])=>{const r=await fetch('/api/content/v1/cards/notebook/'+c+'/update',{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify({id:c,textHtml:h,markup:m,dynamicTextItems:{},dataFileIds:[],subscriptions:[],formulas:[]})});return r.status}""",[cid,html(paras),slate(paras)])
                    made[k]=cid; state["allcards"].append(cid); continue
                sp=CARDS[k]
                d=card_def(sp["title"],sp.get("caption",""),sp["ctype"],sp["cols"],group=sp.get("group"),order=sp.get("order"),filters=sp.get("filters"),big=sp.get("big"),formulas=sp.get("formulas"))
                if sp.get("kind")=="kpi":
                    d["subscriptions"]["big_number"]["columns"]=[{kk:v for kk,v in sp["cols"][0].items() if kk!="mapping"}]
                res=await page.evaluate(JS_SAVE,[{"definition":d,"dataProvider":{"dataSourceId":DSID[sp["ds"]]},"variables":True},pid])
                if res[0]!=200: print("CARD FAIL",k,res); continue
                made[k]=res[1]; state["allcards"].append(res[1])
        # layout
        await page.evaluate("async(p)=>{await fetch('/api/content/v4/pages/'+p+'/layouts/convert/flowToLayout',{method:'POST'})}",pid)
        lay=await page.evaluate("async(p)=>(await fetch('/api/content/v4/pages/'+p+'/layouts')).json()",pid)
        content=[];std=[];cmp=[];y=0;cy=0;ck=0;nid=1
        compact_pending=[]
        for h,items in rows:
            x=0
            for k,w in items:
                if k.startswith("H:"):
                    content.append(item(nid,ck,"HEADER",text=k[2:])); std.append(tpl(ck,x,y,w,h,"HEADER")); cmp.append(tpl(ck,0,cy,12,3,"HEADER")); cy+=3
                elif k in made:
                    cid=made[k]; kp=k.startswith("k_"); tx=k.startswith("T:")
                    if tx: content.append(item(nid,ck,"CARD",cardId=int(cid),cardUrn=str(cid),hideTitle=True,hideWrench=True,showMoreContent=False,chartStyles=False,editInAppViewer=False))
                    else: content.append(item(nid,ck,"CARD",cardId=int(cid),cardUrn=str(cid),hideDescription=(not kp),hideSummary=(not kp),summaryNumberOnly=kp,showMoreContent=False,chartStyles=False,hasSummary=False))
                    std.append(tpl(ck,x,y,w,h,"CARD"))
                    if kp: cmp.append(tpl(ck,0,cy,12,7,"CARD")); cy+=7
                    elif tx: cmp.append(tpl(ck,0,cy,12,8,"CARD")); cy+=8
                    else: cmp.append(tpl(ck,0,cy,12,max(10,h//3),"CARD")); cy+=max(10,h//3)
                x+=w; ck+=1; nid+=1
            y+=h
        # fix: header branch increments
        lay["content"]=content; lay["standard"]["template"]=std; lay["compact"]["template"]=cmp
        lid=lay["layoutId"]
        res=await page.evaluate("""async([l,g])=>{await fetch('/api/content/v4/pages/layouts/'+l+'/writelock',{method:'PUT'});
          const r=await fetch('/api/content/v4/pages/layouts/'+l,{method:'PUT',headers:{'content-type':'application/json'},body:JSON.stringify(g)});const t=await r.text();
          await fetch('/api/content/v4/pages/layouts/'+l+'/writelock',{method:'DELETE'});return [r.status,t.slice(0,200)]}""",[lid,lay])
        print(pname,pid,"layout",res[0],"cards",len(made))
        state["cards"][pname]=made
    json.dump(state,open(STATE,"w"),indent=1)

if __name__=="__main__":
    only=sys.argv[1:] or None
    asyncio.run(session(lambda p,c: build(p,only)))
