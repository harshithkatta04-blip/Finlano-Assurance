# Finlano — controlled evaluation / pilot checklist

The shipped source is synthetic-only. Do not connect it to production financial systems, real PAN/cardholder records, employee identities, or confidential client data. Configuring a model does not establish production readiness.

## LLM configuration
Start with LLM_MODE=disabled to validate deterministic workflows.
For a private OpenAI-compatible endpoint, copy .env.example to .env and set:
LLM_MODE=private
PRIVATE_LLM_URL=http://127.0.0.1:11434/v1
PRIVATE_LLM_MODEL=<your installed approved model>
PRIVATE_LLM_KEY=<only if authentication required>
EXTERNAL_LLM_ENABLED=false

For an approved public provider and synthetic data only:
LLM_MODE=cloud
EXTERNAL_LLM_ENABLED=true
CLOUD_LLM_URL=<approved OpenAI-compatible base URL>
CLOUD_LLM_MODEL=<approved model ID>
CLOUD_LLM_KEY=<provider key>
No original query, evidence, user identifiers, or policy text are sent to the cloud planner. Only fixed control labels and IDs are transmitted. Private routing may send the question to the private endpoint. Provider output is schema-validated against the allowed tool catalog. Provider failure is labeled and falls back only to deterministic controls; no provider crossover occurs.

Never put secrets in screenshots, source or Git. Restart after changing configuration.
Test the guided planner and Copilot with a supported synthetic question, then check the governance activity. Verify the actual model route, not only the text response.

## Controlled remote demo (not public production)
Use a restricted, authenticated network or VPN, HTTPS, a securely configured PostgreSQL database and private credential provisioning. For the TLS endpoint set SECURE_COOKIE=true; do not use this setting on plain HTTP localhost. The default launcher is loopback-only. Never expose its shared local reviewer credentials publicly. Use the unique-password rotation command before any controlled remote evaluation:
python -m backend.bootstrap --reset-passwords --unique-passwords

Run python -m backend.preflight --remote before starting a restricted demo. It checks configuration, not infrastructure or live inference. Have a responsible operator validate TLS, firewall, identity, recovery and backup policy independently.

## Remaining production gates
- Customer security, privacy and audit governance signoff.
- Real source connectors, segregation of duties and evidence verification in operational systems; corrections in this release are structured simulated proposals.
- Enterprise SSO, identity lifecycle and recovery procedures, mandatory MFA policy and per-tenant/domain access policies. Optional operator-enrolled TOTP is implemented for the synthetic workspace.
- Independent penetration testing; load, disaster recovery, durability and backup restore verification on target infrastructure.
- Accuracy evaluation using independently labeled realistic test cases, live-model security evaluation and model governance.
- External deployment monitoring, paging and escalation, cost guardrails, service ownership and incident escalation. Local telemetry and readiness probe are implemented; no hosted on-call integration has been verified.
- Retention, jurisdiction and access controls approved by the client.
Do not describe this package as production-certified or safe for live regulated payment data.
