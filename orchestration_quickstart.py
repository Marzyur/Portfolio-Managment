"""
Quick Start: Using the Agent Orchestrator

This file shows how to use the 5-agent sequential orchestration system.
v1
"""

import pandas as pd
import json
from datetime import datetime
from pathlib import Path

# Add src to path
import sys
sys.path.insert(0, str(Path(__file__).parent / 'src'))

from src.agents.agent_orchestrator import QuanticaAgentOrchestrator


def main():
    """Run the complete sequential orchestration workflow."""
    
    print("=" * 70)
    print("🚀 QUANTICA AGENT ORCHESTRATION - QUICK START")
    print("=" * 70)
    
    # Step 1: Initialize orchestrator
    print("\n[1/4] Initializing 5-agent orchestrator...")
    orchestrator = QuanticaAgentOrchestrator()
    print("✓ Orchestrator ready with all 5 agents")
    
    # Step 2: Load portfolio data
    print("\n[2/4] Loading portfolio data...")
    try:
        portfolio_path = Path(__file__).parent / 'resources' / 'quantica_multi_client_data.csv'
        portfolio_df = pd.read_csv(portfolio_path)
        print(f"✓ Loaded {len(portfolio_df)} holdings for {portfolio_df['Client_ID'].nunique()} clients")
    except FileNotFoundError:
        print("⚠️ Sample data not found, creating synthetic data...")
        portfolio_df = create_sample_portfolio()
    
    # Step 3: Run complete workflow
    print("\n[3/4] Running sequential workflow...")
    print("-" * 70)
    
    try:
        results = orchestrator.run_full_workflow(
            portfolio_df,
            rm_name="Portfolio Manager"
        )
        print("-" * 70)
        
        # Step 4: Display results
        print("\n[4/4] Workflow Complete! Results Summary:")
        print(f"  ✓ Stage 1 (Monitoring):     {len(results.get('breaches', []))} breaches detected")
        print(f"  ✓ Stage 2 (Rebalancing):    {len(results.get('scenarios', []))} scenarios generated")
        print(f"  ✓ Stage 3 (LLM Commentary): {len(results.get('commentary', {}))} commentaries")
        print(f"  ✓ Stage 4 (Approvals):      {len(results.get('approvals', []))} approval decisions")
        print(f"  ✓ Stage 5 (Life Events):    {len(results.get('news_sentiment', []))} assets analyzed")
        
        # Display workflow summary
        summary = orchestrator.get_workflow_summary()
        print(f"\n  Duration: {summary.get('duration_seconds', 0):.2f} seconds")
        print(f"  Status: {summary.get('workflow_status', 'UNKNOWN')}")
        
        # Save results
        print("\n[5/5] Saving results...")
        output_file = orchestrator.save_workflow_results()
        print(f"✓ Results saved to: {output_file}")
        
        # Display sample results
        print("\n" + "=" * 70)
        print("📊 SAMPLE RESULTS")
        print("=" * 70)
        
        # Show first breach
        if results.get('breaches'):
            breaches_df = results['breaches']
            print("\nTop Breach Example:")
            print(breaches_df[['client_name', 'asset_type', 'drift_pct', 'severity']].head(1).to_string())
        
        # Show first scenario
        if results.get('scenarios'):
            scenarios = results['scenarios']
            print("\nScenario Example:")
            if isinstance(scenarios, list) and len(scenarios) > 0:
                scenario = scenarios[0]
                print(f"  Client: {scenario.get('client_name', 'N/A')}")
                print(f"  Type: {scenario.get('scenario_type', 'N/A')}")
                print(f"  Turnover: {scenario.get('total_turnover', 0):.2%}")
        
        # Show news sentiment
        if results.get('news_sentiment'):
            news_results = results['news_sentiment']
            print("\nNews Sentiment Example:")
            for asset in news_results[:2]:
                print(f"  {asset.get('asset_name', 'N/A')}: {asset.get('sentiment', 'N/A')} " +
                      f"({asset.get('sentiment_score', 0):.2f})")
        
        print("\n" + "=" * 70)
        print("✅ ORCHESTRATION COMPLETE - All agents executed sequentially!")
        print("=" * 70)
        
    except Exception as e:
        print(f"\n❌ Workflow failed: {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    return 0


def create_sample_portfolio():
    """Create synthetic portfolio data for testing."""
    import numpy as np
    
    clients = ['Client_A', 'Client_B', 'Client_C']
    assets = ['AAPL', 'MSFT', 'GOOGL', 'TSLA', 'META', 'SPY', 'BND']
    
    data = []
    for client in clients:
        for asset in assets:
            data.append({
                'Client_ID': client,
                'Client_Name': client,
                'Asset_Name': f'{asset} Stock',
                'Ticker': asset,
                'Asset_Type': 'Equity' if asset != 'BND' else 'Bond',
                'Current_Value': np.random.uniform(10000, 100000),
                'Allocation_Percent': np.random.uniform(1, 20),
                'Benchmark_Percent': np.random.uniform(1, 20),
            })
    
    return pd.DataFrame(data)


if __name__ == '__main__':
    import sys
    sys.exit(main())
