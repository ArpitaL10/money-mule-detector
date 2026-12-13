
import csv
from pathlib import Path

FOLDER = Path("member_c_v2_refinement")

FILES = [
    "dashboard_candidate_rings.csv",
    "dashboard_community_summary.csv",
    "dashboard_suspicious_communities.csv",
    "ring_groups_refined.csv",
    "ring_summary_refined.csv",
    "refined_edge_assignments.csv",
    "distinct_membership_groups.csv",
    "community_overlap_summary.csv",
    "community_classification_summary.csv",
    "gather_scatter_attribution_report.csv",
    "daily_detection_coverage.csv",
    "refined_edge_retention.csv",
]


for filename in FILES:
    path = FOLDER / filename

    print("\n" + "=" * 75)
    print("FILE:", filename)

    if not path.exists():
        print("NOT FOUND")
        continue

    print(f"Size: {path.stat().st_size / (1024 * 1024):.2f} MB")

    with path.open(
        "r",
        encoding="utf-8-sig",
        newline=""
    ) as file:
        reader = csv.reader(file)

        header = next(reader, [])
        print("\nCOLUMNS:")
        print(header)

        print("\nFIRST 2 ROWS:")
        for i, row in enumerate(reader):
            print(row)
            if i == 1:
                break
