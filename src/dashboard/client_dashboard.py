"""
Client-Facing Dashboard Component
Allows clients to:
1. View proposals from RM
2. Accept/reject/modify proposals
3. Submit their own suggestions
4. See history of all communications
"""
import streamlit as st
import pandas as pd
from datetime import datetime
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from agents.approval_engine_v2 import BidirectionalApprovalEngine


def render_client_dashboard():
    """Render client-facing dashboard view"""
    
    st.header("👤 Client Portal - Rebalancing Proposals & Suggestions")
    st.markdown("Review proposals from your Relationship Manager. Submit your own ideas too!")
    
    # Client info sidebar
    with st.sidebar:
        st.subheader("Your Information")
        client_name = st.text_input("Your Name:", placeholder="Enter your name", key="client_name_input")
        client_id = st.text_input("Client ID:", placeholder="Auto-filled", key="client_id_input", disabled=True, value="C001")
        client_email = st.text_input("Email:", placeholder="your@email.com", key="client_email")
    
    if not client_name:
        st.warning("Please enter your name to proceed")
        return
    
    # Initialize approval engine
    approval_engine = BidirectionalApprovalEngine()
    
    # Main tabs
    tab1, tab2, tab3, tab4 = st.tabs([
        "📬 Proposals for Review",
        "💡 Submit Your Suggestion",
        "📊 Decision History",
        "💬 Communication Log"
    ])
    
    # ==================== TAB 1: PROPOSALS FOR REVIEW ====================
    with tab1:
        st.subheader("Proposals from Your Relationship Manager")
        
        # Simulated proposals (in production, fetch from DB)
        sample_proposals = [
            {
                'proposal_id': f'SYS-0-{client_id}',
                'scenario_type': 'CONSERVATIVE',
                'sent_date': '2026-04-28',
                'rm_name': 'Jane Smith',
                'status': 'AWAITING_CLIENT_REVIEW',
                'description': 'Conservative rebalancing with minimal turnover (20%)',
                'details': {
                    'current_equity': 85.5,
                    'target_equity': 70.0,
                    'current_debt': 10.0,
                    'target_debt': 20.0,
                    'turnover': '20%',
                    'tax_impact': '$2,500',
                    'timeline': '10 business days'
                },
                'rm_comments': 'This approach balances risk reduction with tax efficiency. Suitable for your profile.'
            },
            {
                'proposal_id': f'SYS-1-{client_id}',
                'scenario_type': 'BALANCED',
                'sent_date': '2026-04-28',
                'rm_name': 'Jane Smith',
                'status': 'AWAITING_CLIENT_REVIEW',
                'description': 'Balanced rebalancing with moderate turnover (40%)',
                'details': {
                    'current_equity': 85.5,
                    'target_equity': 70.0,
                    'current_debt': 10.0,
                    'target_debt': 20.0,
                    'turnover': '40%',
                    'tax_impact': '$5,200',
                    'timeline': '15 business days'
                },
                'rm_comments': 'More aggressive risk reduction. Faster path to compliance.'
            }
        ]
        
        if not sample_proposals:
            st.info("No proposals currently awaiting your review")
        else:
            for proposal in sample_proposals:
                with st.expander(
                    f"📋 {proposal['scenario_type']} - {proposal['sent_date']} (from {proposal['rm_name']})",
                    expanded=False
                ):
                    col1, col2 = st.columns(2)
                    
                    with col1:
                        st.markdown("**Proposal Details**")
                        st.markdown(proposal['description'])
                        st.markdown(f"**RM Comments:** {proposal['rm_comments']}")
                    
                    with col2:
                        st.markdown("**Asset Allocation Changes**")
                        detail_df = pd.DataFrame([
                            {'Asset': 'EQUITY', 'Current': f"{proposal['details']['current_equity']}%", 'Target': f"{proposal['details']['target_equity']}%"},
                            {'Asset': 'DEBT', 'Current': f"{proposal['details']['current_debt']}%", 'Target': f"{proposal['details']['target_debt']}%"}
                        ])
                        st.dataframe(detail_df, use_container_width=True, hide_index=True)
                        
                        st.markdown("**Projected Impact**")
                        st.metric("Portfolio Turnover", proposal['details']['turnover'])
                        st.metric("Est. Tax Impact", proposal['details']['tax_impact'])
                        st.metric("Implementation", proposal['details']['timeline'])
                    
                    st.divider()
                    
                    # Client response options
                    st.markdown("### Your Response")
                    response_col1, response_col2, response_col3 = st.columns(3)
                    
                    with response_col1:
                        if st.button("✅ Accept", key=f"accept_{proposal['proposal_id']}", use_container_width=True):
                            comments = st.text_input(
                                "Optional comments:",
                                placeholder="Why do you like this proposal?",
                                key=f"accept_comments_{proposal['proposal_id']}"
                            )
                            if st.button("Confirm Acceptance", key=f"confirm_accept_{proposal['proposal_id']}", type="primary"):
                                decision = approval_engine.client_accept_proposal(
                                    proposal['proposal_id'],
                                    client_id,
                                    client_name,
                                    comments
                                )
                                st.success(f"✅ You've accepted {proposal['scenario_type']} proposal!")
                                st.info("Your RM will implement this rebalancing within the stated timeline.")
                    
                    with response_col2:
                        if st.button("❌ Reject", key=f"reject_{proposal['proposal_id']}", use_container_width=True):
                            reason = st.text_area(
                                "Please tell us why:",
                                placeholder="Why don't you like this proposal?",
                                key=f"reject_reason_{proposal['proposal_id']}",
                                height=80
                            )
                            if st.button("Confirm Rejection", key=f"confirm_reject_{proposal['proposal_id']}", type="secondary"):
                                decision = approval_engine.client_reject_proposal(
                                    proposal['proposal_id'],
                                    client_id,
                                    client_name,
                                    reason
                                )
                                st.warning(f"✗ You've rejected {proposal['scenario_type']} proposal")
                                st.info("Your RM will reach out with alternative options.")
                    
                    with response_col3:
                        if st.button("🔄 Suggest Changes", key=f"modify_{proposal['proposal_id']}", use_container_width=True):
                            st.markdown("**Suggest Modifications:**")
                            modify_equity = st.slider(
                                "Target EQUITY allocation %",
                                min_value=0,
                                max_value=100,
                                value=int(proposal['details']['target_equity']),
                                key=f"modify_equity_{proposal['proposal_id']}"
                            )
                            modify_debt = st.slider(
                                "Target DEBT allocation %",
                                min_value=0,
                                max_value=100,
                                value=int(proposal['details']['target_debt']),
                                key=f"modify_debt_{proposal['proposal_id']}"
                            )
                            modify_comments = st.text_area(
                                "Why these changes?",
                                placeholder="Explain your preferred allocation...",
                                key=f"modify_comments_{proposal['proposal_id']}",
                                height=80
                            )
                            
                            if st.button("Submit Modified Proposal", key=f"confirm_modify_{proposal['proposal_id']}", type="primary"):
                                modifications = {
                                    'equity_target': modify_equity,
                                    'debt_target': modify_debt,
                                    'rationale': modify_comments
                                }
                                decision = approval_engine.client_modify_suggestion(
                                    proposal['proposal_id'],
                                    client_id,
                                    client_name,
                                    modifications
                                )
                                st.success("✅ Your suggestions sent to RM for review!")
    
    # ==================== TAB 2: SUBMIT YOUR SUGGESTION ====================
    with tab2:
        st.subheader("💡 Submit Your Own Rebalancing Idea")
        st.markdown("""
        Have a specific allocation in mind? Tell your RM!
        They'll review your suggestion and let you know if it aligns with your IPS.
        """)
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("**Your Current Allocation**")
            current_alloc = pd.DataFrame([
                {'Asset': 'EQUITY', 'Current %': 85.5},
                {'Asset': 'DEBT', 'Current %': 10.0},
                {'Asset': 'MF', 'Current %': 4.5}
            ])
            st.dataframe(current_alloc, use_container_width=True, hide_index=True)
        
        with col2:
            st.markdown("**Your Investment Profile**")
            st.info("📊 Moderate-High (Tech-Heavy + Core Index)\n\nBenchmark: 70% Equity | 20% Debt | 10% MF")
        
        st.divider()
        
        st.markdown("### What would you like to change?")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            suggested_equity = st.slider(
                "Desired EQUITY %",
                min_value=0,
                max_value=100,
                value=75,
                key="suggest_equity"
            )
        
        with col2:
            suggested_debt = st.slider(
                "Desired DEBT %",
                min_value=0,
                max_value=100,
                value=20,
                key="suggest_debt"
            )
        
        with col3:
            suggested_mf = 100 - suggested_equity - suggested_debt
            st.metric("MF (Auto-calc)", f"{suggested_mf}%")
        
        st.divider()
        
        st.markdown("### Why do you prefer this allocation?")
        rationale = st.text_area(
            "Please explain your reasoning:",
            placeholder="""
            Example:
            - I have 10+ year investment horizon, comfortable with more growth
            - Recent market downturn makes me want to add equity exposure
            - Upcoming expenses in 3 years, so need to reduce equity risk
            - Market outlook suggests equity will outperform
            """,
            height=120,
            key="suggestion_rationale"
        )
        
        st.markdown("### Risk Tolerance")
        risk_tolerance = st.radio(
            "How would you rate your risk tolerance?",
            ["Conservative", "Moderate", "Moderate-High", "Aggressive"],
            key="risk_tolerance"
        )
        
        if st.button("📤 Submit Suggestion to Your RM", type="primary", use_container_width=True):
            if not rationale.strip():
                st.error("Please provide reasoning for your suggestion")
            else:
                suggestion = {
                    'asset_type': 'PORTFOLIO_ALLOCATION',
                    'suggested_allocation': {
                        'equity': suggested_equity,
                        'debt': suggested_debt,
                        'mf': suggested_mf
                    },
                    'rationale': rationale,
                    'risk_tolerance': risk_tolerance
                }
                
                submission = approval_engine.client_submit_suggestion(
                    client_id,
                    client_name,
                    suggestion
                )
                
                st.success("✅ Your suggestion submitted!")
                st.info(f"""
                **Submission Details:**
                - Submission ID: {submission['submission_id']}
                - Suggested Allocation: {suggested_equity}% Equity | {suggested_debt}% Debt | {suggested_mf}% MF
                - Risk Profile: {risk_tolerance}
                
                Your RM (Jane Smith) will review this and respond within 2-3 business days.
                """)
    
    # ==================== TAB 3: DECISION HISTORY ====================
    with tab3:
        st.subheader("📊 Your Decision & Communication History")
        
        # Simulated history
        history_data = {
            'Date': ['2026-04-28', '2026-04-27', '2026-04-26'],
            'Type': ['Proposal Sent', 'Suggestion Received', 'Proposal Sent'],
            'Details': [
                'BALANCED scenario from Jane Smith',
                'Your risk tolerance assessment noted',
                'CONSERVATIVE scenario from Jane Smith'
            ],
            'Status': ['Awaiting Review', 'Under Review', 'Accepted']
        }
        
        history_df = pd.DataFrame(history_data)
        st.dataframe(history_df, use_container_width=True, hide_index=True)
    
    # ==================== TAB 4: COMMUNICATION LOG ====================
    with tab4:
        st.subheader("💬 Messages from Your Relationship Manager")
        
        messages = [
            {
                'date': '2026-04-28 09:30 AM',
                'from': 'Jane Smith (RM)',
                'subject': 'Portfolio Review Complete',
                'message': """
                Hi [Client Name],
                
                We've completed your quarterly portfolio review. Your current allocation has drifted 
                from your investment policy. I've prepared 3 rebalancing scenarios for your review.
                
                The CONSERVATIVE approach is my recommendation for your profile.
                
                Please review at your convenience and let me know your preference.
                
                Best regards,
                Jane Smith
                Senior Relationship Manager
                """
            },
            {
                'date': '2026-04-25 02:15 PM',
                'from': 'Jane Smith (RM)',
                'subject': 'Follow-up: Your Investment Goals',
                'message': """
                Hi [Client Name],
                
                Following our last meeting, I wanted to confirm your updated investment goals 
                for the next 3 years. Let me know if anything has changed.
                
                We'll use this to adjust your allocation accordingly.
                
                Jane Smith
                """
            }
        ]
        
        for msg in messages:
            with st.expander(f"📧 {msg['from']} - {msg['subject']} ({msg['date']})", expanded=False):
                st.markdown(msg['message'])
        
        st.divider()
        st.markdown("### Send Message to Your RM")
        
        client_message = st.text_area(
            "Your message:",
            placeholder="Type your message here...",
            height=100,
            key="client_message"
        )
        
        if st.button("Send Message", use_container_width=True):
            if client_message.strip():
                st.success("✅ Message sent to Jane Smith!")
                st.info("You'll receive a response within 1 business day.")


if __name__ == "__main__":
    render_client_dashboard()
