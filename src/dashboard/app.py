"""Streamlit Dashboard - RM & Client Interface"""
import streamlit as st
import pandas as pd
from datetime import datetime
import sys
from pathlib import Path
import plotly.express as px

PROJECT_ROOT = Path(__file__).resolve().parent
SRC_ROOT = PROJECT_ROOT / "src"
sys.path.insert(0, str(PROJECT_ROOT))
sys.path.insert(0, str(SRC_ROOT))

from agents.orchestrated_monitoring_agent import OrchestratedPortfolioMonitoringAgent
from agents.orchestrated_rebalancing_agent import OrchestratedRebalancingAgent
from agents.orchestrated_approval_engine import OrchestratedApprovalEngine
from agents.life_events_agent import LifeEventsAgent
from database.audit_db import AuditDatabase
from database.portfolio_db import (
    load_portfolio_flat,
    load_portfolio_valuations,
    load_ips_allocations,
    load_compliance_breaches,
    get_connection,
)
import config

st.set_page_config(page_title="Quantica RM Dashboard", layout="wide")
st.title("📊 Quantica — Portfolio Awareness Dashboard")
st.markdown("AI-powered portfolio monitoring and rebalancing intelligence")

# ✅ Prevent heavy startup (AVOID TIMEOUT)
if "load_app" not in st.session_state:
    st.session_state.load_app = False

if not st.session_state.load_app:
    st.warning("Click below to load dashboard (prevents timeout)")
    if st.button("Load Dashboard"):
        st.session_state.load_app = True
    st.stop()
# ── Cached resource initialisation ──────────────────────────────────────────

@st.cache_resource(show_spinner=False)
def get_life_events_agent():
    return LifeEventsAgent()


@st.cache_resource(show_spinner=False)
def get_audit_database():
    try:
        db = AuditDatabase()
        if db.connect():
            return db
        return None
    except Exception:
        return None


@st.cache_data(ttl=300)
def load_portfolio_data() -> pd.DataFrame:
    """Primary data loader — Azure SQL newquantica database (no local fallback)."""
    try:
        from database.portfolio_db import load_portfolio_flat
        return load_portfolio_flat()
    except Exception as e:
        st.error(f"Error loading portfolio data: {e}")
        return pd.DataFrame()


@st.cache_data(ttl=300)
def load_ips_for_client(client_id: str) -> pd.DataFrame:
    """Load IPS asset allocations for a specific client."""
    df = load_ips_allocations()
    return df[df["Client_ID"] == client_id]


@st.cache_data(ttl=300)
def load_client_holdings(client_id: str) -> pd.DataFrame:
    """Load holdings for a specific client from DB."""
    try:
        conn = get_connection()
        df = pd.read_sql_query(
            """
            SELECT i.Instrument_Type AS Asset_Type,
                   SUM(h.Market_Value) AS Market_Value
            FROM HOLDING h
            JOIN PORTFOLIO  p ON h.Portfolio_ID = p.Portfolio_ID
            JOIN INSTRUMENT i ON h.Instrument_ID = i.Instrument_ID
            WHERE p.Client_ID = ?
            GROUP BY i.Instrument_Type
            """,
            conn,
            params=[client_id],
        )
        conn.close()
        return df
    except Exception:
        return pd.DataFrame()


@st.cache_data(ttl=300)
def load_all_clients() -> pd.DataFrame:
    try:
        conn = get_connection()
        df = pd.read_sql_query(
            "SELECT Client_ID, Legal_Full_Name AS Client_Name, Risk_Profile FROM CLIENT WHERE Status = 'Active'",
            conn,
        )
        conn.close()
        return df
    except Exception:
        return pd.DataFrame()


# audit_db = get_audit_database()
audit_db = None  # disable for now to avoid timeout

# ── Sidebar navigation ───────────────────────────────────────────────────────

st.sidebar.header("⚙️ Navigation")
portal_type = st.sidebar.radio("Portal Type:", ["Relationship Manager", "Client Portal"])

if portal_type == "Relationship Manager":
    rm_views = ["Portfolio Overview", "Breach Alerts", "Rebalancing Scenarios", "Client Submissions", "Audit Trail"]
    view = st.session_state.pop("target_view", None) or st.sidebar.radio("Select View:", rm_views)
else:
    view = st.sidebar.radio(
        "Select View:",
        ["Proposals for Review", "Submit Your Suggestion", "Decision History", "Communication Log"],
    )


# ════════════════════════════════════════════════════════════════════════════
# VIEW 1 — PORTFOLIO OVERVIEW
# ════════════════════════════════════════════════════════════════════════════
if portal_type == "Relationship Manager" and view == "Portfolio Overview":
    st.header("Client Portfolio Overview")

    df_portfolio = load_portfolio_data()

    if df_portfolio.empty:
        st.warning("No portfolio data available.")
        st.stop()

    # ── Summary metrics ──────────────────────────────────────────────────────
    pv = load_portfolio_valuations()
    total_aum     = pv["Total_Market_Value"].sum() + pv["Cash_Value"].sum() if not pv.empty else df_portfolio["Market_Value"].sum()
    num_clients   = df_portfolio["Client_ID"].nunique()
    num_assets    = len(df_portfolio)
    avg_portfolio = total_aum / num_clients if num_clients else 0

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Total AUM",          f"₹{total_aum:,.0f}")
    col2.metric("Clients",            num_clients)
    col3.metric("Total Holdings",     num_assets)
    col4.metric("Avg Portfolio Size", f"₹{avg_portfolio:,.0f}")

    st.divider()

    # ── AUM by client ────────────────────────────────────────────────────────
    st.subheader("Assets Under Management by Client")
    if not pv.empty:
        pv["Total_AUM"] = pv["Total_Market_Value"] + pv["Cash_Value"]
        aum_by_client   = pv.set_index("Client_Name")["Total_AUM"]
    else:
        aum_by_client = df_portfolio.groupby("Client_Name")["Market_Value"].sum()

    col1, col2 = st.columns(2)
    with col1:
        fig1 = px.bar(aum_by_client, title="AUM by Client", labels={"value": "AUM (₹)", "index": "Client"})
        st.plotly_chart(fig1, width="stretch")
    with col2:
        fig2 = px.pie(values=aum_by_client.values, names=aum_by_client.index, title="Portfolio Distribution")
        st.plotly_chart(fig2, width="stretch")

    st.divider()

    # ── Asset type breakdown ─────────────────────────────────────────────────
    st.subheader("Asset Type Distribution")
    asset_breakdown = df_portfolio.groupby("Asset_Type")["Market_Value"].sum()
    fig3 = px.bar(asset_breakdown, title="Holdings by Asset Type", labels={"value": "Market Value (₹)", "index": "Asset Type"})
    st.plotly_chart(fig3, width="stretch")

    st.divider()

    # ── Life Events & News Sentiment ─────────────────────────────────────────
    st.subheader("📰 Life Events & Market News Impact")
    with st.expander("Analyse recent news affecting portfolio assets", expanded=False):
        life_agent = get_life_events_agent()
        if not life_agent.enabled:
            st.warning("Life Events analysis not available. Check Foundry configuration.")
        else:
            clients = df_portfolio["Client_Name"].unique().tolist()
            selected_client_news = st.selectbox(
                "Select client to analyse:", clients, key="life_events_client"
            )
            if st.button("🔍 Analyse Portfolio News"):
                client_holdings = df_portfolio[df_portfolio["Client_Name"] == selected_client_news]
                with st.spinner(f"Scanning news sentinment for {selected_client_news}... portfolio"):
                    sentiment_results = life_agent.analyze_portfolio_news(client_holdings)

                df_sentiment = pd.DataFrame(sentiment_results)
                summary  = life_agent.summarize_sentiment_signals(sentiment_results)
                insights = life_agent.generate_investment_insights(sentiment_results)

                col1, col2 = st.columns(2)
                with col1:
                    st.markdown("### Summary")
                    st.info(summary)
                with col2:
                    st.markdown("### RM Insights")
                    st.success(insights)

                st.markdown("### Asset-Level Sentiment")
                st.dataframe(
                    df_sentiment[["asset_name", "asset_type", "sentiment", "sentiment_score"]],
                    width="stretch",
                )

                if not df_sentiment.empty:
                    impacted = df_sentiment.sort_values("sentiment_score").iloc[0]
                    st.warning(f"⚠️ Negative sentiment detected for {impacted['asset_name']} ({impacted['asset_type']})")
                    st.session_state["event_triggered_asset"] = impacted

                    monitor  = OrchestratedPortfolioMonitoringAgent()
                    breaches = monitor.detect_breaches(df_portfolio)
                    st.subheader("Event Impact Assessment")
                    if not breaches.empty:
                        st.error("⚠️ Portfolio risk detected due to recent events")
                    else:
                        st.success("✅ No immediate allocation breaches detected")

                    if st.button("🔄 Generate Rebalancing for Event Impact"):
                        st.session_state["selected_client_from_breach"] = selected_client_news
                        st.session_state["target_view"] = "Rebalancing Scenarios"
                        st.rerun()

    st.divider()

    # ── Detailed holdings table ───────────────────────────────────────────────
    st.subheader("Detailed Holdings")
    df_display = df_portfolio[["Client_Name", "Asset_Name", "Asset_Type", "Ticker", "Units", "Price_NAV", "Market_Value"]].copy()
    df_display["Market_Value"] = df_display["Market_Value"].apply(lambda x: f"₹{x:,.2f}")
    df_display["Price_NAV"]    = df_display["Price_NAV"].apply(lambda x: f"₹{x:,.2f}" if pd.notna(x) else "N/A")
    st.dataframe(df_display, width="stretch")


# ════════════════════════════════════════════════════════════════════════════
# VIEW 2 — BREACH ALERTS
# ════════════════════════════════════════════════════════════════════════════
elif portal_type == "Relationship Manager" and view == "Breach Alerts":
    st.header("⚠️ Portfolio Breach Detection")

    df_portfolio = load_portfolio_data()
    monitor      = OrchestratedPortfolioMonitoringAgent()
    breaches     = monitor.detect_breaches(df_portfolio)

    # Also show pre-seeded DB breaches
    db_breaches = load_compliance_breaches()

    if not db_breaches.empty:
        st.subheader("Seeded Compliance Breaches (from IPS)")
        st.dataframe(
            db_breaches[["Client_Name", "Constraint_Type", "Constraint_Dimension",
                          "Actual_Value", "Allowed_Limit", "Severity", "Status"]],
            width="stretch",
        )
        st.divider()

    if breaches.empty:
        st.success("✓ No live breaches detected. All portfolios compliant with IPS guidelines.")
    else:
        col1, col2, col3 = st.columns(3)
        col1.metric("Total Breaches",    len(breaches))
        col2.metric("High Severity",     len(breaches[breaches["severity"] == "HIGH"]))
        col3.metric("Medium Severity",   len(breaches[breaches["severity"] == "MEDIUM"]))
        st.divider()

        st.subheader("Detected Breaches")
        for _, breach in breaches.iterrows():
            with st.expander(f"🔴 {breach['client_name']} — {breach['asset_type']} ({breach['drift_pct']}% drift)"):
                col1, col2, col3 = st.columns(3)
                col1.metric("Current Allocation",   f"{breach['current_allocation']}%")
                col2.metric("Benchmark Allocation", f"{breach['benchmark_allocation']}%")
                col3.metric("Drift",                f"{breach['drift_pct']}%")

                if breach["severity"] == "HIGH":
                    st.error("🔴 HIGH RISK: Immediate action recommended")
                else:
                    st.warning("🟠 MEDIUM RISK: Monitor or rebalance soon")

                st.caption(f"Detected: {breach['timestamp']}")
                st.info(
                    f"{breach['asset_type']} allocation deviates from benchmark by "
                    f"{breach['drift_pct']}%. This may increase portfolio risk."
                )

                event_asset = st.session_state.get("event_triggered_asset")
                if event_asset is not None and event_asset["asset_type"] == breach["asset_type"]:
                    st.warning("📉 Recent negative market sentiment detected for this asset")

                if st.button(f"🔄 Rebalance {breach['asset_type']}", key=f"fix_{breach['client_id']}_{breach['asset_type']}"):
                    st.session_state["selected_client_from_breach"] = breach["client_name"]
                    st.session_state["selected_breach"]             = dict(breach)
                    st.session_state["target_view"]                 = "Rebalancing Scenarios"
                    st.rerun()

    st.divider()
    st.info(monitor.generate_alert_summary(breaches))


# ════════════════════════════════════════════════════════════════════════════
# VIEW 3 — REBALANCING SCENARIOS
# ════════════════════════════════════════════════════════════════════════════
elif portal_type == "Relationship Manager" and view == "Rebalancing Scenarios":
    st.header("🔄 Rebalancing Scenarios & Recommendations")

    df_portfolio = load_portfolio_data()
    clients      = df_portfolio["Client_Name"].unique()
    default      = st.session_state.get("selected_client_from_breach", clients[0])

    selected_client = st.selectbox("Select Client:", clients, index=list(clients).index(default))
    client_data     = df_portfolio[df_portfolio["Client_Name"] == selected_client]
    client_profile  = client_data["Profile"].iloc[0]
    client_id       = client_data["Client_ID"].iloc[0]

    st.subheader(f"Client: {selected_client}")
    st.caption(f"Profile: {client_profile} | ID: {client_id}")

    # ── Current allocation ────────────────────────────────────────────────────
    st.subheader("Current Portfolio Allocation")
    current_alloc     = client_data.groupby("Asset_Type")["Market_Value"].sum()
    current_alloc_pct = (current_alloc / current_alloc.sum() * 100).round(2)

    col1, col2 = st.columns(2)
    with col1:
        fig = px.pie(values=current_alloc.values, names=current_alloc.index, title="Current Allocation")
        st.plotly_chart(fig, width="stretch")
    with col2:
        st.metric("Total Portfolio Value", f"₹{current_alloc.sum():,.0f}")
        for asset_type, pct in current_alloc_pct.items():
            st.metric(asset_type, f"{pct}%")

    st.divider()

    # ── IPS targets from DB ───────────────────────────────────────────────────
    ips_df = load_ips_for_client(client_id)
    if not ips_df.empty:
        st.subheader("IPS Target Allocations")
        st.dataframe(
            ips_df[["Asset_Class", "Target_Pct", "Min_Pct", "Max_Pct"]].rename(
                columns={"Asset_Class": "Asset Class", "Target_Pct": "Target %",
                         "Min_Pct": "Min %", "Max_Pct": "Max %"}
            ),
            width="stretch",
            hide_index=True,
        )
        st.divider()

    # ── Build benchmark map from DB IPS ──────────────────────────────────────
    def build_benchmark_from_ips(ips_df: pd.DataFrame) -> dict:
        """Convert IPS allocations to asset-type benchmark dict."""
        benchmark = {}
        for _, row in ips_df.iterrows():
            asset_class = row["Asset_Class"].upper()
            # Map DB asset classes to agent asset type keys
            if "EQUITY" in asset_class:
                benchmark["EQUITY"] = row["Target_Pct"]
            elif "FIXED" in asset_class or "BOND" in asset_class or "DEBT" in asset_class:
                benchmark["BOND"] = row["Target_Pct"]
                benchmark["DEBT"] = row["Target_Pct"]
            elif "GOLD" in asset_class:
                benchmark["ETF"] = row["Target_Pct"]
            elif "MUTUAL" in asset_class or "MF" in asset_class:
                benchmark["MF"] = row["Target_Pct"]
        return benchmark

    benchmark_map = build_benchmark_from_ips(ips_df) if not ips_df.empty else {}

    if st.button("🚀 Generate Rebalancing Scenarios"):
        with st.spinner("Analysing portfolio..."):
            rebalancer = OrchestratedRebalancingAgent()

            breach      = st.session_state.get("selected_breach")
            event_asset = st.session_state.get("event_triggered_asset")

            if breach:
                dominant_asset = breach["asset_type"]
                current_pct    = breach["current_allocation"]
                benchmark_pct  = breach["benchmark_allocation"]
            elif event_asset is not None:
                dominant_asset = event_asset["asset_type"]
                current_pct    = current_alloc_pct.get(dominant_asset, 0)
                benchmark_pct  = benchmark_map.get(dominant_asset, 0)
            else:
                dominant_asset = current_alloc.idxmax()
                current_pct    = current_alloc_pct[dominant_asset]
                benchmark_pct  = benchmark_map.get(dominant_asset, 0)

            breach_info = {
                "client_id":          client_id,
                "client_name":        selected_client,
                "profile":            client_profile,
                "asset_type":         dominant_asset,
                "drift_pct":          round(current_pct - benchmark_pct, 2),
                "benchmark_allocation": benchmark_pct,
            }

            st.markdown(f"### 🎯 Focus Asset: {dominant_asset}")
            st.info(f"⚠️ Rebalancing triggered based on portfolio drift or market event impacting {dominant_asset}.")

            client_data_copy = client_data.copy()
            client_data_copy["Asset_Type"] = client_data_copy["Asset_Type"].replace({"ETF": "EQUITY"}).str.upper()

            scenarios = rebalancer.generate_rebalancing_scenarios(client_data_copy, breach_info)

            # Map client risk profile to single scenario type
            profile_to_scenario = {
                "conservative": "CONSERVATIVE",
                "moderate": "BALANCED",
                "moderate-high": "BALANCED",
                "moderate-conservative": "CONSERVATIVE",
                "aggressive": "FULL_REBALANCE",
            }
            selected_scenario_type = profile_to_scenario.get(client_profile.lower(), "BALANCED")
            
            # Find matching scenario; if not found, use first available
            scenario = next((s for s in scenarios if s["scenario_type"] == selected_scenario_type), scenarios[0])
            
            st.success(f"✓ Applied **{selected_scenario_type}** strategy based on your {client_profile} risk profile")

            scenario["total_turnover"]      = scenario.get("total_turnover") or scenario.get("turnover", 0)
            scenario["estimated_tax_impact"] = scenario.get("estimated_tax_impact") or scenario.get("tax_impact", 0)

            scenario_map   = {"CONSERVATIVE": "20%", "BALANCED": "40%", "FULL_REBALANCE": "100%"}
            turnover_limit = scenario.get("turnover_limit") or scenario_map.get(scenario["scenario_type"], "N/A")

            col1, col2, col3 = st.columns(3)
            col1.metric("Turnover Limit",  turnover_limit)
            col2.metric("Portfolio Churn", f"{scenario['total_turnover']}%")
            col3.metric("Est. Tax Impact", f"₹{scenario['estimated_tax_impact']:,.0f}")

            st.markdown(f"**Description:** {scenario.get('description', '')}")

            # ── Trades table ──────────────────────────────────────────────────
            st.subheader("Recommended Trades")
            trades = scenario.get("trades", {})
            if isinstance(trades, dict):
                trades_df = pd.DataFrame([
                    {"Asset": asset, "Action": "BUY" if amt > 0 else "SELL", "Amount (₹)": f"₹{abs(amt):,.0f}"}
                    for asset, amt in trades.items()
                ])
            else:
                trades_df = pd.DataFrame(trades)
            st.dataframe(trades_df, width="stretch", hide_index=True)

            # ── Before vs After ───────────────────────────────────────────────
            st.subheader("Before vs After Allocation")
            new_alloc = current_alloc.copy()
            # new — handles both list and dict
            if isinstance(trades, dict):
                for asset, amt in trades.items():
                    new_alloc[asset] = max(new_alloc.get(asset, 0) + amt, 0)
            elif isinstance(trades, list):
                for t in trades:
                    asset = t.get('asset_type', '')
                    amt   = t.get('trade_amount', 0)
                    if asset in new_alloc.index:
                        new_alloc[asset] = max(new_alloc[asset] + amt, 0)
                    else:
                        new_alloc[asset] = max(amt, 0)
            
            if new_alloc.sum() > 0:
                new_pct = (new_alloc / new_alloc.sum() * 100).round(2)
            else:
                new_pct = new_alloc.copy()

            col1, col2 = st.columns(2)
            with col1:
                st.plotly_chart(px.pie(values=current_alloc.values, names=current_alloc.index, title="Before"), width="stretch")
            with col2:
                st.plotly_chart(px.pie(values=new_pct.values, names=new_pct.index, title="After"), width="stretch")

            # ── Allocation shift ───────────────────────────────────────────────
            st.subheader("Allocation Shift")
            for asset in current_alloc.index:
                before = round((current_alloc[asset] / current_alloc.sum()) * 100, 2)
                after  = new_pct.get(asset, 0)
                delta  = round(after - before, 2)
                arrow  = "↑" if delta > 0 else "↓"
                st.write(f"{asset}: {before}% → {after}% ({arrow} {abs(delta)}%)")

            # ── Compliance ────────────────────────────────────────────────────
            compliance = rebalancer.run_compliance_check(scenario, client_profile)
            st.subheader("Compliance Status")
            if not compliance["flags"]:
                st.success("✓ All compliance checks passed")
            else:
                for flag in compliance["flags"]:
                    if flag["severity"] == "WARNING":
                        st.warning(f"⚠️ {flag['message']}")
                    else:
                        st.info(f"ℹ️ {flag['message']}")

            st.subheader("Recommendation for RM")
            st.code(rebalancer.generate_recommendation_text(scenario, compliance))

            # ── Approval ──────────────────────────────────────────────────────
            approval_engine = OrchestratedApprovalEngine(audit_db=audit_db)
            if st.button("✓ Approve Selected Scenario"):
                breach_ref = st.session_state.get("selected_breach")
                approval_engine.rm_approve_scenario(
                    scenario_id=scenario["scenario_type"],
                    breach_id=breach_ref.get("asset_type") if breach_ref else "NA",
                    client_id=client_id,
                    rm_name="RM_USER",
                    comments="Approved after review",
                )
                st.session_state.pop("selected_breach", None)
                st.session_state.pop("event_triggered_asset", None)
                st.success(f"✅ Scenario Approved: {scenario['scenario_type']}")


# ════════════════════════════════════════════════════════════════════════════
# VIEW 4 — CLIENT SUBMISSIONS
# ════════════════════════════════════════════════════════════════════════════
elif portal_type == "Relationship Manager" and view == "Client Submissions":
    st.header("📬 Client Suggestions & Submissions")
    st.markdown("Review rebalancing suggestions submitted by clients")

    approval_engine = OrchestratedApprovalEngine(audit_db=audit_db)
    submissions     = approval_engine.get_pending_rm_client_submissions()

    if not submissions:
        st.info("No pending client submissions at this time.")
    else:
        st.metric("📨 Pending Reviews", len(submissions))
        st.divider()

        for submission in submissions:
            suggestion = submission.get("suggestion_data", {})
            with st.expander(
                f"🎯 {submission.get('client_name', 'Unknown')} — {submission.get('timestamp', '')[:10]} (Status: {submission.get('status', '')})",
                expanded=True,
            ):
                col1, col2 = st.columns(2)
                with col1:
                    st.markdown("**Client Information**")
                    st.markdown(f"**Name:** {submission.get('client_name', 'N/A')}")
                    st.markdown(f"**ID:** {submission.get('client_id', 'N/A')}")
                    st.markdown(f"**Submitted:** {submission.get('timestamp', 'N/A')[:10]}")
                with col2:
                    st.markdown("**Suggested Allocation**")
                    alloc = suggestion.get("suggested_allocation", {})
                    if alloc:
                        st.dataframe(
                            pd.DataFrame([
                                {"Asset": k.upper(), "Suggested %": f"{v}%"}
                                for k, v in alloc.items()
                            ]),
                            width="stretch",
                            hide_index=True,
                        )

                st.divider()
                st.markdown("**Client's Rationale**")
                st.info(suggestion.get("rationale", "No rationale provided"))
                st.divider()

                col1, col2, col3 = st.columns(3)
                sub_id = submission.get("submission_id", "")

                with col1:
                    if st.button("✅ Accept", key=f"rm_accept_{sub_id}", width="stretch"):
                        approval_engine.rm_accept_client_suggestion(sub_id, submission.get("client_id"), "RM_USER")
                        st.success("✅ Client suggestion accepted!")

                with col2:
                    if st.button("❌ Reject", key=f"rm_reject_{sub_id}", width="stretch"):
                        approval_engine.rm_reject_client_suggestion(sub_id, submission.get("client_id"), "RM_USER")
                        st.warning("✗ Rejection recorded.")

                with col3:
                    if st.button("🔄 Modify & Propose", key=f"rm_modify_{sub_id}", width="stretch"):
                        st.info("Open Rebalancing Scenarios tab to generate a modified proposal.")


# ════════════════════════════════════════════════════════════════════════════
# VIEW 5 — AUDIT TRAIL
# ════════════════════════════════════════════════════════════════════════════
elif portal_type == "Relationship Manager" and view == "Audit Trail":
    st.header("📋 Audit Trail & Compliance Breaches")
    st.info("All portfolio monitoring decisions and RM approvals are logged for compliance & governance.")

    # ── Live breaches from DB ─────────────────────────────────────────────────
    st.subheader("Open Compliance Breaches")
    db_breaches = load_compliance_breaches()
    if db_breaches.empty:
        st.success("✓ No open compliance breaches in the database.")
    else:
        st.dataframe(db_breaches, width="stretch", hide_index=True)

    st.divider()

    # ── In-session approval decisions ────────────────────────────────────────
    st.subheader("In-Session Approval Decisions")
    approval_engine = OrchestratedApprovalEngine(audit_db=audit_db)
    summary         = approval_engine.get_decision_summary()

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Total Decisions",   summary["total_decisions"])
    col2.metric("RM Approved",       summary["approved"])
    col3.metric("RM Rejected",       summary["rejected"])
    col4.metric("Client Accepted",   summary["client_accepted"])

    if summary["decisions"]:
        st.dataframe(pd.DataFrame(summary["decisions"]), width="stretch", hide_index=True)
    else:
        st.info("No approval decisions recorded in this session yet.")

    st.success("Decisions are persisted to Azure SQL when connected.")


# ════════════════════════════════════════════════════════════════════════════
# CLIENT PORTAL
# ════════════════════════════════════════════════════════════════════════════
elif portal_type == "Client Portal":
    st.sidebar.subheader("👤 Your Information")

    # Client selector from DB
    all_clients = load_all_clients()
    if all_clients.empty:
        st.error("Could not load client list from database.")
        st.stop()

    client_options = {row["Client_Name"]: row["Client_ID"] for _, row in all_clients.iterrows()}
    selected_name  = st.sidebar.selectbox("Select Client:", list(client_options.keys()))
    client_id      = client_options[selected_name]
    client_profile = all_clients.loc[all_clients["Client_ID"] == client_id, "Risk_Profile"].iloc[0]

    st.sidebar.caption(f"ID: {client_id} | Profile: {client_profile}")

    approval_engine = OrchestratedApprovalEngine(audit_db=audit_db)

    # ── Proposals for Review ──────────────────────────────────────────────────
    if view == "Proposals for Review":
        st.header("📬 Proposals from Your Relationship Manager")

        proposals = approval_engine.get_client_dashboard(client_id)
        if not proposals:
            st.info("No proposals currently awaiting your review.")
        else:
            for proposal in proposals:
                with st.expander(
                    f"📋 {proposal.get('scenario_id', 'Proposal')} — from {proposal.get('reviewer', 'RM')}",
                    expanded=True,
                ):
                    st.markdown(f"**Status:** {proposal.get('status', 'N/A')}")
                    st.markdown(f"**Comments:** {proposal.get('comments', 'N/A')}")
                    st.divider()

                    col1, col2, col3 = st.columns(3)
                    proposal_id = proposal.get("proposal_id", "")

                    with col1:
                        if st.button("✅ Accept", key=f"cli_accept_{proposal_id}", width="stretch"):
                            approval_engine.client_accept_proposal(proposal_id, client_id, selected_name, "Accepted")
                            approval_engine.finalize_decision(proposal_id, rm_name="SYSTEM")
                            st.success("✅ Proposal accepted!")
                            st.balloons()
                    with col2:
                        if st.button("❌ Reject", key=f"cli_reject_{proposal_id}", width="stretch"):
                            approval_engine.client_reject_proposal(proposal_id, client_id, selected_name, "Rejected")
                            st.warning("Rejection noted. Your RM will follow up.")
                    with col3:
                        if st.button("🔄 Suggest Changes", key=f"cli_modify_{proposal_id}", width="stretch"):
                            st.info("Submit your preferred allocation in 'Submit Your Suggestion'.")

    # ── Submit Your Suggestion ────────────────────────────────────────────────
    elif view == "Submit Your Suggestion":
        st.header("💡 Submit Your Own Rebalancing Idea")

        # Load actual allocation from DB
        holdings = load_client_holdings(client_id)
        col1, col2 = st.columns(2)
        with col1:
            st.markdown("**Your Current Allocation**")
            if not holdings.empty:
                total = holdings["Market_Value"].sum()
                holdings["Current %"] = (holdings["Market_Value"] / total * 100).round(2)
                st.dataframe(
                    holdings[["Asset_Type", "Market_Value", "Current %"]].rename(
                        columns={"Asset_Type": "Asset", "Market_Value": "Value (₹)"}
                    ),
                    width="stretch",
                    hide_index=True,
                )
            else:
                st.info("No holdings data available.")

        with col2:
            st.markdown("**Your IPS Targets**")
            ips_df = load_ips_for_client(client_id)
            if not ips_df.empty:
                st.dataframe(
                    ips_df[["Asset_Class", "Target_Pct", "Min_Pct", "Max_Pct"]].rename(
                        columns={"Asset_Class": "Asset Class", "Target_Pct": "Target %",
                                 "Min_Pct": "Min %", "Max_Pct": "Max %"}
                    ),
                    width="stretch",
                    hide_index=True,
                )
            else:
                st.info(f"Risk Profile: {client_profile}")

        st.divider()

        col1, col2, col3 = st.columns(3)
        with col1:
            suggested_equity = st.slider("Desired EQUITY %", 0, 100, 75)
        with col2:
            suggested_debt = st.slider("Desired DEBT %", 0, 100, 20)
        with col3:
            suggested_mf = 100 - suggested_equity - suggested_debt
            st.metric("MF (Auto)", f"{suggested_mf}%")

        st.divider()
        rationale = st.text_area("Why do you prefer this allocation?", placeholder="Explain your reasoning...", height=120)

        if st.button("📤 Submit Suggestion", type="primary", width="stretch"):
            if rationale.strip():
                submission = approval_engine.client_submit_suggestion(
                    client_id,
                    selected_name,
                    {
                        "asset_type": "PORTFOLIO_ALLOCATION",
                        "suggested_allocation": {"equity": suggested_equity, "debt": suggested_debt, "mf": suggested_mf},
                        "rationale": rationale,
                    },
                )
                st.success("✅ Suggestion submitted to your RM!")
                st.info("Your RM will review within 2–3 business days.")
            else:
                st.error("Please provide reasoning.")

    # ── Decision History ──────────────────────────────────────────────────────
    elif view == "Decision History":
        st.header("📊 Your Decision History")
        decisions = [d for d in approval_engine.decision_history if d.get("client_id") == client_id]
        if decisions:
            st.dataframe(pd.DataFrame(decisions), width="stretch", hide_index=True)
        else:
            st.info("No decision history recorded in this session yet.")

    # ── Communication Log ─────────────────────────────────────────────────────
    elif view == "Communication Log":
        st.header("💬 Messages from Your Relationship Manager")
        st.info("Communication log will be available when Azure SQL is connected.")


# ════════════════════════════════════════════════════════════════════════════
# FOOTER
# ════════════════════════════════════════════════════════════════════════════
st.divider()
st.caption(f"Last Updated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} | Quantica © 2026 | Capgemini × Microsoft")