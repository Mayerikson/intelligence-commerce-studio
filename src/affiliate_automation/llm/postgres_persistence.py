"""PostgreSQL-backed LLM reservation ledger with conservative recovery semantics."""
from __future__ import annotations

import hashlib
import json
import time
from datetime import date, datetime, timedelta, timezone
from uuid import uuid4

import psycopg
from psycopg.rows import dict_row

from .persistence import Limits, label
from .runtime import LLMError, canonical
from ..postgres_security import postgres_connect_options


def utc() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class PostgresLedger:
    """Drop-in Ledger port for PersistentRuntime; never falls back to SQLite."""

    def __init__(self, dsn: str, *, ttl=3600, max_entries=128,
                 max_bytes=1_000_000, lease_seconds=60):
        if any(type(v) is not int or v < 1 for v in
               (ttl, max_entries, max_bytes, lease_seconds)):
            raise ValueError("invalid_cache_limits")
        if not isinstance(dsn, str) or not dsn.startswith(
            ("postgresql://", "postgres://")
        ):
            raise ValueError("postgresql_url_required")
        self.dsn = dsn
        self.ttl, self.max_entries = ttl, max_entries
        self.max_bytes, self.lease_seconds = max_bytes, lease_seconds
        self.migrate()
        self.recover()

    def _connect(self):
        return psycopg.connect(self.dsn, connect_timeout=5,
                               row_factory=dict_row, autocommit=True,
                               **postgres_connect_options(self.dsn))

    def migrate(self):
        with self._connect() as c:
            with c.transaction():
                if not c.execute(
                    "SELECT 1 FROM information_schema.tables "
                    "WHERE table_schema=current_schema() AND table_name='quota'"
                ).fetchone():
                    raise ValueError("studio_quota_table_required")
                c.execute("""CREATE TABLE IF NOT EXISTS runtime_migrations(
                    version INTEGER PRIMARY KEY, applied_at TEXT NOT NULL)""")
                c.execute("""CREATE TABLE IF NOT EXISTS runtime_ledger(
                    id TEXT PRIMARY KEY, project TEXT NOT NULL, purpose TEXT NOT NULL,
                    provider TEXT NOT NULL, model TEXT NOT NULL,
                    account_id TEXT NOT NULL DEFAULT '', day TEXT NOT NULL,
                    run_id TEXT NOT NULL, operation_id TEXT NOT NULL,
                    request_hash TEXT NOT NULL, calls INTEGER NOT NULL CHECK(calls=1),
                    tokens_est BIGINT NOT NULL, tokens_actual BIGINT,
                    state TEXT NOT NULL CHECK(state IN ('RESERVED','COMPLETED','FAILED','UNKNOWN')),
                    created_at TEXT NOT NULL, finished_at TEXT,
                    UNIQUE(project,purpose,provider,operation_id))""")
                c.execute("""CREATE TABLE IF NOT EXISTS runtime_account_aliases(
                    project TEXT NOT NULL, provider TEXT NOT NULL, account_id TEXT NOT NULL,
                    created_at TEXT NOT NULL, PRIMARY KEY(project,provider))""")
                columns = {row["column_name"] for row in c.execute(
                    "SELECT column_name FROM information_schema.columns "
                    "WHERE table_schema=current_schema() AND table_name='runtime_ledger'"
                ).fetchall()}
                if "account_id" not in columns:
                    c.execute("ALTER TABLE runtime_ledger ADD COLUMN account_id TEXT NOT NULL DEFAULT ''")
                    c.execute("UPDATE runtime_ledger SET account_id=provider WHERE account_id=''")
                c.execute("CREATE INDEX IF NOT EXISTS runtime_account_window "
                          "ON runtime_ledger(project,account_id,created_at)")
                c.execute("""CREATE TABLE IF NOT EXISTS runtime_claims(
                    key TEXT PRIMARY KEY,
                    reservation_id TEXT NOT NULL REFERENCES runtime_ledger(id),
                    lease_until DOUBLE PRECISION NOT NULL)""")
                c.execute("""CREATE TABLE IF NOT EXISTS runtime_cache(
                    key TEXT PRIMARY KEY, project TEXT NOT NULL, purpose TEXT NOT NULL,
                    namespace TEXT NOT NULL, config_version TEXT NOT NULL,
                    body TEXT NOT NULL, body_hash TEXT NOT NULL, size BIGINT NOT NULL,
                    expires_at DOUBLE PRECISION NOT NULL, created_at DOUBLE PRECISION NOT NULL)""")
                versions = {r["version"] for r in c.execute(
                    "SELECT version FROM runtime_migrations").fetchall()}
                if versions - {1, 2}:
                    raise ValueError("unsupported_runtime_schema")
                c.execute(
                    "INSERT INTO runtime_migrations(version,applied_at) VALUES(1,%s) "
                    "ON CONFLICT(version) DO NOTHING", (utc(),)
                )
                c.execute(
                    "INSERT INTO runtime_migrations(version,applied_at) VALUES(2,%s) "
                    "ON CONFLICT(version) DO NOTHING", (utc(),)
                )

    @staticmethod
    def _lock(c, key: str):
        c.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s,0))", (key,))

    def _cached(self, c, key):
        c.execute("DELETE FROM runtime_cache WHERE expires_at<=%s", (time.time(),))
        row = c.execute("SELECT * FROM runtime_cache WHERE key=%s", (key,)).fetchone()
        if not row:
            return None
        body = row["body"]
        if hashlib.sha256(body.encode()).hexdigest() != row["body_hash"]:
            c.execute("DELETE FROM runtime_cache WHERE key=%s", (key,))
            return None
        try:
            return json.loads(body)
        except ValueError:
            c.execute("DELETE FROM runtime_cache WHERE key=%s", (key,))
            return None

    def check_operation(self, project, purpose, provider, operation_id, request_hash):
        with self._connect() as c:
            row = c.execute(
                "SELECT request_hash FROM runtime_ledger WHERE project=%s AND purpose=%s "
                "AND provider=%s AND operation_id=%s",
                (project, purpose, provider, operation_id),
            ).fetchone()
        if row and row["request_hash"] != request_hash:
            raise LLMError("operation_conflict")

    def lookup(self, key):
        with self._connect() as c:
            with c.transaction():
                return self._cached(c, key)

    def reserve(self, *, project, purpose, provider, model, run_id, operation_id,
                request_hash, tokens_est, limits, key=None, account_id=None):
        if not isinstance(limits, Limits):
            raise ValueError("invalid_ledger_limits")
        for value in (project, purpose, provider, model, run_id, operation_id):
            label(value)
        if type(tokens_est) is not int or not 0 <= tokens_est <= 1_000_000:
            raise ValueError("invalid_estimate")
        if len(request_hash) != 64 or any(ch not in "0123456789abcdef" for ch in request_hash):
            raise ValueError("invalid_hash")
        account_id = label(account_id or provider)
        day = utc()[:10]
        quota_provider = account_id if project == "ics" else project + "/" + account_id
        operation_lock = "|".join((project, purpose, provider, operation_id))
        with self._connect() as c:
            with c.transaction():
                self._lock(c, "operation:" + operation_lock)
                self._lock(c, "account-alias:" + project + ":" + provider)
                alias = c.execute(
                    "SELECT account_id FROM runtime_account_aliases WHERE project=%s AND provider=%s",
                    (project, provider),
                ).fetchone()
                if alias and alias["account_id"] != account_id:
                    raise LLMError("account_identity_conflict")
                if not alias:
                    legacy_rows = c.execute(
                        "SELECT 1 FROM runtime_ledger WHERE project=%s AND provider=%s "
                        "AND account_id<>%s LIMIT 1",
                        (project, provider, account_id),
                    ).fetchone()
                    legacy_quota_provider = provider if project == "ics" else project + "/" + provider
                    legacy_quota = None
                    if legacy_quota_provider != quota_provider:
                        legacy_quota = c.execute(
                            "SELECT 1 FROM quota WHERE provider=%s AND used>0 LIMIT 1",
                            (legacy_quota_provider,),
                        ).fetchone()
                    if legacy_rows or legacy_quota:
                        raise LLMError("account_identity_requires_reconciliation")
                    c.execute(
                        "INSERT INTO runtime_account_aliases(project,provider,account_id,created_at) "
                        "VALUES(%s,%s,%s,%s)",
                        (project, provider, account_id, utc()),
                    )
                old = c.execute(
                    "SELECT * FROM runtime_ledger WHERE project=%s AND purpose=%s "
                    "AND provider=%s AND operation_id=%s",
                    (project, purpose, provider, operation_id),
                ).fetchone()
                if old:
                    if old["request_hash"] != request_hash or old["model"] != model:
                        raise LLMError("operation_conflict")
                    return dict(status=old["state"], id=old["id"])
                if key:
                    self._lock(c, "cache-key:" + key)
                    cached = self._cached(c, key)
                    if cached is not None:
                        return dict(status="CACHE", result=cached)
                    claim = c.execute(
                        "SELECT l.state,l.id,c.lease_until FROM runtime_claims c "
                        "JOIN runtime_ledger l ON l.id=c.reservation_id WHERE c.key=%s",
                        (key,),
                    ).fetchone()
                    if claim and claim["state"] == "RESERVED":
                        if claim["lease_until"] > time.time():
                            return dict(status="IN_PROGRESS", id=claim["id"])
                        c.execute(
                            "UPDATE runtime_ledger SET state='UNKNOWN',finished_at=%s "
                            "WHERE id=%s AND state='RESERVED'", (utc(), claim["id"])
                        )
                        return dict(status="UNKNOWN", id=claim["id"])
                    if claim and claim["state"] == "UNKNOWN":
                        return dict(status="UNKNOWN", id=claim["id"])
                # Serialize daily purpose/model token limits across provider rows.
                # One project-wide lock serializes rolling windows across UTC midnight.
                self._lock(c, "quota-scope:" + project + ":rolling-24h")
                c.execute(
                    "INSERT INTO quota(day,provider,used) VALUES(%s,%s,0) "
                    "ON CONFLICT(day,provider) DO NOTHING", (day, quota_provider)
                )
                c.execute(
                    "SELECT used FROM quota WHERE day=%s AND provider=%s FOR UPDATE",
                    (day, quota_provider),
                )
                used = c.execute(
                    "SELECT used FROM quota WHERE day=%s AND provider=%s",
                    (day, quota_provider),
                ).fetchone()["used"]
                if used + 1 > limits.daily_calls:
                    raise LLMError("daily_call_limit")
                rows = c.execute(
                    "SELECT purpose,model,provider,calls,tokens_est FROM runtime_ledger "
                    "WHERE project=%s AND day=%s", (project, day)
                ).fetchall()
                cutoff = (datetime.now(timezone.utc) - timedelta(hours=24)).isoformat(timespec="seconds")
                if limits.provider_rolling_calls is not None:
                    provider_calls = c.execute(
                        "SELECT COALESCE(SUM(calls),0) AS calls FROM runtime_ledger "
                        "WHERE project=%s AND account_id=%s AND created_at >= %s",
                        (project, account_id, cutoff),
                    ).fetchone()["calls"]
                    if provider_calls + 1 > limits.provider_rolling_calls:
                        raise LLMError("provider_rolling_call_limit")
                if limits.provider_rolling_tokens is not None:
                    provider_tokens = c.execute(
                        "SELECT COALESCE(SUM(tokens_est),0) AS tokens_est FROM runtime_ledger "
                        "WHERE project=%s AND account_id=%s AND created_at >= %s",
                        (project, account_id, cutoff),
                    ).fetchone()["tokens_est"]
                    if provider_tokens + tokens_est > limits.provider_rolling_tokens:
                        raise LLMError("provider_rolling_token_limit")
                if limits.model_rolling_calls is not None:
                    model_calls = c.execute(
                        "SELECT COALESCE(SUM(calls),0) AS calls FROM runtime_ledger "
                        "WHERE project=%s AND account_id=%s AND model=%s AND created_at >= %s",
                        (project, account_id, model, cutoff),
                    ).fetchone()["calls"]
                    if model_calls + 1 > limits.model_rolling_calls:
                        raise LLMError("model_rolling_call_limit")
                if limits.model_rolling_tokens is not None:
                    model_tokens = c.execute(
                        "SELECT COALESCE(SUM(tokens_est),0) AS tokens_est FROM runtime_ledger "
                        "WHERE project=%s AND account_id=%s AND model=%s AND created_at >= %s",
                        (project, account_id, model, cutoff),
                    ).fetchone()["tokens_est"]
                    if model_tokens + tokens_est > limits.model_rolling_tokens:
                        raise LLMError("model_rolling_token_limit")
                if limits.purpose_calls is not None and sum(
                    r["calls"] for r in rows if r["purpose"] == purpose
                ) + 1 > limits.purpose_calls:
                    raise LLMError("purpose_call_limit")
                if limits.model_calls is not None and sum(
                    r["calls"] for r in rows if r["model"] == model
                ) + 1 > limits.model_calls:
                    raise LLMError("model_call_limit")
                if limits.daily_tokens is not None and sum(
                    r["tokens_est"] for r in rows
                ) + tokens_est > limits.daily_tokens:
                    raise LLMError("daily_token_limit")
                rid = uuid4().hex
                c.execute(
                    "UPDATE quota SET used=used+1 WHERE day=%s AND provider=%s",
                    (day, quota_provider),
                )
                c.execute(
                    "INSERT INTO runtime_ledger(id,project,purpose,provider,model,account_id,day,run_id,"
                    "operation_id,request_hash,calls,tokens_est,tokens_actual,state,created_at,finished_at) "
                    "VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,1,%s,NULL,'RESERVED',%s,NULL)",
                    (rid, project, purpose, provider, model, account_id, day, run_id, operation_id,
                     request_hash, tokens_est, utc()),
                )
                if key:
                    c.execute(
                        "INSERT INTO runtime_claims(key,reservation_id,lease_until) "
                        "VALUES(%s,%s,%s) ON CONFLICT(key) DO UPDATE SET "
                        "reservation_id=EXCLUDED.reservation_id,lease_until=EXCLUDED.lease_until",
                        (key, rid, time.time() + self.lease_seconds),
                    )
                return dict(status="NEW", id=rid)

    def finish(self, rid, state, *, tokens_actual=None, result=None, cache=None):
        if state not in ("COMPLETED", "FAILED", "UNKNOWN"):
            raise ValueError("invalid_state")
        if tokens_actual is not None and (
            type(tokens_actual) is not int or not 0 <= tokens_actual < 2**63
        ):
            raise ValueError("invalid_actual_tokens")
        with self._connect() as c:
            with c.transaction():
                row = c.execute(
                    "SELECT * FROM runtime_ledger WHERE id=%s FOR UPDATE", (rid,)
                ).fetchone()
                if not row:
                    raise ValueError("unknown_reservation")
                if row["state"] != "RESERVED":
                    return
                c.execute(
                    "UPDATE runtime_ledger SET state=%s,tokens_actual=%s,finished_at=%s "
                    "WHERE id=%s", (state, tokens_actual, utc(), rid)
                )
                if state == "COMPLETED" and result is not None and cache is not None:
                    safe = {k: result[k] for k in
                            ("text", "model", "requested_model", "json", "run_id")
                            if k in result}
                    safe["usage"] = {
                        k: v for k, v in result.get("usage", {}).items()
                        if k in ("total_tokens", "prompt_tokens", "completion_tokens")
                        and type(v) is int and v >= 0
                    }
                    body = canonical(safe)
                    size = len(body.encode())
                    if size > self.max_bytes:
                        return
                    key, namespace, version = cache
                    c.execute(
                        "INSERT INTO runtime_cache(key,project,purpose,namespace,config_version,"
                        "body,body_hash,size,expires_at,created_at) "
                        "VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) "
                        "ON CONFLICT(key) DO UPDATE SET project=EXCLUDED.project,"
                        "purpose=EXCLUDED.purpose,namespace=EXCLUDED.namespace,"
                        "config_version=EXCLUDED.config_version,body=EXCLUDED.body,"
                        "body_hash=EXCLUDED.body_hash,size=EXCLUDED.size,"
                        "expires_at=EXCLUDED.expires_at,created_at=EXCLUDED.created_at",
                        (key, row["project"], row["purpose"], namespace, version, body,
                         hashlib.sha256(body.encode()).hexdigest(), size,
                         time.time() + self.ttl, time.time()),
                    )
                    while True:
                        totals = c.execute(
                            "SELECT COUNT(*) AS n,COALESCE(SUM(size),0) AS bytes FROM runtime_cache"
                        ).fetchone()
                        if totals["n"] <= self.max_entries and totals["bytes"] <= self.max_bytes:
                            break
                        c.execute(
                            "DELETE FROM runtime_cache WHERE key=(SELECT key FROM runtime_cache "
                            "ORDER BY created_at,key LIMIT 1)"
                        )

    def recover(self):
        with self._connect() as c:
            with c.transaction():
                now_ts = time.time()
                c.execute(
                    "UPDATE runtime_ledger SET state='UNKNOWN',finished_at=%s "
                    "WHERE state='RESERVED' AND id IN "
                    "(SELECT reservation_id FROM runtime_claims WHERE lease_until<=%s)",
                    (utc(), now_ts),
                )
                cutoff = datetime.fromtimestamp(
                    now_ts - self.lease_seconds, timezone.utc
                ).isoformat(timespec="seconds")
                c.execute(
                    "UPDATE runtime_ledger SET state='UNKNOWN',finished_at=%s "
                    "WHERE state='RESERVED' AND id NOT IN "
                    "(SELECT reservation_id FROM runtime_claims) AND created_at<%s",
                    (utc(), cutoff),
                )

    def invalidate(self, *, project, purpose, namespace):
        with self._connect() as c:
            with c.transaction():
                c.execute(
                    "DELETE FROM runtime_cache WHERE project=%s AND purpose=%s AND namespace=%s",
                    (project, purpose, namespace),
                )

    def history(self, project="ics"):
        with self._connect() as c:
            rows = c.execute(
                "SELECT * FROM runtime_ledger WHERE project=%s ORDER BY created_at,id",
                (project,),
            ).fetchall()
        return [dict(row) for row in rows]

    def account_usage(self, account_id, project="ics", *, now=None, provider=None):
        """Return reconciled account-scoped rolling-24h usage; mismatch is UNKNOWN."""
        account_id = label(account_id)
        instant = now or datetime.now(timezone.utc)
        if instant.tzinfo is None:
            raise ValueError("timezone_aware_now_required")
        cutoff = (instant - timedelta(hours=24)).isoformat(timespec="seconds")
        current_day = instant.date().isoformat()
        previous_day = (instant.date() - timedelta(days=1)).isoformat()
        quota_provider = account_id if project == "ics" else project + "/" + account_id
        with self._connect() as c:
            if provider is not None:
                provider = label(provider)
                alias = c.execute(
                    "SELECT account_id FROM runtime_account_aliases WHERE project=%s AND provider=%s",
                    (project, provider),
                ).fetchone()
                if alias and alias["account_id"] != account_id:
                    raise LLMError("account_identity_conflict")
                if not alias:
                    legacy_rows = c.execute(
                        "SELECT 1 FROM runtime_ledger WHERE project=%s AND provider=%s "
                        "AND account_id<>%s LIMIT 1",
                        (project, provider, account_id),
                    ).fetchone()
                    legacy_provider = provider if project == "ics" else project + "/" + provider
                    legacy_quota = None
                    if legacy_provider != quota_provider:
                        legacy_quota = c.execute(
                            "SELECT 1 FROM quota WHERE provider=%s AND used>0 LIMIT 1",
                            (legacy_provider,),
                        ).fetchone()
                    if legacy_rows or legacy_quota:
                        raise LLMError("account_identity_requires_reconciliation")
            quota_rows = c.execute(
                "SELECT day,used FROM quota WHERE provider=%s AND day IN (%s,%s)",
                (quota_provider, previous_day, current_day),
            ).fetchall()
            daily_rows = c.execute(
                "SELECT day,COUNT(*) AS calls FROM runtime_ledger "
                "WHERE project=%s AND account_id=%s AND day IN (%s,%s) GROUP BY day",
                (project, account_id, previous_day, current_day),
            ).fetchall()
            rolling = c.execute(
                "SELECT COALESCE(SUM(calls),0) AS calls,"
                "COALESCE(SUM(tokens_est),0) AS tokens_est FROM runtime_ledger "
                "WHERE project=%s AND account_id=%s AND created_at >= %s",
                (project, account_id, cutoff),
            ).fetchone()
        quota = {row["day"]: row["used"] for row in quota_rows}
        daily = {row["day"]: row["calls"] for row in daily_rows}
        reconciled = all(quota.get(day, 0) == daily.get(day, 0)
                         for day in (previous_day, current_day))
        return {
            "calls": max(rolling["calls"], sum(quota.values())),
            "tokens_est": rolling["tokens_est"] if reconciled else None,
            "reconciled": reconciled,
        }

    def provider_usage(self, project="ics", day=None):
        """Return reconciled rolling-24h usage; unmatched daily quota rows make tokens unknown."""
        day = day or utc()[:10]
        yesterday = (date.fromisoformat(day) - timedelta(days=1)).isoformat()
        cutoff = (datetime.now(timezone.utc) - timedelta(hours=24)).isoformat(timespec="seconds")
        with self._connect() as c:
            quota_rows = c.execute(
                "SELECT day,provider,used FROM quota WHERE day IN (%s,%s)",
                (yesterday, day),
            ).fetchall()
            daily_rows = c.execute(
                "SELECT day,provider,COUNT(*) AS calls FROM runtime_ledger "
                "WHERE project=%s AND day IN (%s,%s) GROUP BY day,provider",
                (project, yesterday, day),
            ).fetchall()
            rolling_rows = c.execute(
                "SELECT provider,COALESCE(SUM(calls),0) AS calls,"
                "COALESCE(SUM(tokens_est),0) AS tokens_est FROM runtime_ledger "
                "WHERE project=%s AND created_at >= %s GROUP BY provider",
                (project, cutoff),
            ).fetchall()
        prefix = project + "/" if project != "ics" else ""
        quota = {(row["day"], row["provider"]): row["used"] for row in quota_rows}
        daily = {(row["day"], row["provider"]): row["calls"] for row in daily_rows}
        rolling = {row["provider"]: dict(calls=row["calls"], tokens_est=row["tokens_est"])
                   for row in rolling_rows}
        providers = set(rolling)
        providers.update(
            row['provider'][len(prefix):] if prefix else row['provider']
            for row in quota_rows
            if (prefix and row['provider'].startswith(prefix))
            or (not prefix and '/' not in row['provider'])
        )
        result = {}
        for provider in providers:
            reconciled = all(
                quota.get((quota_day, prefix + provider), 0)
                == daily.get((quota_day, provider), 0)
                for quota_day in (yesterday, day)
            )
            record = rolling.get(provider, {"calls": 0, "tokens_est": 0})
            result[provider] = {
                "calls": record["calls"],
                "tokens_est": record["tokens_est"] if reconciled else None,
            }
        return result
