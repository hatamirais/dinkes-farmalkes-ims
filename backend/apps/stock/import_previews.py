"""File-backed staging for opening-balance CSV previews.

The decoded CSV used to live in the database-backed session. Previews are now
stored as private files named after a random token. The session only keeps small
metadata so the confirm step can find, authorize and expire the file:

    {token: {"created_at": <epoch seconds>, "user_id": <pk>,
             "filename": <sanitized upload name>, "sha256": <hex digest>}}

No database table or migration is involved. Files live under
``PRIVATE_MEDIA_ROOT/import_previews/opening_balance/`` and are removed on
confirm, cancel, expiry, or by the ``cleanup_import_previews`` command.
"""

import hashlib
import logging
import os
import re
import secrets
import time
import unicodedata
from pathlib import Path

from django.conf import settings

logger = logging.getLogger(__name__)

PREVIEW_SESSION_KEY = "stock_opening_balance_import_preview_csv"
PREVIEW_MAX_PER_SESSION = 5
PREVIEW_TTL_SECONDS = 30 * 60
PREVIEW_SUBDIRECTORY = Path("import_previews") / "opening_balance"
PREVIEW_FILE_SUFFIX = ".csv"
# secrets.token_urlsafe(24) always yields 32 characters from this alphabet.
PREVIEW_TOKEN_LENGTH = 32
PREVIEW_TOKEN_PATTERN = re.compile(r"\A[A-Za-z0-9_-]{%d}\Z" % PREVIEW_TOKEN_LENGTH)
PREVIEW_FILENAME_MAX_LENGTH = 100


def _now():
    return time.time()


def preview_directory(create=False):
    """Return the resolved private directory that holds preview files."""
    base = Path(settings.PRIVATE_MEDIA_ROOT) / PREVIEW_SUBDIRECTORY
    if create:
        base.mkdir(parents=True, exist_ok=True, mode=0o700)
    return base.resolve()


def is_valid_token(token):
    return isinstance(token, str) and bool(PREVIEW_TOKEN_PATTERN.match(token))


def preview_path(token):
    """Return the file path for a token, or None if the token is unsafe.

    The token must match the fixed charset and length, and the resolved path
    must be a direct child of the preview directory.
    """
    if not is_valid_token(token):
        return None
    base = preview_directory()
    candidate = (base / f"{token}{PREVIEW_FILE_SUFFIX}").resolve()
    if candidate.parent != base:
        return None
    return candidate


def _delete_file(token):
    path = preview_path(token)
    if path is None:
        return
    try:
        path.unlink()
    except FileNotFoundError:
        pass
    except OSError:
        logger.warning("Could not delete opening balance import preview file.", exc_info=True)


def _sanitize_filename(name):
    name = unicodedata.normalize("NFC", os.path.basename(str(name or "")))
    name = "".join(ch for ch in name if ch.isprintable()).strip()
    return name[:PREVIEW_FILENAME_MAX_LENGTH]


def _entries(session):
    entries = session.get(PREVIEW_SESSION_KEY)
    return entries if isinstance(entries, dict) else {}


def _save_entries(session, entries):
    if entries:
        session[PREVIEW_SESSION_KEY] = entries
    else:
        session.pop(PREVIEW_SESSION_KEY, None)
    session.modified = True


def _is_expired(entry, now):
    try:
        return now - float(entry["created_at"]) > PREVIEW_TTL_SECONDS
    except (KeyError, TypeError, ValueError):
        return True


def purge_expired(session, now=None):
    """Delete expired preview files referenced by this session."""
    now = _now() if now is None else now
    entries = _entries(session)
    kept = {}
    for token, entry in entries.items():
        if isinstance(entry, dict) and not _is_expired(entry, now):
            kept[token] = entry
        else:
            _delete_file(token)
    if kept != entries:
        _save_entries(session, kept)
    return kept


def store_preview(session, user, decoded, filename=""):
    """Write the decoded CSV to a private file and register it in the session."""
    entries = purge_expired(session)
    payload = decoded.encode("utf-8")
    token = secrets.token_urlsafe(24)
    directory = preview_directory(create=True)
    path = directory / f"{token}{PREVIEW_FILE_SUFFIX}"
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "wb") as handle:
        handle.write(payload)
    entries[token] = {
        "created_at": _now(),
        "user_id": user.pk,
        "filename": _sanitize_filename(filename),
        "sha256": hashlib.sha256(payload).hexdigest(),
    }
    while len(entries) > PREVIEW_MAX_PER_SESSION:
        oldest = next(iter(entries))
        entries.pop(oldest)
        _delete_file(oldest)
    _save_entries(session, entries)
    return token


def _owned_preview_entry(session, user, token):
    if not is_valid_token(token):
        return None
    entry = _entries(session).get(token)
    if isinstance(entry, dict) and entry.get("user_id") == user.pk:
        return entry
    return None


def load_preview(session, user, token):
    """Return the decoded CSV for a token owned by ``user``, or None.

    Unknown, malformed, foreign, expired, missing, or tampered previews all
    return None. Expired or corrupt entries are discarded as a side effect.
    """
    entry = _owned_preview_entry(session, user, token)
    if entry is None:
        return None
    if _is_expired(entry, _now()):
        discard_preview(session, user, token)
        return None
    path = preview_path(token)
    if path is None:
        return None
    try:
        payload = path.read_bytes()
    except OSError:
        discard_preview(session, user, token)
        return None
    if hashlib.sha256(payload).hexdigest() != entry.get("sha256"):
        logger.warning("Opening balance import preview failed its integrity check.")
        discard_preview(session, user, token)
        return None
    try:
        return payload.decode("utf-8")
    except UnicodeDecodeError:
        discard_preview(session, user, token)
        return None


def discard_preview(session, user, token):
    """Discard the preview only for its uploader in the current session."""
    if _owned_preview_entry(session, user, token) is None:
        return False
    entries = dict(_entries(session))
    del entries[token]
    _save_entries(session, entries)
    _delete_file(token)
    return True


def cleanup_stale_files(max_age_seconds=PREVIEW_TTL_SECONDS, now=None):
    """Delete preview files older than ``max_age_seconds``; return the count.

    Used by the ``cleanup_import_previews`` command to remove files whose
    session was lost or never came back. Only files whose names match the
    token pattern are considered.
    """
    now = _now() if now is None else now
    directory = preview_directory()
    if not directory.is_dir():
        return 0
    removed = 0
    suffix_length = len(PREVIEW_FILE_SUFFIX)
    for path in directory.iterdir():
        name = path.name
        if not name.endswith(PREVIEW_FILE_SUFFIX):
            continue
        if not is_valid_token(name[:-suffix_length]):
            continue
        try:
            if path.is_symlink() or not path.is_file():
                continue
            if now - path.stat().st_mtime <= max_age_seconds:
                continue
            path.unlink()
            removed += 1
        except FileNotFoundError:
            continue
        except OSError:
            logger.warning("Could not delete stale opening balance preview file.", exc_info=True)
    return removed
