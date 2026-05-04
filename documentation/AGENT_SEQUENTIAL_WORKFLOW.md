# Sequential Agent Orchestration Workflow

## Current Agents Analysis

| Agent | Input | Output | Status |
|-------|-------|--------|--------|
| **MonitoringAgent** | portfolio_df | breaches_df | ✓ Exists |
| **RebalancingAgent** | breaches_df | scenarios_list | ✓ Exists |
| **LLMCommentaryAgent** | scenarios + breaches | commentary_text | ✓ Exists |
| **ApprovalEngine** | scenarios + commentary | approved_decisions | ✓ Exists (2 versions) |
| **LifeEventsAgent** | approved_scenarios | news_sentiment | ✓ Reference impl |

---

## Sequential Data Flow (ORCHESTRATED)

```
portfolio_df (CSV)
    ↓
[1] MonitoringAgent.detect_breaches()
    ├─ Calculate allocations
    ├─ Calculate drift
    └─ OUTPUT: breaches_df
    
    ↓ (BLOCKING - sequential)
    
[2] RebalancingAgent.generate_scenarios()
    ├─ Input: breaches_df + portfolio_df
    ├─ Generate 3 scenarios per breach
    ├─ Run compliance checks
    └─ OUTPUT: scenarios_list
    
    ↓ (BLOCKING - sequential)
    
[3] LLMCommentaryAgent.generate_insights()
    ├─ Input: breaches_df + scenarios_list
    ├─ Explain each breach
    ├─ Recommend scenarios
    └─ OUTPUT: commentary_text
    
    ↓ (BLOCKING - sequential)
    
[4] ApprovalEngine.rm_workflow()
    ├─ Input: scenarios_list + commentary_text
    ├─ RM reviews & approves
    ├─ Client accepts/rejects
    └─ OUTPUT: approved_decisions
    
    ↓ (BLOCKING - sequential)
    
[5] LifeEventsAgent.analyze_portfolio_news()
    ├─ Input: approved_scenarios
    ├─ Search web for news
    ├─ Analyze sentiment
    └─ OUTPUT: news_sentiment + recommendations
```

---

## Implementation Strategy

### ✅ Phase 1: Consolidate Approval Engines
- Remove old `approval_engine.py` (replaced by v2)
- Use `approval_engine_v2.py` as source of truth
- Add Azure AI Projects orchestration

### ✅ Phase 2: Enhance Rebalancing Agent
- Add AIProjectClient initialization
- Use CodeInterpreterTool for scenario validation
- Sequential task execution

### ✅ Phase 3: Enhance LLM Commentary Agent
- Migrate from direct OpenAI to AIProjectClient
- Use agent instead of direct API calls
- Maintain conversation history

### ✅ Phase 4: Create Master Orchestrator
- `agent_orchestrator.py` - Chains all agents
- Sequential execution with error handling
- Conversation state management
- Audit trail for entire workflow

### ✅ Phase 5: Update main.py
- Use orchestrator instead of individual agents
- Single entry point for full workflow

---

## File Changes

### To Remove
- `approval_engine.py` → Redundant (use v2)

### To Create
- `agent_orchestrator.py` → Master orchestrator
- `orchestrated_rebalancing_agent.py` → Rebalancing with tools
- `orchestrated_llm_agent.py` → LLM with AIProjectClient
- `orchestrated_approval_engine.py` → Approval with orchestration
- `life_events_agent.py` → News sentiment (reference pattern)

### To Modify
- `approval_engine_v2.py` → Add orchestration hooks
- `main.py` → Use orchestrator

---

## Example Usage

```python
from src.agents.agent_orchestrator import QuanticaAgentOrchestrator

# Initialize orchestrator
orchestrator = QuanticaAgentOrchestrator()

# Load portfolio
portfolio_df = pd.read_csv('resources/quantica_multi_client_data.csv')

# Run full sequential workflow
results = orchestrator.run_full_workflow(portfolio_df)

# Results contain:
# results['breaches'] - from monitoring
# results['scenarios'] - from rebalancing
# results['commentary'] - from LLM
# results['approvals'] - from approval engine
# results['news_sentiment'] - from life events agent
```

---

## Next Steps

1. Create `agent_orchestrator.py` with master workflow
2. Add orchestration to RebalancingAgent
3. Migrate LLMCommentaryAgent to AIProjectClient
4. Add orchestration to ApprovalEngine
5. Create LifeEventsAgent
6. Update main.py to use orchestrator
