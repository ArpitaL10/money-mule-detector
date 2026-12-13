import plotly.express as px
import streamlit as st

from utils.data_loader import load_shap_importance, show_data_error


def render():
    st.title("🧠 AI Explanation")
    st.caption("Global model feature-importance insights from SHAP outputs")

    try:
        shap_df = load_shap_importance()
    except (FileNotFoundError, ValueError) as exc:
        show_data_error(exc)
        return

    st.info(
        "This file contains global SHAP feature-importance summaries across the model "
        "outputs. It does not contain per-transaction SHAP contributions, so this page "
        "explains model-wide feature influence and cannot yet explain an individual alert."
    )

    st.subheader("How to read this explanation")
    st.markdown(
        "- **Mean absolute SHAP:** global importance magnitude; larger values indicate "
        "a feature had greater average influence on model output.\n"
        "- **Mean SHAP (laundering):** signed mean SHAP summary for the laundering group, "
        "as provided in the handoff file.\n"
        "- **Mean SHAP (non-laundering):** signed mean SHAP summary for the "
        "non-laundering group, as provided in the handoff file.\n\n"
        "These are global summaries, not causal explanations or transaction-specific "
        "evidence."
    )

    st.subheader("Global Feature Importance")
    top_n = st.slider("Number of features to display", min_value=5, max_value=len(shap_df), value=min(15, len(shap_df)))
    top = shap_df.nlargest(top_n, "Mean_Abs_SHAP").sort_values("Mean_Abs_SHAP")
    fig = px.bar(
        top,
        x="Mean_Abs_SHAP",
        y="Feature",
        orientation="h",
        labels={
            "Mean_Abs_SHAP": "Mean absolute SHAP value",
            "Feature": "Model feature",
        },
        title=f"Top {top_n} features by mean absolute SHAP",
    )
    st.plotly_chart(fig, width="stretch")

    st.subheader("Feature-level SHAP summaries")
    search = st.text_input("Search feature name", placeholder="Type a feature name")
    visible = shap_df.copy()
    if search.strip():
        visible = visible[
            visible["Feature"].str.contains(search.strip(), case=False, na=False)
        ]
    visible = visible.rename(columns={
        "Mean_Abs_SHAP": "Mean Absolute SHAP",
        "Mean_SHAP_Laundering": "Mean SHAP — Laundering",
        "Mean_SHAP_NonLaundering": "Mean SHAP — Non-laundering",
    })
    st.dataframe(visible, hide_index=True, width="stretch")

    st.caption(
        "The supplied SHAP output has 52 global feature summaries. Transaction-level "
        "feature contributions would require a separate per-record SHAP output from "
        "the ML pipeline."
    )
