import asyncio, json, sys
from cdp import session
import meta2
D=dict(meta2.D)
ETL="60d8823f-9ceb-4243-8ee5-fb8d21f90350"
FICT="Arcadia Software is a fictional demo company and every row is synthetic."
D[ETL]=dict(name="Beacon - Webinar account engagement joined to Salesforce opportunities (Magic ETL output)",
 desc="Per-account webinar watch minutes and viewings (from the authored synthetic webinar attendance table) left-joined to Salesforce-shaped synthetic opportunities on account name. Built by the Magic ETL dataflow. "+FICT,
 unit="One account that attended the webinar",
 cols={"account_name":("Account that attended the webinar.",["account","company"]),"Minutes watched":("Total minutes watched by people from the account.",["watch time"]),"Viewings":("Number of attendance records for the account.",["attendance count"]),
 "Id":("Salesforce opportunity id; blank when the account has no opportunity.",["opportunity id"]),"Name":("Opportunity name.",["deal"]),"AccountName":("Account name on the opportunity.",["account"]),"StageName":("Salesforce stage of the opportunity.",["stage"]),"Amount":("Opportunity value in AUD.",["value","pipeline"]),"CloseDate":("Expected or actual close date.",[]),"CreatedDate":("Date the opportunity was created.",[]),"CampaignId":("Salesforce campaign id; 7018d000000WbNr is the webinar campaign.",["campaign"]),"LeadSource":("Lead source of the opportunity.",["source"]),"Status_Note__c":("Plain status word such as stalled or closed_won.",["status"])})
async def f(page, ctx):
    await page.goto("https://jay-dev-1114535.domo.com/page/-1", wait_until="domcontentloaded"); await page.wait_for_timeout(2000)
    only=sys.argv[1:]
    for ds,m in D.items():
        if only and ds[:8] not in only: continue
        r=await page.evaluate("""async([ds,m])=>{
          const w=await (await fetch('/api/query/v1/datasources/'+ds+'/wrangle')).json();
          const cols=w.columns.map(c=>({...c,description:(m.cols[c.name]||[c.description||''])[0]}));
          const p=await fetch('/api/query/v1/datasources/'+ds+'/wrangle',{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify({...w,columns:cols})});
          const dict={datasetId:ds,id:null,name:m.name+' dictionary',description:m.desc,unitOfAnalysis:m.unit,columns:cols.map(c=>({name:c.name,description:(m.cols[c.name]||['',[]])[0],synonyms:(m.cols[c.name]||['',[]])[1]||[],subType:null,agentEnabled:true,sampleValues:[]}))};
          let a=await fetch('/api/ai/readiness/v1/data-dictionary/dataset/'+ds,{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify(dict)});
          let st=['POST',a.status];
          if(a.status==409){const ex=(await (await fetch('/api/ai/readiness/v1/data-dictionary/dataset/'+ds)).json())[0].dataDictionary;dict.id=ex.id;
            a=await fetch('/api/ai/readiness/v1/data-dictionary/dataset/'+ds,{method:'PUT',headers:{'content-type':'application/json'},body:JSON.stringify(dict)});st=['PUT',a.status]}
          const w2=await (await fetch('/api/query/v1/datasources/'+ds+'/wrangle')).json();
          const d2=await (await fetch('/api/ai/readiness/v1/data-dictionary/dataset/'+ds)).json();
          return [p.status,st,w2.columns.filter(c=>c.description).length+'/'+w2.columns.length,(d2[0]&&d2[0].dataDictionary.columns.length)]}""",[ds,{"name":m["name"],"desc":m["desc"],"unit":m["unit"],"cols":m["cols"]}])
        print(ds[:8],r)
asyncio.run(session(f))
