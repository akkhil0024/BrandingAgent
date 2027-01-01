import os,re,json,hashlib
import psycopg
from branding.publishing import approved
def confidentiality(body):
    if re.search(r"(?i)(confidential|internal.only|private key|sk-or-v1-|github_pat_|ghp_|\b\d{3}-\d{2}-\d{4}\b|[\w.+-]+@[\w.-]+\.[a-z]{2,})",body):
        raise ValueError("potential confidential content")
def transition(id,action,reference=None):
    with psycopg.connect(os.environ["BRAND_DATABASE_URL"]) as c:
        row=c.execute("SELECT state,expires_at<=now() FROM brand_publications WHERE id=%s FOR UPDATE",(id,)).fetchone()
        if not row:raise ValueError("unknown publication")
        state,expired=row
        if action=="revoke" and state=="approved":target="revoked"
        elif action=="expire" and state=="approved" and expired:target="expired"
        elif action=="confirm_published" and state in ("sending","outcome_unknown") and reference and re.fullmatch(r"urn:li:(share|ugcPost):[0-9]+",reference):target="published"
        else:raise ValueError("invalid transition")
        c.execute("UPDATE brand_publications SET state=%s,external_id=%s WHERE id=%s",(target,reference if target=="published" else None,id))
        c.execute("INSERT INTO brand_audit(action,target) VALUES(%s,%s)",("publication_"+target,str(id)))
        return target
