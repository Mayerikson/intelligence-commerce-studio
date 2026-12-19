"""ICS-owned SQLite reservations and opt-in cache. No prompt or credential storage."""
from __future__ import annotations
import hashlib
import json
import re
import sqlite3
import time
from contextlib import contextmanager, closing
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from uuid import uuid4

from .runtime import (Budget, BudgetExceeded, Completion, LLMError, Runtime,
                      PreDispatchCapacityError, PreDispatchPolicyError, canonical)


def utc():
    return datetime.now(timezone.utc).isoformat(timespec='seconds')


def label(value):
    if not isinstance(value,str) or not re.fullmatch(r'[A-Za-z0-9_.:/-]{1,160}',value):
        raise ValueError('invalid_scope')
    return value


@dataclass(frozen=True)
class Limits:
    daily_calls: int
    purpose_calls: int | None = None
    model_calls: int | None = None
    daily_tokens: int | None = None
    provider_rolling_calls: int | None = None
    provider_rolling_tokens: int | None = None
    model_rolling_calls: int | None = None
    model_rolling_tokens: int | None = None

    def __post_init__(self):
        if type(self.daily_calls) is not int:raise ValueError('daily_calls_required')
        for v in (self.daily_calls,self.purpose_calls,self.model_calls,
                  self.daily_tokens,self.provider_rolling_calls,self.provider_rolling_tokens,
                  self.model_rolling_calls,self.model_rolling_tokens):
            if v is not None and (type(v) is not int or v<0):
                raise ValueError('invalid_ledger_limit')


class Ledger:
    def __init__(self,path,*,ttl=3600,max_entries=128,max_bytes=1000000,lease_seconds=60):
        if any(type(v) is not int or v<1 for v in (ttl,max_entries,max_bytes,lease_seconds)):
            raise ValueError('invalid_cache_limits')
        self.path=Path(path)
        self.ttl,self.max_entries,self.max_bytes,self.lease_seconds=ttl,max_entries,max_bytes,lease_seconds
        if not self.path.is_file():
            raise ValueError('studio_database_required')
        self.migrate()
        self.recover()

    @contextmanager
    def connection(self):
        with closing(sqlite3.connect(self.path,timeout=5,isolation_level=None)) as c:
            c.row_factory=sqlite3.Row
            c.execute('PRAGMA busy_timeout=5000')
            c.execute('PRAGMA foreign_keys=ON')
            c.execute('BEGIN IMMEDIATE')
            try:
                yield c
                c.execute('COMMIT')
            except BaseException:
                c.execute('ROLLBACK')
                raise

    def migrate(self):
        # Runtime owns its migration table, never Studio's schema or user_version.
        statements=[
          'CREATE TABLE IF NOT EXISTS runtime_migrations(version INTEGER PRIMARY KEY, applied_at TEXT NOT NULL)',
          '''CREATE TABLE IF NOT EXISTS runtime_ledger(
          id TEXT PRIMARY KEY,project TEXT NOT NULL,purpose TEXT NOT NULL,provider TEXT NOT NULL,
          model TEXT NOT NULL,account_id TEXT NOT NULL DEFAULT '',day TEXT NOT NULL,run_id TEXT NOT NULL,operation_id TEXT NOT NULL,
          request_hash TEXT NOT NULL,calls INTEGER NOT NULL CHECK(calls=1),tokens_est INTEGER NOT NULL,
          tokens_actual INTEGER,state TEXT NOT NULL CHECK(state IN ('RESERVED','COMPLETED','FAILED','UNKNOWN')),
          created_at TEXT NOT NULL,finished_at TEXT,
          UNIQUE(project,purpose,provider,operation_id))''',
          '''CREATE TABLE IF NOT EXISTS runtime_account_aliases(
          project TEXT NOT NULL,provider TEXT NOT NULL,account_id TEXT NOT NULL,
          created_at TEXT NOT NULL,PRIMARY KEY(project,provider))''',
          '''CREATE TABLE IF NOT EXISTS runtime_claims(
          key TEXT PRIMARY KEY,reservation_id TEXT NOT NULL REFERENCES runtime_ledger(id),
          lease_until REAL NOT NULL)''',
          '''CREATE TABLE IF NOT EXISTS runtime_cache(
          key TEXT PRIMARY KEY,project TEXT NOT NULL,purpose TEXT NOT NULL,namespace TEXT NOT NULL,
          config_version TEXT NOT NULL,body TEXT NOT NULL,body_hash TEXT NOT NULL,
          size INTEGER NOT NULL,expires_at REAL NOT NULL,created_at REAL NOT NULL)''',
          'CREATE INDEX IF NOT EXISTS runtime_daily ON runtime_ledger(project,provider,day)',
          "CREATE TRIGGER IF NOT EXISTS runtime_ledger_no_delete BEFORE DELETE ON runtime_ledger BEGIN SELECT RAISE(ABORT,'ledger history retained'); END",
        ]
        with self.connection() as c:
            if not c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='quota'").fetchone():
                raise ValueError('studio_quota_table_required')
            for sql in statements:c.execute(sql)
            columns={r['name'] for r in c.execute('PRAGMA table_info(runtime_ledger)')}
            if 'account_id' not in columns:
                c.execute("ALTER TABLE runtime_ledger ADD COLUMN account_id TEXT NOT NULL DEFAULT ''")
                c.execute("UPDATE runtime_ledger SET account_id=provider WHERE account_id=''")
            c.execute('CREATE INDEX IF NOT EXISTS runtime_account_window ON runtime_ledger(project,account_id,created_at)')
            versions=[r[0] for r in c.execute('SELECT version FROM runtime_migrations')]
            if set(versions)-{1,2,3}:raise ValueError('unsupported_runtime_schema')
            c.execute('INSERT OR IGNORE INTO runtime_migrations VALUES(1,?)',(utc(),))
            c.execute('INSERT OR IGNORE INTO runtime_migrations VALUES(2,?)',(utc(),))
            c.execute('INSERT OR IGNORE INTO runtime_migrations VALUES(3,?)',(utc(),))

    def _cached(self,c,key):
        c.execute('DELETE FROM runtime_cache WHERE expires_at<=?',(time.time(),))
        row=c.execute('SELECT * FROM runtime_cache WHERE key=?',(key,)).fetchone()
        if not row:return None
        body=row['body']
        if hashlib.sha256(body.encode()).hexdigest()!=row['body_hash']:
            c.execute('DELETE FROM runtime_cache WHERE key=?',(key,));return None
        try:return json.loads(body)
        except ValueError:
            c.execute('DELETE FROM runtime_cache WHERE key=?',(key,));return None

    def check_operation(self,project,purpose,provider,operation_id,request_hash):
        with self.connection() as c:
            row=c.execute('SELECT request_hash FROM runtime_ledger WHERE project=? AND purpose=? AND provider=? AND operation_id=?',
                          (project,purpose,provider,operation_id)).fetchone()
            if row and row['request_hash']!=request_hash:raise LLMError('operation_conflict')

    def lookup(self,key):
        with self.connection() as c:return self._cached(c,key)

    def reserve(self,*,project,purpose,provider,model,run_id,operation_id,request_hash,
                tokens_est,limits,key=None,account_id=None):
        account_id = label(account_id or provider)
        for v in (project,purpose,provider,model,run_id,operation_id):label(v)
        if type(tokens_est) is not int or not 0<=tokens_est<=1000000:
            raise ValueError('invalid_estimate')
        if not re.fullmatch('[a-f0-9]{64}',request_hash):raise ValueError('invalid_hash')
        with self.connection() as c:
            alias = c.execute(
                'SELECT account_id FROM runtime_account_aliases WHERE project=? AND provider=?',
                (project, provider),
            ).fetchone()
            if alias and alias['account_id'] != account_id:
                raise LLMError('account_identity_conflict')
            if not alias:
                legacy_rows = c.execute(
                    'SELECT 1 FROM runtime_ledger WHERE project=? AND provider=? '
                    'AND account_id<>? LIMIT 1',
                    (project, provider, account_id),
                ).fetchone()
                legacy_quota_provider = provider if project == 'ics' else project + '/' + provider
                legacy_quota = c.execute(
                    'SELECT 1 FROM quota WHERE provider=? AND used>0 LIMIT 1',
                    (legacy_quota_provider,),
                ).fetchone() if legacy_quota_provider != (account_id if project == 'ics' else project + '/' + account_id) else None
                if legacy_rows or legacy_quota:
                    raise LLMError('account_identity_requires_reconciliation')
                c.execute(
                    'INSERT INTO runtime_account_aliases VALUES(?,?,?,?)',
                    (project, provider, account_id, utc()),
                )
            old=c.execute('SELECT * FROM runtime_ledger WHERE project=? AND purpose=? AND provider=? AND operation_id=?',
                          (project,purpose,provider,operation_id)).fetchone()
            if old:
                if old['request_hash']!=request_hash or old['model']!=model:raise LLMError('operation_conflict')
                return dict(status=old['state'],id=old['id'])
            if key:
                cached=self._cached(c,key)
                if cached is not None:return dict(status='CACHE',result=cached)
                claim=c.execute('SELECT l.state,l.id,c.lease_until FROM runtime_claims c JOIN runtime_ledger l ON l.id=c.reservation_id WHERE c.key=?',(key,)).fetchone()
                if claim and claim['state']=='RESERVED':
                    if claim['lease_until']>time.time():return dict(status='IN_PROGRESS',id=claim['id'])
                    c.execute("UPDATE runtime_ledger SET state='UNKNOWN',finished_at=? WHERE id=? AND state='RESERVED'",(utc(),claim['id']))
                    return dict(status='UNKNOWN',id=claim['id'])
                if claim and claim['state']=='UNKNOWN':return dict(status='UNKNOWN',id=claim['id'])
            day=utc()[:10]
            quota_provider=account_id if project=='ics' else project+'/'+account_id
            c.execute('INSERT OR IGNORE INTO quota VALUES(?,?,0)',(day,quota_provider))
            used=c.execute('SELECT used FROM quota WHERE day=? AND provider=?',(day,quota_provider)).fetchone()[0]
            if used+1>limits.daily_calls:raise LLMError('daily_call_limit')
            cutoff=(datetime.now(timezone.utc)-timedelta(hours=24)).isoformat(timespec='seconds')
            if limits.provider_rolling_calls is not None:
                provider_calls=c.execute(
                    'SELECT COALESCE(SUM(calls),0) FROM runtime_ledger WHERE project=? AND account_id=? AND created_at>=?',
                    (project,account_id,cutoff)).fetchone()[0]
                if provider_calls+1>limits.provider_rolling_calls:
                    raise LLMError('provider_rolling_call_limit')
            if limits.provider_rolling_tokens is not None:
                provider_tokens=c.execute(
                    'SELECT COALESCE(SUM(tokens_est),0) FROM runtime_ledger WHERE project=? AND account_id=? AND created_at>=?',
                    (project,account_id,cutoff)).fetchone()[0]
                if provider_tokens+tokens_est>limits.provider_rolling_tokens:
                    raise LLMError('provider_rolling_token_limit')
            if limits.model_rolling_calls is not None:
                model_calls=c.execute(
                    'SELECT COALESCE(SUM(calls),0) FROM runtime_ledger '
                    'WHERE project=? AND account_id=? AND model=? AND created_at>=?',
                    (project,account_id,model,cutoff)).fetchone()[0]
                if model_calls+1>limits.model_rolling_calls:
                    raise LLMError('model_rolling_call_limit')
            if limits.model_rolling_tokens is not None:
                model_tokens=c.execute(
                    'SELECT COALESCE(SUM(tokens_est),0) FROM runtime_ledger '
                    'WHERE project=? AND account_id=? AND model=? AND created_at>=?',
                    (project,account_id,model,cutoff)).fetchone()[0]
                if model_tokens+tokens_est>limits.model_rolling_tokens:
                    raise LLMError('model_rolling_token_limit')
            rows=c.execute('SELECT purpose,model,calls,tokens_est FROM runtime_ledger WHERE project=? AND day=?',(project,day)).fetchall()
            if limits.purpose_calls is not None and sum(r['calls'] for r in rows if r['purpose']==purpose)+1>limits.purpose_calls:
                raise LLMError('purpose_call_limit')
            if limits.model_calls is not None and sum(r['calls'] for r in rows if r['model']==model)+1>limits.model_calls:
                raise LLMError('model_call_limit')
            if limits.daily_tokens is not None and sum(r['tokens_est'] for r in rows)+tokens_est>limits.daily_tokens:
                raise LLMError('daily_token_limit')
            rid=uuid4().hex
            c.execute('UPDATE quota SET used=used+1 WHERE day=? AND provider=?',(day,quota_provider))
            c.execute("INSERT INTO runtime_ledger (id,project,purpose,provider,model,account_id,day,run_id,operation_id,request_hash,calls,tokens_est,tokens_actual,state,created_at,finished_at) VALUES(?,?,?,?,?,?,?,?,?,?,1,?,NULL,'RESERVED',?,NULL)",
                      (rid,project,purpose,provider,model,account_id,day,run_id,operation_id,request_hash,tokens_est,utc()))
            if key:c.execute('INSERT OR REPLACE INTO runtime_claims VALUES(?,?,?)',(key,rid,time.time()+self.lease_seconds))
            return dict(status='NEW',id=rid)

    def finish(self,rid,state,*,tokens_actual=None,result=None,cache=None):
        if state not in ('COMPLETED','FAILED','UNKNOWN'):raise ValueError('invalid_state')
        if tokens_actual is not None and (type(tokens_actual) is not int or not 0<=tokens_actual<2**63):raise ValueError('invalid_actual_tokens')
        with self.connection() as c:
            row=c.execute('SELECT * FROM runtime_ledger WHERE id=?',(rid,)).fetchone()
            if not row:raise ValueError('unknown_reservation')
            if row['state']!='RESERVED':return
            c.execute('UPDATE runtime_ledger SET state=?,tokens_actual=?,finished_at=? WHERE id=?',
                      (state,tokens_actual,utc(),rid))
            if state=='COMPLETED' and result is not None and cache is not None:
                safe={k:result[k] for k in ('text','model','requested_model','json','run_id') if k in result}
                safe['usage']={k:v for k,v in result.get('usage',{}).items()
                               if k in ('total_tokens','prompt_tokens','completion_tokens') and type(v) is int and v>=0}
                body=canonical(safe);size=len(body.encode())
                if size>self.max_bytes:return
                key,namespace,version=cache
                c.execute('INSERT OR REPLACE INTO runtime_cache VALUES(?,?,?,?,?,?,?,?,?,?)',
                          (key,row['project'],row['purpose'],namespace,version,body,
                           hashlib.sha256(body.encode()).hexdigest(),size,time.time()+self.ttl,time.time()))
                while True:
                    count,total=c.execute('SELECT COUNT(*),COALESCE(SUM(size),0) FROM runtime_cache').fetchone()
                    if count<=self.max_entries and total<=self.max_bytes:break
                    c.execute('DELETE FROM runtime_cache WHERE key=(SELECT key FROM runtime_cache ORDER BY created_at,key LIMIT 1)')

    def recover(self):
        with self.connection() as c:
            c.execute("UPDATE runtime_ledger SET state='UNKNOWN',finished_at=? WHERE state='RESERVED' AND id IN (SELECT reservation_id FROM runtime_claims WHERE lease_until<=?)",(utc(),time.time()))
            # Non-cached operations also retain conservative uncertainty on explicit recovery.
            c.execute("UPDATE runtime_ledger SET state='UNKNOWN',finished_at=? WHERE state='RESERVED' AND id NOT IN (SELECT reservation_id FROM runtime_claims) AND created_at<?",(utc(),datetime.fromtimestamp(time.time()-self.lease_seconds,timezone.utc).isoformat(timespec='seconds')))

    def invalidate(self,*,project,purpose,namespace):
        with self.connection() as c:
            c.execute('DELETE FROM runtime_cache WHERE project=? AND purpose=? AND namespace=?',(project,purpose,namespace))

    def history(self,project='ics'):
        with self.connection() as c:return [dict(r) for r in c.execute('SELECT * FROM runtime_ledger WHERE project=? ORDER BY created_at,id',(project,))]

    def account_usage(self, account_id, project='ics', *, now=None, provider=None):
        """Return reconciled account-scoped rolling-24h usage; mismatch is UNKNOWN."""
        account_id = label(account_id)
        instant = now or datetime.now(timezone.utc)
        if instant.tzinfo is None:
            raise ValueError('timezone_aware_now_required')
        cutoff = (instant - timedelta(hours=24)).isoformat(timespec='seconds')
        current_day = instant.date().isoformat()
        previous_day = (instant.date() - timedelta(days=1)).isoformat()
        quota_provider = account_id if project == 'ics' else project + '/' + account_id
        with self.connection() as c:
            if provider is not None:
                provider = label(provider)
                alias = c.execute(
                    'SELECT account_id FROM runtime_account_aliases WHERE project=? AND provider=?',
                    (project, provider),
                ).fetchone()
                if alias and alias['account_id'] != account_id:
                    raise LLMError('account_identity_conflict')
                if not alias:
                    legacy_rows = c.execute(
                        'SELECT 1 FROM runtime_ledger WHERE project=? AND provider=? '
                        'AND account_id<>? LIMIT 1',
                        (project, provider, account_id),
                    ).fetchone()
                    legacy_provider = provider if project == 'ics' else project + '/' + provider
                    legacy_quota = c.execute(
                        'SELECT 1 FROM quota WHERE provider=? AND used>0 LIMIT 1',
                        (legacy_provider,),
                    ).fetchone() if legacy_provider != quota_provider else None
                    if legacy_rows or legacy_quota:
                        raise LLMError('account_identity_requires_reconciliation')
            quota_rows = c.execute(
                'SELECT day,used FROM quota WHERE provider=? AND day IN (?,?)',
                (quota_provider, previous_day, current_day),
            ).fetchall()
            daily_rows = c.execute(
                'SELECT day,COUNT(*) AS calls FROM runtime_ledger '
                'WHERE project=? AND account_id=? AND day IN (?,?) GROUP BY day',
                (project, account_id, previous_day, current_day),
            ).fetchall()
            rolling = c.execute(
                'SELECT COALESCE(SUM(calls),0) AS calls,'
                'COALESCE(SUM(tokens_est),0) AS tokens_est '
                'FROM runtime_ledger WHERE project=? AND account_id=? AND created_at>=?',
                (project, account_id, cutoff),
            ).fetchone()
        quota = {r['day']: r['used'] for r in quota_rows}
        daily = {r['day']: r['calls'] for r in daily_rows}
        reconciled = all(quota.get(day, 0) == daily.get(day, 0)
                         for day in (previous_day, current_day))
        return {
            'calls': max(rolling['calls'], sum(quota.values())),
            'tokens_est': rolling['tokens_est'] if reconciled else None,
            'reconciled': reconciled,
        }

    def provider_usage(self, project='ics', day=None):
        """Return reconciled rolling-24h usage; unmatched daily quota rows make tokens unknown."""
        day = day or utc()[:10]
        yesterday = (date.fromisoformat(day) - timedelta(days=1)).isoformat()
        cutoff = (datetime.now(timezone.utc) - timedelta(hours=24)).isoformat(timespec='seconds')
        with self.connection() as c:
            quota_rows = c.execute(
                'SELECT day,provider,used FROM quota WHERE day IN (?,?)',
                (yesterday, day),
            ).fetchall()
            daily_rows = c.execute(
                'SELECT day,provider,COUNT(*) AS calls FROM runtime_ledger '
                'WHERE project=? AND day IN (?,?) GROUP BY day,provider',
                (project, yesterday, day),
            ).fetchall()
            rolling_rows = c.execute(
                'SELECT provider,COALESCE(SUM(calls),0) AS calls,'
                'COALESCE(SUM(tokens_est),0) AS tokens_est FROM runtime_ledger '
                'WHERE project=? AND created_at>=? GROUP BY provider',
                (project, cutoff),
            ).fetchall()
        prefix = project + '/' if project != 'ics' else ''
        quota = {(row['day'], row['provider']): row['used'] for row in quota_rows}
        daily = {(row['day'], row['provider']): row['calls'] for row in daily_rows}
        rolling = {row['provider']: dict(calls=row['calls'], tokens_est=row['tokens_est'])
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
            record = rolling.get(provider, {'calls': 0, 'tokens_est': 0})
            # Legacy/shared daily counters can exist without matching runtime rows.
            # Preserve their consumed-call count conservatively instead of showing
            # zero; the mismatch still makes token usage UNKNOWN and blocks routing.
            quota_calls = sum(
                quota.get((quota_day, prefix + provider), 0)
                for quota_day in (yesterday, day)
            )
            result[provider] = {
                'calls': max(record['calls'], quota_calls),
                'tokens_est': record['tokens_est'] if reconciled else None,
            }
        return result


class PersistentRuntime:
    """Evolves Runtime through its provider port, with no business-domain coupling."""
    def __init__(self,provider,ledger,limits,*,project='ics',purpose='inference',namespace='public',
                 config_version='1',max_tokens=1200,budget=None,account_id=None):
        for v in (project,purpose,namespace,config_version):label(v)
        if getattr(provider,'project',project)!=project:raise ValueError('provider_project_mismatch')
        if provider.zero_cost is not True:raise ValueError('paid_provider_denied')
        self.provider,self.ledger,self.limits=provider,ledger,limits
        self.project,self.purpose,self.namespace,self.config_version=project,purpose,namespace,config_version
        self.account_id=label(account_id or provider.name)
        self.max_tokens,self.budget=max_tokens,budget

    def complete(self,messages,*,operation_id,json_mode=False,cache_allowed=False,
                 propagate_errors=False):
        label(operation_id)
        if type(cache_allowed) is not bool:raise ValueError('cache_opt_in_required')
        if type(propagate_errors) is not bool:raise ValueError('invalid_error_propagation')
        # Validate the exact same bounded message contract as Runtime, without reserving yet.
        if not isinstance(messages,list) or len(messages)>20 or any(not isinstance(m,dict) or set(m)!={'role','content'} or m['role'] not in ('system','user','assistant') or not isinstance(m['content'],str) for m in messages):
            raise LLMError('invalid_messages')
        serialized=canonical(messages)
        if len(serialized.encode())>24000:raise LLMError('input_too_large')
        key=hashlib.sha256(canonical([self.project,self.purpose,self.namespace,self.config_version,
              self.provider.name,getattr(self.provider,'cache_identity',self.provider.name),self.account_id,self.provider.model,self.max_tokens,json_mode,
              hashlib.sha256(serialized.encode()).hexdigest()]).encode()).hexdigest()
        self.ledger.check_operation(self.project,self.purpose,self.provider.name,operation_id,key)
        if cache_allowed:
            cached=self.ledger.lookup(key)
            if cached is not None:
                if propagate_errors:
                    cached=dict(cached)
                    cached['transport_calls']=0
                return cached
        provider=self.provider; ledger=self.ledger
        owner=self;reservation={};received={}
        class AccountedProvider:
            name=provider.name;model=provider.model;scope=provider.scope
            project=owner.project;zero_cost=provider.zero_cost
            def complete(self,msgs,**kwargs):
                try:
                    reservation.update(ledger.reserve(project=owner.project,purpose=owner.purpose,
                        provider=provider.name,model=provider.model,run_id=runtime.run_id,
                        operation_id=operation_id,request_hash=key,
                        tokens_est=len(serialized.encode())+owner.max_tokens,limits=owner.limits,
                        key=key if cache_allowed else None,account_id=owner.account_id))
                except LLMError as exc:
                    if propagate_errors and str(exc) in (
                        'daily_call_limit', 'provider_rolling_call_limit',
                        'provider_rolling_token_limit', 'model_rolling_call_limit',
                        'model_rolling_token_limit'
                    ):
                        raise PreDispatchCapacityError('quota_rejected_before_dispatch') from None
                    if propagate_errors and str(exc) in (
                        'purpose_call_limit', 'model_call_limit', 'daily_token_limit'
                    ):
                        raise PreDispatchPolicyError('global_limit_before_dispatch') from None
                    raise
                if reservation['status']=='CACHE':
                    r=reservation['result'];return Completion(r['text'],r['model'],r['usage'])
                if reservation['status']!='NEW':raise LLMError('operation_'+reservation['status'].lower())
                try:
                    result=provider.complete(msgs,**kwargs)
                    received['result']=result
                    return result
                except BaseException:
                    ledger.finish(reservation['id'],'UNKNOWN')
                    raise
        runtime=Runtime([AccountedProvider()],project=self.project,purpose=self.purpose,
                        budget=self.budget,max_tokens=self.max_tokens,max_cache_entries=0,
                        propagate_errors=propagate_errors)
        try:
            result=runtime.complete(messages,json_mode=json_mode)
        except BaseException as exc:
            if reservation.get('status')=='NEW' and 'result' in received:
                usage=getattr(received['result'],'usage',{})
                self.ledger.finish(reservation['id'],'UNKNOWN' if isinstance(exc,BudgetExceeded) else 'FAILED',
                                   tokens_actual=usage.get('total_tokens'))
            raise
        if reservation.get('status')=='NEW':
            usage=result.get('usage',{})
            no_echo=not any(m['content'] and m['content'] in result['text'] for m in messages)
            self.ledger.finish(reservation['id'],'COMPLETED',tokens_actual=usage.get('total_tokens'),
                result=result if cache_allowed and no_echo else None,
                cache=(key,self.namespace,self.config_version) if cache_allowed else None)
        if propagate_errors:
            result['transport_calls']=runtime.budget.calls
        return result
