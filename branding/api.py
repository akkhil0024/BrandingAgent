import os,secrets,json,hashlib,uuid
import psycopg
from fastapi import FastAPI,Depends,HTTPException
from fastapi.security import HTTPBearer
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel,Field
from branding.review_pg import review
from branding.agents import AGENTS
from branding.schedule import SCHEDULES
from branding.content import content_key
app=FastAPI(title="Brand Command Center")
def auth(credentials=Depends(HTTPBearer())):
    key=os.environ.get("BRAND_ADMIN_TOKEN","")
    if len(key)<32 or not secrets.compare_digest(credentials.credentials,key): raise HTTPException(403,"Forbidden")
def query(sql,args=()):
    with psycopg.connect(os.environ["BRAND_DATABASE_URL"]) as c:
        return c.execute(sql,args).fetchall()
@app.get("/api/overview",dependencies=[Depends(auth)])
def overview():
    return {"drafts":query("SELECT id,state,payload::jsonb->>'task' FROM brand_drafts ORDER BY id DESC LIMIT 100"),"cost":query("SELECT task,sum(reserved),count(*),sum(actual_micro_usd),count(actual_micro_usd) FROM brand_runs GROUP BY task"),"schedules":SCHEDULES,"schedule_status":"configured, not live status","audit":query("SELECT seq,action,target,created_at FROM brand_audit ORDER BY seq DESC LIMIT 100")}
@app.get("/api/research",dependencies=[Depends(auth)])
def research():
    return query("SELECT id,url,body,collected_at FROM brand_knowledge ORDER BY collected_at DESC LIMIT 50")
@app.get("/api/drafts/{id}",dependencies=[Depends(auth)])
def draft(id:str):
    try:return review(id)
    except ValueError:raise HTTPException(404,"Draft unavailable")
class Decision(BaseModel):
    hash:str
    decision:str
@app.post("/api/drafts/{id}/review",dependencies=[Depends(auth)])
def decide(id:str,body:Decision):
    if body.decision not in ("approved","rejected"):raise HTTPException(400,"Invalid decision")
    try:return review(id,body.decision,body.hash)
    except (ValueError,psycopg.IntegrityError):raise HTTPException(409,"Review conflict")
class Edit(BaseModel):
    hash:str
    title:str=Field(min_length=1,max_length=300)
    body:str=Field(min_length=1,max_length=20000)
@app.put("/api/drafts/{id}",dependencies=[Depends(auth)])
def edit(id:str,body:Edit):
    with psycopg.connect(os.environ["BRAND_DATABASE_URL"]) as c:
        row=c.execute("SELECT payload,hash,state FROM brand_drafts WHERE id=%s FOR UPDATE",(id,)).fetchone()
        if not row or row[2]!="pending" or row[1]!=body.hash or hashlib.sha256(row[0].encode()).hexdigest()!=row[1]:raise HTTPException(409,"Edit conflict")
        p=json.loads(row[0]);p["draft"].update(title=body.title,body=body.body)
        raw=json.dumps(p,sort_keys=True);h=hashlib.sha256(raw.encode()).hexdigest()
        c.execute("SELECT pg_advisory_xact_lock(84203)")
        key=content_key(p["draft"])
        if c.execute("SELECT 1 FROM brand_content_keys WHERE task=%s AND digest=%s AND draft_id<>%s",(p["task"],key,id)).fetchone():raise HTTPException(409,"Duplicate content")
        c.execute("DELETE FROM brand_content_keys WHERE draft_id=%s",(id,))
        c.execute("INSERT INTO brand_content_keys VALUES(%s,%s,%s)",(p["task"],key,id))
        c.execute("UPDATE brand_drafts SET payload=%s,hash=%s WHERE id=%s",(raw,h,id))
        c.execute("INSERT INTO brand_audit(action,target) VALUES('edited',%s)",(id,))
    return {"hash":h}
@app.get("/api/drafts/{id}/export",response_class=PlainTextResponse,dependencies=[Depends(auth)])
def export(id:str):
    try:return review(id,"export")
    except ValueError:raise HTTPException(409,"Approval required")
@app.post("/api/run/{task}",dependencies=[Depends(auth)])
async def run(task:str):
    if task not in AGENTS:raise HTTPException(400,"Unknown task")
    from temporalio.client import Client
    client=await __import__("branding.temporal_connection",fromlist=["connect"]).connect()
    id="manual-"+str(uuid.uuid4())
    await client.start_workflow("BrandWorkflow",task,id=id,task_queue="branding")
    query_insert(id)
    return {"id":id}
def query_insert(id):
    with psycopg.connect(os.environ["BRAND_DATABASE_URL"]) as c:c.execute("INSERT INTO brand_audit(action,target) VALUES('run_requested',%s)",(id,))

@app.get("/api/opportunities",dependencies=[Depends(auth)])
def opportunities():
    return query("SELECT id,kind,payload,seen_at FROM brand_opportunities ORDER BY seen_at DESC LIMIT 100")

from fastapi import Request
from branding.analytics import parse,persist,github,summary
@app.post("/api/analytics/import/{kind}",dependencies=[Depends(auth)])
async def import_metrics(kind:str,request:Request):
    raw=bytearray()
    async for chunk in request.stream():
        raw.extend(chunk)
        if len(raw)>2000000:raise HTTPException(413,"File too large")
    try:rows=parse(bytes(raw),kind)
    except (ValueError,KeyError,TypeError,UnicodeError):raise HTTPException(400,"Invalid normalized analytics file")
    with psycopg.connect(os.environ["BRAND_DATABASE_URL"]) as c:persist(c,rows)
    return {"rows":len(rows)}
@app.post("/api/analytics/github",dependencies=[Depends(auth)])
def collect_github():
    rows=github()
    with psycopg.connect(os.environ["BRAND_DATABASE_URL"]) as c:persist(c,rows)
    return {"rows":len(rows)}
@app.get("/api/analytics",dependencies=[Depends(auth)])
def analytics():
    with psycopg.connect(os.environ["BRAND_DATABASE_URL"]) as c:
        return {"series":summary(c),"topics":c.execute("SELECT topic,metric,sum(value) FROM brand_metrics WHERE platform='linkedin' AND subject<>'account' AND metric IN ('impressions','engagements') AND topic<>'' GROUP BY topic,metric").fetchall(),"outcomes":c.execute("SELECT id,kind,label,status,updated_at FROM brand_outcomes ORDER BY updated_at DESC LIMIT 100").fetchall()}
class Outcome(BaseModel):
    kind:str
    label:str=Field(min_length=1,max_length=200)
    status:str=Field(min_length=1,max_length=80)
    id:uuid.UUID|None=None
@app.post("/api/analytics/outcomes",dependencies=[Depends(auth)])
def outcome(body:Outcome):
    if body.kind not in ("recruiter","consulting","conference"):raise HTTPException(400,"Invalid kind")
    id=body.id or uuid.uuid4()
    with psycopg.connect(os.environ["BRAND_DATABASE_URL"]) as c:
        c.execute("INSERT INTO brand_outcomes(id,kind,label,status) VALUES(%s,%s,%s,%s) ON CONFLICT(id) DO UPDATE SET kind=excluded.kind,label=excluded.label,status=excluded.status,updated_at=now()",(id,body.kind,body.label,body.status))
    return {"id":id}

@app.get("/api/analytics/report",dependencies=[Depends(auth)])
def analytics_report():
    from branding.analytics_report import report,local_recommendations
    with psycopg.connect(os.environ["BRAND_DATABASE_URL"]) as c:
        rows=c.execute("SELECT day,metric,value FROM brand_metrics WHERE platform='linkedin' AND subject='account' AND metric IN ('impressions','engagements','followers','new_followers')").fetchall()
        periods=report(rows)
        return {"periods":periods,"recommendations":local_recommendations(periods),"funnels":c.execute("SELECT kind,status,count(*) FROM brand_outcomes GROUP BY kind,status ORDER BY kind,status").fetchall()}

@app.get("/api/analytics/conversions",dependencies=[Depends(auth)])
def historical_conversions():
    from branding.outcome_history import conversions
    return conversions(query("SELECT outcome_id,kind,status FROM brand_outcome_history ORDER BY seq"))

from branding.publishing import authorize,medium_export,enabled
from branding.publication_security import transition
from branding.oauth_store import start,callback,disconnect
class PublishApproval(BaseModel):
    draft_id:str
    hash:str
    account:str
    confirm:bool
@app.post("/api/publications/approve",dependencies=[Depends(auth)])
def publication_approve(body:PublishApproval):
    if not body.confirm:raise HTTPException(400,"Explicit confirmation required")
    try:return authorize(body.draft_id,body.hash,body.account)
    except (ValueError,psycopg.IntegrityError):raise HTTPException(409,"Publication approval denied")
@app.get("/api/publications",dependencies=[Depends(auth)])
def publications():
    return {"enabled":enabled(),"rows":query("SELECT id,draft_id,account,state,expires_at,external_id FROM brand_publications ORDER BY created_at DESC LIMIT 100")}
class PublicationAction(BaseModel):
    action:str
    reference:str|None=None
@app.post("/api/publications/{id}/transition",dependencies=[Depends(auth)])
def publication_transition(id:uuid.UUID,body:PublicationAction):
    try:return {"state":transition(id,body.action,body.reference)}
    except ValueError:raise HTTPException(409,"Invalid transition")
@app.post("/api/oauth/linkedin/start",dependencies=[Depends(auth)])
def oauth_start():return {"url":start()}
@app.get("/api/oauth/linkedin/callback",response_class=PlainTextResponse)
def oauth_callback(code:str,state:str):
    try:callback(code,state)
    except Exception:raise HTTPException(400,"OAuth connection failed") from None
    return "Account connected. Close this window."
@app.post("/api/oauth/linkedin/disconnect",dependencies=[Depends(auth)])
def oauth_disconnect():
    disconnect(os.environ["BRAND_LINKEDIN_AUTHOR"])
    return {"disconnected":True}
@app.get("/api/drafts/{id}/medium/{format}",response_class=PlainTextResponse,dependencies=[Depends(auth)])
def export_medium(id:str,format:str,hash:str):
    try:return medium_export(id,hash,format)
    except ValueError:raise HTTPException(409,"Export denied")

@app.get("/health/live")
def live():return {"status":"ok"}
@app.get("/health/ready")
def ready():
    try:
        with psycopg.connect(os.environ["BRAND_DATABASE_URL"],connect_timeout=3) as c:
            c.execute("SELECT 1 FROM brand_publications LIMIT 1")
            c.execute("SELECT 1 FROM brand_oauth_tokens LIMIT 1")
    except Exception:raise HTTPException(503,"Database unavailable") from None
    return {"status":"ready"}

@app.get("/metrics",include_in_schema=False)
def metrics():
    from prometheus_client import generate_latest,CONTENT_TYPE_LATEST
    from fastapi.responses import Response
    from branding.observability import BUDGET
    with psycopg.connect(os.environ["BRAND_DATABASE_URL"]) as c:
        for period,key in (("day","DAILY_MICRO_USD"),("month","MONTHLY_MICRO_USD")):
            limit=int(os.getenv(key,"0"))
            if limit>0:
                used=c.execute("SELECT COALESCE(sum(COALESCE(actual_micro_usd,reserved)),0) FROM brand_runs WHERE created_at >= date_trunc(%s,now() AT TIME ZONE 'UTC') AT TIME ZONE 'UTC'",(period,)).fetchone()[0]
                BUDGET.labels(period).set(float(used)/limit)
    return Response(generate_latest(),media_type=CONTENT_TYPE_LATEST)
