import os
import stat
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path

from affiliate_automation.studio.local_access import (
    SESSION_KEY, authenticate, authorized, configured_token, login, logout,
    open_private_store, private_backup,
)

if os.name == 'nt':
    from affiliate_automation.studio.windows_acl import verify_private_acl, protect_database_file



class LocalAccessTests(unittest.TestCase):
    def test_missing_or_short_token_fails_closed(self):
        self.assertIsNone(configured_token({}))
        self.assertIsNone(configured_token({'ICS_LOCAL_OPERATOR_TOKEN': 'short'}))
        self.assertFalse(authenticate('anything', None))
        self.assertFalse(authenticate('anything', 'short'))
        self.assertFalse(authorized({}, None))

    def test_login_stores_only_fingerprint_and_rechecks_rotated_token(self):
        secret = 'local-operator-token-with-at-least-24-chars'
        session = {}
        self.assertFalse(login(session, 'wrong', secret))
        self.assertTrue(login(session, secret, secret))
        self.assertNotIn(secret, repr(session))
        self.assertEqual(set(session), {SESSION_KEY})
        self.assertTrue(authorized(session, secret))
        self.assertFalse(authorized(session, secret + '-rotated'))
        self.assertNotIn(SESSION_KEY, session)

    def test_logout_revokes_local_session(self):
        secret = 'local-operator-token-with-at-least-24-chars'
        session = {}
        self.assertTrue(login(session, secret, secret))
        logout(session)
        self.assertFalse(authorized(session, secret))

    def test_store_and_backup_use_private_permissions(self):
        with tempfile.TemporaryDirectory() as folder:
            if os.name == 'nt':
                local_app_data = Path(folder)
                database = local_app_data / 'ICS-Studio' / 'studio.sqlite3'
                with patch.dict(os.environ, {'LOCALAPPDATA': str(local_app_data)}):
                    store = open_private_store(database)
                    try:
                        backup = private_backup(store)
                        self.assertTrue(database.is_file())
                        self.assertTrue(Path(backup).is_file())
                        self.assertTrue(verify_private_acl(database.parent, directory=True))
                        self.assertTrue(verify_private_acl(database, directory=False))
                        self.assertTrue(verify_private_acl(Path(backup), directory=False))
                    finally:
                        store.db.close()
            else:
                database = Path(folder) / 'studio.sqlite3'
                store = open_private_store(database)
                try:
                    backup = private_backup(store)
                    self.assertTrue(database.is_file())
                    self.assertTrue(Path(backup).is_file())
                    self.assertEqual(stat.S_IMODE(database.stat().st_mode), 0o600)
                    self.assertEqual(stat.S_IMODE(Path(backup).stat().st_mode), 0o600)
                finally:
                    store.db.close()

    def test_insecure_custom_parent_fails_closed_on_posix(self):
        with tempfile.TemporaryDirectory() as folder:
            public = Path(folder) / 'custom'
            public.mkdir()
            if os.name == 'posix':
                public.chmod(0o755)
                database = public / 'studio.sqlite3'
                with self.assertRaisesRegex(PermissionError, 'não é privado'):
                    open_private_store(database)
                self.assertFalse(database.exists())
            else:
                database = public / 'studio.sqlite3'
                with self.assertRaisesRegex(PermissionError, 'ACL customizada inválida'):
                    open_private_store(database)
                self.assertFalse(database.exists())

    if os.name == 'nt':
        def test_windows_default_directory_database_and_backup_have_exact_acl(self):
            with tempfile.TemporaryDirectory() as folder:
                local_app_data = Path(folder) / 'LocalAppData'
                local_app_data.mkdir()
                private_dir = local_app_data / 'ICS-Studio'
                private_dir.mkdir()  # Existing default directory is repaired to the approved DACL.
                database = private_dir / 'studio.sqlite3'
                with patch.dict(os.environ, {'LOCALAPPDATA': str(local_app_data)}):
                    store = open_private_store(database)
                    try:
                        self.assertTrue(verify_private_acl(private_dir, directory=True))
                        self.assertTrue(verify_private_acl(database, directory=False))
                        backup = Path(private_backup(store))
                        self.assertTrue(backup.is_file())
                        self.assertTrue(verify_private_acl(backup, directory=False))
                    finally:
                        store.db.close()
    
        def test_windows_existing_custom_database_must_already_have_exact_acl(self):
            with tempfile.TemporaryDirectory() as folder:
                custom = Path(folder) / 'custom'
                from affiliate_automation.studio.windows_acl import ensure_private_directory
                ensure_private_directory(custom, create=True, repair=True)
                database = custom / 'studio.sqlite3'
                database.write_bytes(b'not a database')  # Inherited-only DACL is not a protected file DACL.
                with self.assertRaisesRegex(PermissionError, 'ACL do SQLite/backup inválida'):
                    open_private_store(database)
                self.assertEqual(database.read_bytes(), b'not a database')
    
        def test_windows_inherited_child_acl_is_not_accepted_as_protected_database_acl(self):
            with tempfile.TemporaryDirectory() as folder:
                local_app_data = Path(folder) / 'LocalAppData'
                local_app_data.mkdir()
                private_dir = local_app_data / 'ICS-Studio'
                private_dir.mkdir()
                with patch.dict(os.environ, {'LOCALAPPDATA': str(local_app_data)}):
                    # The dedicated folder is secured, so this child receives only the
                    # two approved inherited ACEs, but its DACL is not protected yet.
                    from affiliate_automation.studio.windows_acl import ensure_private_directory
                    ensure_private_directory(private_dir, create=True, repair=True)
                    inherited_child = private_dir / 'inherited.sqlite3'
                    inherited_child.write_bytes(b'placeholder')
                    with self.assertRaisesRegex(PermissionError, 'ACL do SQLite/backup inválida'):
                        protect_database_file(inherited_child, repair=False)
                    self.assertIsNone(protect_database_file(inherited_child, repair=True))
                    self.assertTrue(verify_private_acl(inherited_child, directory=False))
    

if __name__ == '__main__':
    unittest.main()
