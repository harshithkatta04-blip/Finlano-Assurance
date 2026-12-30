# Security policy

## Evaluation boundary

Finlano Assurance is a synthetic-data technical evaluation. Do not upload, query, or import actual payment, cardholder, customer, employee, vendor, or confidential business records. An internet-accessible sign-in screen does not make the application approved for real customer data.

## Model and data boundaries

- External inference is opt-in and only permitted for exact public educational topics in the synthetic evaluation. The external model receives a canonical, server-defined public topic label, not original audit queries, internal control plans, or record evidence. All audit execution remains local.
- Private inference can receive audit query text; its privacy depends on where the model server is hosted and how access, logs, storage and egress are controlled.
- Unsupported queries require clarification; validated controls execute locally using bounded read-only evidence access. Provider failure does not authorize a private-to-cloud fallback.
- Neither model can independently release an audit report or approve remediation.

These are application-level design controls, not a general guarantee against disclosure. The evaluation is not a substitute for approved data classification, independent penetration testing, or contractual/provider review.

## Responsible review

Use only the supplied synthetic dataset and accounts you have been authorized to access. Do not attempt to disrupt the live demo or scan it beyond ordinary authorized review. Run negative tests and recovery drills on an isolated local instance.

For a suspected vulnerability, use GitHub private vulnerability reporting if enabled, or contact the maintainer privately through an agreed channel. Include the affected version, reproduction steps using synthetic data, and expected versus observed behavior. Do not post exploit details, credentials, tokens, actual data or access logs in public issues.

## Secrets and deployment

Keep environment files, API keys, database passwords, generated reviewer credentials, runtime databases, backups and tunnel authentication tokens out of commits and public screenshots. Use independent credentials for each authorized reviewer; rotate credentials if exposed. Keep the private inference and database ports off the public internet. The live demo is a single-host evaluation; external monitoring, production-grade identity and isolation, a tested PostgreSQL recovery plan, security sign-off and availability objectives are required before handling real customer workloads.

See [operations runbook](OPERATIONS-RUNBOOK.md) and [deployment readiness](DEPLOYMENT-READINESS.md) for the local evaluation procedures and remaining gates.
