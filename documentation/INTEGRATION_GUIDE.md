# Bidirectional Approval Workflow - Integration Guide

## ✅ Implementation Complete

### What's Been Integrated:

1. ✅ **Enhanced Approval Engine** (`src/agents/approval_engine_v2.py`)
   - BidirectionalApprovalEngine with full RM ↔ Client workflow
   - Methods for RM decisions, client responses, and mutual submissions

2. ✅ **Integrated Dashboard** (`src/dashboard/app.py`)
   - "Relationship Manager" portal (4 views + new Client Submissions)
   - "Client Portal" (4 views for clients)
   - Toggle between portals in sidebar

3. ✅ **Database Persistence** (`src/database/audit_db.py`)
   - 6 new methods to store approval decisions
   - Client submissions tracking
   - Workflow audit logging
   - Query methods for dashboard

4. ✅ **Database Schema** (`database/approval_workflow_schema.sql`)
   - `approval_decisions` table (all decisions)
   - `client_submissions` table (client ideas)
   - `approval_workflow_audit` table (complete audit trail)
   - Views and stored procedures for dashboard queries

---

## 🎯 How It Works

### Step 1: System Detection (Automated)
```
Monitoring Agent detects breach
  ↓
System generates 3 scenarios
  ↓
RM gets notification (in "Rebalancing Scenarios" view)
```

### Step 2: RM Review & Approval
```
RM opens "Rebalancing Scenarios" view
RM can:
  ✅ APPROVE scenario → sent to client
  ❌ REJECT scenario → back to analysis
  🔄 MODIFY scenario → adjust parameters → sent to client
```

### Step 3: Client Review
```
Client logs into "Client Portal"
Switches to "Proposals for Review" tab
Client sees RM proposal with:
  - Current vs target allocation
  - Tax impact
  - Timeline
  - RM's comments

Client can:
  ✅ ACCEPT → proposal approved ✓
  ❌ REJECT → RM notified
  🔄 SUGGEST CHANGES → modification request sent to RM
```

### Step 4: RM Reviews Client Suggestion
```
RM opens "Client Submissions" view
Sees pending client submissions

RM can:
  ✅ ACCEPT → "Great! Let me generate a scenario with your 75% equity"
  ❌ REJECT → "Your profile targets 70% max due to risk tolerance"
  🔄 MODIFY → "75% is too high, how about 73%?"
```

### Step 5: Final Approval & Implementation
```
Final proposal sent back to client for approval
Client approves
RM finalizes decision
Ready for implementation ✓
```

---

## 📊 Dashboard Views

### RM Portal

| View | Purpose | Actions |
|------|---------|---------|
| **Portfolio Overview** | Summary stats | View AUM, holdings |
| **Breach Alerts** | Breach detection | See drift analysis |
| **Rebalancing Scenarios** | Generate scenarios | Approve/Reject/Modify |
| **Client Submissions** | Client ideas | Accept/Reject/Modify |
| **Audit Trail** | Compliance log | View all decisions |

### Client Portal

| View | Purpose | Actions |
|------|---------|---------|
| **Proposals for Review** | RM proposals | Accept/Reject/Suggest changes |
| **Submit Your Suggestion** | Own ideas | Propose allocation |
| **Decision History** | All exchanges | Track all proposals |
| **Communication Log** | Messages | Read RM messages |

---

## 💾 Database Tables

### 1. `approval_decisions`
Stores all approval workflow decisions
```sql
- proposal_id (SYS-0-C001 or CLI-C001-123)
- client_id (C001)
- initiator (RM, SYSTEM, or Client Name)
- reviewer (RM or Client Name)
- decision_status (RM_APPROVED, CLIENT_ACCEPTED, etc.)
- comments
- decision_type (RM_DECISION, CLIENT_DECISION, RM_RESPONSE_TO_CLIENT)
- timestamp_created
```

### 2. `client_submissions`
Stores client-submitted suggestions
```sql
- submission_id (CLI-C001-1234567890)
- client_id (C001)
- client_name (John Doe)
- suggestion_data (JSON with allocation, rationale)
- submission_status (CLIENT_SUBMITTED, RM_ACCEPTED, RM_REJECTED, etc.)
- timestamp_created
```

### 3. `approval_workflow_audit`
Complete audit trail of all actions
```sql
- proposal_id or submission_id
- action_type (RM_APPROVE, CLIENT_REJECT, RM_MODIFY, etc.)
- actor_type (RM, CLIENT, SYSTEM)
- actor_name
- timestamp_action
```

---

## 🔌 API Usage

### For RM Code
```python
from src.agents.approval_engine_v2 import BidirectionalApprovalEngine
from src.database.audit_db import AuditDatabase

# Initialize
engine = BidirectionalApprovalEngine()
db = AuditDatabase()

# RM approves scenario
decision = engine.rm_approve_scenario(
    scenario_id=0,
    breach_id=1,
    client_id="C001",
    rm_name="Jane Smith",
    comments="Suitable for your profile"
)

# Log to database
db.log_approval_decision({
    'proposal_id': decision['proposal_id'],
    'scenario_id': 0,
    'client_id': 'C001',
    'rm_name': 'Jane Smith',
    'status': 'RM_APPROVED',
    'comments': 'Suitable for your profile'
})

# Get RM's pending reviews
pending = db.get_approval_workflow('SYS-0-C001')
```

### For Client Code
```python
# Client submits suggestion
submission = engine.client_submit_suggestion(
    client_id="C001",
    client_name="John Doe",
    suggestion_data={
        'asset_type': 'EQUITY',
        'suggested_allocation': 75,
        'rationale': 'I have 10+ year horizon'
    }
)

# Log to database
db.log_client_submission({
    'submission_id': submission['submission_id'],
    'client_id': 'C001',
    'client_name': 'John Doe',
    'suggestion_data': {...},
    'status': 'CLIENT_SUBMITTED'
})

# Client accepts proposal
response = engine.client_accept_proposal(
    proposal_id="SYS-0-C001",
    client_id="C001",
    client_name="John Doe",
    comments="Approved"
)

# Log response
db.log_client_response({
    'proposal_id': 'SYS-0-C001',
    'client_id': 'C001',
    'client_name': 'John Doe',
    'action': 'CLIENT_ACCEPTED',
    'comments': 'Approved'
})
```

---

## 🚀 How to Run

### 1. Start Dashboard
```bash
streamlit run src/dashboard/app.py
```

### 2. Access RM Portal
- Select "Relationship Manager" in sidebar
- Navigate through views:
  - Breach Alerts → view breaches
  - Rebalancing Scenarios → approve/modify proposals
  - Client Submissions → review client ideas
  - Audit Trail → compliance audit

### 3. Access Client Portal
- Select "Client Portal" in sidebar
- Enter your name
- Navigate through views:
  - Proposals for Review → accept/reject/modify
  - Submit Your Suggestion → send allocation ideas
  - Decision History → track exchanges
  - Communication Log → messages

### 4. Database Setup (First Time)
```bash
# Run schema in Azure SQL
sqlcmd -S <server> -d <database> -i database/approval_workflow_schema.sql

# Or copy-paste SQL from file into Azure Portal SQL Editor
```

---

## 📋 Sample Workflow Trace

### Timeline:
```
1. 2026-04-28 09:15 AM
   ACTION: System generates scenarios
   SYSTEM → RM: 3 scenarios for breach

2. 2026-04-28 09:30 AM
   ACTION: RM approves CONSERVATIVE scenario
   RM (Jane Smith) → SYSTEM: APPROVE
   Database: approval_decisions INSERT
             proposal_id='SYS-0-C001', status='RM_APPROVED'

3. 2026-04-28 10:00 AM
   ACTION: Client views proposal
   CLIENT (John Doe) → SYSTEM: VIEWED
   Database: Logged in audit trail

4. 2026-04-28 10:30 AM
   ACTION: Client suggests modification
   CLIENT (John Doe) → RM: "I want 75% equity, not 70%"
   Database: client_submissions INSERT
             submission_id='CLI-C001-123', status='CLIENT_SUBMITTED'

5. 2026-04-28 11:00 AM
   ACTION: RM accepts client suggestion
   RM (Jane Smith) → SYSTEM: ACCEPT_CLIENT_SUGGESTION
   Database: approval_decisions INSERT
             status='RM_ACCEPTED_CLIENT_SUGGESTION'
   
   Next: Generate new scenario with 75% equity target

6. 2026-04-28 11:15 AM
   ACTION: New scenario sent to client
   SYSTEM → CLIENT: Modified proposal with 75% equity
   Database: approval_decisions INSERT
             status='RM_MODIFICATION_REQUESTED'

7. 2026-04-28 14:00 PM
   ACTION: Client accepts modified proposal
   CLIENT (John Doe) → RM: ACCEPT
   Database: approval_decisions INSERT
             status='CLIENT_ACCEPTED'

8. 2026-04-28 14:30 PM
   ACTION: RM finalizes decision
   RM (Jane Smith) → SYSTEM: FINALIZE
   Database: approval_decisions UPDATE
             status='FINALIZED'
   
   Ready for implementation ✓
```

---

## 🔐 Audit Trail Guarantees

✅ **Complete Traceability**
- Every decision logged with timestamp
- Who made it (RM name or client name)
- What changed (detailed comments)
- Why (rationale captured)

✅ **Compliance Ready**
- Export to JSON for regulatory review
- Views for specific proposal workflows
- Stored procedures for reporting
- Immutable records (append-only audit)

---

## 🛠️ Troubleshooting

### Q: Client doesn't see proposals?
A: Check that RM has approved scenario. Proposals only appear after `RM_APPROVED` status.

### Q: RM doesn't see client submissions?
A: Submissions appear only after client calls `client_submit_suggestion()` and it's logged to DB.

### Q: Decision history not showing?
A: Run: `db.get_approval_workflow('proposal_id')` to fetch from database.

### Q: Database connection failing?
A: Check Azure SQL credentials in `.env`:
```
SQL_SERVER=quantica-sql-9308.database.windows.net
SQL_DATABASE=quantica_audit
SQL_USERNAME=sqladmin
SQL_PASSWORD=Quantica@2026!Pass
```

---

## 📝 Summary

| Component | File | Purpose |
|-----------|------|---------|
| Engine | `src/agents/approval_engine_v2.py` | Bidirectional workflow logic |
| Dashboard | `src/dashboard/app.py` | Integrated RM + Client portals |
| Database | `src/database/audit_db.py` | Persistence methods |
| Schema | `database/approval_workflow_schema.sql` | SQL tables & views |

✅ **All 2 integrations complete:**
1. Client dashboard integrated into main app
2. Database persistence with 6 new methods + schema

🎯 **Ready to use!** Run `streamlit run src/dashboard/app.py` and toggle between portals.
