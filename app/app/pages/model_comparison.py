
import plotly.express as px
import streamlit as st
import pandas as pd

from utils.data_loader import (
    load_model_comparison,
    load_model_operational_comparison,
    show_data_error,
)


# --------------------------------------------------
# GRAPHSAGE HISTORICAL EVALUATION RESULTS
# Source: notebooks/04_gnn_model.ipynb
# Evaluated on a different historical validation subset.
# --------------------------------------------------

GRAPHSAGE_AP = 0.04457604497604588

GRAPHSAGE_OPERATIONAL_RESULTS = pd.DataFrame([
    {
        "Top percentage": "0.1%",
        "Top_pct": 0.1,
        "Transactions reviewed": 82,
        "True positives found": 10,
        "Precision": 0.1220,
        "Recall": 0.0521,
    },
    {
        "Top percentage": "0.25%",
        "Top_pct": 0.25,
        "Transactions reviewed": 207,
        "True positives found": 18,
        "Precision": 0.0870,
        "Recall": 0.0938,
    },
    {
        "Top percentage": "0.5%",
        "Top_pct": 0.5,
        "Transactions reviewed": 414,
        "True positives found": 33,
        "Precision": 0.0797,
        "Recall": 0.1719,
    },
    {
        "Top percentage": "1%",
        "Top_pct": 1.0,
        "Transactions reviewed": 829,
        "True positives found": 40,
        "Precision": 0.0483,
        "Recall": 0.2083,
    },
    {
        "Top percentage": "2%",
        "Top_pct": 2.0,
        "Transactions reviewed": 1658,
        "True positives found": 63,
        "Precision": 0.0380,
        "Recall": 0.3281,
    },
    {
        "Top percentage": "5%",
        "Top_pct": 5.0,
        "Transactions reviewed": 4145,
        "True positives found": 108,
        "Precision": 0.0261,
        "Recall": 0.5625,
    },
])

# Preserve the intended categorical order on charts.
GRAPHSAGE_OPERATIONAL_RESULTS["Top percentage"] = pd.Categorical(
    GRAPHSAGE_OPERATIONAL_RESULTS["Top percentage"],
    categories=["0.1%", "0.25%", "0.5%", "1%", "2%", "5%"],
    ordered=True,
)


def render():
    st.title("📈 Model Comparison")

    st.caption(
        "Validation and operational evaluation results from the ML pipeline, "
        "including the historical GraphSAGE baseline."
    )

    try:
        validation_df = load_model_comparison()
        operational_df = load_model_operational_comparison()

    except (FileNotFoundError, ValueError) as exc:
        show_data_error(exc)
        return

    st.info(
        "Validation AP and operational alert metrics are separate evaluations. "
        "GraphSAGE results are displayed separately because its historical "
        "validation subset differs from the full-validation XGBoost evaluation."
    )

    # --------------------------------------------------
    # 1. XGBOOST VALIDATION COMPARISON
    # --------------------------------------------------

    st.header("XGBoost Model Comparison")
    st.subheader("Validation Average Precision")

    best = validation_df.loc[
        validation_df["Validation AP"].idxmax()
    ]

    c1, c2 = st.columns(2)

    c1.metric(
        "Highest Validation AP",
        f'{best["Validation AP"]:.6f}'
    )

    c2.metric(
        "Best-performing XGBoost model",
        str(best["Model"])
    )

    fig = px.bar(
        validation_df.sort_values("Validation AP"),
        x="Validation AP",
        y="Model",
        orientation="h",
        color="Model",
        hover_data=["Feature Set", "Evaluation"],
        title="XGBoost Validation Average Precision",
        labels={
            "Validation AP": "Validation Average Precision"
        },
    )

    st.plotly_chart(fig, width="stretch")

    st.subheader("XGBoost Validation Results Table")

    st.dataframe(
        validation_df,
        hide_index=True,
        width="stretch",
    )

    st.divider()

    # --------------------------------------------------
    # 2. GRAPHSAGE HISTORICAL EVALUATION
    # --------------------------------------------------

    st.header("Graph Neural Network — GraphSAGE")

    st.caption(
        "Historical GraphSAGE checkpoint evaluation recovered from "
        "notebooks/04_gnn_model.ipynb."
    )

    st.warning(
        "Comparability limitation: GraphSAGE was evaluated on a different "
        "historical validation subset. Its AP must not be directly ranked "
        "against the full-validation XGBoost results."
    )

    st.metric(
        "GraphSAGE Validation AP",
        f"{GRAPHSAGE_AP:.6f}"
    )

    st.subheader("GraphSAGE Alert-volume Evaluation")

    st.caption(
        "Precision and recall at different top-percentage review volumes "
        "on the historical validation subset."
    )

    # GraphSAGE precision and recall
    fig_gnn = px.line(
        GRAPHSAGE_OPERATIONAL_RESULTS,
        x="Top percentage",
        y=["Precision", "Recall"],
        markers=True,
        title="GraphSAGE Precision and Recall",
        labels={
            "Top percentage": "Percentage of transactions reviewed",
            "value": "Score",
            "variable": "Metric",
        },
        category_orders={
            "Top percentage": ["0.1%", "0.25%", "0.5%", "1%", "2%", "5%"]
        },
    )

    fig_gnn.update_yaxes(range=[0, 1])

    st.plotly_chart(fig_gnn, width="stretch")

    # GraphSAGE review volume
    fig_gnn_alerts = px.bar(
        GRAPHSAGE_OPERATIONAL_RESULTS,
        x="Top percentage",
        y="Transactions reviewed",
        title="GraphSAGE Review Volume",
        labels={
            "Top percentage": "Percentage of transactions reviewed",
            "Transactions reviewed": "Transactions reviewed",
        },
        category_orders={
            "Top percentage": ["0.1%", "0.25%", "0.5%", "1%", "2%", "5%"]
        },
    )

    st.plotly_chart(fig_gnn_alerts, width="stretch")

    st.subheader("GraphSAGE Historical Results")

    st.dataframe(
        GRAPHSAGE_OPERATIONAL_RESULTS[
            [
                "Top percentage",
                "Transactions reviewed",
                "True positives found",
                "Precision",
                "Recall",
            ]
        ],
        hide_index=True,
        width="stretch",
    )

    st.caption(
        "Source: GraphSAGE checkpoint validation output in "
        "notebooks/04_gnn_model.ipynb. These historical results are not "
        "directly comparable with the XGBoost full-validation evaluation."
    )

    st.divider()

    # --------------------------------------------------
    # 3. XGBOOST OPERATIONAL EVALUATION
    # --------------------------------------------------

    st.header("XGBoost Operational Evaluation")

    st.caption(
        "Operational results at different top-percentage alert thresholds."
    )

    model_options = sorted(
        operational_df["Model"].dropna().unique()
    )

    selected_model = st.selectbox(
        "Select XGBoost model",
        model_options,
    )

    selected = operational_df[
        operational_df["Model"] == selected_model
    ].copy()

    selected = selected.sort_values("Top_pct")

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "Total alert thresholds",
        len(selected)
    )

    c2.metric(
        "Maximum alerts",
        f'{selected["Alerts"].max():,.0f}'
    )

    c3.metric(
        "Maximum true positives",
        f'{selected["True_Positives"].max():,.0f}'
    )

    # XGBoost precision and recall
    fig2 = px.line(
        selected,
        x="Top_pct",
        y=["Precision", "Recall"],
        markers=True,
        title=f"Precision and Recall — {selected_model}",
        labels={
            "Top_pct": "Top percentage of transactions",
            "value": "Score",
            "variable": "Metric",
        },
    )

    st.plotly_chart(fig2, width="stretch")

    # XGBoost alert volume
    fig3 = px.bar(
        selected,
        x="Top_pct",
        y="Alerts",
        title=f"Alert Volume by Threshold — {selected_model}",
        labels={
            "Top_pct": "Top percentage of transactions",
            "Alerts": "Number of alerts",
        },
    )

    st.plotly_chart(fig3, width="stretch")

    st.subheader("XGBoost Operational Results Table")

    st.dataframe(
        selected,
        hide_index=True,
        width="stretch",
    )

    st.caption(
        "Sources: actual ML pipeline comparison files stored in Google Drive "
        "and the historical GraphSAGE notebook evaluation. "
        "Validation AP is not a substitute for operational precision and recall."
    )
