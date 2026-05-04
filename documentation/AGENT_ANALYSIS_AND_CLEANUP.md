# Agent Analysis & Cleanup Plan

## 📋 Current Agent Inventory

### 🎯 PRIMARY ORCHESTRATED AGENTS (6 files - KEEP ALL)
These form the core sequential orchestration pipeline.

| # | File | Purpose | Stage | Status |
|---|------|---------|-------|--------|
| 1 | `agent_orchestrator.py` | Master coordinator - orchestrates all 5 agents sequentially | MASTER | ✅ KEEP |
| 2 | `orchestrated_monitoring_agent.py` | Breach detection via portfolio drift analysis | Stage 1 | ✅ KEEP |
| 3 | `orchestrated_rebalancing_agent.py` | Scenario generation (CONSERVATIVE/BALANCED/FULL) | Stage 2 | ✅ KEEP |
| 4 | `orchestrated_llm_agent.py` | AI commentary & explanations | Stage 3 | ✅ KEEP |
| 5 | `orchestrated_approval_engine.py` | RM approval workflow | Stage 4 | ✅ KEEP |
| 6 | `life_events_agent.py` | News sentiment analysis via WebSearch | Stage 5 | ✅ KEEP |

### 🔄 FALLBACK AGENTS (3 files - KEEP AS FALLBACK)
Original implementations used when orchestration unavailable.

| # | File | Purpose | Fallback For | Status |
|---|------|---------|--------------|--------|
| 7 | `monitoring_agent.py` | Original breach detection (non-orchestrated) | Agent 1 | ✅ KEEP |
| 8 | `rebalancing_agent.py` | Original scenario generation (non-orchestrated) | Agent 2 | ✅ KEEP |
| 9 | `llm_commentary_agent.py` | Original LLM agent (non-orchestrated) | Agent 3 | ✅ KEEP |

### 💾 DATABASE AGENTS (1 file - KEEP)
Enhanced approval engine with database persistence.

| # | File | Purpose | Status |
|---|------|---------|--------|
| 10 | `approval_engine_v2.py` | Bidirectional client-RM workflow with Azure SQL | ✅ KEEP |

### ❌ REDUNDANT AGENTS (1 file - REMOVE)
Outdated versions that have been replaced.

| # | File | Purpose | Replaces | Status |
|---|------|---------|----------|--------|
| 11 | `approval_engine.py` | Original approval engine (simple, non-bidirectional) | Replaced by v2 | ❌ REMOVE |

---

## 📊 Agent Requirements Breakdown

### Sequential Data Flow

```
1️⃣ Monitoring Agent (orchestrated_monitoring_agent.py)
   Input: portfolio_df
   Output: breaches_df (DataFrame with allocation drift)
   Tools: CodeInterpreterTool
   
2️⃣ Rebalancing Agent (orchestrated_rebalancing_agent.py)
   Input: breaches_df + portfolio_df
   Output: scenarios_list (3 scenarios per breach)
   Tools: CodeInterpreterTool
   
3️⃣ LLM Agent (orchestrated_llm_agent.py)
   Input: breaches_df + scenarios_list
   Output: commentary_dict (AI explanations)
   Tools: Azure OpenAI (direct or orchestrated)
   
4️⃣ Approval Engine (orchestrated_approval_engine.py)
   Input: scenarios_list + commentary_dict
   Output: approval_decisions (RM decisions)
   Tools: None (business logic only)
   
5️⃣ Life Events Agent (life_events_agent.py)
   Input: scenarios_list (for asset names)
   Output: news_sentiment (news + sentiment)
   Tools: WebSearchPreviewTool
```

### Requirement Analysis

#### Agent 1: Monitoring ✅
- **Requirement:** Detect portfolio allocation drift vs IPS benchmarks
- **Implementation:** `orchestrated_monitoring_agent.py`
- **Fallback:** `monitoring_agent.py` (if Foundry unavailable)
- **Features:** Sequential per-client analysis, audit trail, drift calculation
- **Status:** COMPLETE

#### Agent 2: Rebalancing ✅
- **Requirement:** Generate 3 rebalancing scenarios per breach
- **Implementation:** `orchestrated_rebalancing_agent.py`
- **Fallback:** `rebalancing_agent.py` (if Foundry unavailable)
- **Features:** Tax impact, turnover calc, compliance checks
- **Status:** COMPLETE

#### Agent 3: LLM Commentary ✅
- **Requirement:** AI explanations for breaches & scenario recommendations
- **Implementation:** `orchestrated_llm_agent.py`
- **Fallback:** `llm_commentary_agent.py` (if Foundry unavailable)
- **Features:** Plain-language insights, client communication
- **Status:** COMPLETE

#### Agent 4: Approval Engine ✅
- **Requirement:** RM approvals + bidirectional client-RM workflow
- **Implementation:** `orchestrated_approval_engine.py` + `approval_engine_v2.py`
- **Fallback:** None (pure business logic)
- **Features:** RM reviews, client submissions, suggestions, tracking
- **Status:** COMPLETE

#### Agent 5: Life Events ✅
- **Requirement:** Asset-level news sentiment analysis
- **Implementation:** `life_events_agent.py` (NEW)
- **Fallback:** None (WebSearch-dependent)
- **Features:** News search, sentiment scoring, watchlist alerts
- **Status:** COMPLETE

---

## 🗑️ Cleanup Plan

### TO REMOVE (1 file)
```
src/agents/approval_engine.py
├─ Reason: Replaced by approval_engine_v2.py
├─ Impact: None (v2 has all features + bidirectional workflow)
├─ Risk: LOW (only used by old code paths)
└─ Action: DELETE
```

### TO KEEP (10 files)

#### Core Orchestration (6 files)
```
src/agents/
├─ agent_orchestrator.py ..................... KEEP (Master coordinator)
├─ orchestrated_monitoring_agent.py .......... KEEP (Agent 1 - orchestrated)
├─ orchestrated_rebalancing_agent.py ........ KEEP (Agent 2 - orchestrated)
├─ orchestrated_llm_agent.py ................ KEEP (Agent 3 - orchestrated)
├─ orchestrated_approval_engine.py ......... KEEP (Agent 4 - orchestrated)
└─ life_events_agent.py ..................... KEEP (Agent 5 - new)
```

#### Fallback Originals (3 files)
```
src/agents/
├─ monitoring_agent.py ....................... KEEP (Fallback for Agent 1)
├─ rebalancing_agent.py ...................... KEEP (Fallback for Agent 2)
└─ llm_commentary_agent.py ................... KEEP (Fallback for Agent 3)
```

#### Database Support (1 file)
```
src/agents/
└─ approval_engine_v2.py ..................... KEEP (Bidirectional + DB)
```

---

## ✅ Cleanup Execution

### Step 1: Remove Redundant Files
```bash
# Delete the original approval_engine.py
rm src/agents/approval_engine.py
```

### Step 2: Verify Structure
```bash
ls -la src/agents/
```

**Expected result:**
- 10 files remaining (down from 11)
- No approval_engine.py
- All orchestrated_*.py files present
- All fallback agents present

### Step 3: Update Imports
Any files importing `approval_engine.ApprovalDecisionEngine` should update to:
```python
from src.agents.approval_engine_v2 import BidirectionalApprovalEngine
# or the backward-compatible alias
from src.agents.approval_engine_v2 import ApprovalDecisionEngine
```

---

## 📈 Benefits After Cleanup

✅ **Cleaner codebase** - Remove redundant v1
✅ **Reduced confusion** - Only one approval engine version
✅ **Better maintainability** - 10 files instead of 11
✅ **Zero functionality loss** - v2 has all v1 features + more
✅ **Clear orchestration path** - Master orchestrator + 5 agents

---

## 🔍 Verification Checklist

- [ ] approval_engine.py removed
- [ ] All 10 remaining agents present
- [ ] agent_orchestrator.py accessible
- [ ] Sequential pipeline intact
- [ ] No import errors
- [ ] Main.py can call run_full_workflow()

---

## 📋 Final Agent Roster

### Agents in src/agents/ folder:

**ORCHESTRATION PIPELINE (6 files):**
1. agent_orchestrator.py
2. orchestrated_monitoring_agent.py
3. orchestrated_rebalancing_agent.py
4. orchestrated_llm_agent.py
5. orchestrated_approval_engine.py
6. life_events_agent.py

**FALLBACKS (3 files):**
7. monitoring_agent.py
8. rebalancing_agent.py
9. llm_commentary_agent.py

**DATABASE (1 file):**
10. approval_engine_v2.py

**TOTAL: 10 active agents** (was 11, removed approval_engine.py)
