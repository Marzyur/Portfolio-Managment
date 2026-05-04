# Agent Orchestration Quick Start

## What Is Orchestration?

**Without Orchestration** (Current):
```
Client Portfolio Data
        ↓
  Direct Python Calls
        ↓
Calculate Allocation ──→ Audit Log
        ↓
Calculate Drift ──────→ Audit Log
        ↓
Return Breaches
```

**With Orchestration** (Enhanced):
```
Client Portfolio Data
        ↓
Create Conversation (once)
        ↓
Submit Task to Agent with Tools
        ↓
Agent uses CodeInterpreter
        ├─ Calculate allocation
        ├─ Calculate drift
        ├─ Validate results
        └─ Return JSON
        ↓
Parse Response + Audit Log
        ↓
Fallback to Direct if needed
```

---

## Why Orchestration Matters

| Issue | Without Orchestration | With Orchestration |
|-------|----------------------|-------------------|
| **Accuracy** | Risk of state drift | Guaranteed by conversation history |
| **Sequential** | Manual loop control | Built-in dependency mgmt |
| **Tools** | OpenAI only | Web Search, Code Interpreter, etc. |
| **Error Recovery** | Try-catch fallbacks | Agent-level retry + tools |
| **Audit Trail** | In-memory only | Persistent conversation logs |
| **Complexity** | All steps in code | Abstract to agent instructions |

---

## Quick Start: Use Orchestrated Monitoring Agent

### Step 1: Set Environment Variables

```bash
# .env or terminal
export FOUNDRY_PROJECT_ENDPOINT="https://your-foundry.eastus.inference.ml.azure.com/"
export MODEL_DEPLOYMENT_NAME="gpt-4o"
export AZURE_SUBSCRIPTION_ID="your-sub-id"
```

### Step 2: Use in Your Code

```python
from src.agents.orchestrated_monitoring_agent import OrchestratedPortfolioMonitoringAgent
import pandas as pd

# Initialize (automatically detects env vars)
monitor = OrchestratedPortfolioMonitoringAgent()
# ✓ Orchestration enabled (if env vars set)
# ⚠️ Orchestration disabled (falls back to direct mode)

# Load portfolio data
portfolio_df = pd.read_csv('resources/quantica_multi_client_data.csv')

# Detect breaches (uses orchestration if enabled)
breaches_df = monitor.detect_breaches(portfolio_df)
# → Logs show: "🤖 Using ORCHESTRATED breach detection"
# → Or: "📊 Using DIRECT breach detection (fallback)"

# Get summary
summary = monitor.generate_alert_summary(breaches_df)
print(summary)

# Access audit trail
audit_trail = monitor.get_audit_trail()
task_history = monitor.get_task_history()
```

### Step 3: See the Difference in Logs

**Direct Mode:**
```
📊 Using DIRECT breach detection (fallback mode)
   Client: Rajesh Kumar (ID: 001) | AUM: $500,000.00
   🔴 BREACH: EQUITY | Drift=8.50%
   Scan complete - Breaches Detected: 5
```

**Orchestrated Mode:**
```
🤖 Using ORCHESTRATED breach detection (Azure AI Projects)
   Client: Rajesh Kumar (ID: 001) | AUM: $500,000.00
   Submitting to orchestration agent...
   ✓ Agent response received (1,234 chars)
   ✓ Processed via agent - 2 breaches found
   Scan complete - Breaches Detected: 5 (Orchestrated)
```

---

## Integration with main.py

### Current main.py

```python
from src.agents.monitoring_agent import PortfolioMonitoringAgent

# Initialize
monitor = PortfolioMonitoringAgent()

# Detect breaches
breaches_df = monitor.detect_breaches(portfolio_df)
```

### Enhanced main.py with Orchestration

```python
# Option 1: Use orchestrated version (recommended)
from src.agents.orchestrated_monitoring_agent import OrchestratedPortfolioMonitoringAgent

monitor = OrchestratedPortfolioMonitoringAgent()
# Automatically uses orchestration if env vars set, falls back otherwise

# Option 2: Keep using direct version
from src.agents.monitoring_agent import PortfolioMonitoringAgent

monitor = PortfolioMonitoringAgent()
# Always uses direct calculation (no Azure dependency)
```

### Updated main.py (Full Example)

```python
import os
import pandas as pd
from datetime import datetime

# Import orchestrated agent
from src.agents.orchestrated_monitoring_agent import OrchestratedPortfolioMonitoringAgent
from src.agents.rebalancing_agent import RebalancingAgent
from src.agents.llm_commentary_agent import LLMCommentaryAgent

def main():
    # Load portfolio data
    portfolio_df = pd.read_csv('resources/quantica_multi_client_data.csv')
    print(f"Loaded {len(portfolio_df)} holdings from {len(portfolio_df['Client_ID'].unique())} clients")
    
    # === ORCHESTRATED MONITORING ===
    print("\n" + "="*80)
    print("STEP 1: Portfolio Monitoring (with Orchestration)")
    print("="*80)
    
    monitor = OrchestratedPortfolioMonitoringAgent()
    breaches_df = monitor.detect_breaches(portfolio_df)
    
    if not breaches_df.empty:
        alert_summary = monitor.generate_alert_summary(breaches_df)
        print(alert_summary)
    
    # === REBALANCING (with scenarios) ===
    print("\n" + "="*80)
    print("STEP 2: Rebalancing Scenarios")
    print("="*80)
    
    rebalancer = RebalancingAgent()
    
    for _, breach in breaches_df.iterrows():
        client_data = portfolio_df[portfolio_df['Client_ID'] == breach['client_id']]
        scenarios = rebalancer.generate_rebalancing_scenarios(client_data, breach)
        
        print(f"\n📊 {breach['client_name']}: {len(scenarios)} scenarios generated")
        for i, scenario in enumerate(scenarios, 1):
            print(f"   Scenario {i}: {scenario['scenario_type']} | {scenario['total_turnover']:.1f}% turnover")
    
    # === LLM COMMENTARY ===
    print("\n" + "="*80)
    print("STEP 3: Client Communications")
    print("="*80)
    
    llm = LLMCommentaryAgent()
    
    # Generate explanations for first breach
    if not breaches_df.empty:
        first_breach = breaches_df.iloc[0]
        explanation = llm.explain_breach(first_breach)
        print(f"\n💬 Breach Explanation for {first_breach['client_name']}:")
        print(explanation)
    
    print("\n✓ Analysis Complete!")

if __name__ == "__main__":
    main()
```

---

## Monitoring Orchestration Status

### Check if Orchestration is Enabled

```python
monitor = OrchestratedPortfolioMonitoringAgent()

if monitor.orchestration_enabled:
    print("✓ Orchestration is ACTIVE")
    print(f"  Endpoint: {monitor.project_client.endpoint}")
    print(f"  Model: {monitor.model}")
else:
    print("⚠️ Orchestration is DISABLED")
    print("  Set FOUNDRY_PROJECT_ENDPOINT and MODEL_DEPLOYMENT_NAME")
```

### View Task History

```python
monitor = OrchestratedPortfolioMonitoringAgent()
breaches_df = monitor.detect_breaches(portfolio_df)

# View orchestration tasks
task_history = monitor.get_task_history()

for task in task_history:
    print(f"[{task['timestamp']}] {task['task']} - {task['status']}")
    print(f"  Client: {task['client_id']}")
    print(f"  Response size: {task['agent_response_length']} chars")
```

### Check Audit Trail with Orchestration Info

```python
import json

# Audit trail is saved to: outputs/audit_drift_YYYY-MM-DDTHH-MM-SS.json
with open('outputs/audit_drift_2026-04-28T18-54-41.json') as f:
    audit = json.load(f)
    
print(f"Orchestration Used: {audit['orchestration_enabled']}")
print(f"Total Audit Entries: {audit['total_audit_entries']}")
print(f"Total Tasks: {audit['total_tasks']}")

# View task history
for task in audit['task_history']:
    print(f"  {task['task']}: {task['status']} ({task['agent_response_length']} chars)")
```

---

## Troubleshooting

### "Orchestration disabled: Missing Foundry endpoint or model deployment settings"

**Solution:**
```bash
# Check environment variables
echo $FOUNDRY_PROJECT_ENDPOINT
echo $MODEL_DEPLOYMENT_NAME

# Set them:
export FOUNDRY_PROJECT_ENDPOINT="https://your-foundry.eastus.inference.ml.azure.com/"
export MODEL_DEPLOYMENT_NAME="gpt-4o"

# Or in Python:
os.environ['FOUNDRY_PROJECT_ENDPOINT'] = 'https://...'
os.environ['MODEL_DEPLOYMENT_NAME'] = 'gpt-4o'
```

### "DefaultAzureCredential() failed to get credentials"

**Solution:**
```bash
# Login to Azure
az login

# Or set authentication env vars
export AZURE_CLIENT_ID="..."
export AZURE_CLIENT_SECRET="..."
export AZURE_TENANT_ID="..."
```

### "Failed to parse agent JSON"

**Cause:** Agent response wasn't valid JSON

**Solution:** Agent automatically falls back to direct calculation:
```python
# Check logs for:
# "Failed to parse agent JSON: ..."
# "Falling back to direct calculation for this client..."

# This is NORMAL - agent tries, falls back gracefully
```

### "Orchestration is slow"

**Reason:** First call to agent creates conversation overhead

**Optimization:**
```python
# Reuse conversation across multiple clients
conversation = self.openai_client.conversations.create()

# Submit multiple tasks to same conversation
# Each task waits for previous one (sequential but efficient)
```

---

## Next Steps: Enhance Other Agents

### Rebalancing Agent

```python
from src.agents.rebalancing_agent import RebalancingAgent
from azure.ai.projects import AIProjectClient

class OrchestratedRebalancingAgent(RebalancingAgent):
    """Same pattern as monitoring agent"""
    
    def __init__(self):
        super().__init__()
        self._setup_orchestration()
    
    def generate_scenarios_orchestrated(self, client_data, breach_info):
        # Task 1: Generate 3 scenarios
        # Task 2: Validate each scenario (depends on Task 1)
        # Task 3: Rank by suitability (depends on Task 2)
        # Return final ranked scenarios
        pass
```

### LLM Commentary Agent

```python
from src.agents.llm_commentary_agent import LLMCommentaryAgent
from azure.ai.projects import AIProjectClient

class OrchestratedLLMAgent(LLMCommentaryAgent):
    """Use agent instead of direct OpenAI calls"""
    
    def __init__(self):
        super().__init__()
        self._setup_orchestration()
    
    def explain_breach_orchestrated(self, breach_data):
        # Submit to agent with tools (retrieval for financial news, etc.)
        # Agent can search for context and generate explanation
        pass
```

---

## Key Learnings

1. **Always have fallback**: Orchestration optional, direct always works
2. **Reuse conversation**: One conversation per workflow, multiple tasks
3. **Log everything**: Task history shows what orchestration did
4. **Validate outputs**: Parse JSON carefully, fallback if invalid
5. **Sequential is accurate**: No parallel execution = guaranteed state

---

## Summary

| Component | Old | New |
|-----------|-----|-----|
| **Monitoring** | Direct calc | `OrchestratedPortfolioMonitoringAgent` |
| **Rebalancing** | Direct scenarios | (Ready to implement) |
| **LLM Commentary** | Direct OpenAI | (Ready to implement) |
| **Accuracy** | Code-based | Agent + conversation history |
| **Tools** | None | CodeInterpreter, WebSearch, etc. |

**Start with:** `OrchestratedPortfolioMonitoringAgent` (already built)
**Then:** Apply same pattern to Rebalancing & LLM agents
**Result:** Sequential, accurate, auditable agent orchestration
