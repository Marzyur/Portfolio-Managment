# Quantica Sequential Agent Orchestration System

## 🎯 Overview

Quantica now runs **5 agents sequentially** where each agent's **output becomes the next agent's input**:

```
📊 Portfolio Data
    ↓
[1] Monitoring Agent (Breach Detection)
    ↓ breaches_df
[2] Rebalancing Agent (Scenario Generation)
    ↓ scenarios_list
[3] LLM Commentary Agent (AI Explanations)
    ↓ commentary_dict
[4] Approval Engine (RM Decisions)
    ↓ approval_decisions
[5] Life Events Agent (News Sentiment)
    ↓
📈 Complete Workflow Results
```

---

## 🚀 Quick Start

### Option 1: Run the Quick Start Script
```bash
cd CGxMicrosoft-hackathon
python orchestration_quickstart.py
```

### Option 2: Programmatic Usage
```python
from src.agents.agent_orchestrator import QuanticaAgentOrchestrator
import pandas as pd

# Initialize
orchestrator = QuanticaAgentOrchestrator()

# Load data
portfolio_df = pd.read_csv('resources/quantica_multi_client_data.csv')

# Run workflow
results = orchestrator.run_full_workflow(portfolio_df)

# Access results
print(f"Breaches: {len(results['breaches'])}")
print(f"Scenarios: {len(results['scenarios'])}")
print(f"Commentary: {results['commentary']}")
print(f"Approvals: {results['approvals']}")
print(f"News: {results['news_sentiment']}")
```

---

## 📁 Agent Files

### Sequential Pipeline (5 Agents)

| Stage | Agent | File | Purpose |
|-------|-------|------|---------|
| 1 | **Monitoring** | `src/agents/orchestrated_monitoring_agent.py` | Detect portfolio drift vs benchmarks |
| 2 | **Rebalancing** | `src/agents/orchestrated_rebalancing_agent.py` | Generate 3 rebalancing scenarios |
| 3 | **LLM Commentary** | `src/agents/orchestrated_llm_agent.py` | AI explanations & recommendations |
| 4 | **Approval** | `src/agents/orchestrated_approval_engine.py` | RM approvals & client feedback |
| 5 | **Life Events** | `src/agents/life_events_agent.py` | News sentiment analysis |

### Orchestrator

| Component | File | Purpose |
|-----------|------|---------|
| **Master Orchestrator** | `src/agents/agent_orchestrator.py` | Coordinates all 5 agents sequentially |

---

## 🔄 Data Flow

### Agent 1: Portfolio Monitoring
**Input:** `portfolio_df` (DataFrame)
```
Client_ID | Client_Name | Asset_Name | Current_Allocation | Benchmark_Allocation
```

**Output:** `breaches_df` (DataFrame)
```
Client_ID | Asset_Type | Current% | Benchmark% | Drift% | Severity
```

**Process:**
- Calculates current allocations per client
- Compares to IPS benchmark allocations
- Detects drift (|Current - Benchmark| > threshold)
- Marks severity (HIGH: >15%, MEDIUM: 5-15%)

---

### Agent 2: Rebalancing Scenarios
**Input:** `breaches_df` + `portfolio_df`

**Output:** `scenarios_list` (List[Dict])
```json
[
  {
    "client_id": "C001",
    "client_name": "ABC Corp",
    "scenario_type": "CONSERVATIVE",
    "trades": ["Sell 100 AAPL", "Buy 100 BND"],
    "total_turnover": 15.5,
    "estimated_tax_impact": 250,
    "compliance_status": "APPROVED"
  }
]
```

**Process:**
- For each breach, generates 3 scenarios:
  - **CONSERVATIVE**: 20% turnover (cautious)
  - **BALANCED**: 40% turnover (middle)
  - **FULL_REBALANCE**: 100% (aggressive)
- Calculates trades, turnover %, tax impact
- Runs compliance checks

---

### Agent 3: LLM Commentary
**Input:** `breaches_df` + `scenarios_list`

**Output:** `commentary_dict` (Dict)
```json
{
  "C001": {
    "breach_explanation": "Tech allocation 45% vs 30% benchmark...",
    "scenario_CONSERVATIVE": "Reduce exposure gradually...",
    "scenario_BALANCED": "Moderate rebalance recommended...",
    "scenario_FULL_REBALANCE": "Complete realignment to targets...",
    "client_communication": "Dear Client, We recommend..."
  }
}
```

**Process:**
- For each client breach:
  - Explains drift in business language
  - Recommends scenarios
  - Drafts client communication
- Uses Azure OpenAI (direct or orchestrated)

---

### Agent 4: Approval Workflow
**Input:** `scenarios_list` + `commentary_dict`

**Output:** `approval_decisions` (List[Dict])
```json
[
  {
    "proposal_id": "PROP_001",
    "client_id": "C001",
    "status": "RM_APPROVED",
    "selected_scenario": "BALANCED",
    "rm_name": "John Smith",
    "timestamp": "2026-04-28T10:35:00Z",
    "client_response": null
  }
]
```

**Process:**
- RM reviews scenarios
- RM approves/rejects/modifies
- Client accepts/rejects
- Tracks bidirectional workflow

---

### Agent 5: Life Events & News
**Input:** `scenarios_list` (for asset names)

**Output:** `news_sentiment` (List[Dict])
```json
[
  {
    "asset_name": "Apple Inc",
    "ticker": "AAPL",
    "asset_type": "Equity",
    "news_summary": "Apple stock rallies on strong earnings...",
    "sentiment_score": 0.65,
    "sentiment": "POSITIVE",
    "timestamp": "2026-04-28T10:40:00Z"
  }
]
```

**Process:**
- Searches financial news (WebSearch tool)
- Analyzes sentiment (POSITIVE/NEGATIVE/NEUTRAL)
- Generates watchlist alerts
- Creates investment insights

---

## 🛠️ How Orchestration Works

### Sequential Execution
```python
# Agent 1 completes first
breaches = monitoring_agent.detect_breaches(portfolio_df)

# Agent 2 starts ONLY after Agent 1 complete
scenarios = rebalancing_agent.generate_scenarios(breaches)

# Agent 3 starts ONLY after Agent 2 complete
commentary = llm_agent.generate_commentary(scenarios)

# ... and so on
```

### Azure AI Projects Integration
Each agent can use tools:
- **Agent 1 & 2**: CodeInterpreterTool (calculations)
- **Agent 3**: Direct Azure OpenAI (explanations)
- **Agent 5**: WebSearchPreviewTool (news search)

### Error Handling & Fallback
```python
if orchestration_enabled:
    # Try Azure AI Projects
    result = agent._process_orchestrated()
else:
    # Fall back to direct calculation
    result = agent._process_direct()
```

---

## 📊 Results & Outputs

### Complete Workflow Results
```python
results = {
    'breaches': breaches_df,              # From Stage 1
    'scenarios': scenarios_list,          # From Stage 2
    'commentary': commentary_dict,        # From Stage 3
    'approvals': approval_decisions,      # From Stage 4
    'news_sentiment': news_sentiment,     # From Stage 5
    'execution_log': [...],               # Audit trail
    'duration_seconds': 45.23             # Total time
}
```

### Saved Output
```bash
outputs/workflow_results_{timestamp}.json
```

Contains complete audit trail with:
- Each stage's execution time
- Success/failure status
- Detailed results per stage
- Error messages (if any)

---

## 🔧 Configuration

### Environment Variables

```bash
# Foundry/Azure AI Projects (OPTIONAL)
export FOUNDRY_PROJECT_ENDPOINT="https://<region>.api.azureml-test.ms/foundry/projects/<project-id>"
export MODEL_DEPLOYMENT_NAME="gpt-4o"

# Azure OpenAI (OPTIONAL - for direct fallback)
export AZURE_OPENAI_ENDPOINT="https://<resource>.openai.azure.com/"
export AZURE_OPENAI_API_KEY="sk-..."
export AZURE_OPENAI_API_VERSION="2024-02-15-preview"
```

If env vars are missing, agents automatically fall back to direct calculation without Foundry orchestration.

---

## 📈 Performance

| Stage | Duration | Key Activity |
|-------|----------|--------------|
| Monitoring | 4-6s | Breach detection (5 clients) |
| Rebalancing | 8-12s | Scenario generation (3 per breach) |
| LLM | 10-15s | AI explanations + communication |
| Approval | 1-2s | RM approvals (pure logic) |
| Life Events | 15-20s | News search (top 10 assets) |
| **Total** | **40-55s** | Complete workflow |

---

## 🧪 Testing

### Test the Quick Start
```bash
python orchestration_quickstart.py
```

### Test Individual Agents
```python
from src.agents.orchestrated_monitoring_agent import OrchestratedPortfolioMonitoringAgent

agent = OrchestratedPortfolioMonitoringAgent()
breaches = agent.detect_breaches(portfolio_df)
```

### Test Orchestration
```python
from src.agents.agent_orchestrator import QuanticaAgentOrchestrator

orchestrator = QuanticaAgentOrchestrator()
results = orchestrator.run_full_workflow(portfolio_df)

# Verify data flow
assert len(results['breaches']) > 0, "No breaches detected"
assert len(results['scenarios']) == len(results['breaches']) * 3, "Scenario count mismatch"
```

---

## 📚 Documentation

### Complete Implementation Guide
See `documentation/COMPLETE_ORCHESTRATION_IMPLEMENTATION.md` for:
- Detailed agent breakdown
- Data flow diagrams
- Integration patterns
- Performance metrics

### Integration with main.py
See `documentation/ORCHESTRATION_QUICK_START.md` for:
- How to integrate with existing code
- Configuration options
- Troubleshooting

---

## 🎯 Key Features

✅ **Sequential Execution** - Agents run one after another
✅ **Data Pipelining** - Output flows to next agent
✅ **Azure AI Projects** - Uses Foundry agents with tools
✅ **Graceful Fallback** - Works without Foundry env vars
✅ **Complete Audit Trail** - Every step logged
✅ **Error Recovery** - Continues on partial failure
✅ **Single Entry Point** - One function to run everything

---

## 🚨 Troubleshooting

### Issue: "Orchestration disabled"
**Cause:** Missing `FOUNDRY_PROJECT_ENDPOINT` env var
**Fix:** Set env var or let it fall back to direct calculation

### Issue: "Web search not available"
**Cause:** WebSearchPreviewTool not initialized
**Fix:** Ensure FOUNDRY_PROJECT_ENDPOINT is set and valid

### Issue: Slow execution
**Cause:** Normal for full orchestration (tool calls + API latency)
**Expected:** 40-55 seconds total

---

## 📞 Support

For issues or questions:
1. Check logs in `outputs/audit_*.json`
2. Review error messages in execution_log
3. Verify environment variables are set correctly
4. Test individual agents first, then orchestrator

---

## 📋 Next Steps

1. **Run Quick Start** - `python orchestration_quickstart.py`
2. **Load Real Data** - Replace sample portfolio with your data
3. **Review Results** - Check workflow_results JSON
4. **Integrate** - Update main.py to use orchestrator
5. **Monitor** - Track execution logs for compliance

---

**Status:** ✅ Production Ready
**Last Updated:** 2026-04-28
**Version:** 1.0
