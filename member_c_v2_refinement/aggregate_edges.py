from pathlib import Path
import sqlite3
import pandas as pd
import pyarrow.parquet as pq

SOURCE = Path("ml_edge_scores.parquet")
OUTPUT_DIR = Path("outputs/integration")
OUTPUT = OUTPUT_DIR / "ml_directed_edge_scores.parquet"
DB = OUTPUT_DIR / "edge_aggregation_temp.db"

BATCH_SIZE = 50000

if not SOURCE.exists():
    raise FileNotFoundError(SOURCE)

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

if DB.exists():
    DB.unlink()

con = sqlite3.connect(DB)

con.execute("""
CREATE TABLE edges (
    from_node TEXT NOT NULL,
    to_node TEXT NOT NULL,
    transaction_count INTEGER NOT NULL,
    risk_sum REAL NOT NULL,
    max_ml_risk_score REAL NOT NULL,
    PRIMARY KEY (from_node, to_node)
)
""")

parquet = pq.ParquetFile(SOURCE)

total_rows = 0
skipped_rows = 0

print("Starting directed-edge aggregation...")
print("Input rows:", parquet.metadata.num_rows)

for batch_number, batch in enumerate(
    parquet.iter_batches(
        batch_size=BATCH_SIZE,
        columns=["From_Node", "To_Node", "ML_Risk_Score"]
    ),
    start=1
):
    df = batch.to_pandas()

    valid = df.dropna(
        subset=["From_Node", "To_Node", "ML_Risk_Score"]
    )

    skipped_rows += len(df) - len(valid)

    grouped = valid.groupby(
        ["From_Node", "To_Node"],
        sort=False
    )["ML_Risk_Score"].agg(
        transaction_count="count",
        risk_sum="sum",
        max_ml_risk_score="max"
    ).reset_index()

    records = [
        (
            str(row.From_Node),
            str(row.To_Node),
            int(row.transaction_count),
            float(row.risk_sum),
            float(row.max_ml_risk_score)
        )
        for row in grouped.itertuples(index=False)
    ]

    con.executemany("""
        INSERT INTO edges (
            from_node, to_node, transaction_count,
            risk_sum, max_ml_risk_score
        )
        VALUES (?, ?, ?, ?, ?)
        ON CONFLICT(from_node, to_node)
        DO UPDATE SET
            transaction_count =
                edges.transaction_count + excluded.transaction_count,
            risk_sum = edges.risk_sum + excluded.risk_sum,
            max_ml_risk_score =
                MAX(edges.max_ml_risk_score, excluded.max_ml_risk_score)
    """, records)

    con.commit()

    total_rows += len(df)

    print(
        f"Processed batch {batch_number}: "
        f"{total_rows:,} transactions"
    )

print("\nWriting final Parquet output...")

result = pd.read_sql_query("""
    SELECT
        from_node AS From_Node,
        to_node AS To_Node,
        transaction_count,
        risk_sum / transaction_count AS mean_ml_risk_score,
        max_ml_risk_score
    FROM edges
    ORDER BY from_node, to_node
""", con)

result.to_parquet(OUTPUT, index=False)

edge_count = len(result)

con.close()

print("\nAGGREGATION COMPLETE")
print("Transactions processed:", f"{total_rows:,}")
print("Rows skipped due to missing required values:", skipped_rows)
print("Unique directed edges:", f"{edge_count:,}")
print("Output:", OUTPUT)
print("\nFirst 5 aggregated edges:")
print(result.head().to_string(index=False))
