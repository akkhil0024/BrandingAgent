import unittest
from unittest.mock import patch
from branding.opportunities import networking,rank,fetch
class OpportunitiesTest(unittest.TestCase):
    def test_rank(self):
        self.assertGreater(rank("MCP agent security"),rank("unrelated"))
    def test_no_pull_requests(self):
        with patch("branding.opportunities.fetch",return_value=[{"title":"MCP security","html_url":"https://github.com/example/repo/issues/1"},{"title":"MCP","pull_request":{}}]):
            self.assertEqual(len(list(networking())),4)
    def test_host_allowlist(self):
        with self.assertRaises(ValueError):fetch("https://example.org")
