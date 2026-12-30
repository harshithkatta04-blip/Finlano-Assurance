# Workflow and routing upgrade

## Deploy safely
This is an additive database migration: startup creates the requests table without resetting the existing database. Back up the live PostgreSQL database and keep .env private before changing branches. Do not execute demo bootstrap with reset-passwords. Build the frontend, run the verification workflow, then restart the same application process. A GitHub push alone does not restart a laptop-hosted ngrok deployment.

## Demo
1. Sign in as Junior Auditor, open an authorized engagement. Expand Capacity & change requests → Request a change.
2. Request 60 additional minutes with a reason. Record already-worked minutes only if they have not previously been logged. The additional forecast does not count as actual cost; any actual overrun is recorded on submission.
3. Chief Audit Executive → Overview → Resolve change request. Approve 30 minutes, full amount or decline. Approval reserves at the requester's configured hourly rate. Previously recorded actual work remains in the ledger.
4. Junior can resume formal handoff after the request is resolved and actual effort is within the allocation. A scope amendment adds supported controls and requires re-review. A staffing change requires a distinct active account for that role; a workspace with just one auditor cannot demonstrate replacement until another eligible account exists.
5. Copilot prompts: "Check admin MFA" (local deterministic); "Investigate administrator authentication risks" (private if recognized and configured); "What is MFA?" (public educational explanation through Gemini when opted in). No cloud fallback for internal audit queries.

## Configuration
Existing LLM_MODE=hybrid, EXTERNAL_LLM_ENABLED=true, SYNTHETIC_DEMO=true and HYBRID_CLOUD_FOR_CATALOG=true remain supported. The last flag now enables external public education only. Configure existing private and cloud endpoint/model settings; no new secret is needed. An external explanation is educational, not audit evidence. Policy retrieval and contextual summaries remain local.

## Boundaries
This increment does not add live payment data connectors, named remediation owners/deadlines, independent source retesting, a quarterly budget rollover UI, SSO, or enforce separate lead/CAE timesheets. Existing source data remains synthetic and immutable. No enterprise workload or provider uptime is claimed from unit tests.
