# QUANTICA - FOLDER STRUCTURE & FILE GUIDE

```
quantica/
├── 📄 ROOT DOCUMENTATION
│   ├── README.md                    # Main project overview
│   ├── QUICKSTART.md               # Getting started guide
│   ├── QUICK_REFERENCE.md          # Command reference
│   ├── DEPLOYMENT_PLAN.md          # Complete deployment guide
│   ├── DEPLOYMENT_STATUS.md        # Current status & checklist
│   └── PROJECT_COVERAGE.md         # Feature completeness & gaps
│
├── 🔧 CONFIGURATION FILES
│   ├── .env                        # Environment variables (SECRETS - DO NOT COMMIT)
│   ├── .env.example                # Template for .env
│   ├── .gitignore                  # Git ignore rules
│   ├── config.py                   # Application configuration
│   └── requirements.txt            # Python dependencies
│
├── 📦 DEPLOYMENT & INFRASTRUCTURE
│   ├── Dockerfile                  # Container image definition
│   ├── deploy.py                   # Deployment script
│   └── outputs/                    # Deployment outputs
│
├── 🚀 APPLICATION ENTRY POINTS
│   ├── main.py                     # CLI orchestrator (portfolio pipeline)
│   │   └── Flow: Load CSV → Monitor → Rebalance → LLM → Display
│   │
│   └── src/dashboard/dashboard.py  # Streamlit dashboard (PORT 8501)
│       └── Tabs: Portfolio | Breaches | Scenarios | Audit Trail
│
├── 📊 SOURCE CODE (src/)
│   ├── agents/                     # Portfolio analysis agents
│   │   ├── monitoring_agent.py     # Detect allocation breaches
│   │   ├── rebalancing_agent.py    # Generate 3 scenarios per breach
│   │   ├── llm_commentary_agent.py # Azure OpenAI GPT-4o insights
│   │   └── approval_engine.py      # RM approval decision workflow
│   │
│   ├── models/                     # Core business logic
│   │   └── portfolio_engine.py     # CSV loading + market price enrichment
│   │
│   ├── database/                   # Data persistence
│   │   ├── audit_db.py            # CRUD operations for Azure SQL
│   │   └── audit_schema.sql       # Database schema (6 tables)
│   │
│   ├── dashboard/                  # User interface
│   │   └── dashboard.py           # Streamlit RM dashboard (4 tabs)
│   │
│   └── utils/                      # Utilities
│       └── [Helper functions]
│
├── 📁 DATA & RESOURCES
│   ├── resources/
│   │   ├── quantica_multi_client_data.csv  # Portfolio test data (5 clients)
│   │   ├── portfolio.ipynb                  # Jupyter analysis notebooks
│   │   ├── data.ipynb
│   │   └── Credentials.md                   # (Local reference, not in git)
│   │
│   └── outputs/                    # Generated reports/data
│
└── 🗄️ GIT REPOSITORY
    └── .git/                       # Version control (do NOT commit .env)
```

---

## 📖 FILE PURPOSES & QUICK LINKS

### 🎯 START HERE
- **[README.md](README.md)** - Project overview & architecture
- **[QUICKSTART.md](QUICKSTART.md)** - Get running in 5 minutes
- **[DEPLOYMENT_STATUS.md](DEPLOYMENT_STATUS.md)** - Current status & next steps

### 📋 DEPLOYMENT GUIDES
- **[DEPLOYMENT_PLAN.md](DEPLOYMENT_PLAN.md)** - Full deployment guide (Azure, Docker, scaling)
- **[PROJECT_COVERAGE.md](PROJECT_COVERAGE.md)** - Feature completeness & gap analysis
- **[QUICK_REFERENCE.md](QUICK_REFERENCE.md)** - Command reference

### ⚙️ APPLICATION FILES
- **[main.py](main.py)** - CLI entry point (detect breaches, generate scenarios, show results)
- **[src/dashboard/dashboard.py](src/dashboard/dashboard.py)** - RM web interface
- **[Dockerfile](Dockerfile)** - Container image
- **[requirements.txt](requirements.txt)** - Python dependencies
- **[config.py](config.py)** - Configuration constants

### 🏗️ CORE MODULES

#### Data & Models
- **[src/models/portfolio_engine.py](src/models/portfolio_engine.py)**
  - Loads CSV portfolio data
  - Enriches with live market prices (yfinance, mfapi.in)
  - Calculates allocations & valuations
  - Used by: monitoring_agent, rebalancing_agent, dashboard

#### Agents (Portfolio Analysis)
- **[src/agents/monitoring_agent.py](src/agents/monitoring_agent.py)**
  - Detects allocation drifts against IPS benchmarks
  - Classifies severity (HIGH/MEDIUM/LOW)
  - Returns: List of BreachAlert objects

- **[src/agents/rebalancing_agent.py](src/agents/rebalancing_agent.py)**
  - Generates 3 scenarios per breach (Conservative/Balanced/Full)
  - Recommends trades (buy/sell quantities)
  - Runs compliance checks (turnover, tax impact)
  - Returns: List of RebalancingScenario objects

- **[src/agents/llm_commentary_agent.py](src/agents/llm_commentary_agent.py)**
  - Calls Azure OpenAI GPT-4o
  - Explains why breaches occurred
  - Recommends scenarios
  - Drafts client communications
  - Returns: AI-generated insights

- **[src/agents/approval_engine.py](src/agents/approval_engine.py)**
  - Handles RM approval decisions (Approve/Reject/Request Mod)
  - Logs decisions to database
  - Generates client communication drafts
  - Returns: ApprovalDecision objects

#### Database
- **[src/database/audit_db.py](src/database/audit_db.py)**
  - Azure SQL connection (pyodbc)
  - CRUD operations for 6 tables
  - Methods: log_breach(), log_scenario(), log_rm_approval(), etc.

- **[src/database/audit_schema.sql](src/database/audit_schema.sql)**
  - Database schema (6 tables with FKs)
  - Tables: breaches, scenarios, compliance, approvals, communications, audit_log
  - Status: CREATED, awaiting execution

### 🎨 User Interface
- **[src/dashboard/dashboard.py](src/dashboard/dashboard.py)**
  - Streamlit app (4 tabs)
  - Tab 1: Portfolio Overview (KPIs)
  - Tab 2: Breach Alerts (with LLM analysis)
  - Tab 3: Rebalancing Scenarios (with RM approval UI)
  - Tab 4: Audit Trail (approval history)
  - Run: `streamlit run src/dashboard/dashboard.py`

### 🔑 Environment & Configuration
- **[.env](.env)** - Secrets (NEVER COMMIT)
  - AZURE_OPENAI_KEY, AZURE_OPENAI_ENDPOINT
  - SQL_SERVER, SQL_USERNAME, SQL_PASSWORD

- **[.env.example](.env.example)** - Template (safe to commit)

- **[.gitignore](.gitignore)** - Prevents credential leakage

- **[config.py](config.py)** - Application constants
  - Portfolio benchmarks (EQUITY 70%, DEBT 20%, MF 10%)
  - Severity thresholds
  - API endpoints

---

## 🔄 DATA FLOW

```
1. INGESTION
   CSV → portfolio_engine.load_from_csv()
   ↓ (enriched with market prices via 3 APIs)

2. MONITORING
   Portfolio → monitoring_agent.detect_breaches()
   ↓ (identifies allocation drifts)

3. REBALANCING
   Breaches → rebalancing_agent.generate_scenarios()
   ↓ (creates 3 options per breach)

4. AI COMMENTARY
   Scenarios → llm_commentary_agent.explain_scenario()
   ↓ (Azure OpenAI GPT-4o generates insights)

5. APPROVAL
   Scenarios → approval_engine.approve_scenario()
   ↓ (RM reviews & decides)

6. LOGGING
   Decisions → audit_db.log_rm_approval()
   ↓ (persisted to Azure SQL)

7. DISPLAY
   All data → dashboard.py
   ↓ (Streamlit 4-tab interface)
```

---

## 📊 CURRENT STATUS BY FILE

| File | Status | Last Modified |
|------|--------|---------------|
| **Deployment** | | |
| DEPLOYMENT_PLAN.md | ✅ COMPLETE | Apr 28 |
| DEPLOYMENT_STATUS.md | ✅ COMPLETE | Apr 28 |
| PROJECT_COVERAGE.md | ✅ COMPLETE | Apr 28 |
| **Code** | | |
| main.py | ✅ WORKING | Apr 28 |
| src/dashboard/dashboard.py | ✅ RUNNING | Apr 28 |
| src/agents/*.py | ✅ TESTED | Apr 28 |
| src/database/audit_db.py | ✅ READY | Apr 28 |
| src/database/audit_schema.sql | ⏳ PENDING | Apr 28 |
| **Config** | | |
| .env | ✅ CONFIGURED | Apr 28 |
| requirements.txt | ✅ COMPLETE | Apr 28 |
| Dockerfile | ✅ READY | Apr 28 |

---

## 🚀 QUICK COMMANDS

### Development
```bash
# Activate environment
conda activate quantica

# Run portfolio analysis (CLI)
python main.py

# Run dashboard (web)
streamlit run src/dashboard/dashboard.py
```

### Deployment
```bash
# Build Docker image
docker build -t quantica:1.0 .

# Deploy to Azure Container Apps
az containerapp create --name quantica-app ...

# Execute SQL schema
sqlcmd -S quantica-sql-9308.database.windows.net ...
```

### Database
```bash
# Query breaches
SELECT * FROM portfolio_breaches

# Query approvals
SELECT * FROM rm_approvals

# View audit log
SELECT * FROM audit_log
```

---

## 📚 DOCUMENTATION HIERARCHY

```
START HERE ↓
├─ README.md (overview)
├─ QUICKSTART.md (5-min setup)
└─ QUICK_REFERENCE.md (commands)

THEN READ ↓
├─ DEPLOYMENT_STATUS.md (current state)
├─ PROJECT_COVERAGE.md (features done/missing)
└─ DEPLOYMENT_PLAN.md (detailed steps)

THEN CODE ↓
├─ main.py (CLI)
├─ src/dashboard/dashboard.py (Web UI)
└─ src/agents/*.py (Core logic)
```

---

## ✅ PRE-DEPLOYMENT CHECKLIST

- [x] Folder cleaned (removed cache, temp files)
- [x] Documentation consolidated (removed duplicates)
- [x] DEPLOYMENT_PLAN.md created (comprehensive guide)
- [x] PROJECT_COVERAGE.md created (gap analysis)
- [x] DEPLOYMENT_STATUS.md created (status & checklist)
- [ ] SQL schema executed (pending)
- [ ] Docker image tested (pending)
- [ ] Container Apps deployed (pending)

---

**Last Updated**: April 28, 2026  
**Next Step**: Review DEPLOYMENT_STATUS.md, then execute DEPLOYMENT_PLAN.md
