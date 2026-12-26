# v0.2 decision and accountability model
This is an engineering design for a fictional global payments company, not a description of Stripe's internal processes.

| Stage | Actor | Automation | Human decision |
|---|---|---|---|
| Proposal | Chief Audit Executive | Validate assigned roles and scope | Define objective and estimate |
| Gate 0 | CAE | Atomically reserve quarterly resources | Authorize plan |
| Test execution | Assigned junior | Natural-language bounded planning, validated read-only control execution, policy matching, evidence hash, priority candidate alert | Select a question or authorized controls; inspect evidence |
| Report | Assigned junior | Consolidate latest results from every approved control | Submit work and actual time |
| Gate 1 | Assigned lead, then CAE | Enforce independence and policy-backed selections; recheck current policy; deduplicate remediation tickets | Lead accepts/excludes or returns findings; CAE releases or returns report |
| Remediation | Department business manager and separate witness | Validate corrected fields and preserve proof hashes | Manager proposes correction, witness attests |
| Gate 2 | Assigned lead | Revalidate evidence and independent witness workflow | Close or return remediation |
| Governance | Compliance officer | Policy state, expiry checks, exceptions and logs | Review time-limited waivers |
| Oversight | Executive | Summary of latest statuses and resource utilization | Read-only, no operational approval |

## Resource walkthrough
Example: baseline 576 hours and ₹288,000 actual; quarter limits 600h and ₹300,000. Gate 0 authorizes 6h / ₹3,500. Available capacity becomes 18h / ₹8,500; actual is unchanged. Junior logs 60 minutes at ₹500/h. Actual is 577h / ₹288,500; remaining reservation 5h / ₹3,000; available capacity remains 18h / ₹8,500. If the report is returned, that recorded effort is retained. If ultimately released or cancelled without further work, the unused reservation is released; available is 23h / ₹11,500. The automated scan is measured in milliseconds and is not a substitute for human effort or provider cost accounting.

## Current boundaries
- Synthetic snapshot only; no live payment system integration or certification.
- No unreviewed candidate creates a ticket; priority candidate alerts appear in application, not external notification systems.
- Scheduled monitoring, notification delivery, real source connectors, resource-rate configuration and timesheet approval/correction are planned gaps, not implemented features.
- Evidence is reconstructed from read-only rules; no free-form SQL, no unrestricted model writes.
- Cloud model routing, when configured and enabled, sends only allowlisted catalog IDs/labels; private mode accepts the query after pattern checks. No provider connection is configured by default. Mock tests verify envelope boundaries, not provider retention/security guarantees.
- CAE estimates and rate defaults are demo assumptions, not actual Stripe operating metrics.
