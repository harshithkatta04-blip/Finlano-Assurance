# NexaPay Assurance — Product and Engineering Blueprint
> Historical v0.1 blueprint. The v0.2 README and ENGAGEMENT_WORKFLOW.md supersede its role, budget, and approval workflow.
**Release:** 0.1.0 | Synthetic pilot candidate | 25 Dec 2026

## Product intent
NexaPay is a governed audit and compliance assurance product for a fictional global payments enterprise. It automates investigation, evidence collection, formal control execution, independent review, departmental remediation and temporary exception tracking. It is not a payment processor, legal compliance certifier, or autonomous decision-maker. A production-oriented MVP can be pitched on synthetic data with measured outcomes. Real customer onboarding is deliberately disabled in this release.

## Requirements baseline and data
* Original plan: 14 operational tables; 2,500 employees; 8 departments; 360 V1/V2 policy clauses; 600h and ₹300,000 per quarter. The actual uploaded snapshot includes 30,158 rows, not an estimated 31,000.
* Preserve messy read-only source; clean twin and original generator belong only to offline evaluation. Don't ship clean twin in runtime container.
* Fixed synthetic evaluation date 2026-12-25. Original seeded Q4 budget has 576h / ₹288,000 already spent; only 24h / ₹12,000 remain. Formal audits allocate two hours and ₹1,000 per selected control (explicit MVP costing assumption); exploratory scans are free of formal-hours allocations.
* Distinguish policy findings from observations. A detector may flag a record but the active applicable policy must actually support an official failure. The original 180 active V2 documents repeat three underlying sets of rules; there are not 180 unique control definitions.

## Roles and responsibilities
| Actor | Scope | Allowed | Forbidden |
|---|---|---|---|
| Junior auditor | Authorized independent audit workspace | Explore controls; submit formal audits; own audit history; read findings/policy/status | Approve or close, change policy, edit source |
| Lead auditor | Independent audit review | Gate 1 approve/return; Gate 2 verify/return; investigate; inspect policy and governance ledger | Submit formal audit, close without reviewed proof, govern exceptions |
| Business manager | Department only | View assigned findings; submit corrected-field proposal; witness other managers' corrections; request exception | Budget access; run audits; own proof witnessing; close; approve waiver |
| Compliance officer | Cross-enterprise oversight | Policy lifecycle, oversight, exception decisions, AI governance | Start formal audits; Gate 1; Gate 2; submit proof |
Credentials are generated at provisioning, tied to synthetic employee IDs, salted scrypt hashes; 30-minute JWT sessions are HttpOnly, SameSite=Strict, checked against revocable DB-backed sessions. TLS and Secure cookies are mandatory for online deployment. Same-origin mutations require a custom header and origin validation. Account throttling is included, but no corporate SSO, MFA or administrator control plane yet.

## Application boundaries
```
React/TypeScript web workspace + optional lazy-loaded Three.js login visualization
         | HTTPS same origin
FastAPI authentication, RBAC, department scope, typed API
         |-------------------- transactional SQL state (Postgres or SQLite)
         |                      users / sessions / runs / tickets / waivers / budget / proof / ledger
         |
LangGraph read-only planner -> fixed control execution -> active-policy retrieval -> verified report
         |                         |
 Secure AI gateway             Strict read-only SQLite source
         |
 cloud: catalog IDs and generic labels only
 private: user intent permitted subject to restricted-pattern block; no raw source records
 disabled: deterministic rule planner, explicitly labelled
```
Run creation and gate transitions use the API's transaction service, not the model. Application-state SQL rows provide durable multi-request review state; no LangGraph interrupt/checkpoint store in this iteration. Formal scans are synchronous (dataset small); distributed jobs and checkpointing can be introduced when duration requires them. An API request can't invent scope, actor, risk, cost, policy, or findings.

## Control and evidence design
| Control | Record source | Applicability |
|---|---|---|
| Vendor maker-checker | vendor_approvals | V2 requires distinct maker/checker |
| SOC 2 expiry | vendor_contracts + vendors | V2 requires valid SOC 2 only for critical vendors; other expiries observations |
| Missing DPA | vendor_contracts | Observation; missing clause in source policy |
| Admin MFA | access_logs | Active admin without MFA |
| Incident timing | security_incidents | High/critical, >6h or overdue and unreported; others observations |
| Regulatory maker-checker | regulatory_filings | Independent approval |
| Late filings | regulatory_filings | Observed status; no explicit filing timeliness rule |
| Retention | transactions_sample | V2 applies to AML-flagged transactions; other missing verification observations |
| Referential integrity | all defined relationships | Data quality observations |

Finding fingerprints use stable check, source table, record key and reason; evidence hash derives from canonical JSON. Policy citation is pinned in the audit record; reviewed policy status is checked before approval. Local retrieval offers active V2 lexical search and fixed exact clause mappings, rather than an untested semantic model. Repeated scans cannot create another ticket with the same fingerprint. Source-read connections enforce read-only and query_only; packaged source is filesystem-read-only. For a new dataset version, formal fingerprints should include the source ID and snapshot version; separate recurrent issues need a recurrence workflow.

## Workflow and transitions
1. Junior auditor asks about a catalog control or selects control(s). Unknown intent prompts clarification. Exploration returns deterministic counts, table IDs, policy excerpts and observations. No budget consumption or state change beyond gateway metadata.
2. Confirm formal run. Validate controls, idempotency key, role, quarter and budget. Single DB transaction locks/reserves cost, computes result and persists draft. Failure rolls back allocation.
3. Lead reviews and approves or returns. Approval opens only policy-backed findings, mapped to owning departments using original controls. Observations remain in report. Returning a draft is terminal for that run; rerun requires new allocation. This tradeoff is visible and needs review for production.
4. Manager submits structured, proposed correction. Server validates allowed corrected field using snapshot rules and stores proof hash; does not edit source. Historical SLA breach cannot be undone; preventive-control review is accepted as a simulated proposal only.
5. Another authenticated manager in the same department must witness; self-witnessing is rejected. Lead verifies proof and attests Gate 2 or returns for correction. Closure is explicitly simulated, not verification against a live enterprise system.
6. Manager may request a time-limited waiver instead; Compliance approves/rejects, separate from closure. Expired waivers reopen on register/overview access.
7. Ledger appends actor/role/dept, actual timestamp, action, target, detail and previous hash. SQLite/Postgres triggers block row update/delete under ordinary DB actions. Host/database owner can bypass; signed external audit anchoring is a future control.

## AI gateway and threat model
External inference defaults off; app only boots for synthetic dataset. Cloud sees a server-generated object of fixed catalog identifiers and generic labels (not user text, source values, IDs, policies, counts or audit evidence). No third-party vector API. Private model receives intent only, not raw source evidence; sensitive patterns are blocked. Hybrid defaults private; optional explicit operator flag allows catalog-only cloud mode for known intents, no provider failure escalates private work into cloud. Validate output against strict list schema, eligible IDs and max cardinality; reject arbitrary tool names/SQL. Agent cannot mutate anything. Model-down fallback is independent deterministic planning with clear status. No claim of free-form Text-to-SQL or full conversational generative synthesis in this release. The planner is a real provider adapter but requires a configured provider and model ID.
* Residual threats: PII detection by pattern is not a DLP certification; privacy relies chiefly on fixed outbound schema. Private runtime isolation, certificate validation, service permissions, model image integrity and TLS need deployment review. Cloud setting must not be used with customer data. No raw prompts stored in security log; browser responses remain scoped.
* Rate limiting: per-account logins; LLM and scan rate/size controls and external egress allowlist must be strengthened before real public unrestricted traffic. Invite-only demos recommended.

## UI design
Distinct NexaPay wordmark and new geometric mark (standalone original brand image not located in ZIP); minimal slate/indigo enterprise workspace. Original Three.js animated assurance object only on login, loaded separately; reduced-motion support. Main workspace focuses on actual KPIs, reliable evidence, pagination, distinct workflow actions, errors/empty/loading states. No stock template dependency or copyrighted software interface copying.
Navigation: overview, copilot, audit center, findings, policy library, exceptions, activity ledger, AI governance filtered by actor. Responsive sidebar supports mobile. All metrics are live from API.

## API contracts
Auth: POST /api/login /api/logout; GET /api/me /api/health.
Read: GET /api/overview /api/catalog /api/runs /api/runs/{id} /api/tickets /api/policies /api/events /api/security /api/waivers.
Query and execution: POST /api/copilot {query}, POST /api/runs {controls,request_key}.
Transitions: POST /api/runs/{id}/gate1; /api/tickets/{id}/proof; /api/tickets/{id}/witness; /api/tickets/{id}/gate2; /api/tickets/{id}/waivers; /api/waivers/{id}; PATCH /api/policies/{id}. Review endpoints use {approve,comment}. Scope errors 403/404, transition conflict 409, validation 422. /docs is FastAPI OpenAPI.

## Zero-spend deployment strategy
Start local on existing hardware. Use free quotas only where terms, memory, storage, egress and uptime permit. Same-origin Docker deployment to a free compute candidate with managed Postgres (e.g. Supabase connection) preserves state over restarts; no state on ephemeral filesystem. Docker Compose local and private network definitions included. Actual managed quotas, Docker runs and production database integration need verification on the target environment. No investment required to test local build; online provider-specific credentials and account provisioning not included. Public-demo accounts should be limited to invite-only; use generated passwords and a secure operator-controlled deployment.
Future: versioned migrations, PostgreSQL roles/backup/recovery, resource limits, object store for actual evidence, approved identity provider, model gateway through controlled network, private GPU inference, monitoring and load tests.

## Acceptance and remaining production gates
* Measured benchmark: 93 synthetic planted anomalies, 93 detected, 0 missed, 0 false positives on the twin; 41 policy-backed findings, 52 observations. This is seeded dataset accuracy, not holdout real-world compliance validity.
* Unit/integration tests verify auth, read-only source, policy statuses, budget concurrency, idempotency, approval separation, department scope, witness, waivers, sensitive prompt blocking and mocked model responses.
* Verified browser smoke: full role-separated audit lifecycle through Gate 2, mobile navigation, no page errors. Before pitching as deployed: configure and test actual LLM endpoint and provider retention; verify Docker/PG on actual host; demonstrate real target deployment restart and persistence; set TLS/cookies; verify access limits and network egress.
* Before customer data: validate control rules against regulator and organizational counsel; real evidence integration and authenticated attestation; customer tenant isolation; threat model/security assessment/penetration test; backup restore; load and resilience tests; audit retention, policy approvals, secrets rotation; model and dependency security; regulatory and contractual approvals. No regulatory certification claim.
