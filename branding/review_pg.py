import os,json,hashlib,argparse
import psycopg
def review(id,decision=None,expected=None):
    with psycopg.connect(os.environ["BRAND_DATABASE_URL"]) as c:
        row=c.execute("SELECT payload,hash,state FROM brand_drafts WHERE id=%s FOR UPDATE",(id,)).fetchone()
        if not row or hashlib.sha256(row[0].encode()).hexdigest()!=row[1]: raise ValueError("missing or modified draft")
        if decision in ("approved","rejected"):
            if row[2]!="pending" or expected!=row[1]: raise ValueError("approval mismatch")
            c.execute("INSERT INTO brand_reviews(id,hash,decision) VALUES(%s,%s,%s)",(id,expected,decision))
            # Existing state constraint permits only pending/approved; rejection is terminal in review ledger.
            c.execute("UPDATE brand_drafts SET state=%s WHERE id=%s",(decision,id))
            c.execute("INSERT INTO brand_audit(action,target) VALUES(%s,%s)",(decision,id))
            row=(row[0],row[1],decision)
        if decision=="export":
            approved=c.execute("SELECT 1 FROM brand_reviews WHERE id=%s AND hash=%s AND decision='approved'",(id,row[1])).fetchone()
            if row[2]!="approved" or not approved: raise ValueError("approval required")
            d=json.loads(row[0])["draft"]
            return "# "+d["title"]+"\n\n"+d["body"]
        return {"payload":json.loads(row[0]),"hash":row[1],"state":row[2]}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("id");p.add_argument("action",choices=["review","approved","rejected","export"]);p.add_argument("--hash");a=p.parse_args()
    print(review(a.id,a.action,a.hash))
