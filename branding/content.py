import hashlib,json,re
def content_key(draft):
    return hashlib.sha256(re.sub(r"\s+"," ",draft["body"].strip().casefold()).encode()).hexdigest()
def research_sources(c):
    row=c.execute("SELECT payload FROM brand_drafts WHERE state='approved' AND payload::jsonb->>'task'='research' ORDER BY id DESC LIMIT 1").fetchone()
    if not row: raise ValueError("approved research required")
    p=json.loads(row[0])
    ids=set(p["draft"]["source_ids"])
    return [s for s in p["sources"] if s["id"] in ids][:2]
