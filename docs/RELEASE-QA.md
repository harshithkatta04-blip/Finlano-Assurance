# Release QA — Finlano v0.5.0

## Why the previous release was inadequate
The former suite prioritized happy-path lifecycle and role access. It did not test keyboard-noise comments, accidental destructive button clicks, same-page reload restoration, draft ownership, network interruption, or interactive metric navigation.

## Defects addressed
| Defect | Correction |
| --- | --- |
| Meaningless notes could change state | Shared Python validators for titles, objectives, audit-related decisions, effort, corrective evidence and exception justification. Client-side hints; server authoritative. This is heuristic validation, not a guarantee of semantic truth. |
| Cancel operated immediately | Explicit user confirmation plus server confirmation required; Gate 0 cannot be used as an alternate cancellation path. |
| Unsaved text disappeared on reload | Per-account/per-record server drafts, route restoration, save status, retry after load/save failure, unload warning while pending. No browser local-storage audit text. Last acknowledged save is the recovery point. |
| Manual planning | Guided templates and control-selection assistant. Default planning is rules-based; optional configured provider selects only validated control IDs. Estimates are illustrative role-based allowances. |
| Weak resource feedback | Proposed and actual allocations, warning at constrained capacity, recommended cost computed from role effort. |
| Static dashboards | Clickable authorized metrics, scoped severity/status counts, filters, workflow shortcuts and guided audit-topic proposals. |
| Draft isolation | Account-bound writes, assignment/department checks, typed field shape checks, no unauthenticated access. |
| Broad lead activity visibility | Limit lead/junior activity records to their own work and assigned engagement/finding targets. |
| Sensitive credentials in deployment | Generated credentials, optional unique password rotation, configuration preflight and controlled remote-demo guide. |

## Automated acceptance criteria
- Reject blank, repeated, keyboard-noise and unrelated audit decision inputs before state mutation.
- Reject invalid cancellation calls; dismissing the confirmation must leave the status unchanged.
- Reject a formal query outside authorized control scope; deterministic guided suggestions never authorize or execute an audit.
- Restore plan title/objective, review note and remediation summary after browser reload; validate private draft storage.
- Simulate a network load failure and a network save failure, retry and restore acknowledged values.
- Carry one full engagement through authorization, authorized query, actual effort, report submission, independent lead review, CAE release, executive oversight, manager correction, witness, lead closure and compliance exception.
- Verify authorization, CSRF/header checks, resource contention and idempotency of identical effort/test requests, source immutability, model gateway with mocked response, policy and waiver behavior.
- Exercise all six role dashboards, public sign-in, navigation and responsive layout at 390 px.
- Verify unique synthetic account passwords and local configuration checks.
- Confirm no runtime DB, credentials, cache, installed modules or test account state in release ZIP.

## Boundaries
No exhaustive semantic language verifier, live model accuracy test, load/security certification, Windows-host execution test, PostgreSQL runtime verification or real source connector is claimed. Unacknowledged drafts can be lost after abrupt close or offline shutdown. Concurrent tabs writing the same draft use last-write-wins semantics; no multi-user draft merging is offered. A customer-facing production release requires separate evidence, organizational approval, integrations and target infrastructure testing. The actual customer-data safety lock remains enabled.
