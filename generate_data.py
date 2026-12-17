import random, csv
from pathlib import Path
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

random.seed(42)
RAW = Path("data/raw")
manifest = {}

def reg(rel, dept, tier, date):
    manifest[rel] = (dept, tier, date)

# ---------- MARKDOWN (messy: inconsistent headings, long paragraphs) ----------
MD = {
 "hr/leave_policy.md": (1, "2023-04-01", """# Leave Policy
All full-time employees get 18 days of paid casual leave per year. Leave accrues monthly and unused days up to 5 can be carried forward.

## sick leave
Employees may take 10 days of paid sick leave. A medical certificate is required for absences longer than 2 consecutive days.

Maternity leave is 26 weeks paid. Paternity leave is 2 weeks paid and must be taken within 6 months of the child's birth.

### Vacation
Vacation requests must be submitted 14 days in advance through the HR portal. Managers approve or reject within 3 working days."""),
 "hr/code_of_conduct.md": (1, "2022-09-15", """# Code of Conduct
We expect respectful behavior at all times. Harassment of any kind is not tolerated and results in disciplinary action.

Conflicts of interest must be disclosed to your manager. Gifts above 50 dollars from vendors must be reported.

## Dress code
Business casual on weekdays. Casual dress is allowed on Fridays."""),
 "hr/onboarding.md": (1, "2024-01-10", """# New Hire Onboarding
Day one: collect laptop and ID badge from IT. Complete tax forms and bank details with HR.

Week one: meet your buddy, attend the security awareness session, and set up your email.
## 30-60-90 plan
In 30 days learn the team's tools. In 60 days own a small project. In 90 days present results to the department head."""),
 "hr/salary_bands.md": (3, "2024-03-01", """# Salary Bands (CONFIDENTIAL)
Level 1 engineers earn 600000 to 900000 per year. Level 2 earn 900000 to 1400000. Level 3 earn 1400000 to 2200000.

Bonus is up to 15 percent of base for meeting targets. Equity grants are reviewed every April."""),
 "hr/remote_work.md": (2, "2024-06-20", """# Remote Work Policy
Employees may work remotely up to 3 days per week with manager approval.

Home office stipend: 15000 reimbursed once for a desk and chair. Internet reimbursement is 1000 per month.
Employees must be reachable between 11am and 4pm in the office timezone."""),
 "finance/expense_policy.md": (2, "2023-07-01", """# Expense Reimbursement Policy
Submit expense claims within 30 days with original receipts. Claims without receipts are rejected.

## Travel
Economy class for flights under 6 hours. Hotels capped at 6000 per night in metro cities.
Daily meal allowance is 1200 when traveling.

## Approval limits
Managers approve up to 25000. Directors approve up to 100000. Anything above needs CFO sign-off."""),
 "finance/budget_2024.md": (3, "2024-01-05", """# Budget Plan 2024
Total operating budget is 48 crore. Engineering gets 40 percent, Sales 25 percent, Operations 20 percent, and the rest is reserved.

Capex for new servers is 3.5 crore, planned for Q2. Hiring freeze applies above grade 7 until Q3 review."""),
 "finance/audit_notes.md": (3, "2024-08-12", """# Internal Audit Notes
Three vendor invoices were paid twice in Q1 and were recovered. Segregation of duties gaps found in the payables team.

Recommendation: enforce two-person approval for payments above 500000.
Petty cash reconciliation is overdue by 2 months."""),
 "finance/tax_guidelines.md": (2, "2023-11-20", """# Tax and TDS Guidelines
TDS must be deposited by the 7th of the following month. Form 16 is issued to employees by June 15.

Vendors must provide a valid PAN. Without PAN, TDS is deducted at a higher rate of 20 percent."""),
 "engineering/incident_runbook.md": (2, "2024-02-20", """# Incident Runbook
When a production alert fires, the on-call engineer acknowledges within 5 minutes.

## Severity levels
SEV1 means full outage, page everyone and open a bridge call. SEV2 is partial degradation. SEV3 is minor.

## Rollback
To roll back a bad deploy, run the rollback pipeline in CI and confirm health checks pass.
Write a postmortem within 3 working days of any SEV1."""),
 "engineering/coding_standards.md": (1, "2023-05-02", """# Coding Standards
All code is reviewed by at least one teammate before merge. Use descriptive names and keep functions short.

Write unit tests for new features. Do not commit secrets or API keys to the repository.
## Branching
Use feature branches named feature/short-description. Squash merge into main."""),
 "engineering/architecture.md": (2, "2024-04-18", """# System Architecture
The platform uses a microservices design. Services talk through a message queue and a REST gateway.

Data is stored in PostgreSQL for transactions and Redis for caching.
The search service indexes documents nightly. Logs go to a central log store with 30 day retention."""),
 "engineering/oncall_guide.md": (2, "2024-09-01", """# On-call Guide
On-call rotates weekly. The primary on-call carries the pager, the secondary is backup.

Handover happens every Monday at 10am. On-call engineers get a day off in lieu after a night incident.
Escalate to the engineering manager if an issue is unresolved after 30 minutes."""),
}
for rel, (tier, date, text) in MD.items():
    p = RAW / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")
    reg(rel, rel.split("/")[0], tier, date)

# ---------- CSVs (messy: blanks, inconsistent values) ----------
def write_csv(rel, header, rows, dept, tier, date):
    p = RAW / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)
    reg(rel, dept, tier, date)

names = ["Asha", "Ravi", "Meera", "Imran", "Priya", "Karan", "Sana", "Dev", "Nisha", "Arjun"]
emps = []
for i, n in enumerate(names):
    emps.append([f"E{100+i}", n, random.choice(["HR", "Finance", "Engineering", "engineering ", ""]),
                 random.choice(["2019-03-01", "2021-07-15", "", "2023-01-10"]),
                 random.choice([55000, 72000, "", 98000, "N/A"])])
write_csv("hr/employees.csv", ["emp_id", "name", "department", "join_date", "monthly_salary"],
          emps, "hr", 3, "2024-05-01")

inv = []
for i in range(25):
    inv.append([f"INV-{2000+i}", random.choice(["Acme Ltd", "Zenith Corp", "BlueSky", ""]),
                random.choice([12000, 45000, 230000, "", 8800]),
                random.choice(["paid", "pending", "overdue", "Paid"]),
                f"2024-{random.randint(1,9):02d}-{random.randint(1,28):02d}"])
write_csv("finance/q3_invoices.csv", ["invoice_id", "vendor", "amount", "status", "date"],
          inv, "finance", 3, "2024-10-15")

exp = []
for i in range(20):
    exp.append([f"EXP-{i}", random.choice(names), random.choice(["Travel", "Meals", "Software", "travel", ""]),
                random.choice([1500, 3200, 780, "", 9000]), random.choice(["approved", "rejected", "pending"])])
write_csv("finance/expense_claims.csv", ["claim_id", "employee", "category", "amount", "status"],
          exp, "finance", 2, "2024-07-30")

tick = []
for i in range(20):
    tick.append([f"T-{500+i}", random.choice(["Login fails", "Slow API", "Disk full", "Memory leak", ""]),
                 random.choice(["SEV1", "SEV2", "SEV3", "sev2"]), random.choice(["open", "closed", ""])])
write_csv("engineering/incident_tickets.csv", ["ticket_id", "title", "severity", "state"],
          tick, "engineering", 2, "2024-08-25")

# ---------- PDFs ----------
def write_pdf(rel, title, paragraphs, dept, tier, date):
    p = RAW / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    c = canvas.Canvas(str(p), pagesize=A4)
    y = 800
    c.setFont("Helvetica-Bold", 14); c.drawString(50, y, title); y -= 30
    c.setFont("Helvetica", 10)
    for para in paragraphs:
        words, line = para.split(), ""
        for w in words:
            if len(line) + len(w) > 95:
                c.drawString(50, y, line); y -= 14; line = ""
                if y < 60: c.showPage(); c.setFont("Helvetica", 10); y = 800
            line += w + " "
        c.drawString(50, y, line); y -= 24
    c.save()
    reg(rel, dept, tier, date)

write_pdf("hr/employee_handbook.pdf", "Employee Handbook", [
    "Welcome to the company. This handbook explains how we work and what you can expect from us.",
    "Working hours are 9:30am to 6:30pm Monday to Friday. Flexible start times are allowed with manager approval.",
    "Health insurance covers employees and up to 4 dependents. Coverage starts on the date of joining.",
    "Performance reviews happen twice a year in June and December. Ratings affect bonus and promotions.",
    "Employees can raise grievances with HR directly or through the anonymous ethics hotline."],
    "hr", 1, "2023-02-01")

write_pdf("finance/vendor_contract.pdf", "Vendor Services Agreement", [
    "This agreement is between the company and Acme Ltd for managed hosting services.",
    "The contract term is 24 months. Either party may terminate with 60 days written notice.",
    "Fees are 450000 per quarter, payable within 30 days of invoice. Late payments incur 2 percent monthly interest.",
    "The vendor guarantees 99.9 percent uptime. Service credits apply if uptime falls below this level."],
    "finance", 3, "2024-03-15")

write_pdf("engineering/security_policy.pdf", "Information Security Policy", [
    "All laptops must use full disk encryption. Passwords must be at least 12 characters and rotated every 90 days.",
    "Multi-factor authentication is mandatory for email, VPN and the code repository.",
    "Report suspected phishing to the security team immediately. Do not click unknown links.",
    "Customer data must never be copied to personal devices or personal cloud storage."],
    "engineering", 2, "2024-01-25")

write_pdf("engineering/deployment_guide.pdf", "Deployment Guide", [
    "Deployments go through CI. A merge to main triggers tests, then a staging deploy.",
    "Production deploys happen Tuesday and Thursday between 11am and 3pm. No deploys on Fridays.",
    "Use feature flags for risky changes. Monitor error rates for 30 minutes after release."],
    "engineering", 1, "2024-05-30")

# ---------- manifest ----------
import yaml
Path("data").mkdir(exist_ok=True)
with open("data/manifest.yaml", "w") as f:
    yaml.dump({k: {"department": v[0], "access_tier": v[1], "date": v[2]}
               for k, v in manifest.items()}, f, sort_keys=True)

print(f"Created {len(manifest)} files + data/manifest.yaml")