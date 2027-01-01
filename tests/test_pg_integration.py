import os,unittest,uuid,json,hashlib
import psycopg
from branding.review_pg import review
from branding.reconcile import reconcile
@unittest.skipUnless(os.getenv("BRAND_TEST_DATABASE")=="1","requires disposable migrated database")
class PgIntegration(unittest.TestCase):
    def test_review_and_billing(self):
        id=str(uuid.uuid4())
        payload=json.dumps({"task":"research","draft":{"title":"Test","body":"Evidence","source_ids":["s"]},"sources":[]})
        h=hashlib.sha256(payload.encode()).hexdigest()
        with psycopg.connect(os.environ["BRAND_DATABASE_URL"]) as c:
            c.execute("SELECT '[1,0]'::vector <=> '[1,0]'::vector")
            c.execute("INSERT INTO brand_runs(id,task,reserved,state) VALUES(%s,'research',100,'completed')",(id,))
            c.execute("INSERT INTO brand_drafts(id,payload,hash,state) VALUES(%s,%s,%s,'pending')",(id,payload,h))
        with self.assertRaises(ValueError):review(id,"export")
        with self.assertRaises(ValueError):review(id,"approved","wrong")
        review(id,"rejected",h)
        self.assertEqual(review(id)["state"],"rejected")
        with self.assertRaises(ValueError):review(id,"export")
        reconcile(id,75,"test-"+id)
        reconcile(id,75,"test-"+id)
        with self.assertRaises(ValueError):reconcile(id,80,"test-"+id)
