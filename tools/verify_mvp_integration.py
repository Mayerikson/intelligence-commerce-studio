"""Offline cross-process homologation. Only disposable synthetic databases are used.
Run from an installed checkout: python -B -X dev tools/verify_mvp_integration.py
No external credentials, providers or operational databases are used.
"""
import contextlib
import hashlib
import http.client
import io
import json
import os
from datetime import datetime, timezone
from pathlib import Path
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import zipfile
from unittest.mock import patch


def offline(event, args):
    if event == 'socket.getaddrinfo' and args[0] == '127.0.0.1':
        return
    if event == 'socket.connect' and args[1][0] == '127.0.0.1':
        return
    if event in ('socket.connect', 'socket.sendto', 'socket.getaddrinfo', 'urllib.Request'):
        raise RuntimeError('External network forbidden')


sys.addaudithook(offline)
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
EVIDENCE = [dict(url='https://www.amazon.com.br/dp/SYNTHETIC',
                 observed_at='2026-12-13T00:00:00Z', fact='Synthetic test only',
                 limitation='No commercial evidence')]


def child_probe(path):
    from affiliate_automation.studio.store import Store
    from affiliate_automation.studio.providers import OpenRouter, Settings
    store = Store(path)
    try:
        settings = Settings(model='fixture/model:free', external_enabled=True, inference_external_authorized=True,
                            inference_cache_authorized=True,
                            cache_enabled=True, max_requests=1,
                            free_tier_plans=[{
                                'provider': 'openrouter', 'model': 'fixture/model:free',
                                'billing_mode': 'free_tier', 'verified_on': datetime.now(timezone.utc).date().isoformat(),
                                'evidence_url': 'https://openrouter.ai/docs/limits',
                                'evidence_kind': 'official_limits', 'account_region': 'BR',
                                'eligibility_verified': True, 'max_daily_calls': 100,
                                'max_daily_tokens': 100000, 'reserve_percent': 20,
                                'priority': 1, 'paid_fallbacks': False,
                                'base_url': 'https://openrouter.ai/api/v1',
                                'api_key_env': 'ICS_OPENROUTER_KEY',
                            }])
        response = io.BytesIO(json.dumps(dict(model=settings.model,
            choices=[dict(message=dict(content='Synthetic public summary'))],
            usage=dict(total_tokens=12))).encode())
        response.status = 200
        with patch.dict(os.environ, {'ICS_OPENROUTER_KEY': 'SYNTHETIC_TEST_KEY'}), \
                patch('urllib.request.build_opener') as transport:
            transport.return_value.open.return_value = response
            result = OpenRouter(settings, store).complete(
                [dict(role='user', content='SYNTHETIC_PROMPT_NOT_TO_PERSIST')])
            assert result['text'] == 'Synthetic public summary'
            calls = transport.return_value.open.call_count
        print(json.dumps(dict(transport_calls=calls,
            quota=store.db.execute('SELECT used FROM quota').fetchone()[0],
            ledger=store.db.execute('SELECT COUNT(*) FROM runtime_ledger').fetchone()[0],
            cache=store.db.execute('SELECT COUNT(*) FROM runtime_cache').fetchone()[0])))
    finally:
        store.db.close()


@contextlib.contextmanager
def running(path):
    process = subprocess.Popen([sys.executable, '-B', '-X', 'dev', __file__,
                                '--server', str(path)],
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    try:
        authority = process.stdout.readline().strip()
        assert re.fullmatch(r'127\.0\.0\.1:\d+', authority), 'Server failed to start'
        yield Client(authority)
    finally:
        process.terminate()
        out, err = process.communicate(timeout=10)
        assert not err, 'Child server stderr: ' + err


class Client:
    def __init__(self, authority):
        self.authority = authority
        self.headers = {}
        status, html, headers = self.request('GET', '/')
        assert status == 200
        nonce = re.search(r'<script nonce="([^"]+)"', html.decode()).group(1)
        self.headers = {'Cookie': headers['Set-Cookie'].split(';')[0],
                        'Origin': 'http://' + authority,
                        'Content-Type': 'application/json', 'X-ICS-Request': nonce}

    def request(self, method, path, data=None):
        conn = http.client.HTTPConnection(self.authority, timeout=10)
        try:
            conn.request(method, path, json.dumps(data) if data else None, self.headers)
            response = conn.getresponse()
            return response.status, response.read(), dict(response.getheaders())
        finally:
            conn.close()

    def action(self, op, data=None, binary=False):
        status, raw, _ = self.request('POST', '/api/action', dict(op=op, data=data or {}))
        assert status == 200, (op, status, raw.decode())
        return raw if binary else json.loads(raw)

    def state(self):
        status, raw, _ = self.request('GET', '/api/state')
        assert status == 200
        return json.loads(raw)


def probe(path):
    run = subprocess.run([sys.executable, '-B', '-X', 'dev', __file__, '--probe', str(path)],
                         capture_output=True, text=True, timeout=30, check=True)
    assert not run.stderr, run.stderr
    return json.loads(run.stdout)


def verify():
    from affiliate_automation.studio.scoring import WEIGHTS
    with tempfile.TemporaryDirectory(prefix='ics-homologation-') as folder:
        path = Path(folder) / 'synthetic.sqlite3'
        with running(path) as app:
            p = app.action('product', dict(id='TEST-INTEGRATED', name='Synthetic homologation product',
                category='Beleza e cuidados pessoais', historical_segment='B',
                status='candidate', evidence=EVIDENCE))
            p = app.action('approve_product', dict(id=p['id'], version=p['version'],
                identity_checked=True, evidence_checked=True, category_checked=True,
                rights_checked=True, owner_note='Synthetic homologation fixture: explicit owner review.'))
            offers = []
            for market, ident, url in [('Amazon', 'SYNTHETIC', EVIDENCE[0]['url']),
                    ('Mercado Livre', 'SYNTHETIC-ML', 'https://www.mercadolivre.com.br/p/SYNTHETIC')]:
                offers.append(app.action('offer', dict(product_id=p['id'], marketplace=market,
                    external_id=ident, url=url, price=40, commission_percent=10, available=True,
                    evidence=EVIDENCE, criteria={k: dict(value=90, source=EVIDENCE[0]['url'],
                    reason='Synthetic', observed_at=EVIDENCE[0]['observed_at']) for k in WEIGHTS})))
            assert len(app.state()['offers']) == 2
            assert offers[0]['score']['points'] == 90
            o = offers[0]
            o = app.action('link', dict(offer_id=o['id'], version=o['version'],
                affiliate_url=o['url']+'?tag=fixture', resolved_url=o['url'], note='Synthetic verification only',
                channels=['Instagram'], destination_matches=True, official_generator=True,
                tag_preserved=True, channel_allowed=True))
            c = app.action('generate', dict(product_id=p['id'], offer_id=o['id'], channels=['Instagram']))
            c = app.action('approve_content', dict(id=c['id'], version=c['version'],
                claims_checked=True, rights_checked=True, disclosure_checked=True,
                link_checked=True, rights_note='Synthetic only'))
            k = app.action('campaign', dict(name='Synthetic integration', content_ids=[c['id']]))
            k = app.action('approve_campaign', dict(id=k['id'], version=k['version'], destinations_checked=True))
            package = app.action('export', dict(id=k['id']), binary=True)
            with zipfile.ZipFile(io.BytesIO(package)) as archive:
                assert 'NOT_PUBLISHED' in archive.read('manifest.json').decode()
                assert len(archive.namelist()) >= 3
            before = probe(path)
            assert before == dict(transport_calls=1, quota=1, ledger=1, cache=1)
        with running(path) as app:
            state = app.state()
            assert len(state['products']) == 1 and len(state['offers']) == 2
            assert app.action('export', dict(id=k['id']), binary=True) == package
            after = probe(path)
            assert after == dict(transport_calls=0, quota=1, ledger=1, cache=1)
            backup = path.parent / app.action('backup')['backup']
        restored = path.parent / 'restored-separate.sqlite3'
        shutil.copyfile(backup, restored)
        with running(restored) as app:
            assert app.state()['products'] == state['products']
            assert app.state()['offers'] == state['offers']
            assert app.action('export', dict(id=k['id']), binary=True) == package
            assert probe(restored) == after
        for db in (path, backup, restored):
            with contextlib.closing(sqlite3.connect(db)) as conn:
                assert conn.execute('PRAGMA integrity_check').fetchone()[0] == 'ok'
                assert conn.execute('PRAGMA foreign_key_check').fetchall() == []
                dump = '\n'.join(conn.iterdump())
                for marker in ('SYNTHETIC_TEST_KEY', 'SYNTHETIC_PROMPT_NOT_TO_PERSIST'):
                    assert marker not in dump
        print(json.dumps(dict(result='PASS', platform=sys.platform,
            workflow='HTTP commercial + subprocess simulated runtime + app restart + separate restore',
            products=1, offers=2, score=90, before_restart=before, after_restart=after,
            backup_integrity='ok', restored_integrity='ok', sensitive_markers_absent=True,
            external_network='blocked by audit hook in every process',
            zip_sha256=hashlib.sha256(package).hexdigest()), indent=2))


if __name__ == '__main__':
    if len(sys.argv) == 3 and sys.argv[1] == '--server':
        from affiliate_automation.studio.web import server
        with server(Path(sys.argv[2])) as http:
            print(http.authority, flush=True)
            try:
                http.serve_forever()
            finally:
                http.studio.store.db.close()
    elif len(sys.argv) == 3 and sys.argv[1] == '--probe':
        child_probe(Path(sys.argv[2]))
    elif len(sys.argv) == 1:
        verify()
        print('::notice title=Integration summary::PASS HTTP commercial, simulated runtime, restart, quota/cache, backup and separate restore')
    else:
        raise SystemExit('No operational database argument accepted')
