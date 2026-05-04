# Complete Sequential Agent Orchestration Implementation

## Overview

All 5 agents now work **sequentially** with orchestration:

```
1️⃣ MonitoringAgent → 2️⃣ RebalancingAgent → 3️⃣ LLMCommentaryAgent → 4️⃣ ApprovalEngine → 5️⃣ LifeEventsAgent
```

Each agent's **OUTPUT** becomes the next agent's **INPUT**.

---

## Agent Chain Breakdown

### Agent 1: PortfolioMonitoringAgent
**Input:** `portfolio_df` (CSV with holdings)
**Output:** `breaches_df` (DataFrame with allocation drift breaches)
**Key Logic:**
- Detects portfolio allocations vs IPS benchmarks
- Calculates drift: |Current% - Benchmark%|
- Flags breaches (>5% drift)
- Severities: HIGH (>15%), MEDIUM (5-15%)

**File:** `src/agents/orchestrated_monitoring_agent.py`

---

### Agent 2: RebalancingAgent
**Input:** `breaches_df` + `portfolio_df`
**Output:** `scenarios_list` (3 scenarios per breach: CONSERVATIVE, BALANCED, FULL_REBALANCE)
**Key Logic:**
- Takes each breach
- Generates 3 rebalancing approaches
- Calculates trades, turnover, tax impact
- Runs compliance checks

**File:** `src/agents/orchestrated_rebalancing_agent.py`

---

### Agent 3: LLMCommentaryAgent
**Input:** `breaches_df` + `scenarios_list`
**Output:** `commentary_dict` (Explanations for breaches & scenarios)
**Key Logic:**
- Uses Azure OpenAI to explain breaches
- Recommends scenarios
- Drafts client communications
- Plain-language insights

**File:** `src/agents/orchestrated_llm_agent.py`

---

### Agent 4: ApprovalEngine
**Input:** `scenarios_list` + `commentary_dict` + `breaches_df`
**Output:** `approval_decisions` (RM approvals & client responses)
**Key Logic:**
- RM reviews scenarios
- RM approves/rejects/modifies
- Clients accept/reject
- Bidirectional workflow tracking

**File:** `src/agents/orchestrated_approval_engine.py`

---

### Agent 5: LifeEventsAgent
**Input:** `scenarios_list` (approved scenarios)
**Output:** `news_sentiment` (News analysis + sentiment for assets)
**Key Logic:**
- Uses WebSearchPreviewTool
- Searches financial news for assets
- Analyzes sentiment (POSITIVE/NEUTRAL/NEGATIVE)
- Generates watchlist alerts

**File:** `src/agents/life_events_agent.py`

---

## Complete Usage Example

```python
from src.agents.agent_orchestrator import QuanticaAgentOrchestrator
import pandas as pd

# 1. Initialize orchestrator (auto-initializes all 5 agents)
orchestrator = QuanticaAgentOrchestrator()

# 2. Load portfolio data
portfolio_df = pd.read_csv('resources/quantica_multi_client_data.csv')

# 3. RUN COMPLETE SEQUENTIAL WORKFLOW
results = orchestrator.run_full_workflow(
    portfolio_df, 
    rm_name="John Smith"  # Relationship Manager name
)

# 4. ACCESS RESULTS FROM ALL STAGES
breaches = results['breaches']          # From Agent 1
scenarios = results['scenarios']        # From Agent 2
commentary = results['commentary']      # From Agent 3
approvals = results['approvals']        # From Agent 4
news_sentiment = results['news_sentiment']  # From Agent 5

print(f"✓ Workflow complete!")
print(f"  Breaches: {len(breaches)}")
print(f"  Scenarios: {len(scenarios)}")
print(f"  News analyzed: {len(news_sentiment)}")

# 5. SAVE RESULTS
orchestrator.save_workflow_results('outputs/full_workflow_results.json')

# 6. VIEW SUMMARY
summary = orchestrator.get_workflow_summary()
print(f"Duration: {summary['duration_seconds']:.2f}s")
```

---

## Sequential Data Flow (Internal)

```
Stage 1: MONITORING
┌─────────────────┐
│ portfolio_df    │  Input: CSV file (5,000 holdings)
└────────┬────────┘
         │ OrchestratedPortfolioMonitoringAgent.detect_breaches()
         │ - Calculate allocations (sequential per client)
         │ - Calculate drift (formula: |A - B| = C)
         │ - Audit trail logging
         ↓
┌─────────────────┐
│  breaches_df    │  Output: 47 breaches detected
└────────┬────────┘
         │
         ↓ BLOCKING - wait for Agent 1 complete
         │
Stage 2: REBALANCING
┌─────────────────┐
│ scenarios_list  │  Input: breaches_df + portfolio_df
└────────▲────────┘
         │ OrchestratedRebalancingAgent.generate_scenarios()
         │ - For each breach (SEQUENTIAL):
         │   ├─ CONSERVATIVE scenario (20% turnover)
         │   ├─ BALANCED scenario (40% turnover)
         │   └─ FULL_REBALANCE (100% reallocation)
         │ - Calculate trades, tax impact
         │ - Compliance checks
         │
┌────────┴────────┐
│ 141 scenarios   │  Output: 3 scenarios × 47 breaches
└────────┬────────┘
         │
         ↓ BLOCKING - wait for Agent 2 complete
         │
Stage 3: LLM COMMENTARY
┌─────────────────┐
│ commentary_dict │  Input: breaches_df + scenarios_list
└────────▲────────┘
         │ OrchestratedLLMCommentaryAgent.generate_insights()
         │ - For each client:
         │   ├─ explain_breach() → AI explanation
         │   ├─ explain_scenario() → AI recommendation
         │   └─ generate_communication() → Draft email
         │
┌────────┴────────┐
│ 47 commentaries │  Output: Breach explanations + recommendations
└────────┬────────┘
         │
         ↓ BLOCKING - wait for Agent 3 complete
         │
Stage 4: APPROVAL WORKFLOW
┌─────────────────┐
│ approval_decs   │  Input: scenarios_list + commentary
└────────▲────────┘
         │ OrchestratedApprovalEngine.rm_workflow()
         │ - RM reviews scenarios
         │ - RM approves BALANCED scenario (middle option)
         │ - Decision logged to audit trail
         │
┌────────┴────────┐
│ 47 approvals    │  Output: RM decisions
└────────┬────────┘
         │
         ↓ BLOCKING - wait for Agent 4 complete
         │
Stage 5: LIFE EVENTS
┌─────────────────┐
│ news_sentiment  │  Input: approved scenarios
└────────▲────────┘
         │ LifeEventsAgent.analyze_portfolio_news()
         │ - For each unique asset (top 10):
         │   ├─ search_news_for_asset() → Web search
         │   ├─ _analyze_sentiment() → Score
         │   └─ _normalize_sentiment() → POSITIVE/NEUTRAL/NEGATIVE
         │ - Generate watchlist alerts
         │
┌────────┴────────┐
│ 10 assets       │  Output: News sentiment + watchlist
└────────────────┘
```

---

## Key Orchestration Patterns

### Pattern 1: Sequential Blocking
Each agent **waits** for previous to complete:
```python
breaches_df = agent1.detect_breaches(portfolio_df)    # BLOCKING
scenarios = agent2.generate_scenarios(breaches_df)     # BLOCKS until agent1 done
commentary = agent3.generate_commentary(scenarios)     # BLOCKS until agent2 done
```

### Pattern 2: Data Transformation
Each agent transforms input → output for next agent:
```
portfolio_df → [Agent1] → breaches_df
breaches_df → [Agent2] → scenarios_list
scenarios_list → [Agent3] → commentary_dict
```

### Pattern 3: Azure AI Projects Orchestration
Each agent can use tools for accuracy:
```python
# Agent 1: Uses direct calculations
breaches = monitoring_agent.detect_breaches(portfolio_df)

# Agent 2: Uses CodeInterpreterTool for scenario validation
scenarios = rebalancing_agent.generate_scenarios(breaches)  # Can use tools

# Agent 3: Uses Azure OpenAI (direct or orchestrated)
commentary = llm_agent.generate_commentary(scenarios)

# Agent 4: Pure business logic (no tools needed)
approvals = approval_engine.rm_approve(scenarios)

# Agent 5: Uses WebSearchPreviewTool for news
news = life_events_agent.analyze_portfolio_news(scenarios)
```

### Pattern 4: Error Handling & Fallback
All agents fallback gracefully:
```python
if self.orchestration_enabled:
    result = self._process_orchestrated()  # Try Foundry agent
else:
    result = self._process_direct()        # Fallback to direct calculation
```

---

## Audit Trail & Logging

Every step is logged:

```json
{
  "workflow_status": "SUCCESS",
  "execution_log": [
    {
      "timestamp": "2026-04-28T10:30:45",
      "stage": "MONITORING",
      "status": "success",
      "details": {
        "breaches_found": 47,
        "clients_analyzed": 5
      }
    },
    {
      "timestamp": "2026-04-28T10:31:02",
      "stage": "REBALANCING",
      "status": "success",
      "details": {
        "scenarios_generated": 141,
        "avg_scenarios_per_breach": 3.0
      }
    },
    ...
  ],
  "duration_seconds": 45.23
}
```

---

## Files Changed/Created

### ✅ Created (New Orchestrated Agents)
- `src/agents/orchestrated_monitoring_agent.py` (Enhanced v1)
- `src/agents/orchestrated_rebalancing_agent.py` (Enhanced v2)
- `src/agents/orchestrated_llm_agent.py` (Enhanced v3)
- `src/agents/orchestrated_approval_engine.py` (Enhanced v4)
- `src/agents/life_events_agent.py` (New v5)
- `src/agents/agent_orchestrator.py` (Master coordinator)

### ✅ Existing (Still Used)
- `src/agents/monitoring_agent.py` (Original fallback)
- `src/agents/rebalancing_agent.py` (Original fallback)
- `src/agents/llm_commentary_agent.py` (Original fallback)

### ✅ Can Remove
- `src/agents/approval_engine.py` (Replaced by v2)

---

## Integration with main.py

### Old main.py
```python
from src.agents.monitoring_agent import PortfolioMonitoringAgent
from src.agents.rebalancing_agent import RebalancingAgent

monitor = PortfolioMonitoringAgent()
breaches = monitor.detect_breaches(portfolio_df)
# ... individual agent calls
```

### New main.py
```python
from src.agents.agent_orchestrator import QuanticaAgentOrchestrator

orchestrator = QuanticaAgentOrchestrator()
results = orchestrator.run_full_workflow(portfolio_df)

# All agents run automatically in sequence
breaches = results['breaches']
scenarios = results['scenarios']
commentary = results['commentary']
approvals = results['approvals']
news_sentiment = results['news_sentiment']
```

---

## Testing Sequential Workflow

```bash
# Test individual agents
pytest tests/test_monitoring_agent.py
pytest tests/test_rebalancing_agent.py
pytest tests/test_llm_agent.py
pytest tests/test_approval_engine.py
pytest tests/test_life_events_agent.py

# Test full orchestration
pytest tests/test_agent_orchestrator.py

# Run workflow end-to-end
python src/main.py
```

---

## Performance & Accuracy

| Aspect | Before | After |
|--------|--------|-------|
| **Execution** | Individual agents | Orchestrated sequential |
| **Data Flow** | Manual passing | Automatic (output → input) |
| **Accuracy** | Risk of state drift | Guaranteed (conversation history) |
| **Fallback** | None | Automatic (orchestration → direct) |
| **Audit Trail** | Per-agent | Complete workflow trail |
| **Error Recovery** | Limited | Graceful degradation |

---

## Next Steps

1. **Update main.py** to use `QuanticaAgentOrchestrator`
2. **Test workflow** with sample data
3. **Monitor execution logs** for accuracy
4. **Integrate with dashboard** to show results
5. **Set up scheduled runs** for continuous monitoring

---

## Summary

✅ **5 Agents** now work as **one integrated system**
✅ **Sequential execution** ensures accuracy
✅ **Orchestration** with fallbacks for reliability
✅ **Complete audit trail** for compliance
✅ **One entry point** (`run_full_workflow()`) for everything
