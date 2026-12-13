from pathlib import Path

import pandas as pd
import streamlit as st


# Project root: Money_Mule_Detector/
PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEMO_DIR = PROJECT_ROOT / "outputs" / "demo"
METRICS_DIR = PROJECT_ROOT / "outputs" / "metrics"

FILES = {
    "transactions": DEMO_DIR / "demo_transaction_scores.csv",
    "accounts": DEMO_DIR / "demo_account_risk_public.csv",
    "models": DEMO_DIR / "demo_model_comparison.csv",
    "shap": METRICS_DIR / "model_1b_shap_importance.csv",
}

REQUIRED_COLUMNS = {
    "transactions": {
        "Transaction_ID", "Timestamp", "From_Node", "To_Node",
        "Amount Received", "Receiving Currency", "Amount Paid",
        "Payment Currency", "Payment Format", "ML_Risk_Score",
    },
    "accounts": {
        "Node_ID", "ML_Account_Risk", "Mean_Incident_Risk",
        "Incident_Transaction_Count",
    },
    "models": {"Model", "Validation_AP", "Test_AP", "Test_Evaluation"},
    "shap": {
        "Feature", "Mean_Abs_SHAP", "Mean_SHAP_Laundering",
        "Mean_SHAP_NonLaundering",
    },
}


@st.cache_data(show_spinner=False)
def _read_csv(path_string: str) -> pd.DataFrame:
    return pd.read_csv(path_string)


def _load(key: str) -> pd.DataFrame:
    path = FILES[key]
    if not path.exists():
        raise FileNotFoundError(
            f"Required data file was not found: {path.relative_to(PROJECT_ROOT)}"
        )
    frame = _read_csv(str(path))
    missing = REQUIRED_COLUMNS[key] - set(frame.columns)
    if missing:
        raise ValueError(
            f"{path.name} is missing required columns: {', '.join(sorted(missing))}"
        )
    return frame.copy()


@st.cache_data(show_spinner=False)
def load_transactions() -> pd.DataFrame:
    df = _load("transactions")
    df["Timestamp"] = pd.to_datetime(df["Timestamp"], errors="coerce")
    df["ML_Risk_Score"] = pd.to_numeric(df["ML_Risk_Score"], errors="coerce")
    for column in ["Amount Received", "Amount Paid"]:
        df[column] = pd.to_numeric(df[column], errors="coerce")
    return df


@st.cache_data(show_spinner=False)
def load_accounts() -> pd.DataFrame:
    df = _load("accounts")
    for column in [
        "ML_Account_Risk", "Mean_Incident_Risk", "Incident_Transaction_Count"
    ]:
        df[column] = pd.to_numeric(df[column], errors="coerce")
    return df


@st.cache_data(show_spinner=False)
def load_model_comparison() -> pd.DataFrame:
    df = _load("models")
    df["Validation_AP"] = pd.to_numeric(df["Validation_AP"], errors="coerce")
    df["Test_AP"] = pd.to_numeric(df["Test_AP"], errors="coerce")
    return df


@st.cache_data(show_spinner=False)
def load_shap_importance() -> pd.DataFrame:
    df = _load("shap")
    for column in [
        "Mean_Abs_SHAP", "Mean_SHAP_Laundering", "Mean_SHAP_NonLaundering"
    ]:
        df[column] = pd.to_numeric(df[column], errors="coerce")
    return df.sort_values("Mean_Abs_SHAP", ascending=False)


def show_data_error(error: Exception) -> None:
    st.error("The dashboard could not load one of its required ML output files.")
    st.code(str(error))
    st.info(
        "Check that the supplied CSV files are inside the project outputs/demo "
        "and outputs/metrics folders, then restart or refresh the app."
    )
    st.stop()
