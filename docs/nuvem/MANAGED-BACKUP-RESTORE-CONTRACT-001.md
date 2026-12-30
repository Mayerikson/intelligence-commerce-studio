# Managed Backup/Restore Acceptance Contract 001

Status: orchestration contract implemented; provider adapter and live restore drill pending.
Scope: ICS cloud persistence only.

## Purpose

A successful snapshot API response is not sufficient evidence of recoverability. The application acceptance gate must require a managed snapshot, an isolated restore, and explicit integrity receipts for the schema, revision history, audit events, and LLM ledger.

## Provider contract

The injected `BackupPort` implementation must provide:

1. `create_snapshot(retention_days=N)` -> `{snapshot_id, status: "created", retention_days: N}`.
2. `restore_snapshot(snapshot_id)` -> `{restore_id, status: "restored", isolated: true}`. The restore target must be isolated and must not replace or mutate production.
3. `verify_restore(snapshot_id)` -> `{source_snapshot_id, restore_id, verified: true, checks: {schema: true, revisions: true, events: true, ledger: true}}`.

The orchestration rejects missing, mismatched, pending, or false receipts. It returns `production_cutover_authorized: false` even after a successful drill; backup acceptance is only one production gate.

## Safety constraints

- No local filesystem or SQLite backup is accepted as a production cloud backup.
- No production restore target may be overwritten by the verification drill.
- Provider credentials and snapshot contents must not be logged or returned to the caller.
- Retention must be an explicit integer from 1 to 3650 days; boolean values are rejected even though Python treats booleans as integers.
- A failed or ambiguous restore is a failure; never retry by overwriting production.
- No provider is selected or provisioned by this contract. No paid resources, DNS, public ingress, or data migration are authorized.

## Current implementation boundary

`studio/backup.py` provides provider-neutral orchestration and fail-closed receipt validation. Unit tests use a fake provider to verify ordering and failure cases. This does not create a real snapshot, implement a provider adapter, encrypt provider data, schedule recurring backups, or prove an actual restore. Those require a selected provider and a live isolated integration environment with an explicit zero-cost ceiling.
