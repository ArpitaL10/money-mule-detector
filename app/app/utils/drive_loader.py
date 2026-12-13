
from io import BytesIO
from pathlib import Path
import sys

import pandas as pd
import streamlit as st

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseDownload


# Project root: money_mule/
PROJECT_ROOT = Path(__file__).resolve().parents[3]

# Member C V2 directory
MEMBER_C_DIR = PROJECT_ROOT / "member_c_v2_refinement"

if str(MEMBER_C_DIR) not in sys.path:
    sys.path.insert(0, str(MEMBER_C_DIR))


SCOPES = ["https://www.googleapis.com/auth/drive.readonly"]


@st.cache_resource
def connect_to_drive():
    """Authenticate with Google Drive using Streamlit Cloud Secrets."""

    try:
        config = st.secrets["google_drive"]

        credentials = Credentials(
            token=None,
            refresh_token=config["refresh_token"],
            token_uri=config["token_uri"],
            client_id=config["client_id"],
            client_secret=config["client_secret"],
            scopes=SCOPES,
        )

        credentials.refresh(Request())

        return build(
            "drive",
            "v3",
            credentials=credentials,
            cache_discovery=False,
        )

    except Exception as exc:
        raise RuntimeError(
            f"Google Drive authentication failed: {exc}"
        ) from exc


def _download_drive_file(file_id: str) -> bytes:
    """Download a Google Drive file."""

    if not file_id or not isinstance(file_id, str):
        raise ValueError("A valid Google Drive file ID is required.")

    service = connect_to_drive()

    request = service.files().get_media(fileId=file_id)

    buffer = BytesIO()

    downloader = MediaIoBaseDownload(
        buffer,
        request,
        chunksize=8 * 1024 * 1024,
    )

    done = False

    while not done:
        _, done = downloader.next_chunk()

    buffer.seek(0)

    return buffer.getvalue()


@st.cache_data(
    show_spinner="Downloading processed CSV from Google Drive...",
    max_entries=12,
)
def load_drive_csv(file_id: str) -> pd.DataFrame:
    """Load a processed CSV from Google Drive."""

    content = _download_drive_file(file_id)

    try:
        return pd.read_csv(BytesIO(content), low_memory=False)

    except Exception as exc:
        raise ValueError(
            f"Could not read Google Drive CSV {file_id}: {exc}"
        ) from exc


@st.cache_data(
    show_spinner="Downloading processed Parquet from Google Drive...",
    max_entries=8,
)
def load_drive_parquet(
    file_id: str,
    columns: tuple | None = None,
) -> pd.DataFrame:
    """Load a processed Parquet file from Google Drive."""

    content = _download_drive_file(file_id)

    try:
        return pd.read_parquet(
            BytesIO(content),
            columns=list(columns) if columns else None,
        )

    except Exception as exc:
        raise ValueError(
            f"Could not read Google Drive Parquet {file_id}: {exc}"
        ) from exc
