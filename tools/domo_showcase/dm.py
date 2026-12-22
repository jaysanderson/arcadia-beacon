import json
DSID=dict(C="dd030e1c-8d54-4a79-86fa-13dd899df6f3",S="f476828c-3ed9-40f9-bea2-a914a1f7307a",W="e4f83f75-5941-4d07-a526-88fbb057ae10",F="9d22ea8b-d575-489a-acee-e5282ea80a3d",V="01ce5c2b-7bd7-4fdc-8cac-5cd051a1711b",L="d89ea2fc-b6e5-4099-b6a4-2c59a2650b33",X="e2e96a2e-4852-4b5f-8294-32d83c565ae6",
  SES="10022176-7120-4134-a56c-2e7496616ef7",ATT="be5abd00-0d59-4cec-a5ff-46a6ad5f8e41",PRO="5c824260-4e7a-4902-8e42-f38664075cf3",ABM="b267e5d3-df8e-4f93-9763-0ae03b716c81",QUE="bd88a635-2b53-404b-aad4-2366722dce7f",POST="51443cd3-d50f-4f50-ae91-c0cc4fc9cae1",LEAD="60ec5f4c-5c31-4c43-9bdf-9c21ffaae613",CM="d97b0d83-59b9-416b-9d77-a82ee3097811",OPP="8c162cde-d100-4e39-aff1-2aefdc7ee3fb")
def col(c,mapping=None,agg=None,alias=None,fmt=None):
    d={"column":c}
    if mapping: d["mapping"]=mapping
    if agg: d["aggregation"]=agg
    if alias: d["alias"]=alias
    if fmt: d["format"]=fmt
    return d
def card_def(title,desc,ctype,main_cols,group=None,order=None,filters=None,big=None,formulas=None,overrides=None,limit=None,cf=None):
    main={"name":"main","columns":main_cols,"filters":filters or [],"orderBy":order or [],"groupBy":[{"column":g} for g in (group or [])],"fiscal":False,"projection":False,"distinct":False}
    if limit: main["limit"]=limit
    bn=big or {"columns":[main_cols[-1] if ctype!="badge_singlevalue" else main_cols[0]]}
    bnn={"name":"big_number","columns":[{k:v for k,v in bn["columns"][0].items() if k!="mapping"}],"filters":filters or [],"orderBy":[],"groupBy":[],"fiscal":False,"projection":False,"distinct":False,"limit":1}
    return {"subscriptions":{"big_number":bnn,"main":main},"formulas":formulas if formulas is not None else {"dsUpdated":[],"dsDeleted":[],"card":[]},
      "annotations":{"new":[],"modified":[],"deleted":[]},"conditionalFormats":cf or {"card":[],"datasource":[]},"controls":[],
      "segments":{"active":[],"create":[],"update":[],"delete":[]},
      "charts":{"main":{"component":"main","chartType":ctype,"overrides":overrides or {},"goal":None}},
      "dynamicTitle":{"text":[{"text":title,"type":"TEXT"}]},"dynamicDescription":{"text":([{"text":desc,"type":"TEXT"}] if desc else []),"displayOnCardDetails":True},
      "chartVersion":"12","inputTable":False,"noDateRange":True,"title":title,"description":desc or ""}
JS_SAVE="""async([body,pageId])=>{const r=await fetch('/api/content/v3/cards/kpi?pageId='+pageId,{method:'PUT',headers:{'content-type':'application/json'},body:JSON.stringify(body)});const t=await r.text();let id=null;try{id=JSON.parse(t).id}catch(e){}return [r.status,id,t.slice(0,300)]}"""
JS_PREVIEW="""async([defn,ds])=>{const r=await fetch('/api/content/v3/cards/kpi/render/preview?parts=graph,annotations,summary',{method:'PUT',headers:{'content-type':'application/json'},body:JSON.stringify({definition:defn,dataProvider:{dataSourceId:ds},chartRequest:{width:960,height:400,console:false,queryOverrides:{functionOverrides:{}}}})});const t=await r.text();return [r.status,t.slice(0,6000)]}"""
def to_preview(d):
    p=json.loads(json.dumps(d))
    p["formulas"]=d["formulas"]["card"] if isinstance(d["formulas"],dict) else d["formulas"]
    p["annotations"]=[]; p["conditionalFormats"]=[]; p["slicers"]=[]
    p["segments"]={"active":[],"definitions":[]}; p["allowTableDrill"]=True; p["noDateRange"]=True
    return p
