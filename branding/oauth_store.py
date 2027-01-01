"""One-time state and encrypted token storage for a single trusted operator."""
import os,hashlib,datetime
import psycopg,httpx
from cryptography.fernet import Fernet
from branding.linkedin_oauth import authorization
def cipher():return Fernet(os.environ["BRAND_OAUTH_ENCRYPTION_KEY"].encode())
def start():
    url,state=authorization()
    with psycopg.connect(os.environ["BRAND_DATABASE_URL"]) as c:
        c.execute("INSERT INTO brand_oauth_states VALUES(%s,now()+interval '10 minutes')",(hashlib.sha256(state.encode()).hexdigest(),))
    return url
def callback(code,state):
    with psycopg.connect(os.environ["BRAND_DATABASE_URL"]) as c:
        row=c.execute("DELETE FROM brand_oauth_states WHERE digest=%s AND expires_at>now() RETURNING digest",(hashlib.sha256(state.encode()).hexdigest(),)).fetchone()
        if not row:raise ValueError("invalid OAuth state")
    with httpx.Client(timeout=15,follow_redirects=False) as h:
        r=h.post("https://www.linkedin.com/oauth/v2/accessToken",data={"grant_type":"authorization_code","code":code,"redirect_uri":os.environ["BRAND_LINKEDIN_REDIRECT_URI"],"client_id":os.environ["BRAND_LINKEDIN_CLIENT_ID"],"client_secret":os.environ["BRAND_LINKEDIN_CLIENT_SECRET"]})
        if r.status_code!=200:raise ValueError("OAuth exchange failed")
        data=r.json();token=data["access_token"];ttl=int(data["expires_in"])
        if ttl<=0:raise ValueError("expired token")
        r=h.get("https://api.linkedin.com/v2/userinfo",headers={"Authorization":"Bearer "+token})
        if r.status_code!=200:raise ValueError("identity lookup failed")
        account="urn:li:person:"+r.json()["sub"]
    if account!=os.environ.get("BRAND_LINKEDIN_AUTHOR"):raise ValueError("unexpected account")
    with psycopg.connect(os.environ["BRAND_DATABASE_URL"]) as c:
        c.execute("INSERT INTO brand_oauth_tokens VALUES(%s,%s,%s) ON CONFLICT(account) DO UPDATE SET ciphertext=excluded.ciphertext,expires_at=excluded.expires_at",(account,cipher().encrypt(token.encode()),datetime.datetime.now(datetime.timezone.utc)+datetime.timedelta(seconds=ttl)))
        c.execute("INSERT INTO brand_audit(action,target) VALUES('oauth_connected',%s)",(account,))
    return account
def token_for(account):
    with psycopg.connect(os.environ["BRAND_DATABASE_URL"]) as c:
        row=c.execute("SELECT ciphertext FROM brand_oauth_tokens WHERE account=%s AND expires_at>now()", (account,)).fetchone()
        if not row:raise ValueError("reconnect OAuth account")
        return cipher().decrypt(bytes(row[0])).decode()
def disconnect(account):
    with psycopg.connect(os.environ["BRAND_DATABASE_URL"]) as c:
        c.execute("DELETE FROM brand_oauth_tokens WHERE account=%s",(account,))
        c.execute("INSERT INTO brand_audit(action,target) VALUES('oauth_disconnected',%s)",(account,))
