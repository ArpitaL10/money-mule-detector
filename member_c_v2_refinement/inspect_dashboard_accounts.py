import pandas as pd

file = "account_ml_risk_scores_with_combined.parquet"

df = pd.read_parquet(file)

print("ACCOUNT DATASET INSPECTION")
print("=" * 55)

print("\nShape:", df.shape)

print("\nColumns and data types:")
print(df.dtypes)

print("\nFirst 5 records:")
print(df.head().to_string(index=False))

print("\nRisk score summary:")
print(df["ML_Account_Risk"].describe())

print("\nMissing values:")
print(df.isnull().sum())

print("\nInspection complete.")
