import plotly.express as px
import streamlit as st

from utils.data_loader import load_full_ml_accounts
from utils.transaction_queries import account_transaction_summary


def render():
    st.title("🔎 Account Investigation")
    st.caption(
        "Investigate full-network ML account risk and transaction history."
    )

    try:
        accounts = load_full_ml_accounts()
    except Exception as exc:
        st.error("Could not load the account risk dataset.")
        st.exception(exc)
        return

    st.info(
        "Account risk statistics come from the full account-level ML dataset. "
        "Transaction history is queried from the full transaction dataset on disk. "
        "ML_Account_Risk is a ranking score, not a calibrated probability."
    )

    st.subheader("Select Account")
    st.markdown("**Highest-ranked accounts**")

    top_accounts = accounts.nlargest(10, "ML_Account_Risk")[
        ["Node_ID", "ML_Account_Risk"]
    ].copy().rename(columns={
        "Node_ID": "Account ID",
        "ML_Account_Risk": "ML Risk Ranking Score",
    })
    st.dataframe(top_accounts, hide_index=True, width="stretch")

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
    st.divider()
    st.subheader("Full-Network Account Risk Profile")

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("ML Account Risk", f"{account['ML_Account_Risk']:.6f}")
    c2.metric("Outgoing Transactions", f"{int(account['outgoing_transactions']):,}")
    c3.metric("Incoming Transactions", f"{int(account['incoming_transactions']):,}")
    c4.metric(
        "Total Account Transactions",
        f"{int(account['outgoing_transactions'] + account['incoming_transactions']):,}",
    )

    risk_data = [
        ("Maximum outgoing risk", account["max_outgoing_risk"]),
        ("Mean outgoing risk", account["mean_outgoing_risk"]),
        ("Maximum incoming risk", account["max_incoming_risk"]),
        ("Mean incoming risk", account["mean_incoming_risk"]),
    ]
    import pandas as pd
    risk_df = pd.DataFrame(risk_data, columns=["Risk Measure", "Score"]).dropna()
    st.markdown("**Directional ML risk scores**")
    if not risk_df.empty:
        fig = px.bar(
            risk_df, x="Risk Measure", y="Score",
            title="Outgoing and Incoming Risk Measures",
            range_y=[0, 1],
        )
        st.plotly_chart(fig, width="stretch")
    else:
        st.warning("No directional risk scores are available.")

    st.caption(
        "ML_Account_Risk is the precomputed combined account score. "
        "Missing directional scores are preserved rather than replaced with zero."
    )

    st.divider()
    st.subheader("Full Transaction History")
    try:
        outgoing_count, incoming_count, out_amounts, in_amounts, history = (
            account_transaction_summary(selected_id)
        )
    except Exception as exc:
        st.error("Could not query this account's transaction history.")
        st.exception(exc)
        return

    c1, c2, c3 = st.columns(3)
    c1.metric("Outgoing Records", f"{outgoing_count:,}")
    c2.metric("Incoming Records", f"{incoming_count:,}")
    c3.metric("Unique Linked Records", f"{outgoing_count + incoming_count:,}")

    left, right = st.columns(2)
    with left:
        st.markdown("**Outgoing amounts by payment currency**")
        st.dataframe(out_amounts, hide_index=True, width="stretch")
    with right:
        st.markdown("**Incoming amounts by receiving currency**")
        st.dataframe(in_amounts, hide_index=True, width="stretch")

    if history.empty:
        st.warning("No matching transactions found for this account.")
        return

    st.subheader("Transaction History")
    history = history.rename(columns={
        "Transaction_ID": "Transaction ID",
        "From_Node": "Sender",
        "To_Node": "Receiver",
        "ML_Risk_Score": "ML Risk Ranking Score",
    })
    columns = [
        "Transaction ID", "Timestamp", "Direction", "Sender", "Receiver",
        "Amount Paid", "Payment Currency", "Amount Received",
        "Receiving Currency", "Payment Format", "ML Risk Ranking Score",
    ]
    st.dataframe(
        history[columns],
        hide_index=True,
        width="stretch",
    )
    st.caption(
        "Showing up to 2,000 latest linked transactions. Currency totals are "
        "kept separate and are not combined across currencies."
    )

    st.subheader("Transaction Activity Over Time")
    history["Timestamp"] = pd.to_datetime(history["Timestamp"], errors="coerce", utc=True)
    daily = (
        history.dropna(subset=["Timestamp"])
        .assign(Date=lambda x: x["Timestamp"].dt.date)
        .groupby(["Date", "Direction"])
        .size()
        .reset_index(name="Transactions")
    )
    if not daily.empty:
        fig = px.line(
            daily, x="Date", y="Transactions", color="Direction",
            markers=True, title="Daily Activity (latest 2,000 linked transactions)",
        )
        st.plotly_chart(fig, width="stretch")

    st.caption(
        "Account ML risk scores and transaction ML risk scores are separate ranking "
        "measures. Currency totals are not combined across currencies."
    )
