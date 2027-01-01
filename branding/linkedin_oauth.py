"""Manual operator OAuth helpers; no token persistence or automatic browser action."""
import os,secrets,hmac
from urllib.parse import urlencode
import httpx
def authorization():
    state=secrets.token_urlsafe(32)
    params={"response_type":"code","client_id":os.environ["BRAND_LINKEDIN_CLIENT_ID"],"redirect_uri":os.environ["BRAND_LINKEDIN_REDIRECT_URI"],"state":state,"scope":"openid profile w_member_social"}
    return "https://www.linkedin.com/oauth/v2/authorization?"+urlencode(params),state
def exchange(code,state,expected_state,client):
    if not expected_state or not hmac.compare_digest(state,expected_state):raise ValueError("OAuth state mismatch")
    r=client.post("https://www.linkedin.com/oauth/v2/accessToken",data={"grant_type":"authorization_code","code":code,"redirect_uri":os.environ["BRAND_LINKEDIN_REDIRECT_URI"],"client_id":os.environ["BRAND_LINKEDIN_CLIENT_ID"],"client_secret":os.environ["BRAND_LINKEDIN_CLIENT_SECRET"]})
    if r.status_code!=200:raise ValueError("OAuth exchange failed")
    token=r.json()["access_token"]
    user=client.get("https://api.linkedin.com/v2/userinfo",headers={"Authorization":"Bearer "+token})
    if user.status_code!=200:raise ValueError("OAuth identity verification failed")
    return token,"urn:li:person:"+user.json()["sub"]
