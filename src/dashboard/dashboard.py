"""Streamlit Dashboard - RM Interface with Approval Workflow"""
import streamlit as st
import pandas as pd
from datetime import datetime
import sys
import os

# Add src directory to path (where agents, models live)
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from agents.monitoring_agent import PortfolioMonitoringAgent
from agents.rebalancing_agent import RebalancingAgent
from agents.llm_commentary_agent import LLMCommentaryAgent
from agents.approval_engine import ApprovalDecisionEngine
from database.audit_db import AuditDatabase

# Page config
st.set_page_config(page_title="Quantica RM Dashboard", layout="wide")
st.title("📊 Quantica - Relationship Manager Dashboard")
st.markdown("Real-time Portfolio Monitoring & Rebalancing Intelligence")

# Navigation
st.sidebar.header("🧭 Navigation")
view = st.sidebar.radio("Select View:", 
                        ["Portfolio Overview", "Breach Alerts", "Rebalancing Scenarios", "Audit Trail"])

# Data loader
@st.cache_data(ttl=300)
def load_portfolio_data():
    return pd.read_csv('resources/quantica_multi_client_data.csv')

# Load data
df_portfolio = load_portfolio_data()

# ==================== VIEW 1: PORTFOLIO OVERVIEW ====================
if view == "Portfolio Overview":
    st.header("Client Portfolio Overview")
    
    # Summary metrics
    col1, col2, col3, col4 = st.columns(4)
    total_aum = df_portfolio['Market_Value'].sum()
    num_clients = df_portfolio['Client_ID'].nunique()
    num_assets = len(df_portfolio)
    avg_portfolio = total_aum / num_clients if num_clients > 0 else 0
    
    col1.metric("💰 Total AUM", f"${total_aum:,.0f}")
    col2.metric("👥 Clients", num_clients)
    col3.metric("📈 Assets", num_assets)
    col4.metric("📊 Avg Size", f"${avg_portfolio:,.0f}")
    
    st.divider()
    
    # Client AUM table
    st.subheader("Assets Under Management by Client")
    aum_by_client = df_portfolio.groupby('Client_Name')['Market_Value'].sum().sort_values(ascending=False)
    aum_table = pd.DataFrame({'Client': aum_by_client.index, 'AUM ($)': [f"${x:,.2f}" for x in aum_by_client.values]})
    st.dataframe(aum_table, use_container_width=True, hide_index=True)
    
    st.divider()
    
    # Asset type breakdown
    st.subheader("Asset Type Distribution")
    asset_breakdown = df_portfolio.groupby('Asset_Type')['Market_Value'].sum().sort_values(ascending=False)
    asset_table = pd.DataFrame({
        'Asset Type': asset_breakdown.index,
        'Total Value ($)': [f"${x:,.2f}" for x in asset_breakdown.values],
        'Percentage': [f"{x:.1f}%" for x in (asset_breakdown.values / asset_breakdown.sum() * 100)]
    })
    st.dataframe(asset_table, use_container_width=True, hide_index=True)
    
    st.divider()
    
    # Holdings table
    st.subheader("Detailed Holdings")
    df_display = df_portfolio[['Client_Name', 'Asset_Name', 'Asset_Type', 'Ticker', 'Units', 'Price_NAV', 'Market_Value']].copy()
    df_display['Market_Value'] = df_display['Market_Value'].apply(lambda x: f"${x:,.2f}")
    df_display['Price_NAV'] = df_display['Price_NAV'].apply(lambda x: f"${x:,.2f}")
    st.dataframe(df_display, use_container_width=True, hide_index=True)

# ==================== VIEW 2: BREACH ALERTS ====================
elif view == "Breach Alerts":
    st.header("⚠️ Portfolio Breach Detection")
    
    monitor = PortfolioMonitoringAgent()
    breaches = monitor.detect_breaches(df_portfolio)
    
    if breaches.empty:
        st.success("✓ No breaches detected. All portfolios compliant with IPS guidelines.")
    else:
        # Summary metrics
        col1, col2, col3 = st.columns(3)
        col1.metric("🔴 Total Breaches", len(breaches))
        col2.metric("🔴 High Severity", len(breaches[breaches['severity'] == 'HIGH']))
        col3.metric("🟡 Medium Severity", len(breaches[breaches['severity'] == 'MEDIUM']))
        
        st.divider()
        
        # Breach summary table
        st.subheader("Breach Summary")
        breach_table = breaches[['client_name', 'asset_type', 'current_allocation', 'benchmark_allocation', 'drift_pct', 'severity']].copy()
        breach_table.columns = ['Client', 'Asset Type', 'Current %', 'Benchmark %', 'Drift %', 'Severity']
        st.dataframe(breach_table, use_container_width=True, hide_index=True)
        
        st.divider()
        
        # Detailed breaches
        st.subheader("Detailed Breach Analysis")
        llm = LLMCommentaryAgent()
        for _, breach in breaches.iterrows():
            emoji = "🔴" if breach['severity'] == 'HIGH' else "🟡"
            with st.expander(f"{emoji} {breach['client_name']} - {breach['asset_type']} ({breach['drift_pct']}% drift)"):
                col1, col2, col3 = st.columns(3)
                col1.metric("Current", f"{breach['current_allocation']}%")
                col2.metric("Benchmark", f"{breach['benchmark_allocation']}%")
                col3.metric("Drift", f"{breach['drift_pct']}%")
                st.caption(f"Severity: {breach['severity']} | Detected: {breach['timestamp']}")
                
                # AI-powered explanation
                st.markdown("**AI Analysis:**")
                explanation = llm.explain_breach({
                    'client_name': breach['client_name'],
                    'asset_type': breach['asset_type'],
                    'current_pct': breach['current_allocation'],
                    'benchmark_pct': breach['benchmark_allocation'],
                    'drift': breach['drift_pct'],
                    'profile': breach.get('profile', 'Unknown')
                })
                st.info(explanation)
    
    st.divider()
    st.info(monitor.generate_alert_summary(breaches))

# ==================== VIEW 3: REBALANCING SCENARIOS ====================
elif view == "Rebalancing Scenarios":
    st.header("🔄 Rebalancing Scenarios & Recommendations")
    
    clients = df_portfolio['Client_Name'].unique()
    selected_client = st.selectbox("Select Client:", clients)
    
    client_data = df_portfolio[df_portfolio['Client_Name'] == selected_client]
    client_profile = client_data['Profile'].iloc[0]
    client_id = client_data['Client_ID'].iloc[0]
    
    st.subheader(f"Client: {selected_client}")
    st.caption(f"Profile: {client_profile} | ID: {client_id}")
    
    # Current allocation
    st.subheader("Current Portfolio Allocation")
    current_alloc = client_data.groupby('Asset_Type')['Market_Value'].sum()
    alloc_table = pd.DataFrame({
        'Asset Type': current_alloc.index,
        'Value ($)': [f"${x:,.2f}" for x in current_alloc.values],
        'Allocation %': [f"{x:.1f}%" for x in (current_alloc.values / current_alloc.sum() * 100)]
    })
    st.dataframe(alloc_table, use_container_width=True, hide_index=True)
    st.metric("Total Portfolio Value", f"${current_alloc.sum():,.2f}")
    
    st.divider()
    
    # Generate scenarios
    if st.button("🚀 Generate Rebalancing Scenarios"):
        with st.spinner("Analyzing portfolio..."):
            rebalancer = RebalancingAgent()
            
            breach_info = {'client_name': selected_client, 'profile': client_profile}
            scenarios = rebalancer.generate_rebalancing_scenarios(client_data, breach_info)
            
            # Display scenarios
            tabs = st.tabs([f"Scenario {i+1}: {s['scenario_type']}" for i, s in enumerate(scenarios)])
            
            for idx, (tab, scenario) in enumerate(zip(tabs, scenarios)):
                with tab:
                    col1, col2, col3 = st.columns(3)
                    col1.metric("Turnover Limit", scenario['turnover_limit'])
                    col2.metric("Portfolio Churn", f"{scenario['total_turnover']}%")
                    col3.metric("Est. Tax Impact", f"${scenario['estimated_tax_impact']:,.2f}")
                    
                    st.markdown(f"**Description:** {scenario['description']}")
                    
                    # Trades
                    st.subheader("Recommended Trades")
                    trades_df = pd.DataFrame(scenario['trades'])
                    if not trades_df.empty:
                        display_trades = trades_df[['asset_type', 'trade_direction', 'current_pct', 'target_pct', 'trade_amount']].copy()
                        display_trades['trade_amount'] = display_trades['trade_amount'].apply(lambda x: f"${x:,.2f}")
                        st.dataframe(display_trades, use_container_width=True, hide_index=True)
                    
                    # Compliance
                    compliance = rebalancer.run_compliance_check(scenario, client_profile)
                    st.subheader("Compliance Status")
                    if not compliance['flags']:
                        st.success("✓ All compliance checks passed")
                    else:
                        for flag in compliance['flags']:
                            if flag['severity'] == 'WARNING':
                                st.warning(f"⚠️  {flag['message']}")
                            else:
                                st.info(f"ℹ️  {flag['message']}")
                    
                    # AI-powered scenario explanation
                    st.divider()
                    st.markdown("**AI Recommendation:**")
                    llm = LLMCommentaryAgent()
                    scenario_explanation = llm.explain_scenario(
                        scenario,
                        selected_client,
                        client_profile
                    )
                    st.success(scenario_explanation)
                    
                    # ==================== RM APPROVAL WORKFLOW ====================
                    st.divider()
                    st.subheader("🔐 Relationship Manager Approval")
                    
                    approval_col1, approval_col2 = st.columns([2, 3])
                    
                    with approval_col1:
                        rm_name = st.text_input("RM Name:", placeholder="Enter your name", key=f"rm_name_{idx}")
                    
                    with approval_col2:
                        st.markdown("<br>", unsafe_allow_html=True)  # Vertical spacer
                        approval_status = st.radio(
                            "Decision:",
                            ["⏳ Pending", "✅ Approve", "❌ Reject", "🔄 Request Modifications"],
                            key=f"approval_status_{idx}",
                            horizontal=True
                        )
                    
                    approval_comments = st.text_area(
                        "Comments/Notes:",
                        placeholder="Add approval comments, reasons for rejection, or modification requests...",
                        key=f"approval_comments_{idx}",
                        height=80
                    )
                    
                    # Approval action buttons
                    approval_action_col1, approval_action_col2, approval_action_col3 = st.columns(3)
                    
                    with approval_action_col1:
                        if st.button(f"✅ APPROVE", key=f"approve_btn_{idx}", use_container_width=True):
                            if not rm_name.strip():
                                st.error("❌ Please enter your name before approving")
                            else:
                                approval_engine = ApprovalDecisionEngine()
                                decision = approval_engine.approve_scenario(
                                    scenario_id=idx,
                                    breach_id=1,  # Would come from data
                                    client_id=selected_client,
                                    rm_name=rm_name,
                                    comments=approval_comments
                                )
                                st.success(f"✓ Scenario approved by {rm_name}!")
                                st.json({
                                    "status": decision['status'],
                                    "timestamp": decision['timestamp'],
                                    "approved_by": rm_name
                                })
                    
                    with approval_action_col2:
                        if st.button(f"❌ REJECT", key=f"reject_btn_{idx}", use_container_width=True):
                            if not rm_name.strip():
                                st.error("❌ Please enter your name before rejecting")
                            else:
                                approval_engine = ApprovalDecisionEngine()
                                decision = approval_engine.reject_scenario(
                                    scenario_id=idx,
                                    breach_id=1,  # Would come from data
                                    client_id=selected_client,
                                    rm_name=rm_name,
                                    reason=approval_comments if approval_comments else "No reason provided"
                                )
                                st.warning(f"✗ Scenario rejected by {rm_name}")
                                st.json({
                                    "status": decision['status'],
                                    "reason": decision['reason'],
                                    "rejected_by": rm_name
                                })
                    
                    with approval_action_col3:
                        if st.button(f"🔄 REQUEST MODIFICATIONS", key=f"modify_btn_{idx}", use_container_width=True):
                            if not rm_name.strip():
                                st.error("❌ Please enter your name before requesting modifications")
                            else:
                                approval_engine = ApprovalDecisionEngine()
                                decision = approval_engine.request_modification(
                                    scenario_id=idx,
                                    breach_id=1,  # Would come from data
                                    client_id=selected_client,
                                    rm_name=rm_name,
                                    modification_request=approval_comments if approval_comments else "No specific modifications requested"
                                )
                                st.info(f"🔄 Modification request logged from {rm_name}")
                                st.json({
                                    "status": decision['status'],
                                    "modification_request": decision['modification_request'],
                                    "requested_by": rm_name
                                })


# ==================== VIEW 4: AUDIT TRAIL ====================
elif view == "Audit Trail":
    st.header("📋 Audit Trail & Decision History")
    st.info("All portfolio monitoring decisions and RM approvals are logged for compliance & governance.")
    
    audit_data = {
        'Timestamp': [datetime.now().isoformat()],
        'Action': ['BREACH_DETECTION'],
        'Client': ['System Ready'],
        'Details': ['Dashboard initialized'],
        'Status': ['ACTIVE'],
        'RM_Review': ['Ready']
    }
    
    audit_df = pd.DataFrame(audit_data)
    st.dataframe(audit_df, use_container_width=True, hide_index=True)
    st.success("✓ Audit logging to Azure SQL ready for deployment")

# Footer
st.divider()
st.caption(f"Last Updated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} | Quantica © 2026")
