"""Google sign-in for the Drive stage (OAuth, scope drive.file only).

The bot never sees the owner's password: Google's own sign-in page opens in
the browser and returns a token, stored in .secrets/google_token.json (never
committed). With the app in Google's "Testing" mode, that token expires after
7 days; when that happens the browser sign-in simply opens again.

    python -m bot.auth_google        # sign in once (or again after expiry)
"""
from __future__ import annotations

import datetime as dt

import logging
import os
import sys
from pathlib import Path

from google.auth.exceptions import RefreshError, TransportError
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow

from bot.config import PROJECT_ROOT, load_config

log = logging.getLogger(__name__)

SCOPES = ["https://www.googleapis.com/auth/drive.file"]     # only files the bot creates
TOKEN_PATH = PROJECT_ROOT / ".secrets" / "google_token.json"
TOKEN_DATE_PATH = PROJECT_ROOT / ".secrets" / "google_token_date.txt"   # date of the last browser sign-in
TOKEN_LIFETIME_DAYS, WARN_AFTER_DAYS = 7, 6          # Google Testing mode: sign-ins last 7 days
SIGN_IN_TIMEOUT_S = 300

_SIGN_IN_MESSAGE = (
    "\nGoogle sign-in needed{reason}.\n"
    "A Google page is opening in your browser:\n"
    "  1. Choose your Google account.\n"
    "  2. If it says 'Google hasn't verified this app', click Advanced, then 'Go to <your app name>'.\n"
    "  3. Click Continue / Allow (the bot can only see files it creates).\n"
    "If no page opens, copy this address into your browser:\n{{url}}\n"
)
_SUCCESS_PAGE = "Listing Bot is signed in to Google Drive. You can close this tab."


class GoogleAuthError(Exception):
    """Sign-in could not be completed (clear message for the owner)."""


def client_secret_path() -> Path:
    """credentials.json location from GOOGLE_CLIENT_SECRET_FILE (relative to the project)."""
    value = os.environ.get("GOOGLE_CLIENT_SECRET_FILE", "").strip() or "credentials.json"
    path = Path(value)
    return path if path.is_absolute() else PROJECT_ROOT / path


def _load_token(token_path: Path) -> Credentials | None:
    if not token_path.is_file():
        return None
    try:
        return Credentials.from_authorized_user_file(str(token_path), SCOPES)
    except (ValueError, OSError) as exc:
        log.warning("Saved Google sign-in is unreadable (%s); signing in again.", exc)
        token_path.unlink(missing_ok=True)
        return None


def _save_token(credentials: Credentials, token_path: Path) -> None:
    token_path.parent.mkdir(parents=True, exist_ok=True)
    token_path.write_text(credentials.to_json(), encoding="utf-8")
    try:
        os.chmod(token_path, 0o600)                 # best effort; Windows keeps the user's ACL
    except OSError:
        pass


def _check_scopes(credentials: Credentials) -> None:
    granted = set(credentials.scopes or SCOPES)
    if not set(SCOPES) <= granted:
        raise GoogleAuthError("Google did not grant Drive access. Run the sign-in again and click Allow.")


def sign_in(reason: str = "", *, secret_path: Path | None = None, token_path: Path = TOKEN_PATH,
            open_browser: bool = True) -> Credentials:
    """Open Google's sign-in page in the browser and store the resulting token."""
    secret_path = secret_path or client_secret_path()
    if not secret_path.is_file():
        raise GoogleAuthError(
            f"Google key file not found: {secret_path}. Download the Desktop OAuth client JSON from "
            "Google Cloud (Clients > Download JSON), rename it to credentials.json and put it in the bot folder."
        )
    try:
        flow = InstalledAppFlow.from_client_secrets_file(str(secret_path), SCOPES)
        credentials = flow.run_local_server(
            port=0, open_browser=open_browser, timeout_seconds=SIGN_IN_TIMEOUT_S,
            authorization_prompt_message=_SIGN_IN_MESSAGE.format(reason=f" ({reason})" if reason else ""),
            success_message=_SUCCESS_PAGE,
        )
    except ValueError as exc:                       # malformed credentials.json
        raise GoogleAuthError(f"credentials.json is not a valid Desktop OAuth key: {exc}") from exc
    except Exception as exc:  # noqa: BLE001 - browser closed, access denied, timeout: all owner-fixable
        raise GoogleAuthError(
            "Google sign-in was not completed (the page was closed, access was denied, or it took longer "
            f"than {SIGN_IN_TIMEOUT_S // 60} minutes). Run the command again and click Allow. Details: {exc}"
        ) from exc
    _check_scopes(credentials)
    _save_token(credentials, token_path)
    if token_path == TOKEN_PATH:
        TOKEN_DATE_PATH.write_text(dt.date.today().isoformat(), encoding="utf-8")
    log.info("Signed in to Google Drive.")
    return credentials


def token_age_days(today: dt.date | None = None, date_path: Path = TOKEN_DATE_PATH) -> int | None:
    """Days since the last browser sign-in (None if never recorded)."""
    if not date_path.is_file():
        return None
    try:
        signed = dt.date.fromisoformat(date_path.read_text(encoding="utf-8").strip())
    except ValueError:
        return None
    return ((today or dt.date.today()) - signed).days


def login_due(today: dt.date | None = None, date_path: Path = TOKEN_DATE_PATH,
              token_path: Path = TOKEN_PATH) -> bool:
    """True from day 6 after the last sign-in, or when there is no token at all."""
    age = token_age_days(today, date_path)
    return not token_path.is_file() or age is None or age >= WARN_AFTER_DAYS


def get_credentials(*, interactive: bool = True, token_path: Path = TOKEN_PATH,
                    secret_path: Path | None = None) -> Credentials:
    """Valid credentials: saved token, refreshed if needed, else a new browser sign-in."""
    credentials = _load_token(token_path)
    reason = "first time"
    if credentials and credentials.valid:
        _check_scopes(credentials)
        return credentials
    if credentials and credentials.expired and credentials.refresh_token:
        try:
            credentials.refresh(Request())
            _save_token(credentials, token_path)
            _check_scopes(credentials)
            return credentials
        except RefreshError:
            # Normal for apps in Google's Testing mode: sign-ins last 7 days
            log.info("Google sign-in expired or was removed; a new sign-in is needed.")
            token_path.unlink(missing_ok=True)
            reason = "your previous sign-in expired, which Google does every 7 days in Testing mode"
        except TransportError as exc:
            raise GoogleAuthError(f"Could not reach Google to renew the sign-in. Check the internet "
                                  f"connection and run again. Details: {exc}") from exc
    elif credentials:
        reason = "your previous sign-in can no longer be renewed"
    if not interactive:
        raise GoogleAuthError("Google sign-in needed. Run: python -m bot.auth_google")
    return sign_in(reason, secret_path=secret_path, token_path=token_path)


def main(argv: list[str] | None = None) -> int:
    """`python -m bot.auth_google [--force]`; --force always opens a fresh sign-in (restarts the 7 days)."""
    from bot.logging_setup import setup_logging
    config = load_config()
    setup_logging(config.resolve(config.paths.logs_dir))
    force = "--force" in (sys.argv[1:] if argv is None else argv)
    try:
        sign_in("Drive Login") if force else get_credentials()
    except GoogleAuthError as exc:
        log.error("Stopped: %s", exc)
        return 2
    log.info("Done: the bot can now use your Google Drive (only the files it creates).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
