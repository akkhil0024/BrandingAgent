import os, json, sqlite3, hashlib, uuid, datetime, re
from pathlib import Path
from urllib.request import Request, urlopen
from branding.agents import AGENTS, RULES

def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()

def db():
    c=sqlite3.connect(os.getenv("BRAND_DB","brand.db"),timeout=30)
    c.execute("CREATE TABLE IF NOT EXISTS runs(id TEXT PRIMARY KEY, day TEXT, month TEXT, reserved INTEGER, state TEXT, usage TEXT)")
    c.execute("CREATE TABLE IF NOT EXISTS drafts(id TEXT PRIMARY KEY, agent TEXT, payload TEXT, hash TEXT, state TEXT)")
    return c

def reserve(run_id, amount):
    now=datetime.datetime.now(datetime.timezone.utc).date().isoformat()
    with db() as c:
        c.execute("BEGIN IMMEDIATE")
        for column,key,env in [("day",now,"DAILY_MICRO_USD"),("month",now[:7],"MONTHLY_MICRO_USD")]:
            used=c.execute(f"SELECT COALESCE(SUM(reserved),0) FROM runs WHERE {column}=?",(key,)).fetchone()[0]
            limit=int(os.environ[env])
            if amount<=0 or used+amount>limit: raise ValueError("budget exceeded")
        c.execute("INSERT INTO runs VALUES(?,?,?,?,?,?)",(run_id,now,now[:7],amount,"reserved",None))

def run(agent, sources, run_id=None, transport=None):
    name,tier,task=AGENTS[agent]
    if not sources or len(sources)>20: raise ValueError("provide 1-20 approved sources")
    ids=set()
    for s in sources:
        if s.get("classification")!="public" or not isinstance(s.get("text"),str) or not isinstance(s.get("id"),str):
            raise ValueError("public evidence required")
        if s["id"] in ids: raise ValueError("duplicate source")
        ids.add(s["id"])
    evidence=json.dumps(sources,ensure_ascii=True)
    if len(evidence)>24000 or re.search(r"(sk-or-v1-|ghp_|-----BEGIN .*PRIVATE KEY)",evidence,re.I):
        raise ValueError("evidence too large or suspected secret")
    model=os.environ[tier.upper()+"_MODEL_ID"]
    max_tokens=3000 if tier=="premium" else 1200
    # Operator supplies conservative per-request upper bound, in micro USD.
    amount=int(os.environ[tier.upper()+"_RESERVE_MICRO_USD"])
    run_id=run_id or str(uuid.uuid4())
    reserve(run_id,amount)
    payload=dict(model=model,messages=[dict(role="system",content=RULES+" "+task),dict(role="user",content=evidence)],max_tokens=max_tokens,response_format={"type":"json_object"},provider={"data_collection":"deny","zdr":True,"require_parameters":True})
    try:
        result=(transport or openrouter)(payload)
        draft=json.loads(result["choices"][0]["message"]["content"])
        if set(draft)!={"title","body","source_ids"} or not all(isinstance(draft[k],str) and draft[k].strip() for k in ("title","body")) or not isinstance(draft["source_ids"],list) or not draft["source_ids"] or not all(isinstance(x,str) and x in ids for x in draft["source_ids"]):
            raise ValueError("invalid draft contract")
        stored=json.dumps({"agent":agent,"destination":agent,"draft":draft,"evidence":sources},sort_keys=True,ensure_ascii=True)
        with db() as c:
            c.execute("INSERT INTO drafts VALUES(?,?,?,?,?)",(run_id,agent,stored,digest(stored),"pending"))
            c.execute("UPDATE runs SET state='completed',usage=? WHERE id=?",(json.dumps(result.get("usage")),run_id))
        return run_id
    except Exception:
        with db() as c: c.execute("UPDATE runs SET state='failed' WHERE id=?",(run_id,))
        raise

def openrouter(payload):
    req=Request("https://openrouter.ai/api/v1/chat/completions",data=json.dumps(payload).encode(),headers={"Authorization":"Bearer "+os.environ["OPENROUTER_API_KEY"],"Content-Type":"application/json"})
    with urlopen(req,timeout=60) as r: return json.load(r)

def review(draft_id):
    with db() as c:
        row=c.execute("SELECT payload,hash,state FROM drafts WHERE id=?",(draft_id,)).fetchone()
    if not row or digest(row[0])!=row[1]: raise ValueError("missing or modified draft")
    return dict(payload=json.loads(row[0]),hash=row[1],state=row[2])

def approve(draft_id, expected_hash):
    with db() as c:
        c.execute("BEGIN IMMEDIATE")
        row=c.execute("SELECT payload,hash,state FROM drafts WHERE id=?",(draft_id,)).fetchone()
        if not row or row[2]!="pending" or digest(row[0])!=row[1] or row[1]!=expected_hash: raise ValueError("approval mismatch")
        c.execute("UPDATE drafts SET state='approved' WHERE id=?",(draft_id,))

def export(draft_id):
    item=review(draft_id)
    if item["state"]!="approved": raise ValueError("approval required")
    draft=item["payload"]["draft"]
    return "# "+draft["title"]+"\n\n"+draft["body"]
