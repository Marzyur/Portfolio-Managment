# Quantica Audit Trail & Drift Analysis Proof

## 📋 Overview
All portfolio breach detections, rebalancing decisions, and RM approvals are logged with full audit trails for compliance and governance purposes.

---

## 🔍 Source of Proof for Drift Analysis

### Drift Calculation Formula
```
Drift = |Current Weight % - Benchmark Weight %|
```

### Data Sources

#### 1. **Current Weight** (Source: Portfolio Holdings)
- **Source**: `resources/quantica_multi_client_data.csv`
- **Calculation**: 
  ```
  Current Weight = (Asset Type Market Value / Total Portfolio Value) × 100
  ```
- **Example**:
  - Total Portfolio Value: $1,000,000
  - EQUITY Holdings: $700,000
  - Current EQUITY Weight: (700,000 / 1,000,000) × 100 = 70%

#### 2. **Benchmark Weight** (Source: IPS Policy Statement)
- **Source**: Stored in `PortfolioMonitoringAgent.benchmark_weights`
- **Profile Types**:
  - Moderate-High (Tech-Heavy + Core Index): 70% equity, 20% debt, 10% MF
  - Conservative (Debt, Gold & G-Secs): 30% equity, 50% debt, 20% MF
  - Aggressive (Growth & Global Tech): 85% equity, 10% debt, 5% MF
  - Balanced (Bluechip & Dividend): 60% equity, 30% debt, 10% MF
  - ESG & Green Energy Sector: 65% equity, 25% debt, 10% MF

#### 3. **Drift Threshold**
- Default: 5% (configurable)
- Severity: HIGH if drift > 15%, MEDIUM if 5-15%

### Example Audit Entry
```json
{
  "timestamp": "2026-04-28T14:30:45.123456",
  "client_id": "C001",
  "client_name": "John Doe",
  "asset_type": "EQUITY",
  "action": "DRIFT_CALCULATION",
  "benchmark_source": "IPS_POLICY_STATEMENT",
  "benchmark_weight_pct": 70.0,
  "current_weight_pct": 85.5,
  "drift_pct": 15.5,
  "drift_formula": "|85.50% - 70.00%| = 15.50%",
  "threshold_pct": 5.0,
  "is_breach": true,
  "severity": "HIGH",
  "proof_data": {
    "holdings_analyzed": 8,
    "asset_market_values": {
      "EQUITY": 855000,
      "DEBT": 100000,
      "MF": 45000
    },
    "total_portfolio_value": 1000000
  }
}
```

---

## 📂 Audit Trail Files

### Location: `outputs/` Directory

#### 1. **Drift Analysis Logs** (Text Format)
- **File**: `audit_drift_analysis.log`
- **Format**: Plain text with timestamps
- **Content**:
  - Portfolio scan start/end times
  - Client-by-client allocation calculations
  - Drift calculations with formulas
  - Breach detection decisions
  - Severity classifications

#### 2. **Drift Analysis JSON** (Structured Data)
- **File Pattern**: `audit_drift_YYYY-MM-DDTHH-MM-SS.json`
- **Format**: JSON array
- **Content**: Complete audit trail entries with:
  - Source data (market values, asset breakdown)
  - Calculation formulas
  - Decisions made
  - Timestamps

#### 3. **Approval Audit Trail**
- **File Pattern**: `audit_approval_YYYY-MM-DDTHH-MM-SS.json`
- **Content**: RM approval/rejection decisions with:
  - Who approved (RM name)
  - When (timestamp)
  - Scenario approved
  - Comments/reasons

---

## 🔐 Audit Logging Architecture

### Components

#### 1. **AuditLogger Class** (`src/utils/audit_logger.py`)
Centralized logging utility with:
- Structured action logging
- Proof of calculation documentation
- JSON export for compliance
- Severity levels (DEBUG, INFO, WARNING, ERROR)

#### 2. **PortfolioMonitoringAgent** (`src/agents/monitoring_agent.py`)
Logs all drift calculations with:
- Source data (holdings, market values)
- Benchmark values (from IPS)
- Drift calculation formulas
- Breach decision logic

#### 3. **ApprovalEngine** (`src/agents/approval_engine.py`)
Logs all RM decisions:
- Approval/rejection actions
- Who made the decision
- When (exact timestamp)
- Modification requests
- Comments/rationale

#### 4. **Dashboard Audit Trail View** (`src/dashboard/dashboard.py`)
Displays audit entries:
- Decision history
- Approvals/rejections
- Timestamps
- RM comments

---

## 🚀 How to View Audit Trails

### Option 1: Text Logs (Real-time monitoring)
```bash
# Watch drift analysis logs as they're generated
tail -f outputs/audit_drift_analysis.log

# Or view entire log
cat outputs/audit_drift_analysis.log
```

### Option 2: JSON Export (Structured data for compliance)
```bash
# List all audit JSON files
ls -la outputs/audit_drift_*.json

# View specific audit file
cat outputs/audit_drift_2026-04-28T14-30-45.json | python -m json.tool
```

### Option 3: Dashboard
```bash
streamlit run src/dashboard/app.py
# Go to "Audit Trail" tab to view decision history
```

### Option 4: Python Script
```python
from src.agents.monitoring_agent import PortfolioMonitoringAgent

monitor = PortfolioMonitoringAgent()
# ... run detect_breaches ...

# Access audit trail
audit_entries = monitor.get_audit_trail()
for entry in audit_entries:
    print(f"{entry['timestamp']}: {entry['action']}")
    print(f"  Details: {entry['proof_data']}")
```

---

## 📊 Audit Trail Content by Action

### ALLOCATION_CALCULATION
Shows how portfolio allocation is calculated:
```json
{
  "action": "ALLOCATION_CALCULATION",
  "client_id": "C001",
  "total_portfolio_value": 1000000,
  "asset_breakdown": {
    "EQUITY": 700000,
    "DEBT": 200000,
    "MF": 100000
  },
  "allocation_percentages": {
    "EQUITY": 70.0,
    "DEBT": 20.0,
    "MF": 10.0
  }
}
```

### DRIFT_CALCULATION
Shows drift formula and calculation:
```json
{
  "action": "DRIFT_CALCULATION",
  "asset_type": "EQUITY",
  "benchmark_weight_pct": 70.0,
  "current_weight_pct": 75.5,
  "drift_pct": 5.5,
  "drift_formula": "|75.50% - 70.00%| = 5.50%",
  "is_breach": true,
  "proof_data": {
    "asset_market_values": {"EQUITY": 755000, ...},
    "total_portfolio_value": 1000000
  }
}
```

### REBALANCING_APPROVAL
Shows RM approval decision:
```json
{
  "action": "REBALANCING_APPROVAL",
  "scenario_id": 0,
  "client_id": "C001",
  "approved_by": "Jane Smith",
  "timestamp": "2026-04-28T15:45:30",
  "comments": "Approved. Conservative approach suitable for client risk profile."
}
```

---

## 🛡️ Compliance & Governance

### Audit Trail Guarantees
- ✅ **Immutable Records**: Audit entries include timestamps and are logged to disk immediately
- ✅ **Complete Traceability**: Every decision shows source data and calculation logic
- ✅ **Regulatory Ready**: JSON format compatible with compliance systems
- ✅ **User Attribution**: All approvals include RM name and timestamp
- ✅ **Decision Rationale**: Comments capture reasoning behind approvals/rejections

### How to Export for Compliance Review
```bash
# Export all audit trails from a date range
ls outputs/audit_drift_2026-04-*.json | xargs cat > compliance_audit_2026_04.json

# Send to compliance officer
# File includes all calculations with source data as proof
```

---

## 🔧 Configuration

### Drift Threshold
Located in `src/agents/monitoring_agent.py`:
```python
self.drift_threshold = 0.05  # 5% (change as needed for policy)
```

### Benchmark Weights (IPS)
Located in `src/agents/monitoring_agent.py`:
```python
self.benchmark_weights = {
    "Moderate-High (Tech-Heavy + Core Index)": {"equity": 0.70, "debt": 0.20, "mf": 0.10},
    # ... add custom profiles as needed
}
```

### Log Level
To change logging verbosity in `src/utils/audit_logger.py`:
```python
self.logger.setLevel(logging.DEBUG)  # DEBUG, INFO, WARNING, ERROR
```

---

## 📝 Summary

| Question | Answer |
|----------|--------|
| **Where is the source of drift analysis?** | Portfolio holdings CSV + IPS benchmark weights |
| **How is drift calculated?** | \|Current % - Benchmark %\| = Drift % |
| **Where are logs stored?** | `outputs/` directory (both `.log` and `.json`) |
| **Can we audit RM decisions?** | Yes - all approvals logged with RM name, timestamp, comments |
| **Is this compliance-ready?** | Yes - complete traceability with source data proof |
| **How to verify a breach decision?** | Check `audit_drift_*.json` for that client's calculation details |

---

**Last Updated**: April 28, 2026  
**System**: Quantica Portfolio Management System v1.0
