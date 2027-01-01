import unittest,os,time
from unittest.mock import patch
import httpx
from branding.publishing import sign,verify,send_linkedin
from branding.linkedin_oauth import exchange
class PublishingTest(unittest.TestCase):
    def test_signature(self):
        with patch.dict(os.environ,{"BRAND_PUBLISH_SIGNING_KEY":"x"*40}):
            d={"expires":int(time.time())+60,"body":"approved"};s=sign(d);verify(d,s)
            with self.assertRaises(ValueError):verify({**d,"body":"changed"},s)
            with self.assertRaises(ValueError):verify({"expires":0},sign({"expires":0}))
    def test_disabled(self):
        with patch.dict(os.environ,{"BRAND_LIVE_PUBLISH":"0"}):
            with self.assertRaises(ValueError):send_linkedin("test","urn:li:person:test","fake",None)
    def test_mock_transport(self):
        def handler(r):
            self.assertEqual(str(r.url),"https://api.linkedin.com/rest/posts")
            self.assertEqual(r.headers["Authorization"],"Bearer fake")
            return httpx.Response(201,headers={"x-restli-id":"urn:li:share:fixture"})
        with patch.dict(os.environ,{"BRAND_LIVE_PUBLISH":"1","BRAND_PUBLISH_KILL_SWITCH":"0","BRAND_LINKEDIN_VERSION":"202612"}):
            with httpx.Client(transport=httpx.MockTransport(handler)) as c:self.assertEqual(send_linkedin("fixture","urn:li:person:test","fake",c),"urn:li:share:fixture")
    def test_oauth_state(self):
        with self.assertRaises(ValueError):exchange("code","wrong","expected",None)
