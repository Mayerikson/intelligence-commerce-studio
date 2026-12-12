"""Verify the frozen Python sources from ICS PR 27 before running native tests."""
import gc
import hashlib
from pathlib import Path
import platform
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
# Paths relative to the ZIP root. Git checkouts may convert LF to CRLF.
EXPECTED = {
    "src/affiliate_automation/__init__.py": "125e68b0d8a39b9d6235ebd052da07462613c307765ad4ca1c90db30c556d97a",
    "src/affiliate_automation/__main__.py": "935a1c1166b0c1ea35a82256345000bf2c73ded718d77773bc27a71ecce28f7d",
    "src/affiliate_automation/_windows_audit.py": "46634dfa24fdbff2bbf61ef3c78c54b0ed8b284e5d59239bbf78f7b99b7b6b9a",
    "src/affiliate_automation/cli.py": "c10a0c1f412be355a7f3cc22d81627ef64c72faff9234c63a83bd388e33d7962",
    "src/affiliate_automation/connectors/__init__.py": "c08c7383c48d947b7a9ef0b087cefec1743a701e09d476ea1777985770feaeb0",
    "src/affiliate_automation/connectors/json_file.py": "dc6dc0ef82b5d550cbb3829b4c7f5947eefe8b2a100508a7008e788b704dc92a",
    "src/affiliate_automation/connectors/openpost.py": "4d93d238c9fca4eba25126a41e9a55564a3041295ce35ce1e00380c3c84653ea",
    "src/affiliate_automation/content.py": "ff1771962adc8d51b7208115878d1f01151a2e442bebf9e2b0880df61c7f7674",
    "src/affiliate_automation/lab.py": "1a9750c83ee2468f4562dd98b519fd0d331960f7b2e1b01b93adc9dd736850dd",
    "src/affiliate_automation/models.py": "49db9e32d31fbd64fc6b116b41879ae6c86c0e5aebda955da814eab0956e7f90",
    "src/affiliate_automation/observability.py": "f7e1fbb9c5ff4320aa009289c715a0c06010b090916b55686d78d5e06f851160",
    "src/affiliate_automation/offline.py": "d6734ba390293f0206ff04a3c28d57a00073c330fa8b15658902b07115c74aab",
    "src/affiliate_automation/pipeline.py": "a9a8a6c6349dfaed4a93e59403568f0ab34738441140017ebc721ed9e1078432",
    "src/affiliate_automation/ports.py": "8165f84668a22eb1dfffc5fd2f78d3b9e0618b690c9c5bf107f5a86c169cc666",
    "src/affiliate_automation/signals.py": "7d1824c07b4e757f0e83cb5b2abdeff61cd79dce646166cf08f5f7e616dfe55b",
    "tests/python/test_automation.py": "5e72caaea3c98d90b70fb3be5f43bfa0c11147e4567a8bf383f427fbdf0ae0c5",
    "tests/python/test_offline_lab.py": "49c66a2a459948645ff80dd4d39b3db276120266572e8540552273001575c76c",
}


def main():
    print("ICS PR 27 | Ownership Compatibility 001", flush=True)
    print(platform.system(), platform.release(), sys.version)
    print("Interpreter:", sys.executable)
    print("Root:", ROOT)
    failures = []
    for folder in ("src/affiliate_automation", "tests/python"):
        for source in (ROOT / folder).rglob("*.py"):
            if source.relative_to(ROOT).as_posix() not in EXPECTED:
                failures.append(f"Unexpected: {source}")
    for name, expected in EXPECTED.items():
        path = ROOT / name
        if not path.is_file():
            failures.append(f"Missing: {path}")
            continue
        data = path.read_bytes().replace(b"\r\n", b"\n")
        actual = hashlib.sha256(data).hexdigest()
        if actual != expected:
            failures.append(f"Mismatch: {path} | SHA256 {actual}")
        if name.endswith("test_automation.py"):
            print("Set-Acl:", b"Set-Acl" in data, "icacls.exe:", b"icacls.exe" in data)
        if name.endswith("openpost.py"):
            print("exc.close():", b"exc.close()" in data)
    if failures:
        print(*failures, sep="\n")
        print("STOP: extract the pinned ZIP into a new empty directory.")
        return 2

    # -B alone prevents writes but can still read older cached bytecode.
    sys.dont_write_bytecode = True
    with tempfile.TemporaryDirectory() as cache:
        sys.pycache_prefix = cache
        sys.path[:0] = [str(ROOT / "src"), str(ROOT / "tests/python")]
        suite = unittest.defaultTestLoader.discover(str(ROOT / "tests/python"))
        for module, name in [
            ("test_automation", "tests/python/test_automation.py"),
            ("affiliate_automation.connectors.openpost", "src/affiliate_automation/connectors/openpost.py"),
            ("affiliate_automation.observability", "src/affiliate_automation/observability.py"),
        ]:
            loaded = getattr(sys.modules.get(module), "__file__", None)
            print(module, loaded, flush=True)
            if not loaded or Path(loaded).resolve() != (ROOT / name).resolve():
                print("STOP: unexpected import path or failed import.")
                return 2
        result = unittest.TextTestRunner(verbosity=2).run(suite)
        del suite
        gc.collect()
        if not result.wasSuccessful() or result.skipped or result.testsRun != 41:
            print("STOP: expected 41 passing tests and no skips.")
            return 1
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
