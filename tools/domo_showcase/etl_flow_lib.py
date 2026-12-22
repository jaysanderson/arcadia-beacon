import asyncio, json, uuid
from cdp import session
IDS=json.load(open("/Users/jsanders/Claude/ARAG-PMK-1/apps/beacon/tools/domo_showcase/flagship_ids.json"))
class Flow:
    def __init__(s,name,desc,outname,outdesc): s.name,s.desc,s.outname,s.outdesc,s.acts=name,desc,outname,outdesc,[]
    def _add(s,t,name,dep,**kw):
        i=f"{t}-{uuid.uuid4()}"; n=len(s.acts)
        a=dict(type=t,id=i,name=name,settings={"preferredDatabaseEntityType":"TEMP_VIEW"},gui={"x":128+220*(n%5),"y":64+150*(n//5),"color":None,"colorSource":None,"sampleJson":None})
        if dep: a["dependsOn"]=dep
        a.update(kw); s.acts.append(a); return i
    def load(s,key,title): return s._add("LoadFromVault",title,None,previewRowLimit=10000,propagateAi=False,filterPolicy="LEGACY",dataSourceId=IDS[key],sourceType="AUTO",executeFlowWhenUpdated=False,pseudoDataSource=False,truncateTextColumns=False,truncateRows=False,onlyLoadNewVersions=False,recentVersionCutoffMs=0,tables=[])
    def const(s,src,name,value,typ="LONG"): return s._add("Constant",name,[src],fields=[{"name":name,"value":value,"type":typ}])
    def expr(s,src,name,pairs): return s._add("ExpressionEvaluator",name,[src],expressions=[{"expression":e,"fieldName":f,"type":t} for f,e,t in pairs])
    def filt(s,src,name,expression): return s._add("Filter",name,[src],expression=expression)
    def group(s,src,name,groups,fields): return s._add("GroupBy",name,[src],input=src,addLineNumber=False,giveBackRow=False,allRows=False,groups=[{"name":g} for g in groups],fields=[{"name":n,"source":sc,"type":t,"valuefield":None,"expression":None,"settings":None} for n,sc,t in fields])
    def join(s,a,b,k1,k2,jt="INNER"): return s._add("MergeJoin","Join",[a,b],joinType=jt,relationshipType="MTM",step1=a,step2=b,keys1=k1,keys2=k2)
    def out(s,src): return s._add("PublishToVault",s.outname,[src],inputs=[src],dataSource={"type":"DataFlow","name":s.outname,"description":s.outdesc,"cloudId":"domo"},writeDataDictionary=True,versionChainType="REPLACE",schemaSource="DATAFLOW",partitioned=False,tables=[])
    def body(s): return {"name":s.name,"description":s.desc,"actions":s.acts,"engineProperties":{"kettle.mode":"STRICT"},"settings":{"sqlDialect":"MAGIC"},"executionSettings":{"resourceScaleFactor":1},"databaseType":"MAGIC","onboardFlowVersion":None}
JS="""async([body,run])=>{
 const post=await fetch('/api/dataprocessing/v1/dataflows',{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify(body)});
 if(post.status!=200) return ['create',post.status,(await post.text()).slice(0,500)];
 const fl=await post.json(); const id=fl.id; if(!run) return ['created',id];
 await fetch('/api/dataprocessing/v1/dataflows/'+id+'/executions',{method:'POST',headers:{'content-type':'application/json'},body:'{}'});
 let st=null;
 for(let i=0;i<60;i++){await new Promise(r=>setTimeout(r,2000));const g=await (await fetch('/api/dataprocessing/v1/dataflows/'+id)).json();st=g.lastExecution&&g.lastExecution.state;if(st&&!['RUNNING','QUEUED','RUNNING_DATA_FLOW'].includes(st)&&!(g.lastExecution.state||'').startsWith('RUNNING'))break}
 const g=await (await fetch('/api/dataprocessing/v1/dataflows/'+id)).json();
 const ds=g.outputs&&g.outputs[0]&&g.outputs[0].dataSourceId;
 return ['ran',id,st,JSON.stringify(g.lastExecution).slice(0,500),ds]}"""
