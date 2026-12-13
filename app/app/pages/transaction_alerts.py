import streamlit as st

from utils.transaction_queries import transaction_summary, search_transactions


def render():
    st.title("🚨 Transaction Alerts")
    st.caption(
        "Explore actual transactions ranked by their model-generated ML risk score."
    )

    try:
        summary = transaction_summary()
    except Exception as exc:
        st.error("Could not prepare the transaction dataset.")
        st.exception(exc)
        return

    st.info(
        "This page queries the full transaction-level ML-scored dataset on disk. "
        "ML risk scores are ranking scores, not calibrated probabilities "
        "or confirmation of criminal activity."
    )

    st.subheader("Full Transaction Network Summary")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Transactions with ML score", f"{summary['total']:,}")
    c2.metric("Unique Senders", f"{summary['unique_senders']:,}")
    c3.metric("Unique Receivers", f"{summary['unique_receivers']:,}")
    c4.metric("Payment Formats", f"{len(summary['formats']):,}")

    st.divider()
    st.subheader("Search, Filter and Sort")

    search_col, score_col = st.columns([1.25, 1])
    with search_col:
        search = st.text_input(
            "Search transaction, sender or receiver",
            placeholder="Transaction ID or account/node ID",
        )
    with score_col:
        score_range = st.slider(
            "ML risk ranking score range",
            min_value=float(summary["min_score"]),
            max_value=float(summary["max_score"]),
            value=(float(summary["min_score"]), float(summary["max_score"])),
            step=max((float(summary["max_score"]) - float(summary["min_score"])) / 1000, 0.000001),
            format="%.3f",
        )

    filter_col, sort_col, direction_col = st.columns(3)
    with filter_col:
        selected_formats = st.multiselect(
            "Payment format",
            options=summary["formats"],
            default=summary["formats"],
        )
    with sort_col:
        sort_by = st.selectbox(
            "Sort by",
            ["ML_Risk_Score", "Timestamp", "Amount Paid", "Amount Received"],
            format_func=lambda x: {
                "ML_Risk_Score": "ML risk score",
                "Timestamp": "Timestamp",
                "Amount Paid": "Amount paid",
                "Amount Received": "Amount received",
            }[x],
        )
    with direction_col:
        descending = st.selectbox(
            "Sort direction",
            ["Highest / newest first", "Lowest / oldest first"],
        ) == "Highest / newest first"

    try:
        matching_count, display = search_transactions(
            score_range[0],
            score_range[1],
            selected_formats,
            search,
            sort_by,
            descending,
            limit=2000,
        )
    except Exception as exc:
        st.error("The transaction query failed.")
        st.exception(exc)
        return

    st.caption(f"Matching transactions: {matching_count:,}")

    display = display.rename(columns={
        "Transaction_ID": "Transaction ID",
        "From_Node": "Sender",
        "To_Node": "Receiver",
        "ML_Risk_Score": "ML Risk Ranking Score",
    })
    display_columns = [
        "Transaction ID", "Timestamp", "Sender", "Receiver",
        "Amount Paid", "Payment Currency", "Amount Received",
        "Receiving Currency", "Payment Format", "ML Risk Ranking Score",
    ]
    st.dataframe(
        display[display_columns],
        hide_index=True,
        width="stretch",
        column_config={
            "ML Risk Ranking Score": st.column_config.NumberColumn(format="%.6f"),
            "Amount Paid": st.column_config.NumberColumn(format="%.2f"),
            "Amount Received": st.column_config.NumberColumn(format="%.2f"),
        },
    )
    if matching_count > 2000:
        st.caption("Showing the first 2,000 matching records. Refine your filters to narrow the results.")

    st.divider()
    st.subheader("Inspect a Transaction")
    transaction_id = st.text_input(
        "Enter an exact Transaction ID",
        placeholder="Paste a transaction ID from the table",
    ).strip()
    if transaction_id:
        try:
            _, matches = search_transactions(
                float(summary["min_score"]),
                float(summary["max_score"]),
                summary["formats"],
                transaction_id,
                "Timestamp",
                True,
                limit=2000,
            )
            matches = matches[
                matches["Transaction_ID"].astype(str) == transaction_id
            ]
            if matches.empty:
                st.warning("No transaction found with that ID.")
            else:
                row = matches.iloc[0]
                st.json({
                    "Transaction ID": str(row["Transaction_ID"]),
                    "Timestamp": str(row["Timestamp"]),
                    "Sender": str(row["From_Node"]),
                    "Receiver": str(row["To_Node"]),
                    "ML risk ranking score": float(row["ML_Risk_Score"]),
                    "Amount paid": f"{row['Amount Paid']:,.2f} {row['Payment Currency']}",
                    "Amount received": f"{row['Amount Received']:,.2f} {row['Receiving Currency']}",
                    "Payment format": str(row["Payment Format"]),
                })
        except Exception as exc:
            st.error("Could not inspect this transaction.")
            st.exception(exc)
