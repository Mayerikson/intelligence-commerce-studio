"""Fail-closed local operator gate and private SQLite helpers."""
from __future__ import annotations

import hashlib
import hmac
import os
import stat
import threading
from datetime import datetime, timezone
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


def _ensure_private_parent(path: Path) -> bool:
    """Prepare the default app folder or validate a custom folder without changing it.

    Returns True only for the dedicated default ICS-Studio directory, whose
    existing ACL may be repaired under the approved policy.
    """
    if os.name == 'nt':
        from .windows_acl import ensure_private_directory

        default_parent = Path(os.environ.get('LOCALAPPDATA') or Path.home()) / 'ICS-Studio'
        # Windows may expose the same temp/profile directory through an 8.3
        # short path and a long path. Compare the existing parent identity
        # rather than relying on string equality.
        try:
            same_parent = os.path.samefile(path.parent.parent, default_parent.parent)
        except OSError:
            same_parent = (
                os.path.normcase(os.path.realpath(path.parent.parent))
                == os.path.normcase(os.path.realpath(default_parent.parent))
            )
        is_default = path.parent.name.casefold() == 'ics-studio' and same_parent
        ensure_private_directory(path.parent, create=is_default, repair=is_default)
        return is_default

    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    if os.name == 'posix':
        info = path.parent.lstat()
        if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid():
            raise PermissionError('Diretório do SQLite deve ser uma pasta local privada da conta atual.')
        if stat.S_IMODE(info.st_mode) & 0o077:
            if path.parent.name not in ('ICS-Studio', 'intelligence-commerce-studio'):
                raise PermissionError('Diretório do SQLite não é privado; aplique chmod 700 ao diretório.')
            os.chmod(path.parent, 0o700)
    return False


def _protect_database_file(path: Path, *, repair: bool = False) -> None:
    if os.name == 'nt':
        from .windows_acl import protect_database_file

        protect_database_file(path, repair=repair)
        return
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
    default_parent = _ensure_private_parent(database)
    existed_before_open = database.exists()
    if os.name == 'nt' and not existed_before_open:
        from .windows_acl import create_private_database_file

        created_securely = create_private_database_file(database)
        if not created_securely:
            # A concurrent creator won the CREATE_NEW race; treat it as an
            # existing object and require its ACL to be compliant.
            existed_before_open = True
    _protect_database_file(database, repair=default_parent and existed_before_open)
    with _UMASK_LOCK:
        previous = os.umask(0o077) if os.name == 'posix' else None
        try:
            store = Store(database)
        finally:
            if previous is not None:
                os.umask(previous)
    # New Windows databases are created with a protected security descriptor
    # before SQLite opens them; existing default files may have their DACL repaired.
    _protect_database_file(database, repair=default_parent and existed_before_open)
    return store


def private_backup(store: Store):
    """Create a Store backup with a protected owner/DACL before writing on Windows."""
    target = store.path.parent / (
        'backup-' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%f') + '.sqlite3'
    )
    if os.name == 'nt':
        from .windows_acl import create_private_database_file

        if not create_private_database_file(target):
            raise FileExistsError('Colisão ao criar o arquivo de backup privado; tente novamente.')
    with _UMASK_LOCK:
        previous = os.umask(0o077) if os.name == 'posix' else None
        try:
            backup = store.backup(target=target)
        finally:
            if previous is not None:
                os.umask(previous)
    _protect_database_file(Path(backup), repair=os.name == 'posix')
    return backup
