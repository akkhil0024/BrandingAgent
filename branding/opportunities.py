"""Read-only public opportunity discovery. Never contacts people or submits CFPs."""
import os,json,hashlib,re
from urllib.request import Request,urlopen
from urllib.parse import urlsplit
import psycopg
TOPICS=("agentic","agent","mcp","pytorch","executorch","inference","security","governance","llm")
REPOS=("pytorch/executorch","vllm-project/vllm","kube-armor/KubeArmor","modelcontextprotocol/python-sdk")
def fetch(url):
    u=urlsplit(url)
    if u.scheme!="https" or u.hostname not in ("api.github.com","api.sessionize.com") or u.username or u.password: raise ValueError("unapproved source")
    with urlopen(Request(url,headers={"Accept":"application/json","User-Agent":"BrandingAgent"}),timeout=15) as r:
        if r.geturl()!=url: raise ValueError("unexpected redirect")
        raw=r.read(1000001)
    if len(raw)>1000000: raise ValueError("oversized response")
    return json.loads(raw)
def rank(text):
    return sum(bool(re.search(r"\b"+re.escape(t)+r"\b",text,re.I)) for t in TOPICS)
def networking():
    for repo in REPOS:
        for item in fetch("https://api.github.com/repos/"+repo+"/issues?state=open&per_page=10"):
            if "pull_request" in item: continue
            title=item.get("title","")
            if rank(title)==0: continue
            yield {"kind":"networking","url":item["html_url"],"title":title,"detail":"Public issue in "+repo+"; review before contributing. No outreach sent.","score":rank(title)}
def conferences():
    # Operator supplies official Sessionize event API IDs; this is not a global CFP search.
    for event in json.loads(os.getenv("BRAND_SESSIONIZE_EVENTS","[]")):
        key=event["id"]
        if not re.fullmatch(r"[A-Za-z0-9]{4,32}",key): raise ValueError("invalid event ID")
        url="https://api.sessionize.com/v2/"+key+"/view/Sessions"
        data=fetch(url)
        if not isinstance(data,list): continue
        titles=[s.get("title","") for g in data if isinstance(g,dict) for s in g.get("sessions",[]) if isinstance(s,dict)]
        title=event["name"]
        yield {"kind":"conference","url":url,"title":title,"detail":"Published session topics: "+ "; ".join(titles[:10])[:600]+". CFP status, deadline and travel support UNKNOWN; verify official organizer page.","score":rank(title+" "+" ".join(titles))}
def collect(task):
    items=sorted(networking() if task=="networking" else conferences(),key=lambda x:x["score"],reverse=True)[:5]
    sources=[]
    with psycopg.connect(os.environ["BRAND_DATABASE_URL"]) as c:
        for item in items:
            raw=json.dumps(item,sort_keys=True)
            if re.search(r"ghp_|sk-or-v1-|ignore (all )?(previous|prior) instructions",raw,re.I):continue
            key=hashlib.sha256((item["kind"]+item["url"]).encode()).hexdigest()[:32]
            c.execute("INSERT INTO brand_opportunities(id,kind,payload) VALUES(%s,%s,%s::jsonb) ON CONFLICT(id) DO UPDATE SET payload=excluded.payload,seen_at=now()",(key,item["kind"],raw))
            sources.append({"id":key,"classification":"public","text":raw[:700]})
    if not sources:raise ValueError("no verified source candidates")
    return sources
