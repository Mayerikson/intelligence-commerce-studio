import os
import stat
import tempfile
import unittest
from pathlib import Path

from affiliate_automation.studio.local_access import (
    SESSION_KEY, authenticate, authorized, configured_token, login, logout,
    open_private_store, private_backup,
)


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
            database = Path(folder) / 'studio.sqlite3'
            store = open_private_store(database)
            try:
                backup = private_backup(store)
                self.assertTrue(database.is_file())
                self.assertTrue(Path(backup).is_file())
                if os.name == 'posix':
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
                store = open_private_store(database)
                try:
                    self.assertTrue(database.exists())
                finally:
                    store.db.close()


if __name__ == '__main__':
    unittest.main()
