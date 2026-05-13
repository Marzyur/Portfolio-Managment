"""
Agent 1 Enhanced: Portfolio Monitoring & Breach Detection with Orchestration

This implementation adds Azure AI Projects orchestration to ensure sequential,
accurate breach detection using Foundry agents and tools.
"""

import pandas as pd
import numpy as np
from datetime import datetime
import logging
import json
from pathlib import Path
import os

from azure.ai.projects import AIProjectClient
import azure.ai.projects.models as projects_models
from azure.identity import DefaultAzureCredential
from dotenv import load_dotenv 
load_dotenv()
import sys
sys.stdout.reconfigure(encoding='utf-8')
# Configure audit logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('outputs/audit_drift_analysis.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class OrchestratedPortfolioMonitoringAgent:
    """
    Enhanced monitoring agent with Azure AI Projects orchestration.
    
    Ensures sequential, accurate breach detection with:
    - Tool-based orchestration via Foundry agents
    - Task dependency management
    - Conversation history for state accuracy
    - Graceful fallback to direct calculation
    """

    def __init__(self):
        self.drift_threshold = 0.05  # 5%
        self.audit_trail = []
        
        # Benchmark weights (same as before)
        self.benchmark_weights = {
            "Moderate-High (Tech-Heavy + Core Index)": {"equity": 0.70, "debt": 0.20, "mf": 0.10},
            "Conservative (Debt, Gold & G-Secs)": {"equity": 0.30, "debt": 0.50, "mf": 0.20},
            "Aggressive (Growth & Global Tech)": {"equity": 0.85, "debt": 0.10, "mf": 0.05},
            "Balanced (Bluechip & Dividend)": {"equity": 0.60, "debt": 0.30, "mf": 0.10},
            "ESG & Green Energy Sector": {"equity": 0.65, "debt": 0.25, "mf": 0.10},
        }
        
        # Orchestration components
        self.project_client = None
        self.openai_client = None
        self.orchestration_enabled = False
        self.task_history = []
        
        self._setup_orchestration()

    def _setup_orchestration(self):
        """Initialize Azure AI Projects for orchestrated execution"""
        try:
            azure_endpoint = os.getenv("FOUNDRY_PROJECT_ENDPOINT")
            model = os.getenv("MODEL_DEPLOYMENT_NAME")
            
            if not azure_endpoint or not model:
                logger.warning("⚠️ FOUNDRY_PROJECT_ENDPOINT or MODEL_DEPLOYMENT_NAME not set - using direct mode")
                self.orchestration_enabled = False
                return
            
            # Strip quotes from environment variables
            endpoint = azure_endpoint.strip('"').strip("'")
            
            # Initialize Azure AI Projects client
            self.project_client = AIProjectClient(
                endpoint=endpoint,
                credential=DefaultAzureCredential(exclude_environment_credential=True)
            )
            self.openai_client = self.project_client.get_openai_client()
            self.model = model
            
            # Create/update agent with tools
            self._ensure_breach_detection_agent()
            
            self.orchestration_enabled = True
            logger.info("✓ Orchestration enabled: Monitoring agent with CodeInterpreter tool")
            
        except Exception as exc:
            logger.warning(f"⚠️ Orchestration setup failed: {type(exc).__name__}: {exc}")
            logger.info("   Falling back to direct breach calculation")
            self.orchestration_enabled = False

    def _ensure_breach_detection_agent(self):
        """Create or update agent with CodeInterpreter tool for calculations"""
        try:
            # Determine correct Agent Definition class
            if hasattr(projects_models, "PromptAgentDefinition"):
                AgentDef = projects_models.PromptAgentDefinition
            elif hasattr(projects_models, "AgentDefinition"):
                AgentDef = projects_models.AgentDefinition
            else:
                raise ImportError("Neither PromptAgentDefinition nor AgentDefinition found in azure.ai.projects.models")

            self.project_client.agents.create_version(
                agent_name="portfolio-monitoring-agent",
                definition=AgentDef(
                    model=self.model,
                    instructions=(
                        "You are a portfolio compliance analyst. Your task is to calculate portfolio allocations, "
                        "detect allocation drift vs benchmarks, and identify breaches.\n\n"
                        "For each client:\n"
                        "1. Calculate total portfolio value\n"
                        "2. Calculate current allocation % by asset type\n"
                        "3. Compare to provided benchmark allocation\n"
                        "4. Calculate drift = |current_pct - benchmark_pct|\n"
                        "5. Flag as breach if drift > 5% (0.05)\n"
                        "6. Set severity: HIGH if drift > 15%, else MEDIUM\n\n"
                        "Return structured JSON with all breaches and calculations"
                    ),
                    tools=[projects_models.CodeInterpreterTool()]
                )
            )
            logger.debug("✓ Agent version 'portfolio-monitoring-agent' created/updated")
        except Exception as e:
            # Ignore if agent version already exists
            logger.debug(f"Agent version creation note: {e}")

    def calculate_portfolio_allocation(self, client_id, client_df):
        """Calculate asset allocation by type with audit trail (direct method)"""
        total_value = client_df['Market_Value'].sum()
        allocation = client_df.groupby('Asset_Type')['Market_Value'].sum() / total_value
        
        audit_entry = {
            'timestamp': datetime.now().isoformat(),
            'client_id': client_id,
            'action': 'ALLOCATION_CALCULATION',
            'total_portfolio_value': float(total_value),
            'asset_breakdown': {
                asset_type: float(value) 
                for asset_type, value in client_df.groupby('Asset_Type')['Market_Value'].sum().items()
            },
            'allocation_percentages': {k: round(v * 100, 2) for k, v in allocation.items()}
        }
        self.audit_trail.append(audit_entry)
        logger.debug(f"Allocation calculated for client {client_id}: ${total_value:,.2f}")
        
        return allocation.to_dict()

    def detect_breaches(self, portfolio_df):
        """
        Main method: Detect breaches using orchestration if available, else direct calculation.
        
        Args:
            portfolio_df: DataFrame with columns: Client_ID, Client_Name, Profile, 
                         Asset_Type, Market_Value
        
        Returns:
            DataFrame with breach details
        """
        if self.orchestration_enabled:
            logger.info("🤖 Using ORCHESTRATED breach detection (Azure AI Projects)")
            return self._detect_breaches_orchestrated(portfolio_df)
        else:
            logger.info("📊 Using DIRECT breach detection (fallback mode)")
            return self._detect_breaches_direct(portfolio_df)

    def _detect_breaches_direct(self, portfolio_df):
        """Direct breach detection (original implementation)"""
        breaches = []
        scan_timestamp = datetime.now().isoformat()
        
        logger.info("="*80)
        logger.info("PORTFOLIO BREACH DETECTION (DIRECT)")
        logger.info(f"Scan Timestamp: {scan_timestamp}")
        logger.info(f"Total Holdings: {len(portfolio_df)}")
        logger.info(f"Total AUM: ${portfolio_df['Market_Value'].sum():,.2f}")
        logger.info("="*80)

        for client_id, client_data in portfolio_df.groupby('Client_ID'):
            client_name = client_data['Client_Name'].iloc[0]
            profile = client_data['Profile'].iloc[0]
            total_value = client_data['Market_Value'].sum()

            logger.info(f"\n📊 Client: {client_name} (ID: {client_id}) | AUM: ${total_value:,.2f}")

            current_alloc = self.calculate_portfolio_allocation(client_id, client_data)
            current_alloc_pct = {k: v * 100 for k, v in current_alloc.items()}

            benchmark = self.benchmark_weights.get(profile, {})
            benchmark_pct = {k.upper(): v * 100 for k, v in benchmark.items()}

            for asset_type, benchmark_weight in benchmark_pct.items():
                current_weight = current_alloc_pct.get(asset_type, 0)
                drift = abs(current_weight - benchmark_weight)
                drift_formula = f"|{current_weight:.2f}% - {benchmark_weight:.2f}%| = {drift:.2f}%"
                is_breach = drift > (self.drift_threshold * 100)
                severity = 'HIGH' if drift > 15 else 'MEDIUM'

                drift_audit = {
                    'timestamp': datetime.now().isoformat(),
                    'client_id': client_id,
                    'client_name': client_name,
                    'asset_type': asset_type,
                    'action': 'DRIFT_CALCULATION',
                    'benchmark_source': 'IPS_POLICY_STATEMENT',
                    'benchmark_weight_pct': round(benchmark_weight, 2),
                    'current_weight_pct': round(current_weight, 2),
                    'drift_pct': round(drift, 2),
                    'drift_formula': drift_formula,
                    'threshold_pct': self.drift_threshold * 100,
                    'is_breach': is_breach,
                    'severity': severity,
                    'breach_type': 'ALLOCATION_DRIFT',
                    'proof_data': {
                        'holdings_analyzed': len(client_data),
                        'asset_market_values': {
                            at: float(mv) 
                            for at, mv in client_data.groupby('Asset_Type')['Market_Value'].sum().items()
                        },
                        'total_portfolio_value': float(total_value)
                    }
                }
                self.audit_trail.append(drift_audit)

                if is_breach:
                    logger.warning(f"   🔴 BREACH: {asset_type} | Current={current_weight:.2f}% vs Benchmark={benchmark_weight:.2f}% | Drift={drift:.2f}%")
                    breaches.append({
                        'client_id': client_id,
                        'client_name': client_name,
                        'profile': profile,
                        'asset_type': asset_type,
                        'current_allocation': round(current_weight, 2),
                        'benchmark_allocation': round(benchmark_weight, 2),
                        'drift_pct': round(drift, 2),
                        'breach_type': 'ALLOCATION_DRIFT',
                        'timestamp': datetime.now().isoformat(),
                        'severity': severity,
                        'drift_formula': drift_formula
                    })

        self._save_audit_trail(scan_timestamp)
        
        logger.info("\n" + "="*80)
        logger.info(f"SCAN COMPLETE - Breaches Detected: {len(breaches)}")
        logger.info("="*80 + "\n")

        return pd.DataFrame(breaches) if breaches else pd.DataFrame()

    def _detect_breaches_orchestrated(self, portfolio_df):
        """Orchestrated breach detection using Azure AI Projects agent"""
        breaches = []
        scan_timestamp = datetime.now().isoformat()
        
        logger.info("="*80)
        logger.info("PORTFOLIO BREACH DETECTION (ORCHESTRATED - Azure AI Projects)")
        logger.info(f"Scan Timestamp: {scan_timestamp}")
        logger.info(f"Total Holdings: {len(portfolio_df)}")
        logger.info(f"Total AUM: ${portfolio_df['Market_Value'].sum():,.2f}")
        logger.info("="*80)

        # Create single conversation for all tasks
        try:
            conversation = self.openai_client.conversations.create()
            logger.debug(f"✓ Conversation created: {conversation.id}")
        except Exception as e:
            logger.error(f"Failed to create conversation: {e}")
            logger.info("Falling back to direct calculation")
            return self._detect_breaches_direct(portfolio_df)

        # Process each client (SEQUENTIAL)
        for client_id, client_data in portfolio_df.groupby('Client_ID'):
            client_name = client_data['Client_Name'].iloc[0]
            profile = client_data['Profile'].iloc[0]
            total_value = client_data['Market_Value'].sum()

            logger.info(f"\n📊 Client: {client_name} (ID: {client_id}) | AUM: ${total_value:,.2f}")
            logger.info("   Submitting to orchestration agent...")

            # Build agent task
            holdings_csv = client_data[['Asset_Type', 'Market_Value']].to_csv(index=False)
            benchmark_dict = self.benchmark_weights.get(profile, {})
            
            task_prompt = f"""
Analyze portfolio breach for client:
- Client ID: {client_id}
- Client Name: {client_name}
- Profile: {profile}
- Benchmark Allocation: {json.dumps({k.upper(): v for k, v in benchmark_dict.items()})}

Holdings data (CSV):
{holdings_csv}

Tasks (SEQUENTIAL):
1. Calculate total portfolio value
2. Calculate current allocation % by asset type (sum of market values / total)
3. Calculate drift for each asset type: |current_pct - benchmark_pct|
4. Identify breaches: drift > 5% (0.05)
5. Set severity: HIGH if drift > 15%, else MEDIUM

Return JSON array with:
[{{"asset_type": "EQUITY", "current_pct": X, "benchmark_pct": Y, "drift_pct": Z, "is_breach": true/false, "severity": "HIGH/MEDIUM"}}]

Also verify calculations are correct by showing: |X - Y| = Z
"""

            # Submit to agent (BLOCKING)
            try:
                response = self.openai_client.responses.create(
                    conversation=conversation.id,
                    extra_body={
                        "agent_reference": {
                            "name": "portfolio-monitoring-agent",
                            "version": "2",
                            "type": "agent_reference"
                        }
                    },
                    input=task_prompt
                )
                
                agent_output = getattr(response, 'output_text', str(response))
                logger.debug(f"Agent response received ({len(agent_output)} chars)")
                
                # Log task
                self.task_history.append({
                    'timestamp': datetime.now().isoformat(),
                    'client_id': client_id,
                    'task': 'breach_detection',
                    'status': 'completed',
                    'agent_response_length': len(agent_output)
                })
                
                # Parse response
                try:
                    # Try to extract JSON from response
                    import re
                    json_match = re.search(r'\[\s*\{.*?\}\s*\]', agent_output, re.DOTALL)
                    if json_match:
                        json_str = json_match.group().strip()

                        if not json_str.startswith('['):
                            raise ValueError("Invalid JSON format")

                        breaches_data = json.loads(json_str)
                    else:
                        raise ValueError("No valid JSON found in response")
                    
                    # Process each breach
                    for breach_data in breaches_data:
                        if breach_data.get('is_breach'):
                            asset_type = breach_data.get('asset_type', 'UNKNOWN')
                            current = breach_data.get('current_pct', 0)
                            benchmark = breach_data.get('benchmark_pct', 0)
                            drift = breach_data.get('drift_pct', 0)
                            severity = breach_data.get('severity', 'MEDIUM')
                            
                            drift_formula = f"|{current:.2f}% - {benchmark:.2f}%| = {drift:.2f}%"
                            
                            logger.warning(f"   🔴 BREACH: {asset_type} | Drift={drift:.2f}% | {drift_formula}")
                            
                            breaches.append({
                                'client_id': client_id,
                                'client_name': client_name,
                                'profile': profile,
                                'asset_type': asset_type,
                                'current_allocation': current,
                                'benchmark_allocation': benchmark,
                                'drift_pct': drift,
                                'breach_type': 'ALLOCATION_DRIFT',
                                'timestamp': datetime.now().isoformat(),
                                'severity': severity,
                                'drift_formula': drift_formula,
                                'orchestrated': True
                            })
                    
                    logger.info(f"   ✓ Processed via agent - {len([b for b in breaches_data if b.get('is_breach')])} breaches found")
                    
                except json.JSONDecodeError as je:
                    logger.warning(f"   ⚠️ Failed to parse agent JSON: {je}")
                    logger.info("   Falling back to direct calculation for this client...")
                    # Fallback: direct calculation for this client
                    direct_breaches = self._detect_breaches_direct(
                        client_data
                    )
                    if not direct_breaches.empty:
                        breaches.extend(direct_breaches.to_dict('records'))
                    
            except Exception as e:
                logger.error(f"   ✗ Agent task failed: {e}")
                logger.info("   Falling back to direct calculation...")
                direct_breaches = self._detect_breaches_direct(
                    client_data
                )
                if not direct_breaches.empty:
                    breaches.extend(direct_breaches.to_dict('records'))

        self._save_audit_trail(scan_timestamp)
        
        logger.info("\n" + "="*80)
        logger.info(f"SCAN COMPLETE - Breaches Detected: {len(breaches)} (Orchestrated)")
        logger.info("="*80 + "\n")

        return pd.DataFrame(breaches) if breaches else pd.DataFrame()

    def generate_alert_summary(self, breaches_df):
        """Generate summary of all breaches"""
        if breaches_df.empty:
            logger.info("✓ No breaches detected. All portfolios compliant.")
            return "✓ No breaches detected. All portfolios compliant."

        high_severity = len(breaches_df[breaches_df['severity'] == 'HIGH'])
        medium_severity = len(breaches_df[breaches_df['severity'] == 'MEDIUM'])
        
        summary = f"\n⚠️  BREACH ALERT SUMMARY\n"
        summary += f"Total Breaches: {len(breaches_df)}\n"
        summary += f"High Severity: {high_severity}\n"
        summary += f"Medium Severity: {medium_severity}\n\n"

        for _, breach in breaches_df.iterrows():
            summary += f"• {breach['client_name']}: {breach['asset_type']} drift {breach['drift_pct']}%\n"

        return summary

    def _save_audit_trail(self, scan_timestamp):
        """Save audit trail and task history to files"""
        try:
            output_dir = Path('outputs')
            output_dir.mkdir(exist_ok=True)
            
            # Save main audit trail
            audit_file = output_dir / f"audit_drift_{scan_timestamp.replace(':', '-')}.json"
            with open(audit_file, 'w') as f:
                json.dump({
                    'scan_timestamp': scan_timestamp,
                    'orchestration_enabled': self.orchestration_enabled,
                    'total_audit_entries': len(self.audit_trail),
                    'total_tasks': len(self.task_history),
                    'audit_trail': self.audit_trail,
                    'task_history': self.task_history
                }, f, indent=2)
            
            logger.info(f"✓ Audit trail saved: {audit_file}")
            
        except Exception as e:
            logger.error(f"Failed to save audit trail: {e}")

    def get_audit_trail(self):
        """Return audit trail for dashboard"""
        return self.audit_trail

    def get_task_history(self):
        """Return orchestration task history"""
        return self.task_history

if __name__ == "__main__":
    print("🚀 Running Portfolio Monitoring Agent Test...\n")

    # ----------------------------
    # Sample Data (Multi-client portfolio)
    # ----------------------------
    data = {
        "Client_ID": ["C001", "C001", "C001", "C002", "C002", "C002"],
        "Client_Name": ["Mayur Pawar", "Mayur Pawar", "Mayur Pawar",
                        "John Doe", "John Doe", "John Doe"],
        "Profile": ["Balanced (Bluechip & Dividend)"] * 3 +
                   ["Aggressive (Growth & Global Tech)"] * 3,
        "Asset_Type": ["EQUITY", "DEBT", "MF",
                       "EQUITY", "DEBT", "MF"],
        "Market_Value": [70000, 20000, 10000,
                         90000, 5000, 5000]
    }

    df = pd.DataFrame(data)

    print("📊 Input Portfolio Data:")
    print(df)
    print("\n")

    # ----------------------------
    # Initialize Agent
    # ----------------------------
    agent = OrchestratedPortfolioMonitoringAgent()

    # ----------------------------
    # Detect Breaches
    # ----------------------------
    breaches = agent.detect_breaches(df)

    print("\n===== BREACH RESULTS =====\n")

    if breaches.empty:
        print("✅ No breaches detected")
    else:
        print(breaches)

    # ----------------------------
    # Summary
    # ----------------------------
    print("\n===== SUMMARY =====\n")
    summary = agent.generate_alert_summary(breaches)
    print(summary)

    # ----------------------------
    # Audit Trail Check
    # ----------------------------
    print("\n===== AUDIT TRAIL =====\n")
    audit = agent.get_audit_trail()
    print(f"Total audit entries: {len(audit)}")

    # Show first few entries
    for entry in audit[:3]:
        print(entry)

    print("\n✅ Test Completed")