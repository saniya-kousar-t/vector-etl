import re
from pathlib import Path

import pandas as pd

from src.chunker import semantic_chunks, fixed_chunks
from src.evaluate import build
from src.ingest import MODEL
from src.query import search

LONG_DIR = Path("data/long_raw")

# doc file -> (title, [(section title, body, question, answer text)])
DOCS = {
    "employee_policy_manual.md": ("Employee Policy Manual", [
        ("Resignation and notice",
         "When an employee decides to leave the company, the process begins with a written resignation letter addressed to the reporting manager. "
         "The letter should state the intended last working day. HR then schedules an exit interview to collect feedback about the team and role. "
         "Final settlement is processed after all company assets are returned. "
         "Employees must serve a notice period of 45 days before their last working day.",
         "How long is the resignation notice period?", "45 days"),
        ("Probation",
         "New hires join on a probation basis so that both sides can evaluate the fit. "
         "During probation the employee works with a mentor who reviews progress every week. Feedback is documented in the HR portal. "
         "Leave accrual continues but is capped during this time. "
         "The probation period lasts 120 days from the joining date.",
         "How long does probation last for new hires?", "120 days"),
        ("Learning budget",
         "The company encourages continuous learning through courses and certifications. "
         "Employees can choose from an approved catalogue or propose their own course with manager approval. "
         "Completion certificates must be uploaded to the portal. "
         "Each employee receives a yearly learning budget of 32000 for external courses.",
         "What is the annual learning budget per employee?", "32000"),
        ("Referral bonus",
         "Employees are rewarded for introducing strong candidates. The referred candidate must not already be in the recruitment pipeline. "
         "The bonus is paid only after the new hire completes the probation period. HR confirms eligibility before payment. "
         "The referral bonus is 27500 per successful hire.",
         "How much is paid for a successful employee referral?", "27500"),
        ("Grievances",
         "Employees who face unfair treatment can raise a formal grievance. "
         "The first step is a conversation with the manager, followed by the HR business partner. "
         "Every complaint is logged and kept confidential. Retaliation against anyone raising a concern is prohibited. "
         "The grievance committee must respond within 9 working days.",
         "How quickly must the grievance committee respond?", "9 working days"),
        ("Relocation",
         "Employees transferred to another city receive relocation support. The company arranges temporary housing near the new office. "
         "Household goods are shipped through an approved vendor. Receipts must be submitted for reimbursement. "
         "The relocation allowance is 85000 as a one time payment.",
         "What one-time allowance is given for relocation?", "85000"),
    ]),
    "it_operations_handbook.md": ("IT Operations Handbook", [
        ("Backups",
         "Reliable backups protect the company from data loss. Databases are copied to a separate region so one outage cannot affect both copies. "
         "Restore tests are run every quarter to prove the copies are usable. Engineers must never store backups on personal drives. "
         "Production databases are backed up every 6 hours.",
         "How often are production databases backed up?", "every 6 hours"),
        ("Log retention",
         "Logs help engineers investigate incidents and prove compliance. Sensitive fields such as passwords are masked before logs are written. "
         "Access to raw logs is limited to the platform team. Older logs are archived to cheaper storage. "
         "Application logs are kept for 400 days before deletion.",
         "How long are application logs retained?", "400 days"),
        ("Access reviews",
         "Access rights tend to pile up as people change roles. To control this, managers review who can reach which systems. "
         "Any access that is no longer needed is removed the same day. Review results are stored for auditors. "
         "Access reviews take place every 90 days.",
         "How frequently are access reviews performed?", "every 90 days"),
        ("Load testing",
         "Before a major launch the team checks how the system behaves under heavy traffic. "
         "Test scripts simulate realistic user journeys instead of simple page loads. Results are compared with the previous release to spot regressions. "
         "Tests run in a staging environment that mirrors production. "
         "The system must sustain 5200 requests per second without errors.",
         "What request rate must the system sustain in load tests?", "5200 requests per second"),
        ("Laptop replacement",
         "Company laptops are replaced on a fixed cycle to keep performance and security current. "
         "Old devices are wiped and either recycled or donated. Employees can request an early replacement for hardware faults. "
         "IT keeps a spare pool for emergencies. Standard laptops are replaced after 42 months.",
         "After how many months is a laptop replaced?", "42 months"),
        ("Vendor service levels",
         "External tools used by engineering must meet service standards. Procurement reviews the contract and the security team reviews the data handling. "
         "A named owner is responsible for the vendor relationship. Outages are tracked and reported monthly. "
         "Critical vendors must respond to a severity one ticket within 22 minutes.",
         "How fast must critical vendors respond to a severity one ticket?", "22 minutes"),
    ]),
    "finance_procedures.md": ("Finance Procedures", [
        ("Invoice approval",
         "Every vendor invoice passes through a three step approval before payment. The requester confirms the goods or services were received. "
         "The budget owner checks the cost centre. Finance verifies tax details and bank information. "
         "Invoices above 750000 need approval from the finance director.",
         "Above what invoice amount is finance director approval needed?", "750000"),
        ("Payment terms",
         "Predictable payment terms help vendors plan their cash flow. The standard cycle starts when a valid invoice is received in the payables inbox. "
         "Disputed invoices are put on hold and the vendor is informed. Early payment discounts are used only when approved by treasury. "
         "Vendors are paid within 38 days of a valid invoice.",
         "Within how many days are vendors paid?", "38 days"),
        ("Petty cash",
         "Small office purchases are handled through petty cash. The custodian keeps a ledger of every withdrawal and its purpose. "
         "Cash is counted and reconciled at the end of each month. Receipts are mandatory for every expense. "
         "The petty cash limit per transaction is 3400.",
         "What is the maximum petty cash amount per transaction?", "3400"),
        ("Asset capitalisation",
         "Equipment purchases are treated differently from everyday spending. "
         "Items that will serve the business for several years are recorded as assets and depreciated over time. "
         "Smaller purchases are expensed immediately. Fixed asset tags are attached by the facilities team. "
         "Any item costing more than 56000 must be capitalised.",
         "What purchase value requires an item to be capitalised?", "56000"),
        ("Month end close",
         "At the end of each month the accounting team closes the books. Sub-ledgers are reconciled with the general ledger and accruals are posted. "
         "Variance reports are sent to department heads for review. Late journal entries need written justification. "
         "The books must be closed by working day 6.",
         "By which working day must month-end close be completed?", "working day 6"),
        ("Foreign currency",
         "Teams that pay overseas vendors face exchange rate risk. Treasury publishes a monthly reference rate used for budgeting. "
         "Payments in foreign currency are booked at the rate on the payment date. Gains and losses are reported separately. "
         "Hedging is considered for contracts larger than 2.5 million.",
         "For which contract size is hedging considered?", "2.5 million"),
    ]),
}

QUESTIONS = [(q, a) for _, secs in DOCS.values() for _, _, q, a in secs]


def write_docs(dst=LONG_DIR):
    dst = Path(dst)
    dst.mkdir(parents=True, exist_ok=True)
    for fname, (title, secs) in DOCS.items():
        parts = [f"# {title}"] + [f"## {t}\n{body}" for t, body, _, _ in secs]
        (dst / fname).write_text("\n\n".join(parts), encoding="utf-8")
    total = sum(len(p.read_text(encoding="utf-8")) for p in dst.glob("*.md"))
    return {"files": len(DOCS), "questions": len(QUESTIONS), "total_chars": total}


def evaluate_long(col, ks=(1, 3)):
    hits = {k: 0 for k in ks}
    for question, answer in QUESTIONS:
        res = search(question, k=max(ks), collection=col)
        for k in ks:
            text = re.sub(r"\s+", " ", " ".join(r["text"] for r in res[:k]))
            if answer in text:
                hits[k] += 1
    n = len(QUESTIONS)
    return {f"answer@{k}": round(hits[k] / n, 2) for k in ks}


def run_long():
    methods = {
        "semantic_0.35": lambda t: semantic_chunks(t, MODEL, threshold=0.35),
        "semantic_0.45": lambda t: semantic_chunks(t, MODEL, threshold=0.45),
        "semantic_0.55": lambda t: semantic_chunks(t, MODEL, threshold=0.55),
        "fixed_300": lambda t: fixed_chunks(t, 300),
        "fixed_500": lambda t: fixed_chunks(t, 500),
        "fixed_1000": lambda t: fixed_chunks(t, 1000),
    }
    rows = []
    for name, fn in methods.items():
        col, info = build(f"long_{name}", fn, root=LONG_DIR)
        rows.append({"method": name, **info, **evaluate_long(col)})
    return pd.DataFrame(rows)