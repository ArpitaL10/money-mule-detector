
from pathlib import Path

from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build

# Read-only access to Google Drive
SCOPES = ["https://www.googleapis.com/auth/drive.readonly"]

BASE_DIR = Path(__file__).resolve().parent.parent
CREDENTIALS_FILE = BASE_DIR / "credentials.json"
TOKEN_FILE = BASE_DIR / "token.json"


def connect_to_drive():
    credentials = None

    if TOKEN_FILE.exists():
        credentials = Credentials.from_authorized_user_file(
            str(TOKEN_FILE), SCOPES
        )

    if credentials and credentials.expired and credentials.refresh_token:
        credentials.refresh(Request())

    if not credentials or not credentials.valid:
        flow = InstalledAppFlow.from_client_secrets_file(
            str(CREDENTIALS_FILE), SCOPES
        )
        credentials = flow.run_local_server(port=0)

        TOKEN_FILE.write_text(credentials.to_json())

    return build("drive", "v3", credentials=credentials)


def main():
    if not CREDENTIALS_FILE.exists():
        print("ERROR: credentials.json was not found.")
        return

    print("Connecting to Google Drive...")

    service = connect_to_drive()

    print("\nSearching for Money_Mule_Detector folder...")

    results = service.files().list(
        q="name = 'Money_Mule_Detector' and mimeType = 'application/vnd.google-apps.folder' and trashed = false",
        pageSize=20,
        fields="files(id, name, mimeType)"
    ).execute()

    folders = results.get("files", [])

    if not folders:
        print("Folder not found. Check its exact name in Google Drive.")
        return

    for folder in folders:
        print(f"\nFound folder: {folder['name']}")
        print("Folder ID:", folder["id"])

        children = service.files().list(
            q=f"'{folder['id']}' in parents and trashed = false",
            pageSize=100,
            fields="files(id, name, mimeType)"
        ).execute()

        print("\nFiles and folders inside:")
        for item in children.get("files", []):
            print("-", item["name"], "|", item["mimeType"])

    print("\nGoogle Drive connection successful!")


if __name__ == "__main__":
    main()
