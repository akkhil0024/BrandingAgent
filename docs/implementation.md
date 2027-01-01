# Draft-first MVP
AgentFabricAI main was inspected: POST /runtime/models/generate deliberately returns 403; POST /runtime/agents/run accepts only message and routes to knowledge, analytics, compliance or clarification. Do not bypass this restriction. The registry command emits six AgentCreate-compatible definitions for administrator review; live registration and governed workflow extension remain pending. The standalone CLI calls OpenRouter directly, not AgentFabricAI.

Configure OPENROUTER_API_KEY, ECONOMY_MODEL_ID, BALANCED_MODEL_ID, PREMIUM_MODEL_ID, corresponding *_RESERVE_MICRO_USD values and DAILY_MICRO_USD/MONTHLY_MICRO_USD. One million micro USD = one USD. Reservations are conservative operator-configured estimates, retained even on failures; not a guaranteed billing cap. Set an independent OpenRouter key limit. No retries or provider privacy downgrade.

Use python -m branding.cli run research private/sources.json, then review ID, approve ID HASH, export ID. Source file is a JSON array of objects with id, classification public, text and optional url. Only manually approved public material; secret regex is not DLP. Analytics CSV must be sanitized and explicitly approved before conversion. GitHub and arXiv helper functions are available but not automatically invoked. No LinkedIn scraping or publishing, no Medium API, no messages or CFP submissions. Local OS user is the trust boundary; approval is hash-bound but not signed, no expiry, no remote authentication. Export is manual and repeatable.

Tests: python -m unittest discover -s tests. Mock model only. Live credentials, model availability and cost estimates must be verified.

Next: extend AgentFabricAI routing and policy registry, integrate Temporal schedules (Asia/Kolkata), PostgreSQL/pgvector, verified pricing and reconciliation, signed approval, authenticated dashboard, source ingestion and quality evaluation. No schedules are activated.
