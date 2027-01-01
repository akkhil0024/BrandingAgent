import unittest,datetime as dt,io
from branding.analytics_report import report,native_rows,local_recommendations
from branding.analytics import parse
class ReportTest(unittest.TestCase):
    def test_rates(self):
        d=dt.date(2026,12,1)
        p=report([(d,"impressions",100),(d,"engagements",5),(d,"followers",100),(d+dt.timedelta(days=1),"followers",110)])[0]
        self.assertEqual(p["engagement_rate"],5)
        self.assertEqual(p["follower_growth_pct"],10)
    def test_native(self):
        from openpyxl import Workbook
        w=Workbook();w.active.title="ENGAGEMENT";w.active.append(["Date","Impressions","Engagements"]);w.active.append(["12/01/2026",100,5])
        s=w.create_sheet("FOLLOWERS");s.append(["Date","New followers"]);s.append(["12/01/2026",3])
        b=io.BytesIO();w.save(b)
        self.assertEqual(len(parse(b.getvalue(),"xlsx")),3)
