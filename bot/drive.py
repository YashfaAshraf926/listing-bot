"""Google Drive client for the bot (PRD 8.1), scope drive.file only.

* Folders and files are found by name inside their parent, so re-running
  updates files in place instead of making duplicates. The Blank Google
  Sheet therefore keeps its ID, and its /copy link (in the Thank You PDF)
  never changes.
* A sign-in that expires mid-run (Google Testing mode: every 7 days) opens
  the browser sign-in again and the request is retried once.
* Temporary Google errors are retried; other errors become DriveError with a
  plain-English message.
"""
from __future__ import annotations

import logging
import mimetypes
import socket
from pathlib import Path
from typing import Any, Callable

import httplib2
from google.auth.exceptions import RefreshError, TransportError
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from googleapiclient.http import MediaFileUpload

log = logging.getLogger(__name__)

FOLDER_MIME = "application/vnd.google-apps.folder"
SHEET_MIME = "application/vnd.google-apps.spreadsheet"
DOC_MIME = "application/vnd.google-apps.document"
SLIDES_MIME = "application/vnd.google-apps.presentation"
PPTX_MIME = "application/vnd.openxmlformats-officedocument.presentationml.presentation"
DOCX_MIME = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
XLSX_MIME = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
_RETRIES = 4                                       # for 429/5xx and dropped connections
_FILE_FIELDS = "id, name, mimeType, webViewLink"

# credentials_provider(force_new_sign_in) -> google credentials
CredentialsProvider = Callable[[bool], Any]


class DriveError(Exception):
    """A Drive request failed (clear message for the owner)."""


def escape_query(value: str) -> str:
    """Escape a value for a Drive search query string literal."""
    return value.replace("\\", "\\\\").replace("'", "\\'")


def sheet_copy_url(file_id: str) -> str:
    return f"https://docs.google.com/spreadsheets/d/{file_id}/copy"


def doc_copy_url(file_id: str) -> str:
    return f"https://docs.google.com/document/d/{file_id}/copy"


def slides_copy_url(file_id: str) -> str:
    return f"https://docs.google.com/presentation/d/{file_id}/copy"


def folder_url(folder_id: str) -> str:
    return f"https://drive.google.com/drive/folders/{folder_id}"


def source_mime(path: Path) -> str:
    if path.suffix.lower() == ".xlsx":
        return XLSX_MIME
    if path.suffix.lower() == ".docx":
        return DOCX_MIME
    if path.suffix.lower() == ".pptx":
        return PPTX_MIME
    return mimetypes.guess_type(path.name)[0] or "application/octet-stream"


class Drive:
    def __init__(self, credentials_provider: CredentialsProvider, *, service: Any = None):
        self._credentials_provider = credentials_provider
        self._service = service or self._build(force_new_sign_in=False)

    def _build(self, *, force_new_sign_in: bool) -> Any:
        credentials = self._credentials_provider(force_new_sign_in)
        return build("drive", "v3", credentials=credentials, cache_discovery=False)

    def _execute(self, make_request: Callable[[Any], Any], action: str) -> Any:
        """Run a request; on an expired sign-in, sign in again and retry once."""
        for attempt in (1, 2):
            try:
                return make_request(self._service).execute(num_retries=_RETRIES)
            except RefreshError:
                if attempt == 2:
                    raise DriveError(f"Google sign-in was refused while trying to {action}.") from None
                log.info("Google sign-in expired during the run; opening the sign-in page again.")
                self._service = self._build(force_new_sign_in=True)
            except HttpError as exc:
                raise DriveError(f"Google Drive could not {action} (HTTP {exc.status_code}): "
                                 f"{exc.reason or exc}") from exc
            except (TransportError, httplib2.HttpLib2Error, socket.error, TimeoutError) as exc:
                raise DriveError(f"Could not reach Google Drive to {action}. Check the internet connection "
                                 f"and run again. Details: {exc}") from exc
        raise AssertionError("unreachable")

    # --- lookups ---------------------------------------------------------------------
    def find(self, name: str, parent_id: str, mime: str | None = None) -> dict | None:
        query = f"name = '{escape_query(name)}' and '{escape_query(parent_id)}' in parents and trashed = false"
        if mime:
            query += f" and mimeType = '{mime}'"
        result = self._execute(lambda s: s.files().list(
            q=query, spaces="drive", orderBy="createdTime", pageSize=10,
            fields=f"files({_FILE_FIELDS})"), f"look for '{name}'")
        files = result.get("files", [])
        if len(files) > 1:
            log.warning("Drive has %d copies of '%s'; using the oldest.", len(files), name)
        return files[0] if files else None

    def list_files(self, parent_id: str) -> list[dict]:
        """Files (not folders) in a folder. With the drive.file scope these are only files this app made."""
        query = (f"'{escape_query(parent_id)}' in parents and trashed = false "
                 f"and mimeType != '{FOLDER_MIME}'")
        result = self._execute(lambda s: s.files().list(
            q=query, spaces="drive", pageSize=200, fields=f"files({_FILE_FIELDS})"), "list a folder")
        return result.get("files", [])

    def move(self, file_id: str, name: str, *, to_parent: str, from_parent: str, new_name: str | None = None) -> dict:
        """Move (and optionally rename) a file or folder. Its ID, sharing and links stay the same."""
        body = {"name": new_name} if new_name else {}
        result = self._execute(lambda s: s.files().update(
            fileId=file_id, addParents=to_parent, removeParents=from_parent, body=body, fields=_FILE_FIELDS),
            f"move '{name}'")
        log.info("Moved on Drive: %s%s", name, f" -> {new_name}" if new_name else "")
        return result

    def trash(self, file_id: str, name: str) -> None:
        """Move a file to the Drive trash (recoverable for 30 days)."""
        self._execute(lambda s: s.files().update(fileId=file_id, body={"trashed": True}, fields="id"),
                      f"move '{name}' to the trash")
        log.info("Moved to Drive trash: %s", name)

    def ensure_folder(self, name: str, parent_id: str = "root") -> str:
        existing = self.find(name, parent_id, FOLDER_MIME)
        if existing:
            return existing["id"]
        created = self._execute(lambda s: s.files().create(
            body={"name": name, "mimeType": FOLDER_MIME, "parents": [parent_id]}, fields="id"),
            f"create the folder '{name}'")
        log.info("Created Drive folder '%s'", name)
        return created["id"]

    # --- uploads ------------------------------------------------------------------------
    def upload(self, path: Path, parent_id: str, *, name: str | None = None,
               convert_to: str | None = None) -> dict:
        """Upload (or replace in place) a file; convert_to=SHEET_MIME makes a Google Sheet."""
        if not path.is_file():
            raise DriveError(f"File to upload not found: {path}")
        name = name or path.name
        target_mime = convert_to or source_mime(path)
        existing = self.find(name, parent_id, target_mime)
        media = MediaFileUpload(str(path), mimetype=source_mime(path), resumable=True)
        if existing:
            result = self._execute(lambda s: s.files().update(
                fileId=existing["id"], media_body=media, fields=_FILE_FIELDS), f"update '{name}'")
            log.info("Updated on Drive: %s", name)
        else:
            body = {"name": name, "parents": [parent_id]}
            if convert_to:
                body["mimeType"] = convert_to
            result = self._execute(lambda s: s.files().create(
                body=body, media_body=media, fields=_FILE_FIELDS), f"upload '{name}'")
            log.info("Uploaded to Drive: %s", name)
        if convert_to and result.get("mimeType") != convert_to:
            raise DriveError(f"'{name}' was not converted to a Google file (got {result.get('mimeType')}).")
        return result

    def export_pdf(self, file_id: str, name: str) -> bytes:
        """The Google file as Google itself prints it (PDF), to check the conversion."""
        return self._execute(lambda s: s.files().export_media(fileId=file_id, mimeType="application/pdf"),
                             f"export '{name}' as PDF")

    def export_text(self, file_id: str, name: str) -> str:
        """The Google file's text (plain text export): small even for a deck too large to export as PDF."""
        data = self._execute(lambda s: s.files().export_media(fileId=file_id, mimeType="text/plain"),
                             f"export '{name}' as text")
        return data.decode("utf-8", errors="replace")

    def share_anyone_with_link(self, file_id: str) -> None:
        """Anyone with the link: Viewer (added once, never duplicated). Never edit access."""
        permissions = self._execute(lambda s: s.permissions().list(
            fileId=file_id, fields="permissions(id, type, role)"), "read sharing settings").get("permissions", [])
        if any(p.get("type") == "anyone" and p.get("role") == "reader" for p in permissions):
            return
        self._execute(lambda s: s.permissions().create(
            fileId=file_id, body={"type": "anyone", "role": "reader"}, fields="id"), "share the sheet")
        log.info("Shared: anyone with the link can view")
