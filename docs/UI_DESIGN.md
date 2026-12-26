# NexaPay v0.3 — Product design system

## Design intent
An original, enterprise-focused interface. The supplied HTML is reference material only; the app does not embed or reproduce it. It retains the NexaPay wordmark and adapts the existing application mark in mineral teal.

- Public experience: deep ink / mineral teal / pale mint, editorial hierarchy, original WebGL globe. The globe depicts the concept of a distributed assurance network, not live locations or financial flows.
- Workspaces: light neutral canvas, dark sidebar, consistent data surfaces. High-signal amber for attention, green for completed/authorized states, red for errors. Motion is restricted to the public illustration; evidence and approval controls are stable.
- Typography: local system font stack, no font downloads; consistent scale with responsive wrapping.
- Information architecture: workspace and governance groups, only role-authorized links, search by page name, direct role-action queues.
- Privacy: landing figures refer to the fixed synthetic baseline; signed-in metrics come from API records. Executive oversight is summary-only. No raw customer data is present.

## Role home pages
| Role | Primary action | Decision context |
|---|---|---|
| Chief Audit Executive | Plan engagement | Gate 0 / release queue, capacity, finding totals |
| Junior Auditor | Audit Copilot | Assigned engagements, tested controls, priority candidates |
| Lead Auditor | Review engagements | Gate 1 queue, Gate 2 verification, open findings |
| Business Manager and witness | Open assigned findings | Department remediation status |
| Compliance Officer | Review exceptions | Active policies, pending exceptions, model mode |
| Executive | View engagements | Released reports, open findings, capacity; read-only |

The engagement workspace retains proposal, authorization, scoped query execution, effort, consolidated report submission, review and release. Existing findings and remediation, policy library, exceptions, and activity/AI governance views use the shared visual system.

## Interaction and accessibility
- Keyboard focus indicators, skip link, responsive mobile sidebar, dialog keyboard handling, password visibility toggle and reduced-motion support.
- The Three.js scene is lazy loaded; animation can be paused and stops visual updates when hidden or offscreen. The illustrative mobile login uses a simpler layout; the public landing maintains the animated scene.
- No automatic sound, motion over financial figures, fake activity or artificial KPI growth.
- QA includes Chromium desktop (1440×960) and mobile (390×844), role navigation and core workflow; a complete accessibility conformance audit and cross-browser/device lab are not included.

## Technical limits
The Three.js bundle is separately lazy loaded. Vite reports a large-chunk advisory, not a build failure. Model integration, live enterprise connections and production hardening remain prior release gaps. No public deployment was performed.
