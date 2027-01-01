"""Operator-only publishing service. Never invoked by agent workflows."""
import os,json,hashlib,hmac,time,uuid,re,html
from datetime import datetime,timezone
import psycopg
import httpx
def digest(text):return hashlib.sha256(text.encode()).hexdigest()
def canonical(data):return json.dumps(data,sort_keys=True,separators=(",",":"),ensure_ascii=False)
def sign(data):
    key=os.environ.get("BRAND_PUBLISH_SIGNING_KEY","")
    if len(key.encode())<32:raise ValueError("signing key unavailable")
    return hmac.new(key.encode(),canonical(data).encode(),hashlib.sha256).hexdigest()
def verify(data,signature):
    if not hmac.compare_digest(sign(data),signature) or data["expires"]<=int(time.time()):raise ValueError("invalid or expired approval")
def enabled():
    return os.getenv("BRAND_LIVE_PUBLISH")=="1" and os.getenv("BRAND_PUBLISH_KILL_SWITCH","1")=="0"
def approved(c,id,expected):
    row=c.execute("SELECT d.payload,d.hash FROM brand_drafts d JOIN brand_reviews r ON r.id=d.id AND r.hash=d.hash WHERE d.id=%s AND d.state='approved' AND r.decision='approved' FOR UPDATE OF d",(id,)).fetchone()
    if not row or row[1]!=expected or digest(row[0])!=expected:raise ValueError("approved draft mismatch")
    return json.loads(row[0])
def authorize(id,expected,account):
    if not re.fullmatch(r"urn:li:person:[A-Za-z0-9_-]+",account):raise ValueError("invalid member account")
    if account!=os.getenv("BRAND_LINKEDIN_AUTHOR"):raise ValueError("account not configured")
    with psycopg.connect(os.environ["BRAND_DATABASE_URL"]) as c:
        p=approved(c,id,expected)
        if p["task"]!="linkedin":raise ValueError("wrong destination")
        body=p["draft"]["body"]
        from branding.publication_security import confidentiality
        confidentiality(body)
        if not 1<=len(body)<=3000:raise ValueError("invalid post length")
        data={"id":str(uuid.uuid4()),"draft":id,"hash":expected,"account":account,"body_hash":digest(body),"destination":"linkedin","action":"publish","expires":int(time.time())+600}
        signature=sign(data)
        c.execute("INSERT INTO brand_publications(id,draft_id,draft_hash,account,body_hash,approval,state,expires_at) VALUES(%s,%s,%s,%s,%s,%s,'approved',%s)",(data["id"],id,expected,account,data["body_hash"],signature,datetime.fromtimestamp(data["expires"],timezone.utc)))
        c.execute("INSERT INTO brand_audit(action,target) VALUES('publication_approved',%s)",(data["id"],))
    return data
def send_linkedin(body,account,token,client):
    if not enabled():raise ValueError("publishing disabled")
    version=os.environ.get("BRAND_LINKEDIN_VERSION","")
    if not re.fullmatch(r"20[0-9]{2}(0[1-9]|1[0-2])",version):raise ValueError("API version required")
    r=client.post("https://api.linkedin.com/rest/posts",headers={"Authorization":"Bearer "+token,"LinkedIn-Version":version,"X-Restli-Protocol-Version":"2.0.0"},json={"author":account,"commentary":body,"visibility":"PUBLIC","distribution":{"feedDistribution":"MAIN_FEED","targetEntities":[],"thirdPartyDistributionChannels":[]},"lifecycleState":"PUBLISHED","isReshareDisabledByAuthor":False})
    if r.status_code!=201 or not r.headers.get("x-restli-id"):raise RuntimeError("publication outcome requires reconciliation")
    return r.headers["x-restli-id"]
def publish(id,client=None):
    if not enabled():raise ValueError("publishing disabled")
    from branding.oauth_store import token_for
    token=token_for(os.environ["BRAND_LINKEDIN_AUTHOR"])
    with psycopg.connect(os.environ["BRAND_DATABASE_URL"]) as c:
        row=c.execute("SELECT draft_id,draft_hash,account,body_hash,approval,state,expires_at,external_id FROM brand_publications WHERE id=%s FOR UPDATE",(id,)).fetchone()
        if not row:raise ValueError("unknown publication")
        draft,h,account,bh,sig,state,expiry,external=row
        if state=="published":return external
        if state!="approved":raise ValueError("publication already attempted; reconcile manually")
        data={"id":str(uuid.UUID(str(id))),"draft":draft,"hash":h,"account":account,"body_hash":bh,"destination":"linkedin","action":"publish","expires":int(expiry.timestamp())}
        verify(data,sig)
        if account!=os.getenv("BRAND_LINKEDIN_AUTHOR"):raise ValueError("account mismatch")
        body=approved(c,draft,h)["draft"]["body"]
        from branding.publication_security import confidentiality
        confidentiality(body)
        if digest(body)!=bh:raise ValueError("content changed")
        c.execute("UPDATE brand_publications SET state='sending' WHERE id=%s",(id,))
        c.execute("INSERT INTO brand_audit(action,target) VALUES('publication_sending',%s)",(str(id),))
    try:
        if client is None:
            with httpx.Client(timeout=20,follow_redirects=False) as http:external=send_linkedin(body,account,token,http)
        else:external=send_linkedin(body,account,token,client)
    except Exception:
        with psycopg.connect(os.environ["BRAND_DATABASE_URL"]) as c:
            c.execute("UPDATE brand_publications SET state='outcome_unknown' WHERE id=%s",(id,))
            c.execute("INSERT INTO brand_audit(action,target) VALUES('publication_unknown',%s)",(str(id),))
        raise ValueError("publication outcome unknown; never retry automatically") from None
    with psycopg.connect(os.environ["BRAND_DATABASE_URL"]) as c:
        c.execute("UPDATE brand_publications SET state='published',external_id=%s WHERE id=%s",(external,id))
        c.execute("INSERT INTO brand_audit(action,target) VALUES('publication_published',%s)",(str(id),))
    return external
def medium_export(id,expected,format):
    with psycopg.connect(os.environ["BRAND_DATABASE_URL"]) as c:
        p=approved(c,id,expected)
        if p["task"]!="github-medium":raise ValueError("wrong destination")
        d=p["draft"]
        if format=="markdown":result="# "+d["title"]+"\n\n"+d["body"]
        elif format=="html":result="<h1>"+html.escape(d["title"])+"</h1><pre>"+html.escape(d["body"])+"</pre>"
        else:raise ValueError("unsupported format")
        c.execute("INSERT INTO brand_audit(action,target) VALUES('medium_export',%s)",(id,))
        return result
