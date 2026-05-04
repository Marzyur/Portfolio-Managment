"""
Quantica Main Entry Point
Run this to execute the full pipeline v1
"""
import sys
import os
import pandas as pd
from datetime import datetime
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

sys.path.insert(0, 'src')

from models.portfolio_engine import PortfolioValuationEngine
from agents.monitoring_agent import PortfolioMonitoringAgent
from agents.rebalancing_agent import RebalancingAgent
from agents.llm_commentary_agent import LLMCommentaryAgent
import config


def main():
    print("\n" + "="*60)
    print("QUANTICA PORTFOLIO MANAGEMENT SYSTEM")
    print("="*60 + "\n")

    # Step 1: Load portfolio data
    print("📂 Loading portfolio data...")
    df_portfolio = pd.read_csv('resources/quantica_multi_client_data.csv')
    print(f"✓ Loaded {len(df_portfolio)} holdings for {df_portfolio['Client_ID'].nunique()} clients")
    print(f"✓ Total AUM: ${df_portfolio['Market_Value'].sum():,.2f}\n")

    # Step 2: Run monitoring agent
    print("🔍 Running Portfolio Monitoring Agent...")
    monitor = PortfolioMonitoringAgent()
    breaches = monitor.detect_breaches(df_portfolio)
    print(monitor.generate_alert_summary(breaches))
    
    # AUDIT: Save drift analysis audit trail
    audit_file = monitor._save_audit_trail(datetime.now().isoformat())
    print(f"📋 Drift analysis proof saved to outputs/ for audit purposes\n")

    # Step 3: If breaches found, run rebalancing agent
    if not breaches.empty:
        print("\n" + "="*60)
        print("⚠️  BREACHES DETECTED - GENERATING REBALANCING SCENARIOS")
        print("="*60 + "\n")

        rebalancer = RebalancingAgent()
        llm = LLMCommentaryAgent()  # Initialize LLM agent

        for idx, breach in breaches.head(1).iterrows():  # Show first breach
            client_id = breach['client_id']
            client_data = df_portfolio[df_portfolio['Client_ID'] == client_id]

            print(f"Processing: {breach['client_name']}")
            print(f"Profile: {breach['profile']}")
            print(f"Breach: {breach['asset_type']} drift {breach['drift_pct']}%")
            print(f"Formula: {breach.get('drift_formula', 'N/A')}\n")
            
            # AI commentary on breach
            print("🤖 AI Analysis:")
            breach_explanation = llm.explain_breach({
                'client_name': breach['client_name'],
                'asset_type': breach['asset_type'],
                'current_pct': breach['current_allocation'],
                'benchmark_pct': breach['benchmark_allocation'],
                'drift': breach['drift_pct'],
                'profile': breach['profile']
            })
            print(f"  {breach_explanation}\n")

            scenarios = rebalancer.generate_rebalancing_scenarios(client_data, breach)

            for scenario in scenarios:
                print(f"\n{'─'*60}")
                print(f"Scenario: {scenario['scenario_type']}")
                print(f"{'─'*60}")
                
                compliance = rebalancer.run_compliance_check(scenario, breach['profile'])
                recommendation = rebalancer.generate_recommendation_text(scenario, compliance)
                print(recommendation)
                
                # AI commentary on scenario
                print(f"\n💡 AI Recommendation:")
                scenario_explanation = llm.explain_scenario(
                    scenario,
                    breach['client_name'],
                    breach['profile']
                )
                print(f"  {scenario_explanation}")

    print("\n" + "="*60)
    print("✓ Analysis Complete")
    print("="*60 + "\n")
    print("📊 Outputs:")
    print("   • Drift Analysis (Proof): outputs/audit_drift_*.json")
    print("   • Audit Trail: outputs/audit_drift_analysis.log")
    print("   • Dashboard: streamlit run src/dashboard/app.py\n")


if __name__ == "__main__":
    main()
