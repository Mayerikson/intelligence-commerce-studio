"""Complete offline regression suite; PostgreSQL contracts run in the dedicated service workflow."""
import gc
from pathlib import Path
import sys
import unittest
import warnings

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))


def offline(event, args):
    if event == 'socket.getaddrinfo' and args[0] == '127.0.0.1':
        return
    if event == 'socket.connect' and args[1][0] == '127.0.0.1':
        return
    if event in ('socket.connect', 'socket.sendto', 'socket.getaddrinfo', 'urllib.Request'):
        raise RuntimeError('External network forbidden during tests')


sys.addaudithook(offline)
with warnings.catch_warnings(record=True) as seen:
    warnings.simplefilter('always', ResourceWarning)
    discovered = unittest.defaultTestLoader.discover(str(ROOT / 'tests/python'), pattern='test*.py')
    postgres_modules = {
        'test_postgres_store', 'test_postgres_ledger',
        'test_postgres_port_contract', 'test_postgres_llm_account_quota',
    }

    def offline_only(suite):
        filtered = unittest.TestSuite()
        for item in suite:
            if isinstance(item, unittest.TestSuite):
                filtered.addTests(offline_only(item))
            elif not any(module in item.id() for module in postgres_modules):
                filtered.addTest(item)
        return filtered

    suite = offline_only(discovered)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    gc.collect()
for test, detail in result.failures + result.errors:
    safe = detail.replace('%', '%25').replace('\r', '%0D').replace('\n', '%0A')
    print('::error title=' + test.id() + '::' + safe, flush=True)
resources = [w for w in seen if issubclass(w.category, ResourceWarning)]
for warning in seen:
    sys.stderr.write(warnings.formatwarning(warning.message, warning.category,
                                           warning.filename, warning.lineno))
print(f'::notice title=Regression summary::RESULT tests={result.testsRun} failures={len(result.failures)} '
      f'errors={len(result.errors)} skips={len(result.skipped)} resource_warnings={len(resources)}')
sys.exit(int(not result.wasSuccessful() or not result.testsRun or bool(result.skipped) or bool(resources)))
