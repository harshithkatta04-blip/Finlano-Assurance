# Finlano Assurance — v0.7.0

A hardened local, synthetic-data evaluation release of an agentic internal-audit workspace for a fictional global payments company. It includes the complete frontend and backend, the prebuilt UI, the read-only source data, audit controls, persistent workflow state, and tests.

## Frozen demonstration

Start with **DEMO-START-HERE.md** for the five-role walkthrough. The optional profiles and independent witness controls remain intact; the application is unchanged from the verified v0.7.0 release.

## Start on Windows

1. Extract the entire ZIP into a new folder. Do not run the script from inside the ZIP.
2. Open the extracted folder in PowerShell. Confirm that `requirements.txt`, `backend`, `frontend` and `Start-Finlano.ps1` are visible at this level.
3. Install Python 3.12 if needed, and run:

   ```powershell
   powershell -ExecutionPolicy Bypass -File .\Start-Finlano.ps1
   ```

4. On first startup, the terminal prints a randomly generated local reviewer password and the provisioned accounts. Save the password securely. It is not in the public UI.
5. Open http://127.0.0.1:8000 in your browser, select Sign in and use the private reviewer guide. Leave PowerShell open while reviewing. Ctrl+C stops the server.

First startup requires an internet connection for Python dependencies. Node.js is not required to run the shipped UI. Existing account passwords and audit state are preserved on restart.

## Linux / macOS or manual start

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m backend.bootstrap
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --no-access-log
```

## Enterprise evaluation upgrades
- Separate Platform Administrator workspace; only operational metadata, not audit evidence or approvals.
- Durable audit execution queue with bounded retries, database leases, stable request keys and persisted job status.
- Database/source-aware readiness, separate liveness, sanitized request correlation IDs, bounded process metrics, worker heartbeats.
- Verified SQLite snapshots and safe restore to a different path; optional enrolled TOTP MFA with encrypted seeds and replay rejection.
- See OPERATIONS-RUNBOOK.md and CTO-DEMO-GUIDE.md for operational review, limitations and pilot gates.

## Prior workflow refinements retained

- Server-side validation rejects obvious keyboard noise, placeholders, unrelated decision notes, blank values and bad input; client hints mirror the checks.
- Confirmation before cancellation, report release, independent approval and policy changes. Cancellation also requires a server-side confirmation field.
- Account-scoped database drafts for planning, effort, decisions, query text and remediation. Wait for **Draft saved**; reload restores the same workspace and saved text. During a save the page warns before leaving. A network interruption before acknowledgment may lose the latest unsaved edit. Drafts are not stored in browser local storage. Copilot response history is not persisted.
- Guided editable planning suggestions and note templates, with explicit deterministic/model-assisted labeling. Human reviewers still validate evidence and own decisions.
- Interactive dashboard metrics, scope-aware severity/status charts, capacity warning and working drill-downs.

## Optional upgrade from v0.4.0

Extract this archive into a new folder. For a clean evaluation, do not copy the old runtime database. To retain existing local history, stop both applications, back up the old folder, copy its `runtime` directory and private `.env` into this release, and then run the launcher. New tables are created at startup. Existing audit records (including cancelled engagements or bad historical notes) are not silently rewritten. Migration with a real existing Windows state has not been tested; keep the backup.

## Review

Read **REVIEWER-GUIDE.md** privately before the presentation. The guide contains role IDs, complete test journeys, and expected outcomes. Do not share the reviewer password or project archive with a public audience.

## Developer notes

To modify the UI, run `cd frontend`, `npm ci`, and `npm run build` using Node.js 22+; restart the backend if required. The server serves the bundled build, not the source files. Run backend tests from the project root:

```bash
python -m unittest discover -s tests -p test_system.py -v
```

Browser tests require Playwright and a fresh disposable local state. On Windows, optional `Verify-Finlano.ps1` installs Playwright/Chromium and executes the regression suite against a disposable DB. Run it in a new PowerShell window with no server on port 8789. See source for environment variables. The default LLM mode is disabled: supported natural-language queries use a deterministic catalog router. Optional private-model and restricted external-model configuration appears in **.env.example**. Never enable external models for confidential inputs.

For model configuration and controlled remote evaluation, see **DEPLOYMENT-READINESS.md**.

## Scope and limitations

No public deployment has been made. This release supports local synthetic-data evaluation only. Real customer data is expressly unsupported. Production onboarding still requires independent security testing, identity integration, data classification and isolation, source connector validation, recovery and operations testing, and organizational approvals. Optional live LLM inference and Docker/PostgreSQL deployment are not certified by this release. No regulatory compliance certification is claimed. Local default state is SQLite; the historical source snapshot is not changed by remediation. Proof is a structured proposal/witness workflow, not a live source-system change.

The architecture documents under docs describe the inherited design and implementation; they may use the former project name. Some synthetic policy/source records retain their original identifiers. This preserves evidence and benchmark reproducibility.
