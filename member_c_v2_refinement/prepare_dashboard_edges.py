import pandas as pd
from pathlib import Path

source = "outputs/integration/ml_directed_edge_scores.parquet"
output = "outputs/dashboard/dashboard_edges.parquet"

print("Loading validated edge dataset...")
df = pd.read_parquet(source)

print("Checking required columns...")
required = [
    "From_Node",
    "To_Node",
    "transaction_count",
    "mean_ml_risk_score",
    "max_ml_risk_score"
]

assert list(df.columns) == required, "Unexpected edge columns!"
assert not df.isnull().any().any(), "Missing values detected!"
assert not df.duplicated(
    subset=["From_Node", "To_Node"]
).any(), "Duplicate directed edges detected!"

print("Saving dashboard edge dataset...")
Path("outputs/dashboard").mkdir(parents=True, exist_ok=True)

df.to_parquet(
    output,
    index=False,
    compression="snappy"
)

print("\nDASHBOARD EDGE DATASET CREATED")
print("=" * 50)
print("Rows:", len(df))
print("Columns:", len(df.columns))
print("Output:", output)
print(
    "Actual file size (MB):",
    round(Path(output).stat().st_size / (1024**2), 2)
)
print("Total transactions represented:", df["transaction_count"].sum())
print("Unique directed edges:", len(df))

print("\nFirst 5 records:")
print(df.head().to_string(index=False))

print("\nCompleted successfully.")
