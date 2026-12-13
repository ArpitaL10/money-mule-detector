
from pathlib import Path
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build

BASE_DIR = Path(__file__).resolve().parent
credentials = Credentials.from_authorized_user_file(
    str(BASE_DIR / "token.json"),
    ["https://www.googleapis.com/auth/drive.readonly"]
)

service = build("drive", "v3", credentials=credentials)

ROOT_ID = "1SpZMs8rEasoP6SlaGAOZpcq2JZNYzUxf"

result = service.files().list(
    q=f"'{ROOT_ID}' in parents and name = 'outputs' and trashed = false",
    fields="files(id, name)"
).execute()

outputs = result.get("files", [])

if not outputs:
    print("Outputs folder not found.")
else:
    outputs_id = outputs[0]["id"]

    result = service.files().list(
        q=f"'{outputs_id}' in parents and trashed = false",
        pageSize=1000,
        fields="files(id, name, mimeType, size)"
    ).execute()

    print("\nFILES DIRECTLY INSIDE OUTPUTS:\n")

    for item in result.get("files", []):
        print(
            item["name"],
            "|",
            item["mimeType"],
            "|",
            item.get("size", "folder")
        )
