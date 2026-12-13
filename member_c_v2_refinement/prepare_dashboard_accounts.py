import pandas as pd
from pathlib import Path

source = "account_ml_risk_scores_with_combined.parquet"
output = "outputs/dashboard/dashboard_accounts.parquet"

print("Loading account-level data...")
df = pd.read_parquet(source)

print("Sorting accounts by ML risk score...")
df = df.sort_values(
    by="ML_Account_Risk",
    ascending=False
).reset_index(drop=True)

Path("outputs/dashboard").mkdir(parents=True, exist_ok=True)

print("Saving dashboard dataset...")
df.to_parquet(output, index=False, compression="snappy")

print("\nDASHBOARD ACCOUNT DATASET CREATED")
print("=" * 50)
print("Rows:", len(df))
print("Columns:", len(df.columns))
print("Output:", output)
print("Actual file size (MB):",
      round(Path(output).stat().st_size / (1024**2), 2))

print("\nTop 10 highest-risk accounts:")
print(
    df[["Node_ID", "ML_Account_Risk"]]
    .head(10)
    .to_string(index=False)
)

print("\nMissing values preserved:")
print(df.isnull().sum())

print("\nCompleted successfully.")
