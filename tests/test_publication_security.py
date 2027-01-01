import unittest,os
from unittest.mock import patch
from branding.publication_security import confidentiality
from branding.publishing import enabled
class SecurityTest(unittest.TestCase):
    def test_confidential(self):
        for text in ("internal only", "confidential", "email me at a@example.com"):
            with self.assertRaises(ValueError):confidentiality(text)
        confidentiality("Public architecture discussion")
    def test_kill(self):
        with patch.dict(os.environ,{"BRAND_LIVE_PUBLISH":"1","BRAND_PUBLISH_KILL_SWITCH":"1"}):self.assertFalse(enabled())
    def test_default(self):
        with patch.dict(os.environ,{},clear=True):self.assertFalse(enabled())
