"""Fail-closed local operator gate and private SQLite helpers."""
from __future__ import annotations

import hashlib
import hmac
import os
import stat
import threading
from pathlib import Path

from .store import Store

SESSION_KEY = '_ics_operator_fingerprint'
TOKEN_ENV = 'ICS_LOCAL_OPERATOR_TOKEN'
_UMASK_LOCK = threading.RLock()


def token_fingerprint(token: str) -> str:
    return hashlib.sha256(token.encode('utf-8')).hexdigest()


def configured_token(environ=None) -> str | None:
    source = os.environ if environ is None else environ
    token = source.get(TOKEN_ENV)
    return token if isinstance(token, str) and len(token) >= 24 else None


def authenticate(submitted: str, expected: str | None) -> bool:
    if not isinstance(submitted, str) or not isinstance(expected, str) or len(expected) < 24:
        return False
    return hmac.compare_digest(submitted.encode('utf-8'), expected.encode('utf-8'))


def login(session_state, submitted: str, expected: str | None) -> bool:
    if not authenticate(submitted, expected):
        session_state.pop(SESSION_KEY, None)
        return False
    session_state[SESSION_KEY] = token_fingerprint(expected)
    return True


def authorized(session_state, expected: str | None) -> bool:
    if not isinstance(expected, str) or len(expected) < 24:
        session_state.pop(SESSION_KEY, None)
        return False
    recorded = session_state.get(SESSION_KEY, '')
    valid = isinstance(recorded, str) and hmac.compare_digest(recorded, token_fingerprint(expected))
    if not valid:
        session_state.pop(SESSION_KEY, None)
    return valid


def logout(session_state) -> None:
    session_state.pop(SESSION_KEY, None)


def _ensure_private_parent(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    if os.name != 'posix':
        return
    info = path.parent.lstat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid():
        raise PermissionError('Diretório do SQLite deve ser uma pasta local privada da conta atual.')
    if stat.S_IMODE(info.st_mode) & 0o077:
        if path.parent.name not in ('ICS-Studio', 'intelligence-commerce-studio'):
            raise PermissionError('Diretório do SQLite não é privado; aplique chmod 700 ao diretório.')
        os.chmod(path.parent, 0o700)


def _protect_database_file(path: Path) -> None:
    if os.name != 'posix':
        return
    try:
        info = path.lstat()
    except FileNotFoundError:
        return
    if (not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid()
            or info.st_nlink != 1):
        raise PermissionError('SQLite deve ser arquivo regular, sem links e pertencente à conta atual.')
    os.chmod(path, 0o600)


def open_private_store(path) -> Store:
    """Open the existing Store only inside a private local directory."""
    database = Path(path).expanduser()
    _ensure_private_parent(database)
    _protect_database_file(database)
    with _UMASK_LOCK:
        previous = os.umask(0o077) if os.name == 'posix' else None
        try:
            store = Store(database)
        finally:
            if previous is not None:
                os.umask(previous)
    _protect_database_file(database)
    return store


def private_backup(store: Store):
    """Create a Store backup with private file permissions on POSIX."""
    with _UMASK_LOCK:
        previous = os.umask(0o077) if os.name == 'posix' else None
        try:
            backup = store.backup()
        finally:
            if previous is not None:
                os.umask(previous)
    _protect_database_file(Path(backup))
    return backup
