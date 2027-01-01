import os,json,hashlib,re
from pathlib import Path
from urllib.request import Request,build_opener,HTTPRedirectHandler
class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):return None
import psycopg
from temporalio import activity,workflow
from temporalio.common import RetryPolicy
from datetime import timedelta

@activity.defn
def generate_draft(task: str) -> str:
    from branding.observability import execution,provenance
    from branding.agents import AGENTS
    if task not in AGENTS:raise ValueError('unknown task')
    with execution(task),provenance(task):return _generate_draft(task)

def _generate_draft(task: str) -> str:
    from branding.agents import AGENTS
    if task not in AGENTS: raise ValueError("unknown task")
    run_id=activity.info().workflow_id
    if task=="analytics" and os.getenv("BRAND_ANALYTICS")=="1":
        from branding.analytics import recommendation_sources
        with psycopg.connect(os.environ["BRAND_DATABASE_URL"]) as c: sources=recommendation_sources(c)
    elif os.getenv("BRAND_OPPORTUNITIES")=="1" and task in ("networking","conference"):
        from branding.opportunities import collect
        sources=collect(task)
    elif task=="linkedin":
        from branding.content import research_sources
        with psycopg.connect(os.environ["BRAND_DATABASE_URL"]) as c: sources=research_sources(c)
    elif os.getenv("BRAND_AUTODISCOVER")=="1" and task in ("research","github-medium"):
        from branding.intelligence import collect
        sources=collect(task)
    else:
        sources=json.loads((Path(os.environ["BRAND_SOURCE_DIR"])/(task+".json")).read_text())
    if not isinstance(sources,list) or not 1<=len(sources)<=10: raise ValueError("invalid evidence")
    ids=set()
    for s in sources:
        if set(s)!={"id","classification","text"} or s["classification"]!="public" or not re.fullmatch(r"[a-zA-Z0-9_.:-]{1,100}",s["id"]) or s["id"] in ids: raise ValueError("invalid public evidence")
        ids.add(s["id"])
    body=json.dumps({"task":task,"sources":sources},ensure_ascii=True)
    if len(body)>4000 or re.search(r"sk-or-v1-|ghp_|-----BEGIN .*PRIVATE KEY",body,re.I): raise ValueError("unsafe evidence")
    tier=AGENTS[task][1]
    amount=int(os.environ[tier.upper()+"_RESERVE_MICRO_USD"])
    with psycopg.connect(os.environ["BRAND_DATABASE_URL"]) as c:
        c.execute("SELECT pg_advisory_xact_lock(84201)")
        existing=c.execute("SELECT state FROM brand_runs WHERE id=%s",(run_id,)).fetchone()
        if existing:
            if existing[0]=="completed": return run_id
            raise ValueError("previous attempt unresolved; manual reconciliation required")
        for period,env in (("day","DAILY_MICRO_USD"),("month","MONTHLY_MICRO_USD")):
            used=c.execute("SELECT COALESCE(sum(COALESCE(actual_micro_usd,reserved)),0) FROM brand_runs WHERE created_at >= date_trunc(%s,now() AT TIME ZONE 'UTC') AT TIME ZONE 'UTC'",(period,)).fetchone()[0]
            if amount<=0 or used+amount>int(os.environ[env]): raise ValueError("budget exceeded")
        c.execute("INSERT INTO brand_runs(id,task,reserved,state) VALUES(%s,%s,%s,'reserved')",(run_id,task,amount))
    # Token is injected by operator; never stored in workflow history.
    base=os.environ["AGENTFABRIC_URL"].rstrip("/")
    if not base.startswith("https://"): raise ValueError("HTTPS required")
    req=Request(base+"/runtime/agents/brand/run",data=body.encode(),headers={"Authorization":"Bearer "+os.environ["AGENTFABRIC_TOKEN"],"Content-Type":"application/json"})
    with build_opener(NoRedirect()).open(req,timeout=90) as r:
        raw=r.read(1000001)
        if len(raw)>1000000:raise ValueError('gateway response too large')
        result=json.loads(raw)
    if result["status"]!="completed" or result["delegated_agent"]!="brand-"+task: raise ValueError("unexpected delegation")
    draft=json.loads(result["response"])
    if set(draft)!={"title","body","source_ids"} or not all(isinstance(draft[k],str) and draft[k].strip() for k in ("title","body")) or not isinstance(draft["source_ids"],list) or not draft["source_ids"] or not all(isinstance(x,str) and x in ids for x in draft["source_ids"]): raise ValueError("invalid draft")
    payload=json.dumps({"task":task,"draft":draft,"sources":sources,"request_id":result["request_id"]},sort_keys=True)
    with psycopg.connect(os.environ["BRAND_DATABASE_URL"]) as c:
        from branding.content import content_key
        c.execute("SELECT pg_advisory_xact_lock(84203)")
        key=content_key(draft)
        if c.execute("SELECT 1 FROM brand_content_keys WHERE task=%s AND digest=%s",(task,key)).fetchone():
            raise ValueError("duplicate generated content")
        c.execute("INSERT INTO brand_drafts VALUES(%s,%s,%s,'pending')",(run_id,payload,hashlib.sha256(payload.encode()).hexdigest()))
        c.execute("INSERT INTO brand_content_keys VALUES(%s,%s,%s)",(task,key,run_id))
        c.execute("INSERT INTO brand_audit(action,target) VALUES('draft_created',%s)",(run_id,))
        c.execute("UPDATE brand_runs SET state='completed' WHERE id=%s",(run_id,))
    return run_id

@workflow.defn
class BrandWorkflow:
    @workflow.run
    async def run(self,task: str) -> str:
        return await workflow.execute_activity("generate_draft",task,start_to_close_timeout=timedelta(minutes=3),retry_policy=RetryPolicy(maximum_attempts=1))
