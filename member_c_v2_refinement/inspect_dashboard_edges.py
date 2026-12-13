import pandas as pd

file = "outputs/integration/ml_directed_edge_scores.parquet"

df = pd.read_parquet(file)

print("EDGE DATASET INSPECTION")
print("=" * 55)

print("\nShape:", df.shape)

print("\nColumns and data types:")
print(df.dtypes)

print("\nFirst 5 records:")
print(df.head().to_string(index=False))

print("\nMissing values:")
print(df.isnull().sum())

print("\nInspection complete.")
