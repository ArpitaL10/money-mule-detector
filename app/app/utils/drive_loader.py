import os
import tempfile
import time
from io import BytesIO
from pathlib import Path

import pandas as pd
import requests
import streamlit as st
from google.auth.transport.requests import AuthorizedSession, Request
from google.oauth2.credentials import Credentials


SCOPES = ["https://www.googleapis.com/auth/drive.readonly"]
DRIVE_MEDIA_URL = "https://www.googleapis.com/drive/v3/files/{file_id}?alt=media"
CHUNK_SIZE = 1024 * 1024


@st.cache_resource
def connect_to_drive():
    """Create a Google Drive OAuth session using Streamlit Cloud Secrets."""
    try:
        config = st.secrets["google_drive"]
        credentials = Credentials(
            token=None,
            refresh_token=config["refresh_token"],
            token_uri=config.get(
                "token_uri", "https://oauth2.googleapis.com/token"
            ),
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


def _validate_file_id(file_id: str) -> str:
    if not isinstance(file_id, str) or not file_id.strip():
        raise ValueError("A valid Google Drive file ID is required.")
    return file_id.strip()


def _download_drive_file(file_id: str) -> bytes:
    """Download a Drive file into memory. Used for the smaller CSV outputs."""
    file_id = _validate_file_id(file_id)
    credentials = connect_to_drive()
    url = DRIVE_MEDIA_URL.format(file_id=file_id)
    last_error = None

    for attempt in range(1, 4):
        session = AuthorizedSession(credentials)
        response = None
        buffer = BytesIO()

        try:
            response = session.get(
                url, stream=True, timeout=(20, 180)
            )
            response.raise_for_status()

            for chunk in response.iter_content(chunk_size=CHUNK_SIZE):
                if chunk:
                    buffer.write(chunk)

            if buffer.tell() == 0:
                raise RuntimeError(
                    f"Google Drive returned an empty file for ID {file_id}."
                )

            return buffer.getvalue()

        except requests.exceptions.HTTPError as exc:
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


def _download_drive_file_to_path(file_id: str, destination: str) -> None:
    """Stream a Drive file directly to disk instead of buffering it in RAM."""
    file_id = _validate_file_id(file_id)
    credentials = connect_to_drive()
    url = DRIVE_MEDIA_URL.format(file_id=file_id)
    last_error = None

    for attempt in range(1, 4):
        session = AuthorizedSession(credentials)
        response = None
        bytes_written = 0

        try:
            response = session.get(
                url, stream=True, timeout=(20, 180)
            )
            response.raise_for_status()

            with open(destination, "wb") as output:
                for chunk in response.iter_content(chunk_size=CHUNK_SIZE):
                    if chunk:
                        output.write(chunk)
                        bytes_written += len(chunk)

            if bytes_written == 0:
                raise RuntimeError(
                    f"Google Drive returned an empty file for ID {file_id}."
                )
            return

        except requests.exceptions.HTTPError as exc:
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

        # Remove a partial download before retrying.
        try:
            if os.path.exists(destination):
                os.remove(destination)
        except OSError:
            pass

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
    max_entries=1,
)
def load_drive_parquet(
    file_id: str,
    columns: tuple | None = None,
) -> pd.DataFrame:
    """Stream Parquet to temporary disk storage, then parse selected columns."""
    temporary_path = None

    try:
        with tempfile.NamedTemporaryFile(
            suffix=".parquet", delete=False
        ) as temporary_file:
            temporary_path = temporary_file.name

        _download_drive_file_to_path(file_id, temporary_path)

        return pd.read_parquet(
            Path(temporary_path),
            columns=list(columns) if columns else None,
        )

    except Exception as exc:
        if isinstance(exc, (RuntimeError, ValueError)):
            raise
        raise ValueError(
            f"Could not download or read Google Drive Parquet {file_id}: {exc}"
        ) from exc

    finally:
        if temporary_path and os.path.exists(temporary_path):
            try:
                os.remove(temporary_path)
            except OSError:
                pass
