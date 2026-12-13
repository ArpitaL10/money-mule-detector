from pathlib import Path
from test_drive import connect_to_drive

service = connect_to_drive()

# Google Drive demo folder
DEMO_FOLDER_ID = "1IH9F9s8xDrw3IX4KDPQhQ08uh8XQIQD_"

# Save files in the main project's outputs/demo folder
PROJECT_ROOT = Path(__file__).resolve().parent.parent
DESTINATION = PROJECT_ROOT / "outputs" / "demo"

DESTINATION.mkdir(parents=True, exist_ok=True)

results = service.files().list(
    q=f"'{DEMO_FOLDER_ID}' in parents and trashed = false",
    pageSize=100,
    fields="files(id, name, mimeType)"
).execute()

files = results.get("files", [])

for file in files:
    file_name = file["name"]
    file_id = file["id"]

    destination_file = DESTINATION / file_name

    if destination_file.exists():
        print(f"Already exists, skipping: {file_name}")
        continue

    request = service.files().get_media(fileId=file_id)

    from googleapiclient.http import MediaIoBaseDownload
    import io

    with io.FileIO(destination_file, "wb") as output:
        downloader = MediaIoBaseDownload(output, request)

        done = False
        while not done:
            status, done = downloader.next_chunk()

    print(f"Downloaded: {file_name}")

print("\nDemo file download complete.")
print("Destination:", DESTINATION)