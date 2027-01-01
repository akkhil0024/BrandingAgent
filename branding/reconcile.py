"""Operator reconciliation against verified provider billing evidence."""
import os
import psycopg
def reconcile(run_id,actual,reference):
    if type(actual) is not int or actual<0 or not reference.strip(): raise ValueError("invalid billing evidence")
    with psycopg.connect(os.environ["BRAND_DATABASE_URL"]) as c:
        c.execute("SELECT pg_advisory_xact_lock(84201)")
        row=c.execute("SELECT actual_micro_usd,billing_reference FROM brand_runs WHERE id=%s FOR UPDATE",(run_id,)).fetchone()
        if not row: raise ValueError("unknown run")
        if row[0] is not None:
            if row==(actual,reference): return
            raise ValueError("already reconciled")
        c.execute("UPDATE brand_runs SET actual_micro_usd=%s,billing_reference=%s WHERE id=%s",(actual,reference,run_id))
        c.execute("INSERT INTO brand_audit(action,target) VALUES('cost_reconciled',%s)",(run_id,))
