import streamlit as st

from pages import (
    overview,
    transaction_alerts,
    account_investigation,
    ring_visualisation,
    ai_explanation,
    model_comparison,
)

st.set_page_config(
    page_title="Money Mule Detector",
    page_icon="🔍",
    layout="wide",
)

pages = [
    st.Page(
        overview.render,
        title="Overview",
        icon="📊",
        default=True,
        url_path="overview",
    ),
    st.Page(
        transaction_alerts.render,
        title="Transaction Alerts",
        icon="🚨",
        url_path="transaction-alerts",
    ),
    st.Page(
        account_investigation.render,
        title="Account Investigation",
        icon="🔎",
        url_path="account-investigation",
    ),
    st.Page(
        ring_visualisation.render,
        title="Ring Visualisation",
        icon="🕸️",
        url_path="ring-visualisation",
    ),
    st.Page(
        ai_explanation.render,
        title="AI Explanation",
        icon="🧠",
        url_path="ai-explanation",
    ),
    st.Page(
        model_comparison.render,
        title="Model Comparison",
        icon="📈",
        url_path="model-comparison",
    ),
]

navigation = st.navigation(pages)

st.sidebar.title("🔍 Money Mule Detector")
st.sidebar.caption("Financial Fraud Detection System")
st.sidebar.divider()
st.sidebar.info(
    "Connected to supplied ML test-sample outputs. Risk scores are ranking "
    "scores, not calibrated probabilities."
)
st.sidebar.caption(
    "Dashboard metrics describe the supplied demo sample, not the full network."
)

navigation.run()
