import sys

sys.path.insert(0, "app/app")

from utils.drive_loader import load_drive_csv

files = {
    "transaction_model_comparison": "1Zhf8PomZmO4g8XZlwqt0WVetklo9qyCB",
    "transaction_model_operational_comparison": "1dbXGKTNrKl-HuUza-zQtrdGV0bxPOAcY",
}

for name, file_id in files.items():
    print(f"\n--- {name} ---")

    df = load_drive_csv(file_id)

    print("Rows:", len(df))
    print("Columns:", df.columns.tolist())
    print(df.head(3).to_string(index=False))