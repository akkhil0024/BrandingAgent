import unittest
from branding.provision import manifest
class ProvisionTest(unittest.TestCase):
    def test_manifest(self):
        m=manifest("demo",{"economy":"eco","balanced":"bal","premium":"prem"})
        self.assertEqual(len(m["agents"]),7)
        self.assertEqual(len(m["policies"]),7)
        for a,p in zip(m["agents"],m["policies"]):
            self.assertEqual(a["agent_id"],p["agent_id"])
            self.assertEqual(p["allowed_models"],[a["model_name"]])
            self.assertEqual(p["allowed_tools"],[])
            self.assertEqual(p["limits"]["max_tool_calls"],0)
