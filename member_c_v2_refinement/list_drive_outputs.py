from test_drive import connect_to_drive

service = connect_to_drive()

outputs_folder_id = "1g48ODjszbg3sPc6hNmBgiBYv938XdSC-"

results = service.files().list(
    q=f"name = 'demo' and '{outputs_folder_id}' in parents and trashed = false",
    pageSize=20,
    fields="files(id, name, mimeType)"
).execute()

folders = results.get("files", [])

for folder in folders:
    print("\nDemo folder ID:", folder["id"])

    children = service.files().list(
        q=f"'{folder['id']}' in parents and trashed = false",
        pageSize=100,
        fields="files(id, name, size, mimeType)"
    ).execute()

    print("\nFiles inside demo:")
    for item in children.get("files", []):
        print(
            "-", item["name"],
            "| Size:", item.get("size", "N/A"),
            "| Type:", item["mimeType"],
            "| ID:", item["id"]
        )