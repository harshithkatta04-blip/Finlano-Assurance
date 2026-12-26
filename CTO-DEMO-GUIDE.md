# Finlano — pitch and technical review

## Positioning
Finlano is a human-governed agentic audit workspace for a fictional global payments organization. The evaluation uses synthetic data only; the AI is constrained to a validated control catalog, reads no unrestricted SQL, and does not make final assurance decisions.

## Demonstrate these six scenarios
1. Sign in as CAE. Create a suggested vendor maker-checker plan, reload to show draft persistence, authorize the scope and reserve resources.
2. Junior: run a query inside the authorized scope. See queued/running/succeeded and resulting evidence. Try a query outside scope and a nonsense string; both are rejected. Record actual human effort separately.
3. Lead: review and accept evidence; CAE releases the report; managers remediate and a distinct witness confirms. Lead verifies closure. Show resource and activity ledger.
4. Administrator E-9000: show health, worker heartbeat, durable job counts, latency and recent sanitized errors; verify there are no audit decisions or evidence screens.
5. In an isolated QA database, run the crash/retry, readiness and backup/restore tests. Demonstrate recovery without duplicate test results; do not intentionally crash a shared presentation server.
6. Use an approved model configuration on synthetic data only. Show the actual routing events and repeat the deterministic fallback test. Live model inference is not preconfigured or verified by this release.

## Questions to anticipate
- **How much data?** Local dataset and QA only; no global transaction throughput claim. Audit execution is a bounded control-query workload, not a real-time payment processing switch.
- **Does it replace auditors?** No. Routine tests run within authorized scope; report release, exceptions and evidence closure require authorized humans.
- **Confidentiality?** External planner receives fixed control identifiers and labels only; private model may receive audit queries. No real customer data in this evaluation. Client deployment requires binding approvals for inference, infrastructure and data.
- **2 AM outage?** Persistent jobs, independent probe, readiness, request IDs, verified snapshots and documented recovery; external monitoring/paging and a staffed on-call rota must be configured.
- **ROI?** Track human minutes, cost and compute independently. Compare measured baseline and pilot workflow; do not invent savings.
- **Scale?** PostgreSQL configuration and durable database queue are architectural paths; distributed load, failover and customer-specific security acceptance remain separate gates.
