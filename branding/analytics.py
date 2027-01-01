"""Local analytics; only aggregate counts may leave the local trust boundary."""
import csv,io,datetime,re,json
METRICS={"impressions","engagements","followers","new_followers","stars","forks","open_issues"}
def parse(raw,kind):
    if len(raw)>2_000_000: raise ValueError("file too large")
    if kind=="csv":
        rows=csv.DictReader(io.StringIO(raw.decode("utf-8-sig")))
    elif kind=="xlsx":
        from openpyxl import load_workbook
        import zipfile
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            if sum(x.file_size for x in z.infolist())>20_000_000: raise ValueError("expanded workbook too large")
        w=load_workbook(io.BytesIO(raw),read_only=True,data_only=True)
        sheet=w.active
        it=sheet.values
        headers=next(it,())
        if {"date","metric","value"}.issubset(headers):
            rows=(dict(zip(headers,r)) for r in it)
        else:
            from branding.analytics_report import native_rows
            rows=native_rows(w)
    else: raise ValueError("unsupported format")
    out=[]
    for r in rows:
        if len(out)>=10000: raise ValueError("too many rows")
        day=r["date"]
        if isinstance(day,datetime.datetime):day=day.date()
        day=datetime.date.fromisoformat(str(day))
        metric=r["metric"]
        if metric not in METRICS:raise ValueError("unknown metric")
        v=str(r["value"])
        if not re.fullmatch(r"[0-9]{1,15}",v):raise ValueError("invalid count")
        subject=str(r.get("subject") or "account")
        topic=str(r.get("topic") or "")
        if len(subject)>200 or len(topic)>100:raise ValueError("field too long")
        out.append((day,"linkedin",subject,metric,int(v),topic))
    if not out:raise ValueError("empty import")
    return out
def persist(c,rows):
    for row in rows:
        c.execute("INSERT INTO brand_metrics(day,platform,subject,metric,value,topic) VALUES(%s,%s,%s,%s,%s,%s) ON CONFLICT(day,platform,subject,metric) DO UPDATE SET value=excluded.value,topic=excluded.topic",row)
def github():
    from branding.opportunities import fetch
    day=datetime.datetime.now(datetime.timezone.utc).date()
    rows=[]
    for repo in ("AgentFabricAI","AgentTracer","ZeroTrustOnDevice","BrandingAgent"):
        d=fetch("https://api.github.com/repos/akkhil0024/"+repo)
        for metric,key in (("stars","stargazers_count"),("forks","forks_count"),("open_issues","open_issues_count")):
            rows.append((day,"github",repo,metric,int(d[key]),""))
    return rows
def summary(c):
    return c.execute("SELECT day,platform,metric,sum(value) FROM brand_metrics WHERE subject='account' OR platform='github' GROUP BY day,platform,metric ORDER BY day DESC LIMIT 365").fetchall()
def recommendation_sources(c):
    # Private LinkedIn and lead data never sent to the public-only gateway.
    rows=c.execute("SELECT metric,sum(value) FROM brand_metrics WHERE platform='github' AND day=(SELECT max(day) FROM brand_metrics WHERE platform='github') GROUP BY metric").fetchall()
    if not rows:raise ValueError("collect public GitHub metrics first")
    return [{"id":"github-public-metrics","classification":"public","text":json.dumps({k:int(v) for k,v in rows})+"; suggest next week's content experiments; no causal claims."}]
