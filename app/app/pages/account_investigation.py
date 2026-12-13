
import pandas as pd
import plotly.express as px
import streamlit as st
from pathlib import Path

from utils.data_loader import load_full_ml_accounts


PROJECT_ROOT = Path(__file__).resolve().parents[3]
TRANSACTION_FILE = (
    PROJECT_ROOT
    / "member_c_v2_refinement"
    / "ml_edge_scores.parquet"
)


@st.cache_data(show_spinner="Loading full transaction history...")
def load_actual_transactions():
    if not TRANSACTION_FILE.exists():
        raise FileNotFoundError(
            f"Transaction dataset not found: {TRANSACTION_FILE}"
        )

    df = pd.read_parquet(TRANSACTION_FILE)

    df["Timestamp"] = pd.to_datetime(
        df["Timestamp"], errors="coerce"
    )

    return df


def render():
    st.title("🔎 Account Investigation")
    st.caption(
        "Investigate full-network ML account risk and actual transaction history."
    )

    try:
        accounts = load_full_ml_accounts()
        transactions = load_actual_transactions()
    except (FileNotFoundError, ValueError) as exc:
        st.error(str(exc))
        return

    st.info(
        "Account risk statistics come from the full 515,088-account ML dataset. "
        "Transaction history comes from the full transaction-level ML dataset. "
        "ML_Account_Risk is a ranking score, not a calibrated probability."
    )

    # Account selection
    st.subheader("Select Account")

    st.markdown("**Highest-ranked accounts**")

    top_accounts = accounts.nlargest(
        10, "ML_Account_Risk"
    )[
        ["Node_ID", "ML_Account_Risk"]
    ].copy()

    top_accounts = top_accounts.rename(columns={
        "Node_ID": "Account ID",
        "ML_Account_Risk": "ML Risk Ranking Score",
    })

    st.dataframe(
        top_accounts,
        hide_index=True,
        width="stretch",
    )

    selected_id = st.text_input(
        "Enter an exact Account ID",
        placeholder="Paste an account ID from the table or another source",
    ).strip()

    if not selected_id:
        st.caption("Enter an Account ID to view its investigation profile.")
        return

    account_matches = accounts[
        accounts["Node_ID"].astype(str) == selected_id
    ]

    if account_matches.empty:
        st.warning("Account ID not found in the account risk dataset.")
        return

    account = account_matches.iloc[0]

    # Full-network account profile
    st.divider()
    st.subheader("Full-Network Account Risk Profile")

    c1, c2, c3, c4 = st.columns(4)

    c1.metric(
        "ML Account Risk",
        f"{account['ML_Account_Risk']:.6f}",
    )
    c2.metric(
        "Outgoing Transactions",
        f"{int(account['outgoing_transactions']):,}",
    )
    c3.metric(
        "Incoming Transactions",
        f"{int(account['incoming_transactions']):,}",
    )
    c4.metric(
        "Total Account Transactions",
        f"{int(account['outgoing_transactions'] + account['incoming_transactions']):,}",
    )

    risk_data = pd.DataFrame({
        "Risk Measure": [
            "Maximum outgoing risk",
            "Mean outgoing risk",
            "Maximum incoming risk",
            "Mean incoming risk",
        ],
        "Score": [
            account["max_outgoing_risk"],
            account["mean_outgoing_risk"],
            account["max_incoming_risk"],
            account["mean_incoming_risk"],
        ],
    }).dropna(subset=["Score"])

    st.markdown("**Directional ML risk scores**")

    if not risk_data.empty:
        fig_risk = px.bar(
            risk_data,
            x="Risk Measure",
            y="Score",
            title="Outgoing and Incoming Risk Measures",
            range_y=[0, 1],
        )
        st.plotly_chart(fig_risk, width="stretch")
    else:
        st.warning("No directional risk scores are available.")

    st.caption(
        "ML_Account_Risk is the precomputed combined account score. "
        "Missing directional scores are preserved rather than replaced with zero."
    )

    # Full transaction history
    st.divider()
    st.subheader("Full Transaction History")

    outgoing = transactions[
        transactions["From_Node"].astype(str) == selected_id
    ].copy()

    incoming = transactions[
        transactions["To_Node"].astype(str) == selected_id
    ].copy()

    linked = pd.concat(
        [
            outgoing.assign(Direction="Outgoing"),
            incoming.assign(Direction="Incoming"),
        ],
        ignore_index=True,
    )

    linked = linked.drop_duplicates(
        subset=["Transaction_ID"]
    )

    c1, c2, c3 = st.columns(3)

    c1.metric("Outgoing Records", f"{len(outgoing):,}")
    c2.metric("Incoming Records", f"{len(incoming):,}")
    c3.metric("Unique Linked Records", f"{len(linked):,}")

    # Currency totals remain separate
    out_amounts = (
        outgoing.groupby("Payment Currency", dropna=False)["Amount Paid"]
        .agg(["count", "sum"])
        .reset_index()
        .rename(columns={
            "Payment Currency": "Currency",
            "count": "Transactions",
            "sum": "Amount Paid",
        })
    )

    in_amounts = (
        incoming.groupby("Receiving Currency", dropna=False)["Amount Received"]
        .agg(["count", "sum"])
        .reset_index()
        .rename(columns={
            "Receiving Currency": "Currency",
            "count": "Transactions",
            "sum": "Amount Received",
        })
    )

    left, right = st.columns(2)

    with left:
        st.markdown("**Outgoing amounts by payment currency**")
        st.dataframe(
            out_amounts,
            hide_index=True,
            width="stretch",
        )

    with right:
        st.markdown("**Incoming amounts by receiving currency**")
        st.dataframe(
            in_amounts,
            hide_index=True,
            width="stretch",
        )

    # Transaction activity
    if not linked.empty:
        st.subheader("Incoming and Outgoing Transaction Activity")

        activity = pd.DataFrame({
            "Direction": ["Incoming", "Outgoing"],
            "Transactions": [len(incoming), len(outgoing)],
        })

        fig = px.bar(
            activity,
            x="Direction",
            y="Transactions",
            title="Account Transaction Activity",
        )
        st.plotly_chart(fig, width="stretch")

        st.subheader("Transaction History")

        history = linked[
            [
                "Transaction_ID",
                "Timestamp",
                "Direction",
                "From_Node",
                "To_Node",
                "Amount Paid",
                "Payment Currency",
                "Amount Received",
                "Receiving Currency",
                "Payment Format",
                "ML_Risk_Score",
            ]
        ].sort_values(
            "Timestamp", ascending=False
        ).rename(columns={
            "Transaction_ID": "Transaction ID",
            "From_Node": "Sender",
            "To_Node": "Receiver",
            "ML_Risk_Score": "ML Risk Ranking Score",
        })

        st.dataframe(
            history.head(2000),
            hide_index=True,
            width="stretch",
        )

        if len(history) > 2000:
            st.caption(
                "Showing the latest 2,000 linked transactions. "
                f"Total matching transactions: {len(history):,}."
            )

        st.subheader("Transaction Activity Over Time")

        daily = (
            linked.dropna(subset=["Timestamp"])
            .assign(Date=lambda x: x["Timestamp"].dt.date)
            .groupby(["Date", "Direction"])
            .size()
            .reset_index(name="Transactions")
        )

        if not daily.empty:
            fig2 = px.line(
                daily,
                x="Date",
                y="Transactions",
                color="Direction",
                markers=True,
                title="Daily Account Transaction Activity",
            )
            st.plotly_chart(fig2, width="stretch")

    else:
        st.warning("No matching transactions found for this account.")

    st.caption(
        "Account ML risk scores and transaction ML risk scores are separate "
        "ranking measures. Currency totals are not combined across currencies."
    )
