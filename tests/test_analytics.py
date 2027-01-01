import unittest
from branding.analytics import parse
class AnalyticsTest(unittest.TestCase):
    def test_csv(self):
        rows=parse(b"date,metric,value,subject,topic\n2026-12-31,followers,100,account,\n","csv")
        self.assertEqual(rows[0][4],100)
    def test_negative(self):
        with self.assertRaises(ValueError):parse(b"date,metric,value\n2026-12-31,followers,-1\n","csv")
    def test_xlsx(self):
        import io
        from openpyxl import Workbook
        w=Workbook();w.active.append(["date","metric","value"]);w.active.append(["2026-12-31","impressions",42]);b=io.BytesIO();w.save(b)
        self.assertEqual(parse(b.getvalue(),"xlsx")[0][4],42)
