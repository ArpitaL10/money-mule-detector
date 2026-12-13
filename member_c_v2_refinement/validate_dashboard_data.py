import pandas as pd
from pathlib import Path

accounts_file = "outputs/dashboard/dashboard_accounts.parquet"
edges_file = "outputs/dashboard/dashboard_edges.parquet"

print("LOADING DASHBOARD DATASETS")
print("=" * 55)

accounts = pd.read_parquet(accounts_file)
edges = pd.read_parquet(edges_file)

print("Accounts:", accounts.shape)
print("Edges:", edges.shape)

account_ids = set(accounts["Node_ID"])
edge_ids = set(edges["From_Node"]) | set(edges["To_Node"])

matched = account_ids & edge_ids
unmatched = edge_ids - account_ids

print("\nACCOUNT-EDGE JOIN CHECK")
print("Matched IDs:", len(matched))
print("Unmatched edge IDs:", len(unmatched))
print("Coverage:", round(len(matched) / len(edge_ids) * 100, 4), "%")

print("\nDATA INTEGRITY CHECK")
print("Duplicate account IDs:", accounts["Node_ID"].duplicated().sum())
print("Duplicate directed edges:", edges.duplicated(
    subset=["From_Node", "To_Node"]
).sum())
print("Missing account risk scores:", accounts["ML_Account_Risk"].isna().sum())
print("Missing edge values:", edges.isna().sum().sum())
print("Transactions represented:", edges["transaction_count"].sum())

print("\nFILE SIZES")
for filename in [accounts_file, edges_file]:
    size = Path(filename).stat().st_size / (1024**2)
    print(f"{filename}: {size:.2f} MB")

print("\nVALIDATION COMPLETE")
