"""Read-only, fixed-host public evidence collectors."""
import json, re, csv, xml.etree.ElementTree as ET
from urllib.request import urlopen
from urllib.parse import urlencode
def read(url):
    with urlopen(url,timeout=20) as r:
        data=r.read(200001)
    if len(data)>200000: raise ValueError("source too large")
    return data
def github(repo,sha,path):
    if repo not in {"akkhil0024/AgentFabricAI","akkhil0024/ZeroTrustOnDevice","akkhil0024/AgentTracer"} or not re.fullmatch("[a-f0-9]{40}",sha) or not re.fullmatch(r"[a-zA-Z0-9_./-]+",path) or ".." in path.split("/") or path.startswith("/") or path.split("/")[-1].startswith("."):
        raise ValueError("repository or path not allowed")
    url=f"https://raw.githubusercontent.com/{repo}/{sha}/{path}"
    return {"id":"github:"+repo+":"+sha+":"+path,"classification":"public","url":url,"text":read(url).decode()[:8000]}
def arxiv(query):
    url="https://export.arxiv.org/api/query?"+urlencode({"search_query":query,"max_results":5,"sortBy":"submittedDate","sortOrder":"descending"})
    root=ET.fromstring(read(url));ns={"a":"http://www.w3.org/2005/Atom"}
    return [{"id":e.findtext("a:id",namespaces=ns),"classification":"public","text":e.findtext("a:title",namespaces=ns)+"\n"+e.findtext("a:summary",namespaces=ns)} for e in root.findall("a:entry",ns)]
def analytics_csv(path):
    with open(path,newline="",encoding="utf-8-sig") as f:
        rows=list(csv.DictReader(f))
    return {"id":"approved-analytics","classification":"public","text":json.dumps(rows[:100])}
