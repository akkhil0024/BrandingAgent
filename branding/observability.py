import os,time,uuid
from contextlib import contextmanager
import httpx
from prometheus_client import Counter,Histogram,Gauge
from opentelemetry import trace
RUNS=Counter("brand_execution_total","Activity outcomes",["outcome"])
LATENCY=Histogram("brand_execution_seconds","Activity duration")
PROVENANCE_FAILURES=Counter("brand_provenance_failures_total","Provenance delivery failures")
BUDGET=Gauge("brand_budget_fraction","Reserved or reconciled spend divided by limit",["period"])
def setup():
    from opentelemetry.sdk.trace import TracerProvider
    from opentelemetry.sdk.resources import Resource
    from opentelemetry.sdk.trace.export import BatchSpanProcessor
    from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
    provider=TracerProvider(resource=Resource.create({"service.name":"branding-agent"}))
    if os.getenv("OTEL_EXPORTER_OTLP_TRACES_ENDPOINT"):
        provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter()))
    trace.set_tracer_provider(provider)
@contextmanager
def execution(task):
    start=time.monotonic()
    with trace.get_tracer("branding").start_as_current_span("brand.generate",attributes={"brand.task":task},record_exception=False,set_status_on_exception=False) as span:
        try:yield
        except BaseException:
            RUNS.labels("error").inc()
            span.set_status(trace.StatusCode.ERROR)
            raise
        else:RUNS.labels("success").inc()
        finally:LATENCY.observe(time.monotonic()-start)
@contextmanager
def provenance(task):
    # AgentTracer HTTP contract inspected in akkhil0024/AgentTracer.
    base=os.getenv("BRAND_AGENTTRACER_URL")
    if not base:
        yield
        return
    if not base.startswith("https://"):raise ValueError("AgentTracer HTTPS required")
    from urllib.parse import urlsplit
    parsed=urlsplit(base)
    if not parsed.hostname or parsed.username or parsed.password or parsed.query or parsed.fragment:raise ValueError("invalid provenance endpoint")
    token=os.environ.get("BRAND_AGENTTRACER_TOKEN")
    if not token:raise ValueError("AgentTracer authentication required")
    with httpx.Client(timeout=10,follow_redirects=False,headers={"Authorization":"Bearer "+token}) as c:
        def post(path,data=None):
            r=c.post(base.rstrip("/")+path,json=data);r.raise_for_status();return r.json()
        tid=str(uuid.UUID(post("/traces")["trace_id"]))
        event={"trace_id":tid,"span_id":str(uuid.uuid4()),"agent_id":"brand-"+task,"actor_id":"branding-worker"}
        def record(kind):
            post("/events",{**event,"event_id":str(uuid.uuid4()),"kind":kind})
        record("agent.start")
        try:yield
        except BaseException:
            try:record("agent.error");post("/traces/"+tid+"/finish")
            except Exception:PROVENANCE_FAILURES.inc()
            raise
        else:
            try:record("agent.end");post("/traces/"+tid+"/finish")
            except Exception:PROVENANCE_FAILURES.inc()
