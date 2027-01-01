import os,tempfile,unittest,json
from unittest.mock import patch
from branding.runtime import run,review,approve,export
from branding.agents import AGENTS
class RuntimeTest(unittest.TestCase):
    def test_all_agents_and_approval(self):
        with tempfile.TemporaryDirectory() as d, patch.dict(os.environ,{"BRAND_DB":d+"/test.db","DAILY_MICRO_USD":"100","MONTHLY_MICRO_USD":"100",**{t+"_MODEL_ID":"test" for t in ("ECONOMY","BALANCED","PREMIUM")},**{t+"_RESERVE_MICRO_USD":"10" for t in ("ECONOMY","BALANCED","PREMIUM")}}):
            source=[{"id":"s1","classification":"public","text":"Synthetic evidence"}]
            def fake(payload):
                return {"choices":[{"message":{"content":json.dumps({"title":"Test","body":"Evidence [s1]","source_ids":["s1"]})}}]}
            for agent in AGENTS:
                id=run(agent,source,transport=fake)
                with self.assertRaises(ValueError):export(id)
                with self.assertRaises(ValueError):approve(id,"wrong")
                approve(id,review(id)["hash"])
                self.assertIn("Evidence",export(id))
                with self.assertRaises(ValueError):approve(id,review(id)["hash"])
            with self.assertRaises(ValueError):run("research",[{"id":"x","classification":"confidential","text":"secret"}],transport=fake)
            for _ in range(4):run("research",source,transport=fake)
            with self.assertRaises(ValueError):run("research",source,transport=fake)
if __name__=="__main__":unittest.main()
