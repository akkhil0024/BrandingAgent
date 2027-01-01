import unittest
from branding.outcome_history import conversions
class HistoryTest(unittest.TestCase):
    def test_observed_only(self):
        r=conversions([("a","recruiter","contacted"),("a","recruiter","replied"),("b","recruiter","contacted"),("c","recruiter","offer")])
        self.assertEqual(r[0]["rate"],50)
        self.assertEqual(r[1]["converted"],0)
    def test_pg(self):
        import os
        if os.getenv("BRAND_TEST_DATABASE")!="1":self.skipTest("database required")
        import psycopg,uuid
        with psycopg.connect(os.environ["BRAND_DATABASE_URL"]) as c:
            id=uuid.uuid4()
            c.execute("INSERT INTO brand_outcomes(id,kind,label,status) VALUES(%s,'recruiter','fixture','contacted')",(id,))
            c.execute("UPDATE brand_outcomes SET status='replied' WHERE id=%s",(id,))
            c.execute("UPDATE brand_outcomes SET status='replied' WHERE id=%s",(id,))
            rows=c.execute("SELECT outcome_id,kind,status FROM brand_outcome_history WHERE outcome_id=%s ORDER BY seq",(id,)).fetchall()
            self.assertEqual(conversions(rows)[0]["rate"],100)
            self.assertEqual(len(rows),2)
            c.rollback()
