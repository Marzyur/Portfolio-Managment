# Agent Orchestration Patterns Guide

## Overview

This guide explains how to implement sequential, accurate agent orchestration using Azure AI Projects. The **LifeEventsAgent** provides the reference pattern.

---

## Pattern 1: LifeEventsAgent (Reference Implementation)

### Key Components

```python
class LifeEventsAgent:
    def __init__(self, azure_endpoint, model, lookback_days=30):
        # 1. Initialize Azure AI Projects client
        self.project_client = AIProjectClient(
            endpoint=endpoint,
            credential=DefaultAzureCredential()
        )
        
        # 2. Get OpenAI client for API calls
        self.openai_client = self.project_client.get_openai_client()
        
        # 3. Define tools for orchestration
        self.search_tool = WebSearchPreviewTool()
        
        # 4. Ensure agent with tools exists
        self._ensure_agent()  # Creates agent version in Foundry
        
        # 5. Set enabled flag
        self.enabled = True
```

### Sequential Execution Flow

```
1. _setup_search_agent()
   └─ Initialize Azure client
   └─ Create/update agent with tools
   
2. search_news_for_asset(asset_name)
   └─ Build query (depends on: asset_name)
   └─ Create conversation
   └─ Call agent with tool (WebSearch)
   └─ Wait for response
   └─ Return text
   
3. analyze_portfolio_news(portfolio_df)
   └─ For each asset (sequential):
       ├─ search_news_for_asset() [BLOCKING]
       ├─ _analyze_sentiment() [BLOCKING]
       ├─ _normalize_sentiment() [BLOCKING]
       └─ Append result
   
4. summarize_sentiment_signals()
   └─ Filter results by sentiment
   └─ Generate summary
```

### Key Orchestration Features

| Feature | Implementation | Why It Matters |
|---------|-----------------|----------------|
| **Tool Integration** | `WebSearchPreviewTool` via `project_client` | Ensures async tasks coordinate through Azure |
| **Sequential Execution** | No parallelization in loops | Maintains state accuracy between steps |
| **State Persistence** | `self.openai_client` maintains conversation | Conversation history tracked by Azure |
| **Error Handling** | Try-catch with fallback to keyword analysis | Graceful degradation if tool unavailable |
| **Structured Output** | Returns consistent schema | Downstream agents expect fixed format |

---

## Pattern 2: Enhanced Monitoring Agent (Orchestrated)

### Original (Non-Orchestrated)

```python
def detect_breaches(self, portfolio_df):
    """Sequential but no tool/task orchestration"""
    for client_id, client_data in portfolio_df.groupby('Client_ID'):
        current_alloc = self.calculate_portfolio_allocation(client_id, client_data)
        # Direct calculation, no tool involvement
```

### Enhanced (Orchestrated)

```python
from azure.ai.projects import AIProjectClient
from azure.ai.projects.models import PromptAgentDefinition, CodeInterpreterTool

class OrchestratedMonitoringAgent(PortfolioMonitoringAgent):
    """Monitoring agent with Foundry orchestration for accuracy"""
    
    def __init__(self, azure_endpoint=None, model=None):
        super().__init__()
        self.azure_endpoint = azure_endpoint or os.getenv("FOUNDRY_PROJECT_ENDPOINT")
        self.model = model or os.getenv("MODEL_DEPLOYMENT_NAME")
        self.project_client = None
        self.openai_client = None
        self._setup_orchestration()
    
    def _setup_orchestration(self):
        """Initialize Azure AI Projects for orchestrated execution"""
        try:
            endpoint = self.azure_endpoint.strip('"').strip("'")
            self.project_client = AIProjectClient(
                endpoint=endpoint,
                credential=DefaultAzureCredential()
            )
            self.openai_client = self.project_client.get_openai_client()
            self._ensure_agent()
            print("✓ Monitoring agent orchestration enabled")
        except Exception as exc:
            print(f"⚠️ Orchestration disabled: {exc}")
            self.openai_client = None
    
    def _ensure_agent(self):
        """Create agent with CodeInterpreter tool for calculations"""
        try:
            self.project_client.agents.create_version(
                agent_name="portfolio-monitoring-agent",
                definition=PromptAgentDefinition(
                    model=self.model,
                    instructions=(
                        "You are a portfolio compliance analyst. "
                        "Use the code interpreter to calculate allocations, drift, and breaches. "
                        "Return structured JSON with: client_id, asset_type, current_pct, benchmark_pct, drift_pct, is_breach"
                    ),
                    tools=[CodeInterpreterTool()]
                )
            )
        except Exception:
            pass  # Agent version exists
    
    def detect_breaches_orchestrated(self, portfolio_df):
        """
        Orchestrated breach detection via Foundry agent.
        Ensures sequential, accurate calculations.
        """
        if not self.openai_client:
            print("Falling back to direct calculation (orchestration unavailable)")
            return self.detect_breaches(portfolio_df)
        
        breaches = []
        scan_timestamp = datetime.now().isoformat()
        
        # Create conversation once
        conversation = self.openai_client.conversations.create()
        
        # For each client, submit task to agent (SEQUENTIAL)
        for client_id, client_data in portfolio_df.groupby('Client_ID'):
            client_name = client_data['Client_Name'].iloc[0]
            profile = client_data['Profile'].iloc[0]
            
            # Build task for agent
            task_prompt = f"""
            Analyze portfolio breach for:
            - Client: {client_name}
            - Profile: {profile}
            - Holdings:
            {client_data[['Asset_Type', 'Market_Value']].to_csv()}
            
            Task:
            1. Calculate total portfolio value
            2. Calculate current allocation % by asset type
            3. Compare to benchmark: {self.benchmark_weights[profile]}
            4. Calculate drift = |current% - benchmark%|
            5. Flag as breach if drift > 5%
            
            Return JSON: {{"client_id": "{client_id}", "breaches": [...]}}
            """
            
            # Submit to agent (BLOCKING - waits for response)
            response = self.openai_client.responses.create(
                conversation=conversation.id,
                extra_body={
                    "agent": {"name": "portfolio-monitoring-agent", "type": "agent_reference"}
                },
                input=task_prompt
            )
            
            # Parse agent response
            try:
                result = json.loads(response.output_text)
                breaches.extend(result.get('breaches', []))
            except Exception as e:
                print(f"⚠️ Failed to parse agent response for {client_name}: {e}")
                # Fallback to direct calculation
                breaches.extend(self._calculate_breaches_direct(client_data, client_id, profile))
        
        self._save_audit_trail(scan_timestamp)
        return pd.DataFrame(breaches) if breaches else pd.DataFrame()
    
    def _calculate_breaches_direct(self, client_data, client_id, profile):
        """Direct calculation fallback"""
        # Reuse existing logic
        return []  # Implementation from parent class
```

---

## Pattern 3: Rebalancing Agent with Task Orchestration

### Key Orchestration Changes

```python
from azure.ai.projects.models import PromptAgentDefinition, CodeInterpreterTool

class OrchestratedRebalancingAgent(RebalancingAgent):
    """Rebalancing with orchestrated scenario validation"""
    
    def __init__(self, azure_endpoint=None, model=None):
        super().__init__()
        self.project_client = None
        self.openai_client = None
        self._setup_orchestration()
    
    def generate_scenarios_orchestrated(self, client_data, breach_info):
        """
        Orchestrated scenario generation:
        1. Generate 3 scenarios (sequential)
        2. Validate each scenario
        3. Calculate tax implications
        4. Return ranked by compliance
        """
        if not self.openai_client:
            print("Falling back to direct generation")
            return self.generate_rebalancing_scenarios(client_data, breach_info)
        
        conversation = self.openai_client.conversations.create()
        
        scenarios = []
        
        # Task 1: Generate scenarios (BLOCKING)
        gen_prompt = f"""
        Generate 3 rebalancing scenarios for:
        - Client: {breach_info['client_name']}
        - Profile: {breach_info['profile']}
        - Current allocation: [computed from data]
        - Breach: {breach_info['asset_type']} at {breach_info['drift_pct']}%
        
        For each scenario, calculate:
        1. Target allocation (conservative/balanced/aggressive)
        2. Required trades
        3. Estimated turnover %
        4. Tax impact estimate
        
        Return JSON array of 3 scenarios
        """
        
        gen_response = self._submit_agent_task(conversation, gen_prompt)
        
        try:
            scenarios_raw = json.loads(gen_response)
        except:
            return self.generate_rebalancing_scenarios(client_data, breach_info)
        
        # Task 2: Validate each scenario (SEQUENTIAL)
        validated = []
        for i, scenario in enumerate(scenarios_raw):
            val_prompt = f"""
            Validate rebalancing scenario {i+1}:
            {json.dumps(scenario)}
            
            Check:
            1. Allocations sum to 100%
            2. All asset types represented
            3. Tax impact reasonable
            4. Compliance issues noted
            
            Return validation result with any warnings
            """
            
            val_response = self._submit_agent_task(conversation, val_prompt)
            validated.append({
                'scenario': scenario,
                'validation': val_response
            })
        
        # Task 3: Rank scenarios (depends on validation results)
        rank_prompt = f"""
        Rank these validated scenarios by suitability:
        {json.dumps(validated, indent=2)}
        
        Return ranked list with recommendations
        """
        
        final_response = self._submit_agent_task(conversation, rank_prompt)
        
        return json.loads(final_response)
    
    def _submit_agent_task(self, conversation, prompt):
        """Submit task to orchestration agent and wait"""
        response = self.openai_client.responses.create(
            conversation=conversation.id,
            extra_body={
                "agent": {"name": "rebalancing-agent", "type": "agent_reference"}
            },
            input=prompt
        )
        return getattr(response, 'output_text', str(response))
```

---

## Pattern 4: Task Dependency Management

### Simple Task Graph

```python
class OrchestrationManager:
    """Manages task dependencies and sequential execution"""
    
    def __init__(self, project_client):
        self.project_client = project_client
        self.conversation = None
        self.task_history = []
    
    def execute_task_sequence(self, tasks):
        """
        Execute tasks sequentially, passing outputs to next task.
        
        tasks = [
            {"name": "fetch_news", "prompt": "..."},
            {"name": "analyze_sentiment", "depends_on": "fetch_news"},
            {"name": "summarize", "depends_on": "analyze_sentiment"}
        ]
        """
        self.conversation = self.project_client.openai_client.conversations.create()
        
        results = {}
        
        for task in tasks:
            deps = task.get('depends_on', [])
            if isinstance(deps, str):
                deps = [deps]
            
            # Wait for dependencies
            for dep in deps:
                if dep not in results:
                    raise ValueError(f"Dependency {dep} not completed")
                print(f"✓ Task '{task['name']}' - dependency '{dep}' ready")
            
            # Build prompt with dependency outputs
            prompt = task['prompt']
            for dep in deps:
                prompt += f"\n\nInput from {dep}:\n{results[dep]}"
            
            # Execute task (BLOCKING)
            print(f"→ Executing task: {task['name']}")
            response = self.project_client.openai_client.responses.create(
                conversation=self.conversation.id,
                extra_body={
                    "agent": {"name": task.get('agent', 'default'), "type": "agent_reference"}
                },
                input=prompt
            )
            
            results[task['name']] = response.output_text
            self.task_history.append({
                'task': task['name'],
                'status': 'completed',
                'timestamp': datetime.now().isoformat(),
                'output_length': len(response.output_text)
            })
            
            print(f"✓ Task '{task['name']}' completed\n")
        
        return results
```

### Usage Example

```python
# Define orchestration workflow
tasks = [
    {
        "name": "detect_breaches",
        "agent": "monitoring-agent",
        "prompt": "Detect portfolio breaches..."
    },
    {
        "name": "generate_scenarios",
        "agent": "rebalancing-agent",
        "depends_on": "detect_breaches",
        "prompt": "Generate scenarios based on breaches..."
    },
    {
        "name": "generate_commentary",
        "agent": "llm-agent",
        "depends_on": ["detect_breaches", "generate_scenarios"],
        "prompt": "Write client communication..."
    }
]

orchestrator = OrchestrationManager(project_client)
results = orchestrator.execute_task_sequence(tasks)

print("Final output:", results['generate_commentary'])
```

---

## Comparison: Before vs After Orchestration

| Aspect | Before (Current) | After (Orchestrated) |
|--------|-----------------|----------------------|
| **Execution** | Direct Python calls | Azure AI Projects agent + tools |
| **Sequential** | Manual loop iteration | Built-in conversation history |
| **Tool Integration** | OpenAI only | WebSearch, CodeInterpreter, etc. |
| **Error Recovery** | Try-catch | Agent-level fallback + retry |
| **Accuracy** | Risk of state drift | Guaranteed by conversation history |
| **Audit Trail** | In-memory JSON | Conversation + agent logs |
| **Scalability** | Single process | Distributed via Foundry |

---

## Implementation Checklist

### Phase 1: Monitoring Agent
- [ ] Add `AIProjectClient` initialization
- [ ] Define agent with `CodeInterpreterTool`
- [ ] Implement `detect_breaches_orchestrated()`
- [ ] Test with sample portfolio
- [ ] Verify audit trail accuracy

### Phase 2: Rebalancing Agent
- [ ] Add orchestration setup
- [ ] Implement `generate_scenarios_orchestrated()`
- [ ] Add task dependency handling
- [ ] Test scenario validation
- [ ] Compare results with direct calculation

### Phase 3: LLM Commentary Agent
- [ ] Migrate to `AIProjectClient`
- [ ] Use agent instead of direct OpenAI calls
- [ ] Add conversation history for context
- [ ] Implement multi-step prompting

### Phase 4: Approval Engine
- [ ] Add orchestration for approval workflow
- [ ] Implement state machine with task dependencies
- [ ] Add distributed decision tracking
- [ ] Test bidirectional workflow

---

## Best Practices

1. **Always wrap endpoint/key handling**:
   ```python
   endpoint = self.azure_endpoint.strip('"').strip("'")
   ```

2. **Create conversation once per workflow**:
   ```python
   conversation = client.conversations.create()
   # Reuse for all steps
   ```

3. **Log task history**:
   ```python
   self.task_history.append({
       'task': name,
       'status': 'completed',
       'timestamp': datetime.now().isoformat()
   })
   ```

4. **Always have fallback to direct calculation**:
   ```python
   if not self.openai_client:
       return self.original_method(data)
   ```

5. **Validate agent responses**:
   ```python
   try:
       result = json.loads(response.output_text)
   except json.JSONDecodeError:
       # Fallback to direct calculation
   ```

---

## References

- **LifeEventsAgent**: `src/agents/llm_commentary_agent.py` (reference implementation)
- **Azure AI Projects SDK**: https://docs.microsoft.com/en-us/python/api/azure-ai-projects/
- **Agents & Tools**: https://docs.microsoft.com/en-us/azure/ai-studio/concepts/agents
