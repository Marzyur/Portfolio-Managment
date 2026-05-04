"""
Agent 2 Enhanced: Rebalancing & Compliance with Orchestration
"""
import pandas as pd
import numpy as np
from datetime import datetime
import os
import logging
import json

from azure.ai.projects import AIProjectClient
from azure.ai.projects.models import PromptAgentDefinition, CodeInterpreterTool
from azure.identity import DefaultAzureCredential
from dotenv import load_dotenv
load_dotenv()
logger = logging.getLogger(__name__)


class OrchestratedRebalancingAgent:
    """Generates rebalancing scenarios with Azure AI Projects orchestration"""

    def __init__(self):
        self.benchmark_weights = {
            "Moderate-High (Tech-Heavy + Core Index)": {"equity": 0.70, "debt": 0.20, "mf": 0.10},
            "Conservative (Debt, Gold & G-Secs)": {"equity": 0.30, "debt": 0.50, "mf": 0.20},
            "Aggressive (Growth & Global Tech)": {"equity": 0.85, "debt": 0.10, "mf": 0.05},
            "Balanced (Bluechip & Dividend)": {"equity": 0.60, "debt": 0.30, "mf": 0.10},
            "ESG & Green Energy Sector": {"equity": 0.65, "debt": 0.25, "mf": 0.10},
        }
        
        self.project_client = None
        self.openai_client = None
        self.orchestration_enabled = False
        self._setup_orchestration()
    
    def _setup_orchestration(self):
        """Initialize Azure AI Projects for orchestrated execution"""
        try:
            azure_endpoint = os.getenv("FOUNDRY_PROJECT_ENDPOINT")
            model = os.getenv("MODEL_DEPLOYMENT_NAME")
            
            if not azure_endpoint or not model:
                logger.warning("Orchestration disabled - set FOUNDRY_PROJECT_ENDPOINT and MODEL_DEPLOYMENT_NAME")
                self.orchestration_enabled = False
                return
            
            endpoint = azure_endpoint.strip('"').strip("'")
            self.project_client = AIProjectClient(
                endpoint=endpoint,
                credential=DefaultAzureCredential(exclude_environment_credential=True)
            )
            self.openai_client = self.project_client.get_openai_client()
            self.model = model
            self._ensure_agent()
            
            self.orchestration_enabled = True
            logger.info("✓ Rebalancing orchestration enabled")
            
        except Exception as exc:
            logger.warning(f"⚠️ Orchestration setup failed: {exc}")
            self.orchestration_enabled = False
    
    def _ensure_agent(self):
        """Create agent with CodeInterpreter for scenario calculations"""
        try:
            self.project_client.agents.create_version(
                agent_name="rebalancing-agent",
                definition=PromptAgentDefinition(
                    model=self.model,
                    instructions=(
                        "You are a portfolio rebalancing analyst. "
                        "Perfrom monte-carlo simulation"
                        "Generate rebalancing scenarios with trades, tax impact, and compliance checks."
                        "Use the provided client data and benchmark to calculate trades needed to rebalance."
                        "Perform monte carlo simulations to estimate tax impact and run compliance checks based on turnover and tax thresholds."
                    ),
                    tools=[CodeInterpreterTool()]
                )
            )
        except Exception:
            pass
    
    def generate_rebalancing_scenarios(self, client_data, breach_info):
        """
        Generate 3 rebalancing scenarios.
        Uses orchestration if available, falls back to direct calculation.
        """
        if self.orchestration_enabled:
            return self._generate_scenarios_orchestrated(client_data, breach_info)
        else:
            return self._generate_scenarios_direct(client_data, breach_info)
    
    def _generate_scenarios_direct(self, client_data, breach_info):
        """Direct scenario generation (non-orchestrated)"""
        client_name = breach_info['client_name']
        profile = breach_info['profile']
        total_value = client_data['Market_Value'].sum()

        benchmark = self.benchmark_weights.get(profile, {})
        benchmark_pct = {k.upper(): v for k, v in benchmark.items()}

        scenarios = []

        # Scenario 1: Conservative
        scenario1 = self._create_scenario(
            client_data, benchmark_pct, total_value, "CONSERVATIVE",
            turnover_limit=0.20, breach_info=breach_info
        )
        scenarios.append(scenario1)

        # Scenario 2: Balanced
        scenario2 = self._create_scenario(
            client_data, benchmark_pct, total_value, "BALANCED",
            turnover_limit=0.40, breach_info=breach_info
        )
        scenarios.append(scenario2)

        # Scenario 3: Full Rebalance
        scenario3 = self._create_scenario(
            client_data, benchmark_pct, total_value, "FULL_REBALANCE",
            turnover_limit=1.0, breach_info=breach_info
        )
        scenarios.append(scenario3)

        return scenarios
    
    def _generate_scenarios_orchestrated(self, client_data, breach_info):
        """Orchestrated scenario generation via Azure agent"""
        logger.info(f"  🤖 Generating scenarios via orchestration for {breach_info['client_name']}")
        
        try:
            conversation = self.openai_client.conversations.create()
            
            # Prepare data
            holdings_csv = client_data[['Asset_Type', 'Market_Value']].to_csv(index=False)
            benchmark = self.benchmark_weights.get(breach_info['profile'], {})
            
            task_prompt = f"""
                Generate 3 rebalancing scenarios for:
                - Client: {breach_info['client_name']}
                - Current drift: {breach_info['asset_type']} is {breach_info['drift_pct']}% vs {breach_info['benchmark_allocation']}%
                - Profile: {breach_info['profile']}
                - Benchmark: {json.dumps({k.upper(): v for k, v in benchmark.items()})}

                Holdings:
                {holdings_csv}

                For each scenario (CONSERVATIVE, BALANCED, FULL_REBALANCE):
                1. Calculate trades needed
                2. Calculate total turnover %
                3. Estimate tax impact (assume 10% capital gains tax)
                4. Run compliance checks

                Return JSON: [{{"scenario_type": "...", "trades": [...], "turnover": X%, "tax_impact": Y, "compliant": true/false}}]
            """
            
            response = self.openai_client.responses.create(
                conversation=conversation.id,
                extra_body={"agent_reference": {"name": "rebalancing-agent","version": "1", "type": "agent_reference"}},
                input=task_prompt
            )

            print(response)
            
            # Parse response
            try:
                agent_output = response.output_text
                import re
                json_match = re.search(r'\[\s*\{.*\}\s*\]', agent_output, re.DOTALL)
                if json_match:
                    scenarios_data = json.loads(json_match.group())
                    # ✅ Validate structure
                    if not isinstance(scenarios_data, list) or not all(isinstance(s, dict) for s in scenarios_data):
                        raise ValueError("Invalid scenario structure")
                    
                    # Enhance with metadata
                    for scenario in scenarios_data:
                        # Normalize AI agent trade keys to internal format
                        normalized_trades = []
                        for t in scenario.get('trades', []):
                            normalized_trades.append({
                                'asset_type':      t.get('Asset_Type',  t.get('asset_type', 'UNKNOWN')),
                                'trade_amount':    t.get('Trade_Value',  t.get('trade_amount', 0)),
                                'trade_direction': t.get('Direction',    t.get('trade_direction', 'BUY')),
                            })
                        scenario['trades']               = normalized_trades
                        scenario['total_turnover']       = scenario.get('turnover',    scenario.get('total_turnover', 0))
                        scenario['estimated_tax_impact'] = scenario.get('tax_impact',  scenario.get('estimated_tax_impact', 0))
                        scenario['client_id']            = breach_info.get('client_id')
                        scenario['client_name']          = breach_info['client_name']
                        scenario['profile']              = breach_info['profile']
                    
                    logger.info(f"  ✓ Generated {len(scenarios_data)} scenarios via orchestration")
                    return scenarios_data
                else:
                    return self._generate_scenarios_direct(client_data, breach_info)
                    
            except json.JSONDecodeError:
                logger.warning("  ⚠️ Failed to parse orchestrated scenarios, falling back to direct")
                return self._generate_scenarios_direct(client_data, breach_info)
                
        except Exception as e:
            logger.warning(f"  ⚠️ Orchestration failed: {e}, falling back to direct")
            return self._generate_scenarios_direct(client_data, breach_info)
    
    def _create_scenario(self, client_data, benchmark, total_value, scenario_type, turnover_limit, breach_info):
        """Create a scenario (direct calculation)"""

        # Normalise DB instrument types to benchmark keys
        type_map = {'BOND': 'DEBT', 'ETF': 'EQUITY', 'CASH': 'DEBT', 'MUTUAL_FUND': 'MF'}
        client_data = client_data.copy()
        client_data['Asset_Type'] = client_data['Asset_Type'].replace(type_map)

        trades = []
        total_trades_value = 0

        # ✅ Normalize once
        client_data['Asset_Type'] = client_data['Asset_Type'].str.upper()

        print("DEBUG Asset Types:", client_data['Asset_Type'].unique())
        print("DEBUG Benchmark Keys:", benchmark.keys())

        for asset_type, target_pct in benchmark.items():

            current_assets = client_data[client_data['Asset_Type'] == asset_type]

            current_value = current_assets['Market_Value'].sum()
            current_pct = current_value / total_value if total_value > 0 else 0

            target_value = total_value * target_pct

            # ✅ Apply scenario scaling
            trade_amount_full = target_value - current_value
            trade_amount = trade_amount_full * turnover_limit

            if abs(trade_amount) > 1:
                trades.append({
                    'asset_type': asset_type,
                    'current_value': round(current_value, 2),
                    'target_value': round(target_value, 2),
                    'trade_amount': round(trade_amount, 2),
                    'trade_direction': 'BUY' if trade_amount > 0 else 'SELL',
                    'current_pct': round(current_pct * 100, 2),
                    'target_pct': round(target_pct * 100, 2),
                })

                total_trades_value += abs(trade_amount)

        return {
            'scenario_type': scenario_type,
            'turnover_limit': f"{turnover_limit*100:.0f}%",
            'trades': trades,
            'total_turnover': round(total_trades_value / total_value * 100, 2) if total_value > 0 else 0,
            'estimated_tax_impact': round(total_trades_value * 0.10, 2),
            'client_id': breach_info.get('client_id'),
            'client_name': breach_info.get('client_name'),
            'profile': breach_info.get('profile'),
            'description': self._get_scenario_description(scenario_type)
        }
    
    def _get_scenario_description(self, scenario_type):
        """Get scenario description"""
        descriptions = {
            'CONSERVATIVE': 'Minimal changes - keep most holdings, small adjustments',
            'BALANCED': 'Moderate rebalancing - reallocate ~40% of portfolio',
            'FULL_REBALANCE': 'Complete reset to IPS benchmark'
        }
        return descriptions.get(scenario_type, '')
    
    def run_compliance_check(self, scenario, profile):
        """Run compliance check on scenario"""
        turnover = scenario.get('total_turnover') or scenario.get('turnover', 0)
        tax_impact = scenario.get('estimated_tax_impact') or scenario.get('tax_impact', 0)

        compliance = {
            'scenario_type': scenario['scenario_type'],
            'passed': True,
            'flags': [],
        }


        if turnover > 50:
            compliance['flags'].append({
                'rule': 'HIGH_TURNOVER',
                'message': f"Turnover {turnover}% exceeds threshold",
                'severity': 'WARNING'
            })

        if tax_impact > 5000:
            compliance['flags'].append({
                'rule': 'TAX_IMPACT',
                'message': f"Tax impact: ₹{tax_impact:,.2f}",
                'severity': 'INFO'
            })

        return compliance
    
    def generate_recommendation_text(self, scenario, compliance):
        """Generate human-readable recommendation text for a scenario"""

        lines = []

        # Header
        lines.append(f"Scenario: {scenario.get('scenario_type', 'N/A')}")
        lines.append(f"Client: {scenario.get('client_name', 'N/A')}")
        lines.append(f"Profile: {scenario.get('profile', 'N/A')}")
        lines.append("")

        # Description
        if scenario.get('description'):
            lines.append(f"Strategy: {scenario['description']}")
            lines.append("")

        # Trades
        lines.append("Recommended Trades:")
        
        trades = scenario.get('trades', [])
        print("DEBUG TRADES:", trades)

        if trades:

            # ✅ CASE 1: trades is a dictionary
            if isinstance(trades, dict):
                for asset, amount in trades.items():
                    direction = 'BUY' if amount > 0 else 'SELL'
                    lines.append(f"- {direction} {asset}: {amount}")
            
            # ✅ CASE 2: trades is a list
            elif isinstance(trades, list):
                for t in trades:

                    if isinstance(t, str):
                        lines.append(f"- {t}")

                    elif isinstance(t, dict):
                        asset = t.get('asset_type', 'UNKNOWN')
                        amount = t.get('trade_amount', 0)

                        direction = t.get('trade_direction')
                        if not direction:
                            direction = 'BUY' if amount > 0 else 'SELL'

                        current_pct = t.get('current_pct')
                        target_pct = t.get('target_pct')

                        if current_pct is not None and target_pct is not None:
                            lines.append(
                                f"- {direction} {asset}: {amount} "
                                f"(from {current_pct}% to {target_pct}%)"
                            )
                        else:
                            lines.append(f"- {direction} {asset}: {amount}")

                    else:
                        lines.append(f"- {str(t)}")
        else:
            lines.append("- No significant trades required")

        
        # Metrics
        turnover = scenario.get('total_turnover') or scenario.get('turnover', 0)
        tax = scenario.get('estimated_tax_impact') or scenario.get('tax_impact', 0)

        lines.append(f"Total Turnover: {round(turnover, 2)}%")
        lines.append(f"Estimated Tax Impact: ₹{tax:,.2f}")
        lines.append("")

        # Compliance
        lines.append("Compliance Check:")
        
        if compliance.get('passed', True):
            lines.append("✅ Passed")
        else:
            lines.append("❌ Failed")

        if compliance.get('flags'):
            lines.append("Flags:")
            for flag in compliance['flags']:
                lines.append(
                    f"- [{flag.get('severity','INFO')}] "
                    f"{flag.get('rule','UNKNOWN')}: "
                    f"{flag.get('message','')}"
                )

        return "\n".join(lines)
    
if __name__ == "__main__":
    import pandas as pd

    print("🚀 Running Rebalancing Agent Test...\n")

    # ----------------------------
    # Sample Portfolio Data
    # ----------------------------
    client_data = pd.DataFrame({
        "Asset_Type": ["EQUITY", "DEBT", "MF", "EQUITY", "MF"],
        "Market_Value": [50000, 20000, 10000, 30000, 5000]
    })

    # ----------------------------
    # Breach Info
    # ----------------------------
    breach_info = {
        "client_id": "C123",
        "client_name": "Mayur Pawar",
        "profile": "Balanced (Bluechip & Dividend)",
        "asset_type": "EQUITY",
        "drift_pct": 75,
        "benchmark_allocation": 60
    }

    # ----------------------------
    # Initialize Agent
    # ----------------------------
    agent = OrchestratedRebalancingAgent()

    # ----------------------------
    # Generate Scenarios
    # ----------------------------
    scenarios = agent.generate_rebalancing_scenarios(client_data, breach_info)

    print("===== GENERATED SCENARIOS =====\n")

    for scenario in scenarios:
        print("=" * 60)
        print(f"Scenario: {scenario.get('scenario_type')}")

        # Compliance check
        compliance = agent.run_compliance_check(
            scenario,
            breach_info['profile']
        )

        # Recommendation text
        recommendation = agent.generate_recommendation_text(
            scenario,
            compliance
        )

        print(recommendation)
        print("=" * 60)

    print("\n✅ Test Completed")