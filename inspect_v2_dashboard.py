
from pathlib import Path
import pandas as pd

folder = Path("outputs/dashboard/v2")

files = {
    "Candidate rings": "dashboard_candidate_rings.parquet",
    "Candidate memberships": "dashboard_candidate_memberships.parquet",
    "Candidate edges": "dashboard_candidate_edges.parquet",
}

for label, filename in files.items():
    path = folder / filename
    df = pd.read_parquet(path)

    print(f"\n{'=' * 60}")
    print(label)
    print("Shape:", df.shape)
    print("Columns:", df.columns.tolist())
    print("\nFirst 2 rows:")
    print(df.head(2).to_string(index=False))

print("\nInspection complete.")
