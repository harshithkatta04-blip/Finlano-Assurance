# Finlano Assurance — private reviewer guide

**For authorized reviewers only.** This guide is not part of the served website. Use the local password printed on first setup (or unique passwords for a controlled remote evaluation); never display it on a presentation screen. These accounts are synthetic and share a local evaluation password for convenience, not a production identity design.

| Role | Employee ID | Responsibility |
|---|---|---|
| Chief Audit Executive (CAE) | E-1304 | Authorizes scope and resources; releases consolidated reports |
| Junior Auditor | E-0010 | Executes approved controls, records effort, submits report |
| Lead Auditor | E-0006 | Independently reviews report, accepts findings, verifies remediation |
| Procurement Business Manager | E-0004 | Proposes corrective action or requests temporary exception |
| Independent Procurement Witness | E-0008 | Separate same-department identity confirms proposed correction |
| Compliance Officer | E-0005 | Reviews policy versions and time-limited exceptions |
| Platform Administrator | E-9000 | Operational health, jobs, backup metadata; no evidence or approvals |
| Executive Oversight | E-2002 | Read-only aggregate assurance and resource oversight |

## Automated verification

You do not need to repeat this journey manually after every change. The Windows QA launcher **Verify-Finlano.ps1** uses disposable state and runs backend, browser workflow, UI and interrupted-draft recovery checks. Run it in a new terminal after installing the environment. It does not verify a live provider or production infrastructure.

Administrator can sign in first to verify readiness, then sign out before the audit walkthrough. No need to manually approve routine tests within the authorized scope.

## Full walkthrough (use a fresh local state)

For the frozen five-role presentation, use **DEMO-START-HERE.md**. This full walkthrough is retained for QA and optional governance scenarios.

1. **CAE → Engagements → New engagement.** Title: Quarterly vendor approval review. Objective: Review maker-checker segregation of duties. Select only Vendor maker-checker. Retain assigned junior and lead, set estimate 360 minutes and ₹3,500. Create proposal (use the guided topic selector and Suggest plan, or editable manual values). Wait for Draft saved before leaving. Record a meaningful reason and click **Authorize scope & reserve** (Gate 0).
2. **Junior → Engagements → Quarterly vendor approval review.** In Run an audit query within scope, enter `Check vendor maker checker`, then Run query. Expect six policy-backed candidates on the original synthetic snapshot. No individual approval is required for these authorized tests. An out-of-scope query such as `Check MFA` is blocked. The separate Audit Copilot permits exploration; exploration does not open tickets.
3. **Junior:** log 60 minutes of actual effort (evidence validation), record submission reason, submit consolidated report. Actual human work counts immediately; a report return does not erase time. An automated test does not itself count as human hours. Further allocation requires a CAE amendment if exhausted.
4. **Lead → Engagements → same engagement.** Inspect candidates and their policy evidence. Select all policy-backed candidates; accept six findings and review report, or return with explanation if evidence is inadequate. No business tickets exist yet.
5. **CAE → same engagement.** Inspect independent review, record release reason, select Release report & open tickets (Gate 1). Six tickets should be created; unused commitment is released. Duplicate active findings are deduplicated. Executive can see engagement summary but cannot release or inspect the detailed report.
6. **Business manager → Findings & remediation → choose a vendor maker-checker finding.** Note the current `created by` value. Enter a distinct active procurement employee ID in Corrected field: approved by — E-0004 is valid if it differs from created by; otherwise use E-0008. Add a correction summary of at least 20 characters and submit for independent review. Expect Witness required. This does not update the read-only source system.
7. **Witness → Findings & remediation → same ticket.** Review the proposed correction, add a note and Approve. The submitter cannot witness their own action. Expect Proof review.
8. **Lead → same finding.** Examine evidence and witness information, record a review note, Approve (Gate 2). Expect Closed. A lead must not close an unwitnessed correction; returned proof remains open for revision.
9. **Business manager → different open ticket → Request exception.** Choose a future expiry and enter a meaningful justification. Submit exception request.
10. **Compliance officer → Exceptions.** Review the request, record independent reasoning, then Approve or Return. A temporary approved exception is not a remediation closure; expiry reopens the finding. Check Policy library for version status. Changing a policy version affects future tests; do not alter the policy used by the walkthrough until it is complete.
11. **Executive → Overview / Engagements.** Check overall exposure, spend and capacity. Executive does not execute tests or make audit decisions.
12. **Authorized audit roles → Activity ledger.** Review recorded handoffs and timestamps. Sign out after each identity.

## Verify expected controls

- Junior cannot authorize resources, release reports, accept findings on behalf of lead, or close remediation.
- Lead is independent from the preparer; CAE release comes after lead review.
- Business managers only see their department's tickets; witness must be different from submitter.
- Only policy-backed accepted findings can become formal tickets. Observations remain visible for investigation.
- Budget distinguishes reserved capacity, actual effort and unused capacity. No double counting for retried effort requests.
- The evaluation starts at a synthetic quarter baseline of 576 hours actual; the example adds one hour. Real usage rates and budgets require configuration with a client.
- Source data is read-only. The system checks correction proposals and records review, but does not claim proof from live payment systems.

## Recovery during a local review

If the first-run password is lost, stop the server and run the reset command from the extracted folder:

```powershell
.\.venv\Scripts\python.exe -m backend.bootstrap --reset-passwords
```

This rotates all synthetic provisioned reviewer accounts, invalidates active sessions, and prints a new private password. It preserves audit state. Restart Start-Finlano.ps1 afterward.

For an entirely fresh walkthrough, stop the server, rename the `runtime` directory to a backup name, and start again. A new local state and reviewer password are created; the previous state remains in the backup. Do not do this on a real or shared environment.
