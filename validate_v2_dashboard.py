
import pandas as pd
from pathlib import Path

folder = Path("outputs/dashboard/v2")

rings = pd.read_parquet(folder / "dashboard_candidate_rings.parquet")
memberships = pd.read_parquet(folder / "dashboard_candidate_memberships.parquet")
edges = pd.read_parquet(folder / "dashboard_candidate_edges.parquet")

candidate_ids = set(rings["Refined_Community_ID"].dropna())

# 1. Check membership-to-ring matching
membership_ids = set(memberships["Refined_Community_ID"].dropna())
matched_memberships = memberships["Refined_Community_ID"].isin(candidate_ids).sum()

# 2. Check edge-to-ring matching
source_matches = edges["Source_Refined_Community_ID"].isin(candidate_ids)
destination_matches = edges["Destination_Refined_Community_ID"].isin(candidate_ids)

edge_matches = source_matches | destination_matches

# 3. Check edge classifications
edge_types = edges["Refined_Edge_Type"].value_counts(dropna=False)

# 4. Check missing IDs
print("\nV2 DASHBOARD VALIDATION")
print("=" * 50)

print("Candidate ring IDs:", len(candidate_ids))
print(
    "Duplicate candidate ring IDs:",
    rings["Refined_Community_ID"].duplicated().sum()
)

print("\nMEMBERSHIP VALIDATION")
print("Total membership rows:", len(memberships))
print("Matched membership rows:", matched_memberships)
print("Unmatched membership rows:", len(memberships) - matched_memberships)

print("\nEDGE VALIDATION")
print("Total candidate-related edges:", len(edges))
print("Edges matching candidate ring IDs:", edge_matches.sum())
print("Edges without a candidate ring match:", (~edge_matches).sum())

print("\nEDGE TYPES")
print(edge_types.to_string())

print("\nMISSING VALUES")
print("Missing membership community IDs:",
      memberships["Refined_Community_ID"].isna().sum())
print("Missing edge source community IDs:",
      edges["Source_Refined_Community_ID"].isna().sum())
print("Missing edge destination community IDs:",
      edges["Destination_Refined_Community_ID"].isna().sum())

print("\nVALIDATION COMPLETE")
