import pandas as pd
import numpy as np

file = "account_ml_risk_scores_with_combined.parquet"

print("Reading account-level file...")
df = pd.read_parquet(file)

print("\nChecking duplicate account IDs...")
print("Duplicate Node_ID:", df["Node_ID"].duplicated().sum())

print("\nChecking missing values:")
print(df.isna().sum())

print("\nValidating combined account risk...")
expected = df[
    ["max_outgoing_risk", "max_incoming_risk"]
].max(axis=1, skipna=True)

actual = df["ML_Account_Risk"]

matches = np.isclose(
    expected,
    actual,
    rtol=1e-5,
    atol=1e-8,
    equal_nan=True
)

print("Matching scores:", int(matches.sum()))
print("Mismatched scores:", int((~matches).sum()))

print("\nCombined risk score statistics:")
print(actual.describe())

print("\nVALIDATION COMPLETE")
