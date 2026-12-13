import pandas as pd
import pyarrow.parquet as pq

path = "outputs/integration/ml_directed_edge_scores.parquet"

df = pd.read_parquet(path)

print("\nEDGE OUTPUT VALIDATION")
print("=" * 55)

print("Total directed edges:", len(df))

print("\nMissing values:")
print(df.isna().sum())

print("\nDuplicate directed pairs:")
print(df.duplicated(["From_Node", "To_Node"]).sum())

print("\nTotal aggregated transactions:")
print(df["transaction_count"].sum())

print("\nTransaction count statistics:")
print(df["transaction_count"].describe())

print("\nML risk statistics:")
print(df[["mean_ml_risk_score", "max_ml_risk_score"]].describe())

print("\nFirst 5 rows:")
print(df.head().to_string(index=False))

print("\nFile size (MB):",
      round(pq.ParquetFile(path).metadata.serialized_size / (1024**2), 2))

print("\nVALIDATION COMPLETE")
