"""Acceptance tests for provider-neutral managed backup verification."""
import unittest

from affiliate_automation.studio.backup import (
    BackupVerificationError,
    verify_managed_backup,
)


class FakeBackup:
    def __init__(self):
        self.calls = []
        self.checks = {"schema": True, "revisions": True, "events": True, "ledger": True}

    def create_snapshot(self, *, retention_days):
        self.calls.append(("snapshot", retention_days))
        return {"snapshot_id": "snap-001", "status": "created",
                "retention_days": retention_days}

    def restore_snapshot(self, snapshot_id):
        self.calls.append(("restore", snapshot_id))
        return {"restore_id": "restore-001", "status": "restored", "isolated": True}

    def verify_restore(self, snapshot_id):
        self.calls.append(("verify", snapshot_id))
        return {"source_snapshot_id": snapshot_id, "restore_id": "restore-001",
                "verified": True, "checks": self.checks}


class ManagedBackupTests(unittest.TestCase):
    def test_snapshot_is_restored_in_isolation_and_all_domains_verified(self):
        provider = FakeBackup()
        result = verify_managed_backup(provider, retention_days=30)
        self.assertEqual(result["status"], "verified")
        self.assertFalse(result["production_cutover_authorized"])
        self.assertEqual(provider.calls, [
            ("snapshot", 30), ("restore", "snap-001"), ("verify", "snap-001")
        ])

    def test_invalid_retention_is_rejected_before_provider_calls(self):
        provider = FakeBackup()
        with self.assertRaisesRegex(ValueError, "invalid_backup_retention"):
            verify_managed_backup(provider, retention_days=0)
        self.assertEqual(provider.calls, [])

    def test_boolean_retention_receipt_fails_closed(self):
        provider = FakeBackup()
        provider.create_snapshot = lambda *, retention_days: {
            "snapshot_id": "snap-001", "status": "created", "retention_days": True,
        }
        with self.assertRaisesRegex(BackupVerificationError, "managed_snapshot_not_confirmed"):
            verify_managed_backup(provider, retention_days=1)

    def test_unconfirmed_snapshot_fails_closed(self):
        provider = FakeBackup()
        provider.create_snapshot = lambda *, retention_days: {
            "snapshot_id": "snap-001", "status": "pending",
            "retention_days": retention_days,
        }
        with self.assertRaisesRegex(BackupVerificationError, "managed_snapshot_not_confirmed"):
            verify_managed_backup(provider, retention_days=30)

    def test_non_isolated_restore_fails_closed(self):
        provider = FakeBackup()
        provider.restore_snapshot = lambda snapshot_id: {
            "restore_id": "restore-001", "status": "restored", "isolated": False,
        }
        with self.assertRaisesRegex(BackupVerificationError, "isolated_restore_not_confirmed"):
            verify_managed_backup(provider, retention_days=30)

    def test_missing_ledger_integrity_fails_closed(self):
        provider = FakeBackup()
        provider.checks["ledger"] = False
        with self.assertRaisesRegex(BackupVerificationError, "restore_integrity_not_verified"):
            verify_managed_backup(provider, retention_days=30)

    def test_wrong_snapshot_receipt_fails_closed(self):
        provider = FakeBackup()
        original = provider.verify_restore
        provider.verify_restore = lambda snapshot_id: {
            **original(snapshot_id), "source_snapshot_id": "different-snapshot"
        }
        with self.assertRaisesRegex(BackupVerificationError, "restore_integrity_not_verified"):
            verify_managed_backup(provider, retention_days=30)


if __name__ == "__main__":
    unittest.main()
