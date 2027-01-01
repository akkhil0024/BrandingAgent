import os,sys,asyncio,hashlib
from pathlib import Path
import psycopg
def secret(name):
    return Path("/run/secrets/"+name).read_text().strip()
def configure(role):
    os.environ["BRAND_DATABASE_URL"]=secret("database_url")
    os.environ["BRAND_LIVE_PUBLISH"]="0"
    os.environ["BRAND_PUBLISH_KILL_SWITCH"]="1"
    if role=="api":
        os.environ["BRAND_ADMIN_TOKEN"]=secret("admin_token")
    if role=="worker":
        os.environ["AGENTFABRIC_TOKEN"]=secret("agentfabric_token")
        if os.getenv("BRAND_AGENTTRACER_URL"):
            os.environ["BRAND_AGENTTRACER_TOKEN"]=secret("agenttracer_token")
def migrate():
    # Fresh deployment only; existing installations require an audited baseline.
    with psycopg.connect(os.environ["BRAND_DATABASE_URL"],autocommit=True) as c:
        c.execute("SELECT pg_advisory_lock(84299)")
        c.execute("CREATE TABLE IF NOT EXISTS brand_schema_history(name text PRIMARY KEY,digest text NOT NULL)")
        for p in sorted(Path("/app/sql").glob("[0-9]*.sql")):
            raw=p.read_text();h=hashlib.sha256(raw.encode()).hexdigest()
            old=c.execute("SELECT digest FROM brand_schema_history WHERE name=%s",(p.name,)).fetchone()
            if old:
                if old[0]!=h:raise RuntimeError("migration checksum mismatch")
                continue
            c.execute(raw)
            c.execute("INSERT INTO brand_schema_history VALUES(%s,%s)",(p.name,h))
def main():
    role=sys.argv[1];configure(role)
    if role in ('api','worker'):
        from branding.observability import setup
        setup()
    if role=="migrate":migrate()
    elif role=="api":
        import uvicorn
        from branding.api import app
        from fastapi.staticfiles import StaticFiles
        app.mount("/",StaticFiles(directory="/app/static",html=True),name="dashboard")
        uvicorn.run(app,host="0.0.0.0",port=8000,access_log=False)
    elif role=="worker":
        from prometheus_client import start_http_server
        if os.getenv("BRAND_WORKER_METRICS_PORT"):
            start_http_server(int(os.environ["BRAND_WORKER_METRICS_PORT"]))
        from branding.schedule import main
        sys.argv=[sys.argv[0],"worker"]
        asyncio.run(main())
    else:raise ValueError("unsupported role")
if __name__=="__main__":main()
