"""Append-only entity revisions, transactional events, quotas and cold recovery."""
from __future__ import annotations
from contextlib import contextmanager, closing
from uuid import uuid4
import hashlib
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path


def now():
    return datetime.now(timezone.utc).isoformat(timespec='seconds')


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, allow_nan=False,
                      separators=(',', ':'))


def digest(value):
    return hashlib.sha256(canonical(value).encode()).hexdigest()


class Store:
    backend = 'sqlite'

    def close(self):
        self.db.close()

    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(self.path)
        self.db.execute('PRAGMA foreign_keys=ON')
        self.db.executescript('''
        CREATE TABLE IF NOT EXISTS revisions(
          kind TEXT NOT NULL, id TEXT NOT NULL, version INTEGER NOT NULL,
          body TEXT NOT NULL, at TEXT NOT NULL, PRIMARY KEY(kind,id,version));
        CREATE TABLE IF NOT EXISTS events(
          seq INTEGER PRIMARY KEY, at TEXT NOT NULL, actor TEXT NOT NULL,
          action TEXT NOT NULL, ref TEXT NOT NULL, hash TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS quota(
          day TEXT NOT NULL, provider TEXT NOT NULL, used INTEGER NOT NULL,
          PRIMARY KEY(day,provider));
        ''')

    @contextmanager
    def atomic(self):
        # Acquire SQLite's reserved writer lock before reading approval inputs.
        # Nested operations use savepoints under the same transaction.
        if not self.db.in_transaction:
            self.db.execute('BEGIN IMMEDIATE')
            try:
                yield
                self.db.commit()
            except Exception:
                self.db.rollback()
                raise
            return
        point='s'+uuid4().hex
        self.db.execute('SAVEPOINT '+point)
        try:
            yield
            self.db.execute('RELEASE SAVEPOINT '+point)
        except Exception:
            self.db.execute('ROLLBACK TO SAVEPOINT '+point)
            self.db.execute('RELEASE SAVEPOINT '+point)
            raise

    def lock_evidence_source(self, source_id: str) -> None:
        if not isinstance(source_id, str) or not source_id:
            raise ValueError('invalid_evidence_source_id')
        # BEGIN IMMEDIATE in atomic() serializes SQLite writers globally.
        if not self.db.in_transaction:
            raise RuntimeError('evidence_source_lock_requires_transaction')

    def get(self, kind, ident):
        row = self.db.execute('SELECT version,body FROM revisions WHERE kind=? AND id=? '
                              'ORDER BY version DESC LIMIT 1',(kind,ident)).fetchone()
        if not row:
            raise ValueError('Registro não encontrado')
        return dict(json.loads(row[1]), id=ident, version=row[0])

    def list(self, kind):
        ids = self.db.execute('SELECT DISTINCT id FROM revisions WHERE kind=? ORDER BY id',
                              (kind,)).fetchall()
        return [self.get(kind, row[0]) for row in ids]

    def put(self, kind, ident, body, expected=0, actor='owner'):
        clean = {k:v for k,v in body.items() if k not in ('version','id')}
        try:
            old = self.get(kind,ident)
        except ValueError:
            old = {'version':0}
        if old['version'] != expected:
            raise ValueError('Versão mudou. Atualize antes de editar.')
        old_clean = {k:v for k,v in old.items() if k not in ('version','id')}
        if old['version'] and canonical(old_clean)==canonical(clean):
            return old
        version=expected+1
        with self.atomic():
            self.db.execute('INSERT INTO revisions VALUES(?,?,?,?,?)',
                            (kind,ident,version,canonical(clean),now()))
            self.db.execute('INSERT INTO events(at,actor,action,ref,hash) VALUES(?,?,?,?,?)',
                            (now(),actor,kind+'.saved',ident,digest(clean)))
        return self.get(kind,ident)

    def reserve(self, provider, limit):
        day=now()[:10]
        with self.atomic():
            self.db.execute('INSERT OR IGNORE INTO quota VALUES(?,?,0)',(day,provider))
            cursor=self.db.execute('UPDATE quota SET used=used+1 WHERE day=? AND provider=? AND used<?',
                                   (day,provider,limit))
            if cursor.rowcount!=1:
                raise ValueError('Limite diário de requisições atingido. Sem nova tentativa automática.')

    def backup(self, target=None):
        target = Path(target) if target is not None else self.path.parent/(
            'backup-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%f')+'.sqlite3'
        )
        with closing(sqlite3.connect(target)) as copy:
            self.db.backup(copy)
            if copy.execute('PRAGMA integrity_check').fetchone()[0]!='ok':
                raise ValueError('Backup inválido')
        return target

    def events(self, limit=50, before_seq=None):
        if type(limit) is not int or not 1 <= limit <= 100:
            raise ValueError('invalid_event_page_size')
        if before_seq is not None and (type(before_seq) is not int or before_seq < 1):
            raise ValueError('invalid_event_cursor')
        if before_seq is None:
            rows = self.db.execute(
                'SELECT seq,at,actor,action,ref,hash FROM events ORDER BY seq DESC LIMIT ?',
                (limit + 1,),
            ).fetchall()
        else:
            rows = self.db.execute(
                'SELECT seq,at,actor,action,ref,hash FROM events WHERE seq < ? ORDER BY seq DESC LIMIT ?',
                (before_seq, limit + 1),
            ).fetchall()
        return [dict(zip(('seq','at','actor','action','ref','hash'), row)) for row in rows]

    def history(self, kind, ident):
        return [dict(version=v,body=json.loads(b),at=t) for v,b,t in self.db.execute(
            'SELECT version,body,at FROM revisions WHERE kind=? AND id=? ORDER BY version',
            (kind,ident))]
