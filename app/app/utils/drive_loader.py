from io import BytesIO
import time

import pandas as pd
import requests
import streamlit as st
from google.auth.transport.requests import Request
from google.auth.transport.requests import AuthorizedSession
from google.oauth2.credentials import Credentials


SCOPES = ["https://www.googleapis.com/auth/drive.readonly"]
DRIVE_MEDIA_URL = "https://www.googleapis.com/drive/v3/files/{file_id}?alt=media"


@st.cache_resource
def connect_to_drive():
    """Create a Google Drive OAuth session using Streamlit Cloud Secrets."""
    try:
        config = st.secrets["google_drive"]
        credentials = Credentials(
            token=None,
            refresh_token=config["refresh_token"],
            token_uri=config.get("token_uri", "https://oauth2.googleapis.com/token"),
            client_id=config["client_id"],
            client_secret=config["client_secret"],
            scopes=SCOPES,
        )
        credentials.refresh(Request())
        return credentials
    except Exception as exc:
        raise RuntimeError(
            "Google Drive authentication failed. Check the [google_drive] "
            "secrets and confirm that the OAuth account can access the files."
        ) from exc


def _download_drive_file(file_id: str) -> bytes:
    """Stream a Drive file over an authorized HTTPS session with retries.

    This avoids googleapiclient's chunk downloader, which was producing an
    SSL RECORD_LAYER_FAILURE followed by a secondary NoneType.close error.
    """
    if not isinstance(file_id, str) or not file_id.strip():
        raise ValueError("A valid Google Drive file ID is required.")

    credentials = connect_to_drive()
    url = DRIVE_MEDIA_URL.format(file_id=file_id.strip())
    last_error = None

    # Recreate the HTTPS session on each attempt so a broken TLS connection
    # is not reused for the next attempt.
    for attempt in range(1, 4):
        session = AuthorizedSession(credentials)
        response = None
        buffer = BytesIO()

        try:
            response = session.get(
                url,
                stream=True,
                timeout=(20, 180),
            )
            response.raise_for_status()

            for chunk in response.iter_content(chunk_size=1024 * 1024):
                if chunk:
                    buffer.write(chunk)

            if buffer.tell() == 0:
                raise RuntimeError(
                    f"Google Drive returned an empty file for ID {file_id}."
                )

            buffer.seek(0)
            return buffer.getvalue()

        except requests.exceptions.HTTPError as exc:
            # Authentication/permission errors will not be fixed by retrying.
            status = getattr(exc.response, "status_code", None)
            if status not in (429, 500, 502, 503, 504):
                detail = ""
                if exc.response is not None:
                    try:
                        detail = exc.response.text[:500]
                    except Exception:
                        pass
                raise RuntimeError(
                    f"Google Drive rejected file {file_id} "
                    f"(HTTP {status}). Check file sharing permissions. {detail}"
                ) from exc
            last_error = exc

        except (requests.exceptions.RequestException, OSError) as exc:
            last_error = exc

        finally:
            if response is not None:
                response.close()
            session.close()
            buffer.close()

        if attempt < 3:
            time.sleep(2 ** attempt)

    raise RuntimeError(
        f"Could not download Google Drive file {file_id} after 3 attempts. "
        f"Last network error: {type(last_error).__name__}: {last_error}"
    ) from last_error


@st.cache_data(
    show_spinner="Downloading processed CSV from Google Drive...",
    max_entries=12,
)
def load_drive_csv(file_id: str) -> pd.DataFrame:
    """Download and parse a processed CSV; cache the result by file ID."""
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
    """Download and parse a processed Parquet file; cache by file ID/columns."""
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
