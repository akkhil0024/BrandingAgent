import os,unittest,uuid,json,hashlib
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch
@unittest.skipUnless(os.getenv("BRAND_TEST_DATABASE")=="1","disposable database required")
class PublicationPG(unittest.TestCase):
    def test_concurrent_approval(self):
        import psycopg
        from branding.publishing import authorize
        from branding.publication_security import transition
        id=str(uuid.uuid4());account="urn:li:person:fixture"
        raw=json.dumps({"task":"linkedin","draft":{"title":"fixture","body":"Public fixture "+id}})
        h=hashlib.sha256(raw.encode()).hexdigest()
        with psycopg.connect(os.environ["BRAND_DATABASE_URL"]) as c:
            c.execute("INSERT INTO brand_runs(id,task,reserved,state) VALUES(%s,'linkedin',1,'completed')",(id,))
            c.execute("INSERT INTO brand_drafts(id,payload,hash,state) VALUES(%s,%s,%s,'approved')",(id,raw,h))
            c.execute("INSERT INTO brand_reviews(id,hash,decision) VALUES(%s,%s,'approved')",(id,h))
        def attempt(_):
            try:return authorize(id,h,account)
            except psycopg.IntegrityError:return None
        with patch.dict(os.environ,{"BRAND_LINKEDIN_AUTHOR":account,"BRAND_PUBLISH_SIGNING_KEY":"x"*40}):
            with ThreadPoolExecutor(2) as pool:results=list(pool.map(attempt,range(2)))
            self.assertEqual(sum(x is not None for x in results),1)
            approval=next(x for x in results if x)
            transition(approval["id"],"revoke")
            with self.assertRaises(ValueError):transition(approval["id"],"revoke")
            self.assertNotEqual(authorize(id,h,account)["id"],approval["id"])
