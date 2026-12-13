
import plotly.express as px
import streamlit as st

from utils.data_loader import (
    load_full_ml_accounts,
    load_v2_candidate_rings,
    load_v2_candidate_edges,
    show_data_error,
)


def render():
    st.title("Money Mule Detector")
    st.caption("Financial Fraud Detection and Monitoring System")

    try:
        # Real Google Drive processed outputs
        accounts = load_full_ml_accounts()
        communities = load_v2_candidate_rings()
        edges = load_v2_candidate_edges()

    except (FileNotFoundError, ValueError, KeyError) as exc:
        show_data_error(exc)
        return

    # -----------------------------
    # SYSTEM METRICS
    # -----------------------------
    total_accounts = accounts["Node_ID"].nunique()
    total_relationships = len(edges)
    total_transactions = int(edges["Total_Transactions"].sum())
    total_communities = communities["Community_ID"].nunique()

    st.info(
        "This overview uses real account-level ML risk scores and "
        "Graph V2 community and suspicious-edge outputs. ML risk scores "
        "are ranking scores, not calibrated probabilities. Graph "
        "suspiciousness scores are separate heuristic measures. "
        "Candidate communities are not confirmed criminal rings."
    )

    st.subheader("System Overview")

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Total Accounts", f"{total_accounts:,}")
    col2.metric("Directed Relationships", f"{total_relationships:,}")
    col3.metric("Transactions Represented", f"{total_transactions:,}")
    col4.metric("Candidate Communities", f"{total_communities:,}")

    st.divider()

    # -----------------------------
    # ACCOUNT ML RISK
    # -----------------------------
    st.subheader("Account ML Risk Overview")

    left, right = st.columns(2)

    with left:
        fig = px.histogram(
            accounts,
            x="ML_Account_Risk",
            nbins=40,
            title="Distribution of Account ML Risk Scores",
            labels={
                "ML_Account_Risk": "ML Account Risk Score",
                "count": "Accounts",
            },
        )
        st.plotly_chart(fig, width="stretch")

    with right:
        top_accounts = accounts.nlargest(
            10, "ML_Account_Risk"
        )[
            [
                "Node_ID",
                "ML_Account_Risk",
                "outgoing_transactions",
                "incoming_transactions",
            ]
        ].copy()

        top_accounts = top_accounts.rename(
            columns={
                "Node_ID": "Account",
                "ML_Account_Risk": "ML Risk Score",
                "outgoing_transactions": "Outgoing Transactions",
                "incoming_transactions": "Incoming Transactions",
            }
        )

        st.subheader("10 Highest-Ranked Accounts")
        st.dataframe(
            top_accounts,
            hide_index=True,
            width="stretch",
        )

    st.divider()

    # -----------------------------
    # GRAPH EDGE OVERVIEW
    # -----------------------------
    st.subheader("Suspicious Transaction Relationships")

    left, right = st.columns(2)

    with left:
        fig = px.histogram(
            edges,
            x="Total_Transactions",
            nbins=40,
            title="Transactions per Directed Account Pair",
            labels={
                "Total_Transactions": "Transactions",
                "count": "Account Pairs",
            },
        )
        st.plotly_chart(fig, width="stretch")

    with right:
        fig = px.histogram(
            edges,
            x="Suspiciousness_Score",
            nbins=40,
            title="Distribution of Graph Suspiciousness Scores",
            labels={
                "Suspiciousness_Score": "Graph Suspiciousness Score",
                "count": "Account Pairs",
            },
        )
        st.plotly_chart(fig, width="stretch")

    # Risk-level breakdown
    if "Risk_Level" in edges.columns:
        risk_counts = (
            edges["Risk_Level"]
            .fillna("Unclassified")
            .value_counts()
            .rename_axis("Risk Level")
            .reset_index(name="Relationship Count")
        )

        fig = px.bar(
            risk_counts,
            x="Risk Level",
            y="Relationship Count",
            title="Graph Relationship Risk-Level Distribution",
        )
        st.plotly_chart(fig, width="stretch")

    st.divider()

    # -----------------------------
    # GRAPH V2 COMMUNITY OVERVIEW
    # -----------------------------
    st.subheader("Graph V2 Candidate Community Overview")

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Candidate Communities",
        f"{total_communities:,}",
    )

    col2.metric(
        "Total Membership Instances",
        f"{int(communities['Account_Count'].sum()):,}",
    )

    col3.metric(
        "Suspicious Account-Pair Edges",
        f"{len(edges):,}",
    )

    left, right = st.columns(2)

    with left:
        fig = px.histogram(
            communities,
            x="Account_Count",
            nbins=40,
            title="Candidate Community Size Distribution",
            labels={
                "Account_Count": "Accounts per Community",
                "count": "Communities",
            },
        )
        st.plotly_chart(fig, width="stretch")

    with right:
        community_risk = communities[
            "Detection_Method"
        ].fillna("Unclassified").value_counts().reset_index()

        community_risk.columns = [
            "Detection Method",
            "Community Count",
        ]

        fig = px.bar(
            community_risk,
            x="Detection Method",
            y="Community Count",
            title="Candidate Communities by Detection Method",
        )
        st.plotly_chart(fig, width="stretch")

    # -----------------------------
    # TOP CANDIDATE COMMUNITIES
    # -----------------------------
    st.subheader("Largest Candidate Communities")

    display_columns = [
        "Community_ID",
        "Detection_Method",
        "Account_Count",
        "Suspicious_Edge_Count",
        "Average_Suspiciousness_Score",
        "Maximum_Suspiciousness_Score",
        "Critical_Edges",
        "High_Risk_Edges",
        "Internal_Edge_Percentage",
    ]

    available_columns = [
        column for column in display_columns
        if column in communities.columns
    ]

    top_communities = communities.nlargest(
        10, "Account_Count"
    )[available_columns]

    st.dataframe(
        top_communities,
        hide_index=True,
        width="stretch",
    )

    st.caption(
        "Graph V2 community instances are configuration- and "
        "time-window-specific. An account can appear in multiple "
        "community memberships. Membership counts therefore do not "
        "represent unique accounts. Community detection and graph "
        "suspiciousness are heuristic outputs, not proof of fraud. "
        "ML account risk and graph suspiciousness remain separate."
    )
