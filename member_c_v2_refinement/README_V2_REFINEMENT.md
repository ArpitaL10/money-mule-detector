
# Member C — Person 1
# V2 Final Refinement

## Objective

Address the four concerns raised during the V2
graph pipeline review.

The original V1 and V2 files remain unchanged.

## 1. Large Community Refinement

Communities above 100 accounts were selected for
hierarchical Louvain experiments.

Tested resolutions: 1.5, 2.0 and 3.0.

Random seed: 42.

A subdivision was selected only when it reduced
the largest community and retained at least 90%
of the parent community's internal directed edges.

Original component and parent community IDs
are preserved.

Communities that remain large are labelled as
suspicious communities rather than candidate rings.

Dashboard candidate rings contain 2–50 accounts
and at least one internal suspicious edge.

These thresholds are heuristic presentation rules,
not validated fraud classification thresholds.

### Refinement Results

Configuration  Community_Instances_Before  Largest_Before  Community_Instances_After  Largest_After  Largest_Community_Reduction_Percent
          24H                       54966           13416                      55396          13416                                  0.0
           7D                       93918           15454                      95815          15454                                  0.0
 Unrestricted                       10020           15666                      11410          15666                                  0.0

### Refined Edge Retention

Configuration  Suspicious_Edge_Memberships  Internal_Edges  Cross_Community_Edges  Unmatched_Edges  Internal_Edge_Retention_Percent
          24H                       273325          258987                  14338                0                            94.75
 Unrestricted                       114052          107985                   6067                0                            94.68
           7D                       629754          602921                  26833                0                            95.74

## 2. Date Coverage Investigation

The source dataset spans September 1–18, 2022.

All dates are included in the daily coverage report.

September 15–18 were independently investigated
using the original detection criteria.

Total absolute difference between original and
recomputed tail pattern counts: 0

Daily evidence end timestamps are exclusive.
A September 14 pattern can therefore end at
September 15 00:00:00.

### Date Investigation Results

Transaction_Date  Detected_Patterns  Total_Recomputed_Patterns  Total_Absolute_Difference
      2022-09-15                  0                          0                          0
      2022-09-16                  0                          0                          0
      2022-09-17                  0                          0                          0
      2022-09-18                  0                          0                          0

## 3. Gather-Scatter Attribution

Gather-Scatter requires at least two distinct
incoming sources and two distinct outgoing
destinations for a common account on the same day.

Only directed relationships incident to a qualifying
account on its qualifying date receive evidence
under this structural definition.

Incorrectly flagged daily relationships:
0

Missing qualifying daily relationships:
0

The attribution does not prove chronological
movement of the same funds.

A real account example and network visualizations
are included in the refinement outputs.

## 4. Overlapping Communities

Community instances are identified independently
by configuration, window and community ID.

SHA-256 signatures of sorted distinct account IDs
identify exact account-membership matches.

Distinct membership groups are not confirmed
criminal rings.

Partially overlapping groups are not merged.

Temporal graph edges are not unioned across windows.

### Community Overlap Results

Pipeline_Version      Configuration  Community_Instances  Distinct_Membership_Groups  Repeated_Exact_Membership_Instances  Account_Memberships  Exact_Membership_Deduplication_Percent
              V2                24H                54966                       30437                                24529               310469                                   44.63
              V2                 7D                93918                       23473                                70445               685126                                   75.01
              V2       Unrestricted                10020                       10020                                    0               114585                                    0.00
              V2 All_Configurations               158904                       35234                               123670              1110180                                   77.83
      V2_Refined                24H                55396                       30866                                24530               310469                                   44.28
      V2_Refined                 7D                95815                       25244                                70571               685126                                   73.65
      V2_Refined       Unrestricted                11410                       11410                                    0               114585                                    0.00
      V2_Refined All_Configurations               162621                       38027                               124594              1110180                                   76.62

## 5. Output Interpretation

The original V2 edge scores, node features and
pattern outputs remain unchanged.

The refined community files supplement the original
V2 ring outputs.

Original ring-level amount fields and incident
statistics retain their original parent-community
meaning and must not be treated as refined metrics.

The refined summary provides recalculated internal
and cross-community relationship counts and risk
statistics, but not refined financial aggregates.

No ML integration has been performed.

Ground-truth performance evaluation is reserved
for Person 2.

## 6. Review Status

Tail pattern differences: 0

Incorrect Gather-Scatter flags: 0

Missing Gather-Scatter flags: 0

Unmatched refined edges: 0

Review status:
Ready for team review

Final pipeline approval remains subject to
team review of the refinement results.
