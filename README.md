# Finlano Assurance

**Human-governed agentic AI for risk-based internal auditing in financial infrastructure.**

[![Verify](https://github.com/harshithkatta04-blip/Finlano-Assurance/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/harshithkatta04-blip/Finlano-Assurance/actions/workflows/ci.yml)
![Evaluation](https://img.shields.io/badge/release-v0.7.0%20evaluation-574be0)
![Data](https://img.shields.io/badge/data-synthetic%20only-167b65)

[Live evaluation demo](https://halves-moonlit-awaken.ngrok-free.dev) · [Architecture](#architecture) · [Workflow](#audit-workflow) · [Evidence](#evaluation-evidence) · [Run locally](#run-locally) · [Security](SECURITY.md)

## Why Finlano?

Internal audit teams must reconcile large volumes of evidence, assess control exceptions, apply the correct policy, and coordinate independent reviews while operating within limited human capacity. Unrestricted AI decisions introduce additional confidentiality and accountability risks.

Finlano combines natural-language investigation, bounded AI planning, read-only deterministic control execution, policy-aware evidence classification, and human approval workflows. It is designed for a fictional global payments organization and uses synthetic evidence. It does not process live payments or replace an auditor's professional judgment.

**Current status:** a working, remotely accessible evaluation MVP. The live demonstration is hosted on a single development machine and is available when its backend, database, tunnel and relevant model services are running. Request evaluation credentials privately from the maintainer. The link is not a production service or an availability commitment.

## Product capabilities

- Natural-language Audit Copilot with private and external inference routes and an explicit validated control catalog.
- Nine control families, including segregation of duties, vendor assurance, missing data-processing agreements, administrator MFA, incident reporting, regulatory filings, retention, and referential integrity.
- Read-only evidence evaluation, explicit policy-backed candidates versus observations, record-level drill-down and structured exports.
- Risk-based engagement planning, scoped testing, independent report review, release, and remediation verification.
- Quarterly capacity tracking: reserved versus actual human effort and unspent capacity; separate automated execution measurements.
- Role-specific dashboards, guided suggestions, persistent acknowledged drafts, session-expiry sign-in recovery, and contextual follow-ups within the current investigation.
- Durable execution queue, bounded retries, operational status, correlation IDs, worker health and activity history.

## Hybrid AI and resource governance

This release separates internal investigations from general education. Earlier demo screenshots showing cloud planning for internal catalog checks are historical, not the current routing behavior.

Auditors request extra time, new controls or staffing changes from an open engagement. The CAE approves, partially approves (time), or declines with a recorded reason. Estimated resources are reserved only upon authorization; unlogged actual work, explicitly reported in an extension request, is recorded regardless of approval. Pending requests and unreconciled overruns block formal handoff. Scope or staffing changes return work for re-review. The request panel shows utilization and warning thresholds at 75%, 90% and 100%.

### Routing contract

| Request or condition | Handling |
| --- | --- |
| Exact supported control check | Local deterministic execution; no model request. |
| Exact public educational question (e.g. “What is MFA?”) | External Gemini-compatible explanation, only with synthetic mode and explicit external opt-in. Sends a canonical public topic only, not the original prompt, policy, records or counts. |
| Supported internal-context query | Private Ollama planner, using the locally demonstrated Qwen2.5 3B model. The private endpoint can receive query text. |
| Restricted pattern | Deterministic handling or rejection; no automatic transmission to an external provider. |
| Unsupported or ambiguous request | Clarification instead of arbitrary tool execution. |
| Provider failure or invalid plan | Bounded deterministic fallback where supported; no automatic private-to-cloud failover. |

The rule engine, not the model, determines matching records and policy applicability. The planner can request only validated supported controls; it does not execute arbitrary SQL or authorize workflow decisions. The external route is optional and disabled by default. This deliberately narrow routing policy is not a general-purpose confidential-data classifier.

## Architecture

```mermaid
flowchart TD
    U["Role-based React workspace"] --> A["FastAPI: authentication, authorization and validation"]
    A --> R["Bounded query router / agent orchestration"]
    R --> C["Exact public education allowlist"]
    R --> E["Deterministic read-only control engine"]
    R --> P["Private Ollama planner"]
    R --> F["Deterministic fallback / clarification"]
    C --> G["External Gemini-compatible explanation"]
    G --> A
    P --> V["Validate allowed control plan"]
    F --> V
    V --> E["Deterministic read-only control engine"]
    E --> S[("Synthetic evidence snapshot — SQLite")]
    E --> B["Policy resolution and evidence assembly"]
    B --> A
    A --> W["Human-governed workflow and durable jobs"]
    W --> D[("PostgreSQL workflow state / local SQLite option")]
```

The diagram is a logical view of the evaluation architecture, not a claim of distributed infrastructure. External model calls require network access and provider quota. Private inference runs on the deployment host, not on each reviewer's device. Its local execution does not make the entire remotely accessed application offline-capable.

### Technology

| Layer | Technology |
| --- | --- |
| Interface | React, TypeScript, Vite, Three.js |
| API and orchestration | Python, FastAPI, LangGraph |
| Private AI | Ollama, Qwen2.5 3B (demonstrated configuration) |
| External AI | Gemini through its configured OpenAI-compatible endpoint |
| Evidence and workflow state | Read-only SQLite source snapshot; PostgreSQL or local SQLite workflow state |
| Evaluation deployment | Dockerized PostgreSQL, local application and Ollama, HTTPS ngrok tunnel |
| Quality checks | Python unittest, TypeScript/Vite build, Playwright, synthetic benchmark and crash-recovery drill, GitHub Actions |

## Audit workflow

```mermaid
flowchart LR
    A["Plan and authorize scope"] --> B["Reserve human capacity"]
    B --> C["Run authorized controls"]
    C --> D["Independent lead review"]
    D -->|Rework| C
    D -->|Accepted| E["CAE release"]
    E --> F["Business remediation"]
    F --> G["Independent witness"]
    G --> H["Lead verifies closure"]
```

| Core role | Accountability |
| --- | --- |
| Chief Audit Executive (CAE) | Authorizes engagement scope and resources; approves release of independently reviewed reports. |
| Junior Auditor | Explores risks, performs authorized controls, documents evidence and records actual effort. |
| Lead Auditor | Independently reviews work, returns insufficient evidence, recommends acceptance and verifies closure. |
| Business Manager | Proposes remediation; a distinct authorized witness confirms it. |
| Platform Administrator | Monitors operational health without audit-evidence access or audit approval authority. |

Additional compliance and executive oversight capabilities support extended governance scenarios. Routine control tests within previously approved scope do not each need a new CAE approval. Exploratory queries do not consume formal engagement allocations, but they are not free in operational terms. Actual human time is recorded when work occurs, even if evidence is returned for rework. Authorization reserves capacity; review does not magically erase cost. Automated runtime is measured separately. Remediation in the synthetic demo does not modify its historical source snapshot.

## Evaluation evidence

These are documented local QA observations, not results from a customer environment.

| Test | Recorded outcome |
| --- | --- |
| Seeded synthetic anomaly benchmark | 93 expected, 93 detected; no false positives/negatives against the supplied seeded labels |
| Clean synthetic comparison dataset | 0 detections |
| Policy resolution | 41 policy-backed candidates and 52 observations; 0 invalid policy citations in benchmark |
| Deterministic benchmark runtime | 89.82 ms for the recorded local control benchmark; excludes live LLM latency |
| Forced worker/web process restart | One committed test after two attempts; no duplicate human charge |
| Local HTTP smoke test | 100 successful requests, concurrency 10, p95 155.8 ms |
| End-to-end human workflow | Documented local browser QA across authorization, testing, review, release and remediation |
| Private and external model routes | Earlier demo demonstrated both routes; current release separates public education from local audit execution |
| Remote evaluation | Maintainer demonstrated login and model routing on the single-host demo |

Reproduce the baseline using [benchmark results](docs/benchmark-results.json), [release QA](docs/FINAL-RELEASE-QA.md), and the tests in this repository. The earlier release QA predates live-model and remote deployment setup; it records the local evaluation only. The CI badge reports the current workflow status, not a guarantee that every deployment is healthy.

## Run locally

Requirements: Python 3.12, Node.js 24 (used by CI), npm. Docker, Ollama and an external API key are optional for the local deterministic evaluation.

From a fresh clone:

```powershell
git clone https://github.com/harshithkatta04-blip/Finlano-Assurance.git
cd Finlano-Assurance
cd frontend
npm ci
npm run build
cd ..
powershell -ExecutionPolicy Bypass -File .\Start-Finlano.ps1
```

Open http://127.0.0.1:8000. Store generated local reviewer credentials privately. Existing credentials and persisted workflow state should be retained on subsequent startups. Do not expose bootstrap output or passwords in screenshots.

For Linux/macOS, build the frontend as above and then, from the project root:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m backend.bootstrap
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --no-access-log
```

### Optional model configuration

The default deterministic mode works without either LLM. For a fresh synthetic local evaluation, copy `.env.example` to `.env` if it does not exist. Never overwrite an existing deployment's environment or secrets. Install Ollama, then pull `qwen2.5:3b`. With Ollama running locally, configure these example values (not a complete deployment environment):

```dotenv
SYNTHETIC_DEMO=true
LLM_MODE=hybrid
PRIVATE_LLM_URL=http://127.0.0.1:11434/v1
PRIVATE_LLM_MODEL=qwen2.5:3b
HYBRID_CLOUD_FOR_CATALOG=true
EXTERNAL_LLM_ENABLED=true
CLOUD_LLM_URL=https://generativelanguage.googleapis.com/v1beta/openai
CLOUD_LLM_MODEL=your-approved-model-id
CLOUD_LLM_KEY=your-private-api-key
```

Replace placeholders only in the private server environment. Set remote HTTPS cookie configuration appropriately; do not disable secure cookies on an HTTPS deployment to work around a login problem. For private-only operation, disable external inference and set the private mode. The approved external model must be available for the holder's API account; free quotas and model availability can change. Never put real financial or personal data into this evaluation, even in private mode.

### Verification

From the project root, with Python dependencies installed:

```bash
python -m unittest discover -s tests -p 'test_*.py' -v
```

For full local Windows verification (including browser integration), use `Verify-Finlano.ps1` in a disposable test environment. Do not run crash drills against the shared live demo.

## Security and operations

- Synthetic evaluation boundary; authenticated role-based access enforced server-side.
- Explicit external routing allowlist with minimized provider payload, no raw evidence sharing, and no cross-provider fallback.
- Distinct roles and accounts for independent review; administrators restricted to operational functions.
- Durable job state and documented recovery; local backup/restore and forced restart evidence.
- Public landing page with credential-gated workspace. The maintainer configured HTTPS tunneling and request rate limits for the current demo; this is not a substitute for production perimeter defense.

See [SECURITY.md](SECURITY.md), [deployment readiness](DEPLOYMENT-READINESS.md), [operations runbook](OPERATIONS-RUNBOOK.md), and [CTO demo guide](CTO-DEMO-GUIDE.md). Historical documents may describe earlier local-only release conditions.

## Roadmap toward an enterprise pilot

- [ ] Independent security assessment and threat modeling; validate end-to-end egress rules and secret rotation.
- [ ] Enterprise SSO, identity lifecycle, environment isolation and customer-specific policy/source connectors.
- [ ] Dedicated infrastructure, PostgreSQL backup and restore drill, external monitoring and staffed incident response.
- [ ] Target-workload load, failover and recovery tests with agreed availability and capacity objectives.
- [ ] Customer-approved inference/data governance and measured auditor productivity study.

No real customer data is supported, no enterprise SLA is offered, and no regulatory certification or production readiness sign-off is claimed. The current release is a technical evaluation intended to support a controlled pilot discussion.

See [CHANGELOG.md](CHANGELOG.md) for the evaluation history.
