# Bidirectional Approval Workflow - RM ↔ Client

## 📊 System Architecture

```
System Generates Scenarios
         ↓
    RM Reviews
    ├─ ✅ Approve → Sent to Client
    ├─ ❌ Reject → Back to System
    ├─ 🔄 Modify → Sent to Client (modified version)
         ↓
    Client Reviews (sees modified proposal)
    ├─ ✅ Accept → Approved ✓ (ready to implement)
    ├─ ❌ Reject → RM notified → Adjust & resend
    ├─ 🔄 Suggest Changes → RM reviews client modifications
         ↓
    (Parallel) Client Submits Own Suggestion
    ├─ RM Reviews Client Idea
    ├─ ✅ Accept → Generate new scenario based on client input
    ├─ ❌ Reject → Explain why to client
         ↓
    Final Decision
    └─ 🎯 Finalized (ready for implementation)
```

---

## 🔄 Complete Workflow Examples

### Example 1: RM Proposes → Client Accepts
```
1. System detects breach: EQUITY 85% vs Benchmark 70%
2. RM generates 3 scenarios
3. RM reviews & selects CONSERVATIVE scenario
4. RM approves & sends to client
5. Client views proposal
6. Client accepts
7. Final: Rebalancing approved ✓
```

### Example 2: RM Proposes → Client Suggests Changes
```
1. RM sends CONSERVATIVE scenario (70% equity target)
2. Client views it
3. Client thinks: "I want 75% equity, not 70%"
4. Client submits modification request
5. RM receives client suggestion
6. RM accepts client's 75% target
7. RM generates new scenario with 75% equity
8. RM sends modified proposal to client
9. Client accepts
10. Final: Rebalancing approved ✓
```

### Example 3: Client-Initiated Suggestion
```
1. Client proactively submits: "I want 80% equity"
2. RM receives notification
3. RM reviews against IPS (benchmark is 70%)
4. RM thinks: "80% is too aggressive for their profile"
5. RM rejects with explanation: "Exceeds your risk tolerance"
6. Client sees rejection + RM's reasoning
7. Client resubmits: "Actually, 75% equity"
8. RM accepts 75%
9. RM generates scenario
10. RM sends to client for final approval
11. Client accepts
12. Final: Approved ✓
```

---

## 💻 API: BidirectionalApprovalEngine

### RM Methods

#### 1. Approve Scenario
```python
approval_engine.rm_approve_scenario(
    scenario_id=0,
    breach_id=1,
    client_id="C001",
    rm_name="Jane Smith",
    comments="Suitable for your profile"
)
```

#### 2. Reject Scenario
```python
approval_engine.rm_reject_scenario(
    scenario_id=1,
    breach_id=1,
    client_id="C001",
    rm_name="Jane Smith",
    reason="Too aggressive given market conditions"
)
```

#### 3. Modify & Send to Client
```python
approval_engine.rm_modify_scenario(
    scenario_id=0,
    breach_id=1,
    client_id="C001",
    rm_name="Jane Smith",
    modifications={
        'turnover_limit': 0.30,  # Changed from 0.20
        'comment': 'Adjusted for faster compliance'
    }
)
# Now client sees modified proposal
```

#### 4. Accept Client Suggestion
```python
approval_engine.rm_accept_client_suggestion(
    submission_id="CLI-C001-1234567890",
    client_id="C001",
    rm_name="Jane Smith",
    comments="Great thinking! 75% aligns with your goals"
)
# Now RM generates scenario with client's 75% target
```

#### 5. Reject Client Suggestion
```python
approval_engine.rm_reject_client_suggestion(
    submission_id="CLI-C001-1234567890",
    client_id="C001",
    rm_name="Jane Smith",
    reason="80% equity exceeds your risk tolerance per IPS"
)
# Client sees rejection + explanation
```

### Client Methods

#### 1. View Proposal (logged)
```python
approval_engine.client_view_proposal(
    proposal_id="SYS-0-C001",
    client_id="C001",
    client_name="John Doe"
)
```

#### 2. Accept Proposal
```python
approval_engine.client_accept_proposal(
    proposal_id="SYS-0-C001",
    client_id="C001",
    client_name="John Doe",
    comments="I'm comfortable with this approach"
)
```

#### 3. Reject Proposal
```python
approval_engine.client_reject_proposal(
    proposal_id="SYS-0-C001",
    client_id="C001",
    client_name="John Doe",
    reason="Too much turnover, concerned about fees"
)
```

#### 4. Submit Own Suggestion
```python
approval_engine.client_submit_suggestion(
    client_id="C001",
    client_name="John Doe",
    suggestion_data={
        'asset_type': 'EQUITY',
        'suggested_allocation': 75,
        'rationale': 'I have 10+ year horizon, comfortable with growth',
        'risk_tolerance': 'Moderate-High'
    }
)
# Returns submission_id: "CLI-C001-1234567890"
```

#### 5. Modify Own Suggestion
```python
approval_engine.client_modify_suggestion(
    submission_id="CLI-C001-1234567890",
    client_id="C001",
    client_name="John Doe",
    modifications={
        'suggested_allocation': 73,  # Adjusted from 75
        'rationale': 'After reflection, slightly more conservative'
    }
)
```

### Utility Methods

#### Get Pending Reviews
```python
# RM gets proposals awaiting their review
pending_rm = approval_engine.get_pending_rm_reviews()

# Clients get proposals awaiting their review
pending_client = approval_engine.get_pending_client_reviews("C001")

# RM gets client submissions to review
pending_submissions = approval_engine.get_pending_rm_client_submissions()
```

#### Get Complete Workflow
```python
# See all decisions for a proposal
workflow = approval_engine.get_proposal_workflow("SYS-0-C001")
# Returns: [
#   {status: 'RM_APPROVED', timestamp: '...'},
#   {status: 'SENT_TO_CLIENT', timestamp: '...'},
#   {status: 'CLIENT_ACCEPTED', timestamp: '...'},
# ]
```

#### Finalize Decision
```python
approval_engine.finalize_decision(
    proposal_id="SYS-0-C001",
    rm_name="Jane Smith",
    status="FINALIZED"
)
# Sets decision status to FINALIZED, ready for implementation
```

#### Export for Compliance
```python
approval_engine.export_decision_history("approval_workflow.json")
# Exports complete history to outputs/approval_workflow.json
```

---

## 🎛️ Dashboard Integration

### RM View (Existing)
- Breach Alerts tab: Review breaches
- Rebalancing Scenarios tab: Generate/modify scenarios
- Send proposals to clients
- See client responses
- Respond to client suggestions

### Client View (New)
- **Proposals for Review**: See RM proposals, accept/reject/modify
- **Submit Suggestion**: Proactively propose allocation changes
- **Decision History**: Track all exchanges
- **Communication Log**: Messages from RM + ability to message back

---

## 📋 Audit Trail

Every action is logged with:
- **Timestamp** (exact moment)
- **User** (RM name or client name)
- **Action** (approve, reject, modify, submit, etc.)
- **Proposal/Submission ID** (what it relates to)
- **Comments/Rationale** (why they made the decision)
- **Status Change** (what changed as a result)

### Audit Entry Example
```json
{
  "timestamp": "2026-04-28T14:32:15.123456",
  "action": "CLIENT_MODIFICATION",
  "client_name": "John Doe",
  "proposal_id": "SYS-0-C001",
  "modifications": {
    "equity_target": 75,
    "debt_target": 20,
    "rationale": "I want slightly more growth exposure"
  },
  "status": "CLIENT_MODIFICATION_SUGGESTED"
}
```

Export all decisions:
```bash
# Creates outputs/approval_workflow.json with complete history
approval_engine.export_decision_history()
```

---

## 🔐 Rights & Permissions

| Action | RM | Client |
|--------|----|----|
| View portfolio data | ✅ | ❌ |
| Generate scenarios | ✅ | ❌ |
| Approve/reject scenarios | ✅ | ✅ |
| Modify proposals | ✅ | ✅ (suggests changes) |
| Submit own allocation ideas | ❌ | ✅ |
| See client suggestions | ✅ | ❌ |
| Finalize decision | ✅ | ❌ |
| Implement trades | ✅ | ❌ |

---

## 🚀 How to Use

### For RM:
```python
from src.agents.approval_engine_v2 import BidirectionalApprovalEngine

engine = BidirectionalApprovalEngine()

# 1. Generate scenario (system)
# 2. Review and approve
engine.rm_approve_scenario(
    scenario_id=0, breach_id=1, client_id="C001",
    rm_name="Jane Smith", comments="..."
)
# 3. Proposal automatically sent to client

# 4. Wait for client response
# 5. If client submits suggestion:
engine.rm_accept_client_suggestion(...)

# 6. Generate new scenario based on client input
# 7. Send to client for final approval

# 8. Client accepts? Finalize!
engine.finalize_decision("SYS-0-C001", "Jane Smith")
```

### For Client (via Dashboard):
```
1. Go to "Client Portal" tab
2. See "Proposals for Review" tab
3. Read RM proposal & comments
4. Choice:
   - ✅ Accept → Done!
   - ❌ Reject → RM will adjust
   - 🔄 Suggest Changes → Propose your allocation
5. OR go to "Submit Your Suggestion" tab
   - Submit proactive idea
   - RM will review & respond
```

---

## Summary

✅ **System-generated proposals** → RM review → Client review → Final approval  
✅ **RM can modify** proposals before sending to client  
✅ **Clients can accept/reject/modify** proposals  
✅ **Clients can proactively submit** their own ideas  
✅ **RM can accept/reject** client ideas  
✅ **Complete audit trail** of all decisions & communications  
✅ **Transparent bidirectional workflow** - both parties engaged  

This creates a truly collaborative approval process where:
- **System** provides recommendations
- **RM** provides expertise & oversight
- **Client** has agency & voice in decision
- **All actions** are audited for compliance
