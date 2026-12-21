import asyncio, json, os, httpx
from cdp import session
ENV=dict(l.strip().split("=",1) for l in open("/Users/jsanders/Claude/ARAG-PMK-1/apps/beacon/.env") if "=" in l and not l.startswith("#"))
FICT="Arcadia Software is a fictional demo company and every row is synthetic."
D_FIND_PLACEHOLDER=None
D={
"dd030e1c-8d54-4a79-86fa-13dd899df6f3":dict(
  name="Beacon - campaign spend and pipeline",
  desc="Spend and sourced pipeline for each marketing campaign, one row per campaign, in Australian dollars. Pipeline per dollar is the efficiency measure the exec dashboard leads with. "+FICT,
  unit="One marketing campaign",
  cols={
   "campaign_id":("Unique campaign code, for example CMP-004.",["campaign code","id"]),
   "campaign_name":("Campaign name. 'Platform observability webinar series' is the webinar and 'Arcadia Field Day Sydney 2026' is the in-person event.",["campaign","programme","initiative"]),
   "campaign_type":("Kind of campaign: nurture, event, paid_social, webinar, paid_search, partner or competitive.",["type","programme type"]),
   "channel":("Where the campaign ran: email, in-person, linkedin, online, google_ads or mixed.",["medium","route to market"]),
   "spend_aud":("Campaign spend in Australian dollars (AUD).",["spend","cost","budget","investment"]),
   "opps":("Number of sales opportunities sourced by the campaign.",["opportunities","deals","sourced opps"]),
   "pipeline_aud":("Total value of the opportunities the campaign sourced, in AUD.",["pipeline","sourced pipeline","pipeline value"]),
   "pipeline_status":("Whether the campaign sourced any pipeline: 'Sourced pipeline' or 'No pipeline sourced'.",["sourced","outcome"]),
   "pipeline_per_dollar":("Pipeline value divided by spend. A value of 44.6 means $44.60 of pipeline for every $1 spent.",["return","ROI","pipeline efficiency","ratio","multiple"]),
  }),
"f476828c-3ed9-40f9-bea2-a914a1f7307a":dict(
  name="Beacon - opportunities by stage",
  desc="Open and closed sales opportunities rolled up by stage: how many deals and how many Australian dollars sit in each. Stalled means the deal has stopped moving. "+FICT,
  unit="One sales stage",
  cols={
   "stage":("Sales stage: proposal, negotiation, stalled, closed_won or closed_lost. Stalled deals have stopped moving.",["deal stage","funnel stage","status"]),
   "opps":("Number of opportunities in the stage.",["opportunities","deals","count"]),
   "value_aud":("Combined value of the opportunities in the stage, in AUD. Total across all five stages is $2,955,000.",["pipeline","value","amount","dollars"]),
  }),
"e4f83f75-5941-4d07-a526-88fbb057ae10":dict(
  name="Beacon - weekly web traffic",
  desc="Weekly website sessions by source, medium and landing page, with engagement and conversions. Source is web analytics data. "+FICT,
  unit="One week, source and landing page",
  cols={
   "week_start":("Monday that starts the reporting week.",["week","date"]),
   "session_source":("Where the visit came from, for example email or google.",["source","referrer"]),
   "session_medium":("Traffic medium, for example email or organic.",["medium","channel"]),
   "session_campaign":("Campaign tag on the visit. Matches a campaign name in lower-case, hyphenated form.",["campaign","utm campaign"]),
   "landing_page":("First page of the visit, for example /pricing.",["page","landing url"]),
   "sessions":("Number of visits.",["visits","traffic"]),
   "engaged_sessions":("Visits that lasted longer than ten seconds or had a conversion or a second page view.",["engaged visits"]),
   "conversions":("Number of conversion events, such as a demo request.",["leads","goal completions"]),
   "avg_engagement_time_sec":("Average engaged time per visit, in seconds.",["engagement time","time on page"]),
  }),
"9d22ea8b-d575-489a-acee-e5282ea80a3d":dict(
  name="Beacon - insight agent findings",
  desc="The ranked findings from the latest Beacon insight agent run (18 Dec 2026), one row per finding, each with confidence, the dollar value it cites and a recommended action. A finding is a pattern the agent found by reading the campaign, call, opportunity and AI-visibility data together. "+FICT,
  unit="One insight finding",
  cols={
   "run_id":("Identifier of the agent run that produced the finding.",["run","run identifier"]),
   "run_started":("When the agent run started (UTC).",["run time","date"]),
   "rank":("Position of the finding in the run, 1 being the most important.",["priority","order"]),
   "finding":("Plain-English statement of what the agent found.",["insight","observation","result"]),
   "confidence":("The agent's confidence in the finding: high, medium or low.",["certainty"]),
   "value_cited_aud":("Dollar value of pipeline or spend the finding cites, in AUD. Zero when the finding is about a gap rather than an amount.",["value","impact","dollars at stake"]),
   "recommended_action":("What the agent recommends doing about the finding.",["recommendation","next step","action"]),
   "evidence_count":("Number of source records the finding rests on.",["evidence","sources"]),
  }),
"01ce5c2b-7bd7-4fdc-8cac-5cd051a1711b":dict(
  name="Beacon - AI answer visibility",
  desc="Probes of buyer questions put to AI answer assistants, recording whether Arcadia or the competitor Corvexa is cited and which source domain is named. Used to show who owns the AI answer. "+FICT,
  unit="One buying question asked of one assistant on one date",
  cols={
   "probe_date":("Date the question was put to the assistant.",["date","probe date"]),
   "buying_question":("The buyer-style question asked.",["question","prompt","query"]),
   "question_category":("Topic of the question: compliance_reporting, platform_comparison or remote_operations.",["category","topic","theme"]),
   "llm_name":("Which AI answer assistant was asked (anonymised as assistant_a or assistant_b).",["assistant","model","engine"]),
   "arcadia_cited":("True when the answer cited Arcadia.",["arcadia mentioned"]),
   "corvexa_cited":("True when the answer cited the competitor Corvexa.",["corvexa mentioned","competitor cited"]),
   "cited_domain":("The source domain the answer cited, or none.",["source","cited source"]),
   "mention_order":("Position at which a vendor was mentioned in the answer. 0 means no vendor was named.",["rank in answer"]),
   "arcadia_cited_flag":("1 when Arcadia was cited, otherwise 0. Sum it to count citations.",["arcadia citations"]),
   "corvexa_cited_flag":("1 when Corvexa was cited, otherwise 0. Sum it to count citations.",["corvexa citations"]),
  }),
"e2e96a2e-4852-4b5f-8294-32d83c565ae6":dict(
  name="Beacon - AI citations by vendor",
  desc="The AI answer probes reshaped to one row per vendor per probe, so a chart can compare Arcadia and Corvexa side by side. Cited is 1 when the answer cited that vendor. "+FICT,
  unit="One probe and one vendor",
  cols={
   "probe_date":("Date the question was put to the assistant.",["date"]),
   "question_category":("Topic of the question: compliance_reporting, platform_comparison or remote_operations.",["topic","category"]),
   "llm_name":("Which AI answer assistant was asked (anonymised as assistant_a or assistant_b).",["assistant"]),
   "vendor":("The vendor the row is about: Arcadia or Corvexa.",["company","brand","competitor"]),
   "cited":("1 when the answer cited the vendor, otherwise 0. Sum it to count citations.",["mentions","citations"]),
  }),
"d89ea2fc-b6e5-4099-b6a4-2c59a2650b33":dict(
  name="Beacon - live insight feed (webhook)",
  desc="Real-time landing table for the Beacon insight agent. Each row is one finding from a Marketing Intelligence run, pushed by signed webhook the moment a run completes. Rows append, so a re-push of the same run adds a second copy: filter on run_id. "+FICT,
  unit="One insight finding as pushed by webhook",
  cols={}),
}
D["d89ea2fc-b6e5-4099-b6a4-2c59a2650b33"]["cols"]=dict(D["9d22ea8b-d575-489a-acee-e5282ea80a3d"]["cols"])
D["d89ea2fc-b6e5-4099-b6a4-2c59a2650b33"]["cols"].update({"pushed_at":("When Beacon sent the row to Domo (UTC).",["push time","received"]),"source":("Which system sent the row. Always beacon.",["origin"]),"_BATCH_ID_":("Domo's internal batch number for the webhook import.",[]),"_BATCH_LAST_RUN_":("When Domo last imported the webhook batch.",["import time"])})
import sys
from meta2 import D as D2
D=D2
ONLY=sys.argv[1:] 
async def f(page, ctx):
    await page.goto("https://jay-dev-1114535.domo.com/page/-1", wait_until="domcontentloaded")
    await page.wait_for_timeout(2500)
    for dsid,m in D.items():
        if not m or (ONLY and dsid[:8] not in ONLY): continue
        r=await page.evaluate("""async([ds,m])=>{
          const o={};
          const g=await fetch('/api/data/v3/datasources/'+ds+'?includeAllDetails=true&includePrivate=true');const j=await g.json();
          const sc=(j.schema&&j.schema.columns)||[];
          o.cols=sc.map(c=>c.name);
          const cols=sc.map((c,i)=>({id:c.name,name:c.name,type:c.type,visible:true,order:i,description:(m.cols[c.name]||[''])[0],agentEnabled:true}));
          const w=await fetch('/api/query/v1/datasources/'+ds+'/wrangle',{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify({columns:cols})});
          o.wrangle=w.status;
          const dict={datasetId:ds,id:null,name:m.name+' dictionary',description:m.desc,unitOfAnalysis:m.unit,columns:sc.map(c=>({name:c.name,description:(m.cols[c.name]||['',[]])[0],synonyms:(m.cols[c.name]||['',[]])[1],subType:null,agentEnabled:true,sampleValues:[]}))};
          const a=await fetch('/api/ai/readiness/v1/data-dictionary/dataset/'+ds,{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify(dict)});
          o.dict=[a.status,(await a.text()).slice(0,200)];
          if(a.status==409){const ex=(await (await fetch('/api/ai/readiness/v1/data-dictionary/dataset/'+ds)).json())[0].dataDictionary;dict.id=ex.id;
            const p=await fetch('/api/ai/readiness/v1/data-dictionary/dataset/'+ds,{method:'PUT',headers:{'content-type':'application/json'},body:JSON.stringify(dict)});
            o.dict=['PUT '+p.status,(await p.text()).slice(0,300)]}
          return o}""",[dsid,{"name":m["name"],"desc":m["desc"],"unit":m["unit"],"cols":m["cols"]}])
        print(m["name"],r["wrangle"],r["dict"][0],r["dict"][1][:150] if "PUT" in str(r["dict"][0]) else "",[c for c in r["cols"] if c not in m["cols"]])
asyncio.run(session(f))
