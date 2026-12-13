import pyarrow.parquet as pq
from pathlib import Path

files = [
    "ml_edge_scores.parquet",
    "account_ml_risk_scores.parquet",
    "account_ml_risk_scores_with_combined.parquet"
]

for filename in files:
    path = Path(filename)

    print("\n" + "=" * 75)
    print("FILE:", filename)
    print("=" * 75)

    if not path.exists():
        print("FILE NOT FOUND")
        continue

    parquet = pq.ParquetFile(path)
    metadata = parquet.metadata

    print("Rows:", metadata.num_rows)
    print("Columns:", metadata.num_columns)
    print("Row groups:", metadata.num_row_groups)
    print("\nCOLUMN NAMES AND TYPES:")

    for field in parquet.schema_arrow:
        print(f"  {field.name}: {field.type}")

    print("\nFIRST 5 ROWS:")
    for batch in parquet.iter_batches(batch_size=5):
        print(batch.to_pandas().to_string(index=False))
        break

print("\nINSPECTION COMPLETE")
