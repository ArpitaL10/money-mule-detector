
from pathlib import Path
import pandas as pd

SOURCE = Path("member_c_v2_refinement")
OUTPUT = Path("outputs/dashboard/v2")

OUTPUT.mkdir(parents=True, exist_ok=True)

print("Preparing refined V2 dashboard datasets...")


# -------------------------------------------------
# 1. Candidate ring metadata
# -------------------------------------------------

print("\nReading candidate ring metadata...")

candidates = pd.read_csv(
    SOURCE / "dashboard_candidate_rings.csv"
)

candidates["Dashboard_Eligible_Flag"] = pd.to_numeric(
    candidates["Dashboard_Eligible_Flag"],
    errors="coerce"
)

candidates = candidates[
    candidates["Dashboard_Eligible_Flag"] == 1
].copy()

candidate_columns = [
    "Configuration",
    "Window_ID",
    "Refined_Community_ID",
    "Parent_Community_ID",
    "Account_Count",
    "Window_Start",
    "Window_End",
    "Internal_Suspicious_Edges",
    "Average_Suspiciousness_Score",
    "Maximum_Suspiciousness_Score",
    "Critical_Edges",
    "High_Risk_Edges",
    "Medium_Risk_Edges",
    "Cross_Community_Out_Edges",
    "Cross_Community_In_Edges",
    "Dashboard_Display_Type",
    "Membership_Signature",
    "Unique_Membership_Group_ID",
    "Repeated_Membership_Flag",
    "Cross_Configuration_Flag",
]

candidates = candidates[candidate_columns]

candidates.to_parquet(
    OUTPUT / "dashboard_candidate_rings.parquet",
    index=False
)

print("Eligible candidate records:", len(candidates))


# -------------------------------------------------
# 2. Candidate ring account memberships
# -------------------------------------------------

print("\nReading refined account memberships...")

candidate_ids = set(candidates["Refined_Community_ID"].dropna())

membership_columns = [
    "Node_ID",
    "Ring_ID",
    "Refined_Community_ID",
    "Configuration",
    "Window_ID",
    "Window_Start",
    "Window_End",
    "Refined_Community_Size",
    "Internal_Suspicious_Edge_Count",
    "Internal_Average_Incident_Score",
    "Internal_Maximum_Incident_Score",
]

memberships = pd.read_csv(
    SOURCE / "ring_groups_refined.csv",
    usecols=membership_columns
)

memberships = memberships[
    memberships["Refined_Community_ID"].isin(candidate_ids)
].copy()

memberships.to_parquet(
    OUTPUT / "dashboard_candidate_memberships.parquet",
    index=False
)

print("Candidate membership records:", len(memberships))


# -------------------------------------------------
# 3. Edges belonging to candidate communities
# -------------------------------------------------

print("\nReading refined edge assignments in chunks...")

candidate_edges = []

edge_columns = [
    "Configuration",
    "Window_ID",
    "From_Node",
    "To_Node",
    "Suspiciousness_Score",
    "Risk_Level",
    "Source_Refined_Community_ID",
    "Destination_Refined_Community_ID",
    "Refined_Edge_Type",
]

for chunk in pd.read_csv(
    SOURCE / "refined_edge_assignments.csv",
    usecols=edge_columns,
    chunksize=250_000
):
    source_match = chunk["Source_Refined_Community_ID"].isin(candidate_ids)
    destination_match = chunk["Destination_Refined_Community_ID"].isin(candidate_ids)

    selected = chunk[source_match | destination_match].copy()

    if not selected.empty:
        candidate_edges.append(selected)

    print("Processed edge chunk:", len(chunk))


if candidate_edges:
    edges = pd.concat(candidate_edges, ignore_index=True)
else:
    edges = pd.DataFrame(columns=edge_columns)

edges.to_parquet(
    OUTPUT / "dashboard_candidate_edges.parquet",
    index=False
)

print("Candidate-related edge records:", len(edges))


# -------------------------------------------------
# 4. Final summary
# -------------------------------------------------

print("\nPREPARATION COMPLETE")

for file in OUTPUT.glob("*.parquet"):
    size_mb = file.stat().st_size / (1024 * 1024)
    print(f"{file.name}: {size_mb:.2f} MB")

print("\nOriginal refinement CSV files were not modified.")
