import os,unittest,datetime as dt,uuid
from branding.analytics import persist
@unittest.skipUnless(os.getenv("BRAND_TEST_DATABASE")=="1","disposable database required")
class AnalyticsPG(unittest.TestCase):
    def test_upsert(self):
        import psycopg
        with psycopg.connect(os.environ["BRAND_DATABASE_URL"]) as c:
            subject=str(uuid.uuid4());row=(dt.date(2026,12,1),"linkedin",subject,"impressions",10,"AI")
            persist(c,[row,row]);self.assertEqual(c.execute("SELECT count(*) FROM brand_metrics WHERE subject=%s",(subject,)).fetchone()[0],1)
            persist(c,[row[:4]+(20,)+row[5:]])
            self.assertEqual(c.execute("SELECT value FROM brand_metrics WHERE subject=%s",(subject,)).fetchone()[0],20)
            c.rollback()
