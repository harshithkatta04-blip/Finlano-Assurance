import os
import json
import random
import sqlite3
from datetime import datetime, timedelta

random.seed(42)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
POLICY_DIR = os.path.join(DATA_DIR, "policies")

os.makedirs(POLICY_DIR, exist_ok=True)

CLEAN_DB = os.path.join(DATA_DIR, "clean_grc.db")
MESSY_DB = os.path.join(DATA_DIR, "messy_grc.db")
APP_DB = os.path.join(DATA_DIR, "app_state.db")

# ---------------------------------------------------------------------------
# 1. Shared 14-table GRC schema (clean_grc.db & messy_grc.db)
# ---------------------------------------------------------------------------
GRC_SCHEMA = """
CREATE TABLE departments (
    dept_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    head_emp_id TEXT NOT NULL
);

CREATE TABLE employees (
    emp_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    role TEXT NOT NULL,
    dept_id TEXT NOT NULL,
    manager_id TEXT,
    status TEXT NOT NULL
);

CREATE TABLE vendors (
    vendor_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    category TEXT NOT NULL,
    risk_tier TEXT NOT NULL,
    onboarded_date TEXT NOT NULL,
    status TEXT NOT NULL
);

CREATE TABLE vendor_approvals (
    approval_id TEXT PRIMARY KEY,
    vendor_id TEXT NOT NULL,
    created_by TEXT NOT NULL,
    approved_by TEXT NOT NULL,
    approval_date TEXT NOT NULL,
    due_diligence_complete INTEGER NOT NULL
);

CREATE TABLE vendor_contracts (
    contract_id TEXT PRIMARY KEY,
    vendor_id TEXT NOT NULL,
    soc2_expiry_date TEXT NOT NULL,
    dpa_signed INTEGER NOT NULL,
    annual_value_inr REAL NOT NULL,
    status TEXT NOT NULL
);

CREATE TABLE access_logs (
    log_id TEXT PRIMARY KEY,
    emp_id TEXT NOT NULL,
    system_name TEXT NOT NULL,
    access_level TEXT NOT NULL,
    granted_date TEXT NOT NULL,
    revoked_date TEXT,
    mfa_enabled INTEGER NOT NULL
);

CREATE TABLE security_incidents (
    incident_id TEXT PRIMARY KEY,
    system_name TEXT NOT NULL,
    severity TEXT NOT NULL,
    detected_at TEXT NOT NULL,
    reported_to_reg_at TEXT,
    status TEXT NOT NULL
);

CREATE TABLE data_privacy_requests (
    request_id TEXT PRIMARY KEY,
    customer_region TEXT NOT NULL,
    request_type TEXT NOT NULL,
    received_date TEXT NOT NULL,
    completed_date TEXT,
    status TEXT NOT NULL
);

CREATE TABLE regulatory_obligations (
    obligation_id TEXT PRIMARY KEY,
    framework TEXT NOT NULL,
    rule_name TEXT NOT NULL,
    jurisdiction TEXT NOT NULL,
    due_date TEXT NOT NULL,
    owner_dept_id TEXT NOT NULL
);

CREATE TABLE regulatory_filings (
    filing_id TEXT PRIMARY KEY,
    obligation_id TEXT NOT NULL,
    period TEXT NOT NULL,
    filed_date TEXT NOT NULL,
    status TEXT NOT NULL,
    prepared_by TEXT NOT NULL,
    reviewed_by TEXT NOT NULL
);

CREATE TABLE transactions_sample (
    txn_id TEXT PRIMARY KEY,
    merchant_id TEXT NOT NULL,
    amount_inr REAL NOT NULL,
    txn_date TEXT NOT NULL,
    aml_flagged INTEGER NOT NULL,
    retention_verified INTEGER NOT NULL
);

CREATE TABLE controls (
    control_id TEXT PRIMARY KEY,
    control_name TEXT NOT NULL,
    risk_area TEXT NOT NULL,
    owner_dept_id TEXT NOT NULL,
    policy_id TEXT NOT NULL
);

CREATE TABLE control_tests (
    test_id TEXT PRIMARY KEY,
    control_id TEXT NOT NULL,
    auditor_id TEXT NOT NULL,
    test_date TEXT NOT NULL,
    result TEXT NOT NULL,
    hours_spent REAL NOT NULL,
    cost_inr REAL NOT NULL
);

CREATE TABLE audit_findings (
    finding_id TEXT PRIMARY KEY,
    test_id TEXT NOT NULL,
    control_id TEXT NOT NULL,
    severity TEXT NOT NULL,
    summary TEXT NOT NULL,
    status TEXT NOT NULL,
    quarter TEXT NOT NULL
);
"""

# ---------------------------------------------------------------------------
# 2. App state schema (app_state.db) — read/write by FastAPI
# ---------------------------------------------------------------------------
APP_SCHEMA = """
CREATE TABLE approved_reports (
    report_id TEXT PRIMARY KEY,
    finding_ref TEXT,
    title TEXT NOT NULL,
    risk_area TEXT NOT NULL,
    severity TEXT NOT NULL,
    report_json TEXT NOT NULL,
    approved_by TEXT NOT NULL,
    approved_at TEXT NOT NULL
);

CREATE TABLE remediation_tickets (
    ticket_id TEXT PRIMARY KEY,
    report_id TEXT,
    title TEXT NOT NULL,
    risk_area TEXT NOT NULL,
    severity TEXT NOT NULL,
    status TEXT NOT NULL,
    owner_dept TEXT NOT NULL,
    assigned_role TEXT NOT NULL,
    original_creator TEXT,
    violation_date TEXT NOT NULL,
    policy_ref TEXT NOT NULL,
    sql_evidence TEXT,
    due_date TEXT NOT NULL,
    resolution_action TEXT,
    secondary_approver TEXT,
    fix_date TEXT,
    evidence_ref TEXT,
    fix_summary TEXT,
    closed_by TEXT,
    closed_at TEXT,
    created_at TEXT NOT NULL
);

CREATE TABLE ticket_events (
    event_id INTEGER PRIMARY KEY AUTOINCREMENT,
    ticket_id TEXT NOT NULL,
    action TEXT NOT NULL,
    actor_role TEXT NOT NULL,
    comment TEXT,
    timestamp TEXT NOT NULL
);

CREATE TABLE budget_usage (
    budget_id INTEGER PRIMARY KEY AUTOINCREMENT,
    quarter TEXT NOT NULL,
    total_hours_limit REAL NOT NULL DEFAULT 600.0,
    total_cost_limit_inr REAL NOT NULL DEFAULT 300000.0,
    hours_used REAL NOT NULL DEFAULT 0.0,
    cost_used_inr REAL NOT NULL DEFAULT 0.0,
    updated_at TEXT NOT NULL
);
"""

# ---------------------------------------------------------------------------
# 3. Helpers
# ---------------------------------------------------------------------------
FIRST_NAMES = [
    "Aarav", "Vivaan", "Aditya", "Arjun", "Rohan", "Karan", "Vikram", "Siddharth",
    "Rahul", "Amit", "Nikhil", "Varun", "Kunal", "Pranav", "Harsh", "Dev",
    "Ananya", "Priya", "Sneha", "Neha", "Meera", "Divya", "Isha", "Kavya",
    "Pooja", "Riya", "Tanvi", "Shreya", "Aditi", "Alice", "Bob", "Liam",
    "Maya", "Noah", "Elena", "Lucas", "Sophia", "Daniel", "Nisha", "Surya"
]
LAST_NAMES = [
    "Sharma", "Verma", "Nair", "Iyer", "Mehta", "Kapoor", "Rao", "Reddy",
    "Kulkarni", "Joshi", "Gupta", "Patel", "Das", "Menon", "Bhat", "Singh",
    "Chopra", "Desai", "Malhotra", "Pillai", "Banerjee", "Chatterjee", "Bose", "Sen"
]

VENDOR_PREFIXES = [
    "CloudScale", "KYCVerify", "ApexBank", "CardShield", "PulseMetrics", "SwiftID",
    "LogStream", "PayGuard", "DocuSigna", "EuroBridge", "NovaSMS", "VaultKey",
    "ClearTax", "InsightBI", "SafeMail", "TrustLedger", "FinCore", "RiskLens",
    "ShieldNet", "DataVault", "AuthGrid", "CorePay", "SecureLink", "RegTech"
]
VENDOR_SUFFIXES = [
    "India Pvt Ltd", "EU GmbH", "Systems", "Cloud Inc", "SaaS", "Technologies",
    "Solutions", "Analytics", "Security", "Networks", "Global", "Services"
]

def rand_date(start="2026-01-01", end="2026-12-20") -> str:
    s = datetime.strptime(start, "%Y-%m-%d")
    e = datetime.strptime(end, "%Y-%m-%d")
    return (s + timedelta(days=random.randint(0, (e - s).days))).strftime("%Y-%m-%d")

def messy_date(iso_date_str: str) -> str:
    dt = datetime.strptime(iso_date_str, "%Y-%m-%d")
    fmt = random.choice(["%d/%m/%Y", "%b %d, %Y", "%d-%m-%y", "%Y-%m-%d"])
    return dt.strftime(fmt)

# ---------------------------------------------------------------------------
# 4. Generate 2,500-employee enterprise dataset
# ---------------------------------------------------------------------------
def build_clean_data():
    departments = [
        ("D-ENG", "Platform Engineering", "E-0001"),
        ("D-SEC", "Cloud Security & Infra", "E-0002"),
        ("D-FIN", "Finance & Treasury", "E-0003"),
        ("D-PRC", "Procurement & Vendor Ops", "E-0004"),
        ("D-LGL", "Legal, Privacy & Compliance", "E-0005"),
        ("D-AUD", "Internal Audit & Risk", "E-0006"),
        ("D-OPS", "Merchant Operations & Support", "E-0007"),
        ("D-SLS", "Sales, Growth & Partnerships", "E-0008"),
    ]

    # Realistic 2,500-employee headcount distribution across 8 departments
    dept_quotas = [
        ("D-ENG", 780, ["Software Engineer", "Senior Engineer", "Staff Engineer", "ML Engineer", "Engineering Manager"]),
        ("D-SEC", 180, ["Security Engineer", "Cloud Security Analyst", "DevSecOps Lead", "SOC Analyst"]),
        ("D-FIN", 140, ["Treasury Analyst", "AML Compliance Analyst", "Finance Manager", "Controller"]),
        ("D-PRC", 90, ["Procurement Manager", "Vendor Risk Specialist", "Sourcing Analyst", "Senior Procurement Manager"]),
        ("D-LGL", 110, ["Privacy Officer", "Compliance Analyst", "Legal Counsel", "Regulatory Affairs Lead"]),
        ("D-AUD", 40, ["Internal Auditor", "IT Security Auditor", "Senior Auditor", "Lead Auditor"]),
        ("D-OPS", 660, ["Risk Ops Specialist", "KYC Reviewer", "Merchant Support Lead", "Operations Manager"]),
        ("D-SLS", 500, ["Account Executive", "Solutions Architect", "Partnerships Manager", "Sales Director"]),
    ]

    # Seed key leadership / named demo employees first (E-0001..E-0010)
    employees = [
        ("E-0001", "Vikram Rao", "VP Engineering", "D-ENG", None, "Active"),
        ("E-0002", "Neha Kulkarni", "CISO", "D-SEC", None, "Active"),
        ("E-0003", "Ananya Mehta", "Finance Director", "D-FIN", None, "Active"),
        ("E-0004", "Rohan Kapoor", "Head of Procurement", "D-PRC", None, "Active"),
        ("E-0005", "Priya Nair", "Chief Compliance Officer", "D-LGL", None, "Active"),
        ("E-0006", "Arjun Verma", "Lead Auditor", "D-AUD", None, "Active"),
        ("E-0007", "Siddharth Das", "VP Merchant Operations", "D-OPS", None, "Active"),
        ("E-0008", "Alice Sharma", "Procurement Manager", "D-PRC", "E-0004", "Active"),
        ("E-0009", "Bob Menon", "Senior Procurement Manager", "D-PRC", "E-0004", "Active"),
        ("E-0010", "Sneha Iyer", "Internal Auditor", "D-AUD", "E-0006", "Active"),
    ]

    dept_heads = {d: h for d, _, h in departments}
    dept_assigned = {d: 0 for d, _, _ in departments}
    for e in employees:
        dept_assigned[e[3]] += 1

    emp_num = len(employees) + 1
    dept_emp_ids = {d: [e[0] for e in employees if e[3] == d] for d, _, _ in departments}

    for dept_id, quota, roles in dept_quotas:
        remaining = quota - dept_assigned[dept_id]
        for _ in range(remaining):
            eid = f"E-{emp_num:04d}"
            name = f"{random.choice(FIRST_NAMES)} {random.choice(LAST_NAMES)}"
            role = random.choice(roles)
            status = "Inactive" if random.random() < 0.04 else "Active"
            employees.append((eid, name, role, dept_id, dept_heads[dept_id], status))
            dept_emp_ids[dept_id].append(eid)
            emp_num += 1

    # Vendors (250)
    categories = ["Cloud Infra", "KYC API", "Bank Partner", "Security", "SaaS", "Analytics", "Comms", "Regulatory SaaS"]
    tiers = ["Critical", "High", "Medium", "Low"]
    vendors, vendor_approvals, vendor_contracts = [], [], []
    prc_emps = dept_emp_ids["D-PRC"]

    for i in range(1, 251):
        vid = f"V-{1000 + i}"
        vname = f"{random.choice(VENDOR_PREFIXES)} {random.choice(VENDOR_SUFFIXES)} #{i}" if i > 24 else f"{VENDOR_PREFIXES[i-1]} {VENDOR_SUFFIXES[i % len(VENDOR_SUFFIXES)]}"
        cat = random.choice(categories)
        tier = random.choices(tiers, weights=[0.15, 0.25, 0.35, 0.25])[0]
        onboarded = rand_date("2024-06-01", "2026-12-01")
        vendors.append((vid, vname, cat, tier, onboarded, "Active"))

        creator = "E-0008" if i == 2 else random.choice(prc_emps)
        approver = random.choice([e for e in prc_emps if e != creator])
        vendor_approvals.append((f"VA-{i:04d}", vid, creator, approver, onboarded, 1))

        expiry = "2027-06-30" if tier in ("Critical", "High") else "2027-03-31"
        vendor_contracts.append((
            f"VC-{i:04d}", vid, expiry, 1,
            round(random.uniform(350000, 12000000), 2), "Active"
        ))

    # Access logs (10,000)
    systems = [
        "checkout-api-prod", "merchant-payout-engine", "fraud-scoring-ml",
        "kyc-vault-eu", "iam-okta-prod", "treasury-ledger-db",
        "settlement-bridge-in", "card-vault-pci"
    ]
    all_emp_ids = [e[0] for e in employees]
    access_logs = []
    for i in range(1, 10001):
        emp = random.choice(all_emp_ids)
        g_date = rand_date("2026-01-01", "2026-11-30")
        r_date = rand_date("2026-12-01", "2026-12-20") if i % 6 == 0 else None
        lvl = random.choices(["Read", "Write", "Admin"], weights=[0.6, 0.28, 0.12])[0]
        access_logs.append((f"AL-{i:05d}", emp, random.choice(systems), lvl, g_date, r_date, 1))

    # Security incidents (180)
    security_incidents = []
    for i in range(1, 181):
        detected_dt = datetime(2026, random.randint(1, 12), random.randint(1, 20), random.randint(0, 23), random.randint(0, 59))
        reported_dt = detected_dt + timedelta(hours=random.randint(1, 5))
        sev = random.choices(["Low", "Medium", "High", "Critical"], weights=[0.35, 0.35, 0.2, 0.1])[0]
        security_incidents.append((
            f"INC-{i:04d}", random.choice(systems), sev,
            detected_dt.strftime("%Y-%m-%d %H:%M"),
            reported_dt.strftime("%Y-%m-%d %H:%M"),
            "Resolved"
        ))

    # Data privacy requests (1,200)
    data_privacy_requests = []
    for i in range(1, 1201):
        rec = rand_date("2026-01-01", "2026-11-25")
        comp = (datetime.strptime(rec, "%Y-%m-%d") + timedelta(days=random.randint(1, 18))).strftime("%Y-%m-%d")
        data_privacy_requests.append((
            f"DPR-{i:04d}", random.choice(["IN", "EU", "US"]),
            random.choice(["Consent Withdrawal", "Data Deletion", "Data Export", "Rectification"]),
            rec, comp, "Completed"
        ))

    # Regulatory obligations (32) & filings (128 = 4 quarters)
    frameworks = [
        ("RBI PA", "IN", "D-FIN"), ("PMLA", "IN", "D-FIN"),
        ("DPDP Act", "IN", "D-LGL"), ("CERT-In", "IN", "D-SEC"),
        ("GDPR", "EU", "D-LGL"), ("PCI-DSS v4.0.1", "Global", "D-SEC"),
        ("EU AI Act", "EU", "D-ENG"), ("ISO 27001", "Global", "D-SEC"),
    ]
    obligations, filings = [], []
    fin_emps = dept_emp_ids["D-FIN"]
    quarters = [("2026-Q1", "2026-03-20"), ("2026-Q2", "2026-06-20"), ("2026-Q3", "2026-09-20"), ("2026-Q4", "2026-12-18")]
    f_idx = 1
    for i in range(1, 33):
        fw, jur, owner_dept = frameworks[(i - 1) % len(frameworks)]
        obl_id = f"OBL-{i:03d}"
        obligations.append((obl_id, fw, f"{fw} Compliance Check #{(i-1)//len(frameworks)+1}", jur, "2026-12-18", owner_dept))
        for q_name, due in quarters:
            filed = (datetime.strptime(due, "%Y-%m-%d") - timedelta(days=random.randint(1, 6))).strftime("%Y-%m-%d")
            prep = random.choice(fin_emps)
            rev = random.choice([e for e in fin_emps if e != prep])
            filings.append((f"FIL-{f_idx:04d}", obl_id, q_name, filed, "Filed On Time", prep, rev))
            f_idx += 1

    # Transactions sample (15,000)
    transactions = []
    for i in range(1, 15001):
        amt = round(random.uniform(500, 1200000), 2)
        aml = 1 if (amt > 900000 and random.random() < 0.25) else 0
        transactions.append((
            f"TXN-{i:05d}", f"M-{random.randint(1000, 2499)}",
            amt, rand_date("2026-01-01", "2026-12-20"), aml, 1
        ))

    # Controls (48), tests (192), findings (120)
    controls = []
    risk_policy_map = [("Vendor", "D-PRC", "POL-VRM-V2"), ("Privacy", "D-SEC", "POL-SEC-V2"), ("Regulatory", "D-FIN", "POL-REG-V2")]
    for i in range(1, 49):
        area, owner_d, pol = risk_policy_map[(i - 1) % 3]
        controls.append((f"CTL-{i:03d}", f"{area} Control #{i}", area, owner_d, pol))

    aud_emps = dept_emp_ids["D-AUD"]
    control_tests = []
    t_idx = 1
    for q_name, _ in quarters:
        for ctl_id, _, _, _, _ in controls:
            # Q4 budget: 48 tests * 12 hrs = 576 hrs; 48 * 6000 = ₹2,88,000 (right under 600 hrs / ₹3L)
            hrs = 12.0 if q_name == "2026-Q4" else round(random.uniform(6.0, 12.0), 1)
            cost = 6000.0 if q_name == "2026-Q4" else round(hrs * 500.0, 2)
            t_date = rand_date("2026-10-01", "2026-12-18") if q_name == "2026-Q4" else rand_date("2026-01-01", "2026-09-30")
            control_tests.append((f"TST-{t_idx:04d}", ctl_id, random.choice(aud_emps), t_date, "Pass", hrs, cost))
            t_idx += 1

    audit_findings = []
    for i in range(1, 121):
        t_row = control_tests[i - 1]
        audit_findings.append((
            f"FND-{i:04d}", t_row[0], t_row[1], "Low",
            f"Routine verification completed for {t_row[1]}.", "Closed", "2026-Q4" if i > 90 else "2026-Q3"
        ))

    return {
        "departments": departments,
        "employees": employees,
        "vendors": vendors,
        "vendor_approvals": vendor_approvals,
        "vendor_contracts": vendor_contracts,
        "access_logs": access_logs,
        "security_incidents": security_incidents,
        "data_privacy_requests": data_privacy_requests,
        "regulatory_obligations": obligations,
        "regulatory_filings": filings,
        "transactions_sample": transactions,
        "controls": controls,
        "control_tests": control_tests,
        "audit_findings": audit_findings,
    }

def write_grc_db(db_path: str, data: dict):
    if os.path.exists(db_path):
        os.remove(db_path)
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute("PRAGMA journal_mode = WAL;")
    cur.execute("PRAGMA synchronous = NORMAL;")
    cur.executescript(GRC_SCHEMA)
    with conn:
        for table, rows in data.items():
            if not rows:
                continue
            placeholders = ",".join(["?"] * len(rows[0]))
            cur.executemany(f"INSERT INTO {table} VALUES ({placeholders})", rows)
    conn.close()

# ---------------------------------------------------------------------------
# 5. Plant realistic messy traps into messy_grc.db
# ---------------------------------------------------------------------------
def build_messy_data(clean: dict) -> dict:
    messy = {k: [list(r) for r in v] for k, v in clean.items()}

    # A. SoD Violations (creator == approver)
    for idx in [1, 5, 19, 44, 88, 120]:
        messy["vendor_approvals"][idx][3] = messy["vendor_approvals"][idx][2]
    for idx in [0, 12, 35, 96]:
        messy["regulatory_filings"][idx][6] = messy["regulatory_filings"][idx][5]

    # B. Expired SOC 2 & missing DPA
    for idx in [1, 14, 33, 72]:
        messy["vendor_contracts"][idx][2] = "2026-08-15"
    for idx in [4, 21, 50, 99]:
        messy["vendor_contracts"][idx][3] = 0

    # C. CERT-In 6-hour incident SLA breaches & unreported incidents
    for idx in [1, 15, 42, 77, 110]:
        dt = datetime.strptime(messy["security_incidents"][idx][3], "%Y-%m-%d %H:%M")
        messy["security_incidents"][idx][4] = (dt + timedelta(hours=random.randint(9, 28))).strftime("%Y-%m-%d %H:%M")
    for idx in [4, 63, 140]:
        messy["security_incidents"][idx][4] = None

    # D. Admin access without MFA
    for idx in range(0, 10000, 400):
        messy["access_logs"][idx][3] = "Admin"
        messy["access_logs"][idx][6] = 0

    # E. Late filings & unverified PMLA retention
    for idx in [2, 18, 47, 102, 119]:
        messy["regulatory_filings"][idx][3] = "2026-12-22"
        messy["regulatory_filings"][idx][4] = "Filed Late"
    for idx in range(9, 15000, 600):
        messy["transactions_sample"][idx][5] = 0

    # F. Failed control tests & Open High/Critical findings
    for idx in [0, 3, 5, 144, 147, 150]:
        messy["control_tests"][idx][4] = "Fail"
    messy["audit_findings"][0][3] = "High"
    messy["audit_findings"][0][4] = "SoD violation: Vendor V-1002 created and approved by E-0008 (Alice Sharma)."
    messy["audit_findings"][0][5] = "Open"
    messy["audit_findings"][3][3] = "Critical"
    messy["audit_findings"][3][4] = "CERT-In 6-hour reporting window breached on INC-0002."
    messy["audit_findings"][3][5] = "Open"

    # G. Exactly 12 broken Foreign Keys (orphaned references)
    for offset in range(3):
        messy["vendor_approvals"][200 + offset][1] = f"V-99{offset+1:02d}"
        messy["vendor_contracts"][200 + offset][1] = f"V-98{offset+1:02d}"
        messy["control_tests"][170 + offset][1] = f"CTL-99{offset+1}"
        messy["audit_findings"][100 + offset][1] = f"TST-99{offset+1:02d}"

    # H. Mixed date formats across tables
    for row in messy["vendor_approvals"]:
        row[4] = messy_date(row[4])
    for row in messy["vendor_contracts"]:
        row[2] = messy_date(row[2])
    for row in messy["control_tests"]:
        row[3] = messy_date(row[3])
    for row in messy["regulatory_filings"]:
        row[3] = messy_date(row[3])

    return {k: [tuple(r) for r in v] for k, v in messy.items()}

# ---------------------------------------------------------------------------
# 6. Build app_state.db
# ---------------------------------------------------------------------------
def build_app_state_db():
    if os.path.exists(APP_DB):
        os.remove(APP_DB)
    conn = sqlite3.connect(APP_DB)
    cur = conn.cursor()
    cur.executescript(APP_SCHEMA)
    cur.execute(
        "INSERT INTO budget_usage (quarter, total_hours_limit, total_cost_limit_inr, hours_used, cost_used_inr, updated_at) VALUES (?,?,?,?,?,?)",
        ("2026-Q4", 600.0, 300000.0, 576.0, 288000.0, "2026-12-22 10:00:00")
    )
    conn.commit()
    conn.close()

# ---------------------------------------------------------------------------
# 7. Generate 360 policy docs (180 superseded V1 + 180 active V2)
# ---------------------------------------------------------------------------
def build_policy_docs():
    domains = [
        ("vendor", "POL-VRM", "Vendor Risk Management", "Creator and approver of any vendor record MUST be two distinct employees (Segregation of Duties). Critical vendors require an active SOC 2 report.", "Creator can self-approve low-risk vendors under ₹10L."),
        ("privacy", "POL-SEC", "Data Privacy & Cybersecurity", "All Critical/High security incidents MUST be reported to CERT-In within 6 hours. Admin access requires MFA enabled at all times.", "Security incidents should be reported within 48 hours."),
        ("regulatory", "POL-REG", "Regulatory & Reporting", "All regulatory filings require independent maker-checker review before submission. AML-flagged transactions require verified 5-year PMLA retention.", "Single analyst sign-off is acceptable for routine filings."),
    ]
    count = 0
    for domain, prefix, title, v2_rule, v1_rule in domains:
        for i in range(1, 61):
            for ver, status, rule, eff in [
                ("V1", "superseded", v1_rule, "2024-04-01"),
                ("V2", "active", v2_rule, "2026-07-01"),
            ]:
                doc = {
                    "doc_id": f"{prefix}-{i:03d}-{ver}",
                    "policy_id": f"{prefix}-{ver}",
                    "domain": domain,
                    "title": f"NexaPay {title} Standard — Clause {i} ({ver})",
                    "version": ver,
                    "status": status,
                    "effective_date": eff,
                    "content": f"[{ver} - {status.upper()}] {title} Clause {i}: {rule}"
                }
                with open(os.path.join(POLICY_DIR, f"{doc['doc_id']}.json"), "w", encoding="utf-8") as f:
                    json.dump(doc, f, indent=2)
                count += 1
    return count

if __name__ == "__main__":
    clean = build_clean_data()
    messy = build_messy_data(clean)
    write_grc_db(CLEAN_DB, clean)
    write_grc_db(MESSY_DB, messy)
    build_app_state_db()
    total_docs = build_policy_docs()

    total_rows = sum(len(v) for v in clean.values())
    print(f"Done! {total_rows:,} rows per DB (2,500 employees, 15,000 txns, 10,000 access logs)")
    print(f"  clean_grc.db -> {os.path.getsize(CLEAN_DB) / (1024*1024):.2f} MB")
    print(f"  messy_grc.db -> {os.path.getsize(MESSY_DB) / (1024*1024):.2f} MB")
    print(f"  app_state.db -> {os.path.getsize(APP_DB) / 1024:.1f} KB")
    print(f"  policies/    -> {total_docs} JSON files")