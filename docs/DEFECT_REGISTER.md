# Re-engineering defect register
> Historical v0.1 defect register. See ENGAGEMENT_WORKFLOW.md for the current workflow.
| Original issue | Resolution in rebuild | Status |
|---|---|---|
| Compliance Officer controls Gate 2 contrary to original Three Lines Model | Both lead gates, distinct department witness and authenticated identity | Tested |
| Shared hardcoded password and fallback secret | Provision generated credential; scrypt; required secret; revocable short session | Tested |
| Role only JWT, no department scope | Identity checked against state record; department filters and transition guards | Tested |
| Hardcoded department and high severity | Explicit versioned catalog routes based on supplied control ownership; risk tier for policy matching | Implemented; owner mapping is MVP assumption |
| Duplicate synthesis function | Replaced with bounded LangGraph planning, deterministic execution and transparent failure state | Tested using mock LLM; no live key |
| Uncontrolled context to LLM | Fixed external allowlist, no raw text or results, schema verification | Mock transport tests pass |
| V1 leakage / conflicting clauses | Exact effective active V2 lookup + local lexical search; distinct clauses | Tested |
| Budget race / double submit | Atomic lock and server-costed reservation + idempotent request key | SQLite concurrency tested; PG path untested |
| Unverified remediation reference | Structured corrected-field proposal, digest, independent manager witness then lead verification | Synthetic workflow tested; real operational proof not verified |
| Contradictory benchmark | Independent seeded anomaly oracle against original clean twin | Verified |
| Unpinned packages and runtime artifacts | Pinned Python direct deps / lockfile for Node; excludes old runtime checkpoints, DB WAL and node_modules | Builds successfully |
| Monolithic JS UI | Components within TypeScript entry + separate API and 3D module, role views | Build and full browser smoke pass; component extraction and typed API schema further work |
| No operational run recovery | Durable DB review state; formal compute synchronous in transaction | DB reopen/startup tested; process crash recovery on deployment pending |
| Waivers could hide risk permanently | Explicit expiry, reopen on access, compliance-only decision | Tested |
| Missing official standalone logo | Kept wordmark from old UI; temporary distinct CSS mark for review | Awaiting supplied logo |
