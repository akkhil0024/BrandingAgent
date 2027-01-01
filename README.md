# BrandingAgent

**A governed, multi-agent AI platform for building a technical personal brand.**

BrandingAgent helps engineers, technology leaders, researchers and consultants turn public technical evidence into useful content, discover professional opportunities and measure their reach. It combines specialist AI agents with durable workflows, human review, cost controls and auditable execution. It is not an autonomous social-media spam bot.

## What it does

| Specialist | Purpose |
| --- | --- |
| Research | Collect and summarize relevant public AI research and engineering developments. |
| LinkedIn | Prepare evidence-grounded technical posts for human review. |
| GitHub / Medium | Turn public repository changes into technical article drafts. |
| Networking | Identify relevant professional opportunities and prepare outreach drafts. |
| Conference | Discover speaking opportunities and prepare submission material. |
| Analytics | Import LinkedIn analytics, collect public GitHub metrics and track professional outcomes. |

The React Command Center provides draft review, editing, approval, analytics, cost visibility and publication authorization. Medium exports are manual. LinkedIn publishing is disabled by default and requires separate authorization.

## Architecture

```mermaid
flowchart TD
    U[Operator] --> UI[React Command Center]
    UI --> API[FastAPI]
    API --> DB[(PostgreSQL + pgvector)]
    API --> T[Temporal]
    T --> W[BrandingAgent worker]
    W --> S[Public evidence collection]
    W --> G[AgentFabricAI governed gateway]
    G --> M[Registered model deployments]
    W --> DB
    DB --> R[Human draft review]
    R --> P[Separate publication authorization]
    P --> L[LinkedIn adapter - disabled by default]
    R --> E[Manual Medium export]
    W -. optional telemetry .-> O[OpenTelemetry / AgentTracer]
```

[AgentFabricAI](https://github.com/akkhil0024/AgentFabricAI) provides the governed model execution boundary. [AgentTracer](https://github.com/akkhil0024/AgentTracer) is the companion execution-provenance project. External integration requires separate provisioning and validation.

## Security and governance

- Public evidence only for the governed generation path; basic confidentiality screening is not comprehensive DLP.
- Specialist agents generate drafts, not external publishing actions.
- Human approval is bound to the saved draft hash; publication authorization additionally binds destination, account, content and expiry.
- PostgreSQL publication ledger prevents duplicate authorization and supports revocation and manual reconciliation of uncertain outcomes.
- Model-cost reservations and reconciliation constrain expenditure; unknown outcomes require operator review.
- OAuth token encryption and one-time state handling are implemented, subject to integration validation.
- Live publishing is disabled by default. Keep the kill switch enabled.
- The legacy local runtime is a prototype, not the governed production execution path.

## Technology stack

Python, FastAPI, React, PostgreSQL, pgvector, Temporal, Docker Compose, AgentFabricAI, OpenTelemetry and Prometheus/Grafana configuration.

## Repository layout

| Path | Purpose |
| --- | --- |
| `branding/agents.py` | Specialist definitions |
| `branding/durable.py`, `branding/schedule.py` | Durable execution and schedule definitions |
| `branding/intelligence.py`, `branding/opportunities.py` | Public evidence and opportunity collection |
| `branding/api.py`, `dashboard/` | Operator Command Center |
| `branding/analytics*.py`, `branding/outcome_history.py` | Analytics and conversion tracking |
| `branding/publishing.py`, `branding/oauth_store.py` | Publishing controls and OAuth storage |
| `sql/` | Numbered PostgreSQL migrations |
| `deployment/`, `compose.production.yaml` | Deployment candidate and operations configuration |
| `tests/`, `.github/workflows/` | Regression, integration and deployment checks |

## Getting started

Clone the repository and create an isolated Python environment:

```sh
git clone https://github.com/akkhil0024/BrandingAgent.git
cd BrandingAgent
python -m venv .venv
source .venv/bin/activate
pip install -r requirements-dashboard.txt
python -m unittest discover -s tests -v
```

Database-dependent tests require a disposable migrated PostgreSQL instance and explicit test configuration. See the integration workflow for the required environment.

For the frontend build:

```sh
cd dashboard
npm install
npm run build
```

For deployment, follow [Milestone 8 deployment instructions](docs/milestone-8.md). Configure secret files outside version control, provision external Temporal and AgentFabricAI services, and use a fresh database unless an existing installation has been safely baselined. Do not start the worker or install schedules until queued workflows and permissions have been reviewed.

Keep these safe settings:

```sh
BRAND_LIVE_PUBLISH=0
BRAND_PUBLISH_KILL_SWITCH=1
```

## Documentation

- [Initial implementation](docs/implementation.md)
- [Durable execution and governed routing](docs/milestone-2.md)
- [Research intelligence](docs/milestone-3.md)
- [Command Center](docs/milestone-4.md)
- [Networking and conference intelligence](docs/milestone-5.md)
- [Analytics](docs/milestone-6.md)
- [Publishing authorization](docs/milestone-7.md)
- [Publishing security](docs/milestone-7.1.md)
- [Deployment](docs/milestone-8.md)
- [Observability](docs/milestone-8.1.md)

## Project status

**Development / release acceptance pending.** The repository contains implementation and deployment candidates, not a certified production service. Follow [PR #12](https://github.com/akkhil0024/BrandingAgent/pull/12) and [GitHub Actions](https://github.com/akkhil0024/BrandingAgent/actions) for outstanding deployment, recovery, security and integration validation. Do not interpret committed tests or configuration as passing runtime evidence.

The goal is to demonstrate useful agentic automation with bounded autonomy, explicit human authorization, durable execution and measurable outcomes.
