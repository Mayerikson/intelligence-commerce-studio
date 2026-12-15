"""Provider-neutral managed backup/restore acceptance gate.

This module orchestrates an injected BackupPort. It does not create local files,
provision a provider, or claim that a snapshot is production-safe by itself.
"""
from __future__ import annotations

from typing import Any

from .ports import BackupPort


class BackupVerificationError(RuntimeError):
    """A managed backup or isolated restore failed its acceptance contract."""


def verify_managed_backup(backup: BackupPort, *, retention_days: int) -> dict[str, Any]:
    """Create a managed snapshot, restore it in isolation, and verify integrity.

    Provider adapters must return explicit, machine-verifiable receipts. A
    missing field is a failure, never an implicit success.
    """
    if type(retention_days) is not int or not 1 <= retention_days <= 3650:
        raise ValueError("invalid_backup_retention")

    snapshot = backup.create_snapshot(retention_days=retention_days)
    snapshot_id = snapshot.get("snapshot_id") if isinstance(snapshot, dict) else None
    if (not isinstance(snapshot_id, str) or not snapshot_id.strip()
            or snapshot.get("status") != "created"
            or type(snapshot.get("retention_days")) is not int
            or snapshot.get("retention_days") != retention_days):
        raise BackupVerificationError("managed_snapshot_not_confirmed")

    restored = backup.restore_snapshot(snapshot_id)
    restore_id = restored.get("restore_id") if isinstance(restored, dict) else None
    if (not isinstance(restore_id, str) or not restore_id.strip()
            or restored.get("status") != "restored"
            or restored.get("isolated") is not True):
        raise BackupVerificationError("isolated_restore_not_confirmed")

    verification = backup.verify_restore(snapshot_id)
    required_checks = ("schema", "revisions", "events", "ledger")
    checks = verification.get("checks") if isinstance(verification, dict) else None
    if (not isinstance(verification, dict)
            or verification.get("source_snapshot_id") != snapshot_id
            or verification.get("restore_id") != restore_id
            or verification.get("verified") is not True
            or not isinstance(checks, dict)
            or any(checks.get(name) is not True for name in required_checks)):
        raise BackupVerificationError("restore_integrity_not_verified")

    return {
        "status": "verified",
        "snapshot_id": snapshot_id,
        "restore_id": restore_id,
        "retention_days": retention_days,
        "checks": {name: True for name in required_checks},
        "production_cutover_authorized": False,
    }
