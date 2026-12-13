
import sys

sys.path.insert(0, "member_c_v2_refinement")

from test_drive import connect_to_drive

service = connect_to_drive()

outputs_id = "1g48ODjszbg3sPc6hNmBgiBYv938XdSC-"

folders = service.files().list(
    q=f"name = 'metrics' and '{outputs_id}' in parents and trashed = false",
    fields="files(id, name)",
).execute()

for folder in folders.get("files", []):
    print("\nMetrics folder:", folder["id"])

    results = service.files().list(
        q=f"'{folder['id']}' in parents and trashed = false",
        pageSize=100,
        fields="files(id, name, size, mimeType)",
    ).execute()

    for item in results.get("files", []):
        print(item)
