# Finlano Assurance — Frozen demo scope

This is the final five-role demonstration of the previously verified v0.7.0 application. Its runtime, UI, synthetic dataset, automation, validation and governance behavior are unchanged. Only the demo documentation is simplified. Do not deploy with confidential or real payment data.

## Start here

Extract the complete archive into a new folder, open PowerShell in that folder, and run:

```powershell
powershell -ExecutionPolicy Bypass -File .\Start-Finlano.ps1
```

Open http://127.0.0.1:8000. The initial local reviewer password is generated in the private terminal. Never display it to the audience. A fresh state is recommended for the demo.

## Five core roles

| Role | Employee ID | Core purpose |
|---|---|---|
| Chief Audit Executive | E-1304 | Plans, authorizes resources and formally releases reports |
| Junior Auditor | E-0010 | Runs authorized audit queries, validates evidence and submits reports |
| Lead Auditor | E-0006 | Independently reviews findings and verifies remediation |
| Business Manager | E-0004 | Proposes corrective action |
| Platform Administrator | E-9000 | Monitors operations, reliability and recovery without access to audit decisions |

The executive and compliance profiles remain available for optional demonstrations, not mandatory handoffs. An independent witness is a separate identity of the business-manager role (E-0008), not an additional role type. A guarded correction must still be independently witnessed before closure. Do not bypass this control for the demo.

## Main demonstration — one business story

**1. CAE — plan and authorize.** Open Engagements > New engagement. Use the planning topic Vendor maker checker. Title: Quarterly vendor approval review. Objective: Review vendor approvals for segregation of duties. Select only the vendor maker-checker control, retain the assigned junior and lead, use 360 estimated minutes and ₹3,500 estimated cost. Create the proposal. Enter the decision reason: Authorize the scoped vendor segregation of duties review and reserve the assigned resources. Authorize scope & reserve. Show that actual effort and reservations are separate.

**2. Junior — execute within scope.** Open the engagement and run: Check vendor maker checker. The synthetic snapshot should produce six policy-backed candidates. Show the job status, evidence, policy reference and no per-test human approval. An unrelated MFA query is blocked, as is a nonsense query. Log 60 minutes for evidence validation with a meaningful description; submit the consolidated report with a substantive reason. Automated compute time is not counted as human hours.

**3. Lead and CAE — review and release.** The lead independently inspects the evidence, accepts the six policy-backed findings and reviews the report (with a meaningful reason). CAE formally releases the independently reviewed report and opens remediation tickets. Unused reserved resources are released. Review the budget and activity ledger.

**4. Business manager — corrective action.** Open one procurement finding. Propose a distinct active procurement approver, different from the creator, and record a meaningful correction summary. Submit it. Show the Witness required status, which proves that the app prevents self-approval. This is the primary five-identity demo stopping point for remediation.

**Optional closure (same business-manager role, second identity):** Sign in as E-0008, review the proposed correction and independently approve it; sign in again as the lead E-0006 and verify the witnessed proof with a review note. The selected finding can now be closed. Exact evidence field guidance is in REVIEWER-GUIDE.md. The simulated correction does not change the read-only source DB.

**5. Platform Administrator — operational assurance.** Open Operations. Show state/source readiness, worker heartbeat, job counts, latency and sanitized incident data. Explain that the admin cannot approve audits or see audit evidence. Do not intentionally crash the demo server; use the documented isolated crash drill and QA results.

## LLM and deployment

The default works with a bounded deterministic catalog router even with no model API configured. Configure a private-model endpoint or a restricted public provider using DEPLOYMENT-READINESS.md and .env.example. Verify the actual model route using synthetic data before presenting; do not call deterministic routing a live LLM. Never use real confidential records in this release.

Default startup is local-only. No public deployment has been made. Review target infrastructure, secrets, security, backups, identity and network access separately before restricted remote evaluation.

## Freeze rules

- No additional role types, agents, pages or feature expansion for the pitch.
- Preserve the approval, segregation-of-duties, budget, evidence, and reliability controls in v0.7.0.
- Only fix release blockers discovered in QA or live-model configuration. Re-run affected tests when changes are made.
- Do not claim production certification, zero downtime, or global throughput. Use measured local results in docs/FINAL-RELEASE-QA.md.
- Full optional review scenarios remain in REVIEWER-GUIDE.md; verification commands remain in Verify-Finlano.ps1.

The original v0.7.0 tests passed before this documentation-only packaging. No live model, new deployment, or new runtime functionality is claimed by this frozen demo package.
