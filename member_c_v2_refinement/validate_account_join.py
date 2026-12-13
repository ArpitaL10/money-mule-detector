import pandas as pd

edges_file = "outputs/integration/ml_directed_edge_scores.parquet"
accounts_file = "account_ml_risk_scores_with_combined.parquet"

print("Loading account IDs...")
accounts = pd.read_parquet(accounts_file, columns=["Node_ID"])
account_ids = set(accounts["Node_ID"].dropna())

print("Loading edge account IDs...")
edges = pd.read_parquet(
    edges_file,
    columns=["From_Node", "To_Node"]
)

from_ids = set(edges["From_Node"].dropna())
to_ids = set(edges["To_Node"].dropna())
edge_ids = from_ids | to_ids

print("\nACCOUNT-EDGE JOIN VALIDATION")
print("=" * 55)

print("Unique account IDs in account file:", len(account_ids))
print("Unique source accounts in edges:", len(from_ids))
print("Unique destination accounts in edges:", len(to_ids))
print("Unique accounts across edges:", len(edge_ids))

matched = edge_ids & account_ids
missing = edge_ids - account_ids

print("\nMatched accounts:", len(matched))
print("Unmatched accounts:", len(missing))

print(
    "Account ID coverage:",
    round(len(matched) / len(edge_ids) * 100, 4),
    "%"
)

print("\nFirst 10 unmatched IDs:")
print(list(missing)[:10])

print("\nJOIN VALIDATION COMPLETE")
