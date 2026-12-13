from __future__ import annotations

import os
import tempfile
from pathlib import Path

import duckdb
import streamlit as st

from utils.data_loader import DRIVE_FILES
from utils.drive_loader import _download_drive_file_to_path


TRANSACTION_COLUMNS = [
    "Transaction_ID", "Timestamp", "From_Node", "To_Node",
    "Amount Received", "Receiving Currency", "Amount Paid",
    "Payment Currency", "Payment Format", "ML_Risk_Score",
]


@st.cache_resource(show_spinner="Preparing transaction database on disk...")
def transaction_parquet_path() -> str:
    """Download the Parquet file once per app process; keep it on disk."""
    fd, path = tempfile.mkstemp(prefix="money_mule_transactions_", suffix=".parquet")
    os.close(fd)
    try:
        _download_drive_file_to_path(
            DRIVE_FILES["transactions"],
            path,
        )
        return path
    except Exception:
        try:
            os.remove(path)
        except OSError:
            pass
        raise


def _connection():
    path = transaction_parquet_path()
    # Escape single quotes in a local filesystem path before embedding it in SQL.
    safe_path = str(Path(path).resolve()).replace("'", "''")
    con = duckdb.connect(database=":memory:")
    con.execute("SET threads = 2")
    con.execute("SET memory_limit = '512MB'")
    return con, f"read_parquet('{safe_path}')"


@st.cache_data(show_spinner="Calculating transaction summary...", max_entries=2)
def transaction_summary():
    con, source = _connection()
    try:
        row = con.execute(f"""
            SELECT
                COUNT(*) AS total,
                COUNT(DISTINCT From_Node) AS unique_senders,
                COUNT(DISTINCT To_Node) AS unique_receivers,
                MIN(ML_Risk_Score) AS min_score,
                MAX(ML_Risk_Score) AS max_score
            FROM {source}
            WHERE ML_Risk_Score IS NOT NULL
        """).fetchone()
        formats = con.execute(
            f"SELECT DISTINCT \"Payment Format\" FROM {source} "
            "WHERE \"Payment Format\" IS NOT NULL ORDER BY 1"
        ).fetchall()
        return {
            "total": int(row[0] or 0),
            "unique_senders": int(row[1] or 0),
            "unique_receivers": int(row[2] or 0),
            "min_score": float(row[3] or 0),
            "max_score": float(row[4] or 0),
            "formats": [x[0] for x in formats],
        }
    finally:
        con.close()


def search_transactions(
    score_min: float,
    score_max: float,
    formats: list[str],
    search: str,
    sort_by: str,
    descending: bool,
    limit: int = 2000,
):
    allowed_sort = {
        "ML_Risk_Score": "ML_Risk_Score",
        "Timestamp": "Timestamp",
        "Amount Paid": '"Amount Paid"',
        "Amount Received": '"Amount Received"',
    }
    sort_sql = allowed_sort.get(sort_by, "ML_Risk_Score")
    direction = "DESC" if descending else "ASC"

    con, source = _connection()
    try:
        conditions = [
            "ML_Risk_Score IS NOT NULL",
            "ML_Risk_Score BETWEEN ? AND ?",
        ]
        params = [score_min, score_max]

        if formats:
            placeholders = ", ".join(["?"] * len(formats))
            conditions.append(f'"Payment Format" IN ({placeholders})')
            params.extend(formats)
        else:
            conditions.append("1 = 0")

        if search.strip():
            conditions.append(
                "(CAST(Transaction_ID AS VARCHAR) ILIKE ? "
                "OR CAST(From_Node AS VARCHAR) ILIKE ? "
                "OR CAST(To_Node AS VARCHAR) ILIKE ?)"
            )
            term = f"%{search.strip()}%"
            params.extend([term, term, term])

        where_sql = " AND ".join(conditions)
        count = con.execute(
            f"SELECT COUNT(*) FROM {source} WHERE {where_sql}", params
        ).fetchone()[0]

        result = con.execute(
            f"""
            SELECT {", ".join('"' + c + '"' for c in TRANSACTION_COLUMNS)}
            FROM {source}
            WHERE {where_sql}
            ORDER BY {sort_sql} {direction} NULLS LAST
            LIMIT ?
            """,
            params + [limit],
        ).df()
        return int(count), result
    finally:
        con.close()


def account_transaction_summary(account_id: str):
    con, source = _connection()
    try:
        outgoing_count = con.execute(
            f"SELECT COUNT(*) FROM {source} WHERE CAST(From_Node AS VARCHAR) = ?",
            [account_id],
        ).fetchone()[0]
        incoming_count = con.execute(
            f"SELECT COUNT(*) FROM {source} WHERE CAST(To_Node AS VARCHAR) = ?",
            [account_id],
        ).fetchone()[0]

        outgoing_amounts = con.execute(
            f"""
            SELECT "Payment Currency" AS Currency,
                   COUNT(*) AS Transactions,
                   SUM("Amount Paid") AS "Amount Paid"
            FROM {source}
            WHERE CAST(From_Node AS VARCHAR) = ?
            GROUP BY "Payment Currency"
            ORDER BY Transactions DESC
            """,
            [account_id],
        ).df()

        incoming_amounts = con.execute(
            f"""
            SELECT "Receiving Currency" AS Currency,
                   COUNT(*) AS Transactions,
                   SUM("Amount Received") AS "Amount Received"
            FROM {source}
            WHERE CAST(To_Node AS VARCHAR) = ?
            GROUP BY "Receiving Currency"
            ORDER BY Transactions DESC
            """,
            [account_id],
        ).df()

        history = con.execute(
            f"""
            SELECT *,
                CASE
                    WHEN CAST(From_Node AS VARCHAR) = ? THEN 'Outgoing'
                    ELSE 'Incoming'
                END AS Direction
            FROM {source}
            WHERE CAST(From_Node AS VARCHAR) = ?
               OR CAST(To_Node AS VARCHAR) = ?
            ORDER BY Timestamp DESC NULLS LAST
            LIMIT 2000
            """,
            [account_id, account_id, account_id],
        ).df()

        return (
            int(outgoing_count),
            int(incoming_count),
            outgoing_amounts,
            incoming_amounts,
            history,
        )
    finally:
        con.close()
