"""Public discovery; no credentials sent to source sites."""
import hashlib,json,re,os
from urllib.request import urlopen
from urllib.parse import urlencode
import xml.etree.ElementTree as ET
import psycopg

REPOS=("AgentFabricAI","AgentTracer","ZeroTrustOnDevice")
def read(url):
    with urlopen(url,timeout=20) as r:
        data=r.read(500001)
    if len(data)>500000: raise ValueError("source too large")
    return data

def research():
    url="https://export.arxiv.org/api/query?"+urlencode({"search_query":"all:agentic OR all:ExecuTorch OR all:LLM security","max_results":8,"sortBy":"submittedDate","sortOrder":"descending"})
    ns={"a":"http://www.w3.org/2005/Atom"}
    for e in ET.fromstring(read(url)).findall("a:entry",ns):
        yield e.findtext("a:id",namespaces=ns),e.findtext("a:title",namespaces=ns)+"\n"+e.findtext("a:summary",namespaces=ns)

def repositories():
    for repo in REPOS:
        base="https://api.github.com/repos/akkhil0024/"+repo
        commits=json.loads(read(base+"/commits?per_page=2"))
        for item in commits:
            sha=item["sha"]
            if not re.fullmatch("[a-f0-9]{40}",sha): continue
            detail=json.loads(read(base+"/commits/"+sha))
            text="Commit "+sha+"\n"+detail["commit"]["message"]+"\n"
            for f in detail.get("files",[])[:8]:
                if re.search(r"secret|credential|\.env|\.pem|\.key",f["filename"],re.I): continue
                text+=f["filename"]+"\n"+f.get("patch","")[:600]+"\n"
            yield "https://github.com/akkhil0024/"+repo+"/commit/"+sha,text

def safe(text):
    return not re.search(r"sk-or-v1-|ghp_|github_pat_|-----BEGIN .*PRIVATE KEY|ignore (all )?(previous|prior) instructions",text,re.I)

def collect(task):
    from sentence_transformers import SentenceTransformer
    # Operator provisions a pinned local model directory; no remote model loading.
    model=SentenceTransformer(os.environ["BRAND_EMBEDDING_DIR"],local_files_only=True,trust_remote_code=False)
    rows=research() if task in ("research","linkedin") else repositories()
    selected=[]
    with psycopg.connect(os.environ["BRAND_DATABASE_URL"]) as c:
        c.execute("SELECT pg_advisory_xact_lock(84202)")
        for url,body in rows:
            if not safe(body): continue
            body=body[:850]
            h=hashlib.sha256(body.encode()).hexdigest()
            vec=model.encode(body,normalize_embeddings=True).tolist()
            if len(vec)!=384: raise ValueError("embedding dimension mismatch")
            v=json.dumps(vec)
            existing=c.execute("SELECT id,url,body FROM brand_knowledge WHERE hash=%s OR embedding <=> %s::vector < 0.08 ORDER BY embedding <=> %s::vector LIMIT 1",(h,v,v)).fetchone()
            if existing:
                sid,url,body=existing
            else:
                sid=h[:32]
                c.execute("INSERT INTO brand_knowledge(id,url,body,hash,embedding) VALUES(%s,%s,%s,%s,%s::vector)",(sid,url,body,h,v))
            if sid not in {s["id"] for s in selected}:
                selected.append({"id":sid,"classification":"public","text":url+"\n"+body})
            if len(selected)>=2: break
    if not selected: raise ValueError("no safe public evidence")
    return selected
