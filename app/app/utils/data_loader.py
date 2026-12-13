from __future__ import annotations

import pandas as pd
import streamlit as st

from utils.drive_loader import load_drive_csv, load_drive_parquet

# Confirmed Google Drive IDs from the user's Money_Mule_Detector/outputs folder.
DRIVE_FILES = {
    "transactions": "1ImIafNYfGkrFKLFHqHzaeon6hv8d_5gG",  # ml_edge_scores.parquet
    "account_risk": "1AH9VhGHdygcijs0name-tJjUrCxQDYr9",  # account_ml_risk_scores.parquet
    "account_risk_with_ml_score": "1V-uVHI24eUE3iYx4qW35T1nkIfyuXyEX",
    "ring_groups_v2": "1OKmUvXFwg-os4UHw68mJolYmLyd5JnRy",
    "node_features_v2": "1uSm_f4Ymjs-YGJZCwiq5VFLgi4-MazsU",
    "edge_scores_v2": "1f-8Dr-kwmUjZNuRRSsZT6PVEVFwfqmFr",
    "ring_summary_v2": "1AInSenX1cN-85jIpjHeZyr96KNfRRYg9",
    "graph_patterns_v2": "1ewDepal_HYsIMXHASXo78Fc5X8M508pJ",
    "model_comparison": "1Zhf8PomZmO4g8XZlwqt0WVetklo9qyCB",
    "model_operational_comparison": "1dbXGKTNrKl-HuUza-zQtrdGV0bxPOAcY",
    "shap": "1p6ftaq2oPGq-0lK25NooCIstPgi0eud1",
}

TRANSACTION_COLUMNS = (
    "Transaction_ID", "Timestamp", "From_Node", "To_Node",
    "Amount Received", "Receiving Currency", "Amount Paid",
    "Payment Currency", "Payment Format", "ML_Risk_Score",
)

RING_SUMMARY_REQUIRED = {
    "Ring_ID", "Account_Count", "Suspicious_Edge_Count",
    "Average_Suspiciousness_Score", "Maximum_Suspiciousness_Score",
    "Total_Transaction_Amount", "Critical_Edges", "High_Risk_Edges",
    "Medium_Risk_Edges", "Configuration", "Window_ID", "Window_Start",
    "Window_End", "Community_ID", "Detection_Method",
    "Total_Transaction_Count", "Cross_Community_Out_Edges",
    "Cross_Community_In_Edges", "Internal_Edge_Percentage",
}

RING_GROUP_REQUIRED = {
    "Node_ID", "Ring_ID", "Ring_Size", "Suspicious_Edge_Count",
    "Average_Incident_Score", "Maximum_Incident_Score", "Configuration",
    "Window_ID", "Window_Start", "Window_End", "Community_ID",
    "Detection_Method", "Internal_Suspicious_Edge_Count",
    "Cross_Community_Edge_Count", "Internal_Average_Incident_Score",
    "Internal_Maximum_Incident_Score",
}

EDGE_SCORE_REQUIRED = {
    "From_Node", "To_Node", "Total_Transactions", "Total_Amount",
    "Average_Amount", "Maximum_Amount", "Active_Days",
    "Cycle_Flag", "Repeated_Transfer_Flag", "Scatter_Gather_Flag",
    "Gather_Scatter_Flag", "Temporal_Burst_Flag", "Activity_Spike_Flag",
    "Rapid_Pass_Through_Flag", "Rapid_Multi_Hop_Flag",
    "Evidence_Record_Count", "Pattern_Type_Count", "First_Evidence_Time",
    "Last_Evidence_Time", "Rapid_Chain_Score", "Raw_Suspiciousness_Score",
    "Suspiciousness_Score", "Risk_Level",
}

NODE_FEATURE_REQUIRED = {
    "Node_ID", "In_Degree", "Out_Degree", "Total_Degree",
    "Incoming_Amount", "Outgoing_Amount", "Fan_In_Count", "Fan_Out_Count",
    "Suspicious_Pattern_Count", "Fan_In_Flag", "Fan_Out_Flag",
    "Suspicious_Fan_Flag", "Rapid_Within_5m_Count",
    "Rapid_Within_30m_Count", "Rapid_Within_1h_Count", "Cycle_Edge_Count",
    "Repeated_Transfer_Edge_Count", "Scatter_Gather_Edge_Count",
    "Gather_Scatter_Edge_Count", "Temporal_Burst_Edge_Count",
    "Activity_Spike_Edge_Count", "Rapid_Pass_Through_Count",
    "Rapid_Multi_Hop_Count", "Suspicious_Edge_Count",
    "Average_Incident_Score", "Maximum_Incident_Score",
    "High_Risk_Edge_Count", "Critical_Risk_Edge_Count",
}


def _check_columns(df: pd.DataFrame, required: set[str], label: str) -> pd.DataFrame:
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"{label} is missing required columns: {', '.join(sorted(missing))}")
    return df


def _numeric(df: pd.DataFrame, columns: list[str]) -> pd.DataFrame:
    for column in columns:
        if column in df.columns:
            df[column] = pd.to_numeric(df[column], errors="coerce")
    return df


@st.cache_data(show_spinner="Loading real ML-scored transactions from Google Drive...", max_entries=2)
def load_transactions() -> pd.DataFrame:
    """Load the full transaction-level XGBoost scoring output, not demo data."""
    df = load_drive_parquet(DRIVE_FILES["transactions"], columns=TRANSACTION_COLUMNS)
    _check_columns(df, set(TRANSACTION_COLUMNS), "ml_edge_scores.parquet")
    df["Timestamp"] = pd.to_datetime(df["Timestamp"], errors="coerce", utc=True)
    _numeric(df, ["ML_Risk_Score", "Amount Received", "Amount Paid"])
    df["From_Node"] = df["From_Node"].astype("string")
    df["To_Node"] = df["To_Node"].astype("string")
    return df


@st.cache_data(show_spinner="Loading Graph V2 community summaries...", max_entries=4)
def load_v2_ring_summary() -> pd.DataFrame:
    df = load_drive_csv(DRIVE_FILES["ring_summary_v2"])
    _check_columns(df, RING_SUMMARY_REQUIRED, "ring_summary_v2.csv")
    _numeric(df, [
        "Account_Count", "Suspicious_Edge_Count", "Average_Suspiciousness_Score",
        "Maximum_Suspiciousness_Score", "Total_Transaction_Amount", "Critical_Edges",
        "High_Risk_Edges", "Medium_Risk_Edges", "Total_Transaction_Count",
        "Cross_Community_Out_Edges", "Cross_Community_In_Edges", "Internal_Edge_Percentage",
    ])
    for column in ["Window_Start", "Window_End"]:
        df[column] = pd.to_datetime(df[column], errors="coerce", utc=True)
    return df


@st.cache_data(show_spinner="Loading Graph V2 account memberships...", max_entries=4)
def load_v2_ring_groups() -> pd.DataFrame:
    df = load_drive_csv(DRIVE_FILES["ring_groups_v2"])
    _check_columns(df, RING_GROUP_REQUIRED, "ring_groups_v2.csv")
    df["Node_ID"] = df["Node_ID"].astype("string")
    _numeric(df, [
        "Ring_Size", "Suspicious_Edge_Count", "Average_Incident_Score",
        "Maximum_Incident_Score", "Internal_Suspicious_Edge_Count",
        "Cross_Community_Edge_Count", "Internal_Average_Incident_Score",
        "Internal_Maximum_Incident_Score",
    ])
    for column in ["Window_Start", "Window_End"]:
        df[column] = pd.to_datetime(df[column], errors="coerce", utc=True)
    return df


@st.cache_data(show_spinner="Loading Graph V2 suspicious account-pair edges...", max_entries=4)
def load_v2_edge_scores() -> pd.DataFrame:
    df = load_drive_csv(DRIVE_FILES["edge_scores_v2"])
    _check_columns(df, EDGE_SCORE_REQUIRED, "edge_scores_v2.csv")
    df["From_Node"] = df["From_Node"].astype("string")
    df["To_Node"] = df["To_Node"].astype("string")
    _numeric(df, [
        "Total_Transactions", "Total_Amount", "Average_Amount", "Maximum_Amount",
        "Active_Days", "Evidence_Record_Count", "Pattern_Type_Count", "Rapid_Chain_Score",
        "Raw_Suspiciousness_Score", "Suspiciousness_Score",
    ])
    for column in ["First_Evidence_Time", "Last_Evidence_Time"]:
        df[column] = pd.to_datetime(df[column], errors="coerce", utc=True)
    return df


@st.cache_data(show_spinner="Loading Graph V2 account features...", max_entries=4)
def load_v2_node_features() -> pd.DataFrame:
    df = load_drive_csv(DRIVE_FILES["node_features_v2"])
    _check_columns(df, NODE_FEATURE_REQUIRED, "node_features_v2.csv")
    df["Node_ID"] = df["Node_ID"].astype("string")
    return _numeric(df, [column for column in NODE_FEATURE_REQUIRED if column != "Node_ID"])


@st.cache_data(show_spinner="Loading Graph V2 detected patterns...", max_entries=4)
def load_v2_graph_patterns() -> pd.DataFrame:
    df = load_drive_csv(DRIVE_FILES["graph_patterns_v2"])
    required = {
        "Pattern_ID", "Pattern_Type", "Transaction_Date", "Node_List", "Node_Count",
        "Pattern_Details", "Evidence_Start", "Evidence_End", "Temporal_Precision",
        "Cross_Midnight_Flag", "Pattern_Family", "Source_File",
    }
    _check_columns(df, required, "graph_patterns_v2.csv")
    for column in ["Transaction_Date", "Evidence_Start", "Evidence_End"]:
        df[column] = pd.to_datetime(df[column], errors="coerce", utc=True)
    return df


@st.cache_data(show_spinner="Loading real account-level ML risk scores...", max_entries=3)
def load_full_ml_accounts() -> pd.DataFrame:
    df = load_drive_parquet(DRIVE_FILES["account_risk_with_ml_score"])
    required = {
        "Node_ID", "outgoing_transactions", "incoming_transactions",
        "max_outgoing_risk", "max_incoming_risk", "mean_outgoing_risk",
        "mean_incoming_risk", "ML_Account_Risk",
    }
    _check_columns(df, required, "account_ml_risk_scores_with_combined.parquet")
    return _numeric(df, list(required - {"Node_ID"}))


# Backwards-compatible names for the current Ring Visualisation page.
def load_v2_candidate_rings() -> pd.DataFrame:
    return load_v2_ring_summary()


def load_v2_candidate_memberships() -> pd.DataFrame:
    return load_v2_ring_groups()


def load_v2_candidate_edges() -> pd.DataFrame:
    return load_v2_edge_scores()


@st.cache_data(show_spinner="Loading model comparison from Google Drive...", max_entries=3)
def load_model_comparison() -> pd.DataFrame:
    df = load_drive_csv(DRIVE_FILES["model_comparison"])
    required = {"Model", "Feature Set", "Validation AP", "Evaluation"}
    return _check_columns(df, required, "model comparison file")


@st.cache_data(show_spinner="Loading operational model evaluation from Google Drive...", max_entries=3)
def load_model_operational_comparison() -> pd.DataFrame:
    df = load_drive_csv(DRIVE_FILES["model_operational_comparison"])
    required = {"Model", "Top_pct", "Alerts", "True_Positives", "Precision", "Recall"}
    _check_columns(df, required, "operational model comparison file")
    return _numeric(df, ["Top_pct", "Alerts", "True_Positives", "Precision", "Recall"])


@st.cache_data(show_spinner="Loading SHAP results from Google Drive...", max_entries=3)
def load_shap_importance() -> pd.DataFrame:
    df = load_drive_csv(DRIVE_FILES["shap"])
    required = {"Feature", "Mean_Abs_SHAP", "Mean_SHAP_Laundering", "Mean_SHAP_NonLaundering"}
    _check_columns(df, required, "SHAP importance file")
    _numeric(df, ["Mean_Abs_SHAP", "Mean_SHAP_Laundering", "Mean_SHAP_NonLaundering"])
    return df.sort_values("Mean_Abs_SHAP", ascending=False)


def show_data_error(error: Exception) -> None:
    st.error("The dashboard could not load one of the real processed datasets from Google Drive.")
    st.code(str(error))
    st.info("Check the Google Drive OAuth connection, file permissions, and the configured file IDs.")
    st.stop()

# Compatibility aliases used by other existing dashboard pages. These now
# resolve to real processed Drive outputs rather than demo/local placeholder data.
def load_accounts() -> pd.DataFrame:
    return load_full_ml_accounts()


def load_directed_edges() -> pd.DataFrame:
    return load_v2_edge_scores()
