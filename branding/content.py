import hashlib,json,re
def content_key(draft):
    return hashlib.sha256(re.sub(r"\s+"," ",draft["body"].strip().casefold()).encode()).hexdigest()
def research_sources(c):
    row=c.execute("SELECT d.payload FROM brand_drafts d JOIN brand_reviews r ON r.id=d.id AND r.hash=d.hash AND r.decision='approved' WHERE d.state='approved' AND d.payload::jsonb->>'task'='research' ORDER BY r.reviewed_at DESC,d.id DESC LIMIT 1").fetchone()
    if not row: raise ValueError("approved research required")
    p=json.loads(row[0])
    ids=set(p["draft"]["source_ids"])
    return [s for s in p["sources"] if s["id"] in ids][:2]
