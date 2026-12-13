
from pathlib import Path

import pandas as pd
import streamlit as st


PROJECT_ROOT = Path(__file__).resolve().parents[3]
TRANSACTION_FILE = (
    PROJECT_ROOT
    / "member_c_v2_refinement"
    / "ml_edge_scores.parquet"
)


@st.cache_data(show_spinner="Loading actual transaction-level ML scores...")
def load_actual_transactions():
    if not TRANSACTION_FILE.exists():
        raise FileNotFoundError(
            f"Actual transaction file was not found: {TRANSACTION_FILE}"
        )

    df = pd.read_parquet(TRANSACTION_FILE)

    required_columns = [
        "Transaction_ID",
        "Timestamp",
        "From_Node",
        "To_Node",
        "Amount Paid",
        "Payment Currency",
        "Amount Received",
        "Receiving Currency",
        "Payment Format",
        "ML_Risk_Score",
    ]

    missing = [col for col in required_columns if col not in df.columns]

    if missing:
        raise ValueError(f"Missing transaction columns: {missing}")

    df["ML_Risk_Score"] = pd.to_numeric(
        df["ML_Risk_Score"], errors="coerce"
    )

    return df.dropna(subset=["ML_Risk_Score"])


def render():
    st.title("🚨 Transaction Alerts")
    st.caption(
        "Explore actual transactions ranked by their model-generated ML risk score."
    )

    try:
        df = load_actual_transactions()
    except (FileNotFoundError, ValueError) as exc:
        st.error(str(exc))
        return

    st.info(
        "This page uses the full transaction-level ML-scored dataset. "
        "ML risk scores are ranking scores, not calibrated probabilities "
        "or confirmation of criminal activity."
    )

    # Summary
    st.subheader("Full Transaction Network Summary")

    c1, c2, c3, c4 = st.columns(4)

    c1.metric("Transactions", f"{len(df):,}")
    c2.metric("Unique Senders", f"{df['From_Node'].nunique():,}")
    c3.metric("Unique Receivers", f"{df['To_Node'].nunique():,}")
    c4.metric("Payment Formats", f"{df['Payment Format'].nunique():,}")

    st.divider()
    st.subheader("Search, Filter and Sort")

    search_col, score_col = st.columns([1.25, 1])

    with search_col:
        search = st.text_input(
            "Search transaction, sender or receiver",
            placeholder="Transaction ID or account/node ID",
        )

    with score_col:
        score_min = float(df["ML_Risk_Score"].min())
        score_max = float(df["ML_Risk_Score"].max())

        score_range = st.slider(
            "ML risk ranking score range",
            min_value=score_min,
            max_value=score_max,
            value=(score_min, score_max),
            step=0.001,
            format="%.3f",
        )

    filter_col, sort_col, direction_col = st.columns(3)

    with filter_col:
        payment_formats = sorted(
            df["Payment Format"].dropna().unique().tolist()
        )

        selected_formats = st.multiselect(
            "Payment format",
            options=payment_formats,
            default=payment_formats,
        )

    with sort_col:
        sort_by = st.selectbox(
            "Sort by",
            [
                "ML_Risk_Score",
                "Timestamp",
                "Amount Paid",
                "Amount Received",
            ],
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

    # Apply filters
    filtered = df[
        df["ML_Risk_Score"].between(
            score_range[0], score_range[1], inclusive="both"
        )
        & df["Payment Format"].isin(selected_formats)
    ]

    if search.strip():
        term = search.strip()

        mask = (
            filtered["Transaction_ID"].astype(str).str.contains(
                term, case=False, na=False
            )
            | filtered["From_Node"].astype(str).str.contains(
                term, case=False, na=False
            )
            | filtered["To_Node"].astype(str).str.contains(
                term, case=False, na=False
            )
        )

        filtered = filtered[mask]

    filtered = filtered.sort_values(
        sort_by,
        ascending=not descending,
        na_position="last",
    )

    st.caption(
        f"Matching transactions: {len(filtered):,}"
    )

    # Limit displayed rows to keep the dashboard responsive
    display_limit = 2000
    display_df = filtered.head(display_limit).copy()

    display = display_df.rename(columns={
        "Transaction_ID": "Transaction ID",
        "From_Node": "Sender",
        "To_Node": "Receiver",
        "ML_Risk_Score": "ML Risk Ranking Score",
    })

    display_columns = [
        "Transaction ID",
        "Timestamp",
        "Sender",
        "Receiver",
        "Amount Paid",
        "Payment Currency",
        "Amount Received",
        "Receiving Currency",
        "Payment Format",
        "ML Risk Ranking Score",
    ]

    st.dataframe(
        display[display_columns],
        hide_index=True,
        width="stretch",
        column_config={
            "ML Risk Ranking Score": st.column_config.NumberColumn(
                format="%.6f"
            ),
            "Amount Paid": st.column_config.NumberColumn(
                format="%.2f"
            ),
            "Amount Received": st.column_config.NumberColumn(
                format="%.2f"
            ),
        },
    )

    if len(filtered) > display_limit:
        st.caption(
            f"Showing the first {display_limit:,} matching records. "
            "Refine your filters to narrow the results."
        )

    # Transaction inspection
    st.divider()
    st.subheader("Inspect a Transaction")

    transaction_id = st.text_input(
        "Enter an exact Transaction ID",
        placeholder="Paste a transaction ID from the table",
    )

    if transaction_id.strip():
        matches = df[
            df["Transaction_ID"].astype(str) == transaction_id.strip()
        ]

        if matches.empty:
            st.warning("No transaction found with that ID.")
        else:
            row = matches.iloc[0]

            details = {
                "Transaction ID": str(row["Transaction_ID"]),
                "Timestamp": str(row["Timestamp"]),
                "Sender": str(row["From_Node"]),
                "Receiver": str(row["To_Node"]),
                "ML risk ranking score": f"{row['ML_Risk_Score']:.6f}",
                "Amount paid": (
                    f"{row['Amount Paid']:,.2f} "
                    f"{row['Payment Currency']}"
                ),
                "Amount received": (
                    f"{row['Amount Received']:,.2f} "
                    f"{row['Receiving Currency']}"
                ),
                "Payment format": str(row["Payment Format"]),
            }

            st.json(details)
