"""Security regressions adapted from PR #27 cdd5441, no external calls."""
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from affiliate_automation.observability import JSONLAuditSink

def assert_private(test: unittest.TestCase, path: Path) -> None:
    if os.name == "nt":
        # Independent of the production ctypes bindings. Compare SIDs, not
        # localized account names or the Windows emulation of st_mode.
        run_acl_check(path, """
$me = [System.Security.Principal.WindowsIdentity]::GetCurrent().User
$sid = [System.Security.Principal.SecurityIdentifier]
$rules = @($acl.GetAccessRules($true, $true, $sid))
if ($acl.GetOwner($sid).Value -ne $me.Value) { throw 'Wrong owner' }
if (!$acl.AreAccessRulesProtected) { throw 'Inheritance enabled' }
if ($rules.Count -ne 1) { throw 'Unexpected rule count' }
$r = $rules[0]
if ($r.IsInherited -or $r.IdentityReference.Value -ne $me.Value) { throw 'Wrong trustee' }
if ($r.AccessControlType -ne 'Allow' -or $r.FileSystemRights -ne 'FullControl') { throw 'Wrong rights' }
""")
    else:
        test.assertEqual(os.stat(path).st_mode & 0o7777, 0o600)
        test.assertEqual(os.stat(path).st_uid, os.geteuid())


def run_acl_check(path: Path, script: str) -> str:
    powershell = Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
    # .NET Framework API avoids PowerShell module autoloading inherited from
    # a hosted pwsh parent; the ACL checks below remain independent and exact.
    result = subprocess.run(
        [str(powershell), "-NoLogo", "-NoProfile", "-NonInteractive", "-Command",
         "$ErrorActionPreference='Stop'; $acl=[System.IO.File]::GetAccessControl($env:ICS_TEST_FILE);" + script],
        env={**os.environ, "ICS_TEST_FILE": str(path)}, check=False, timeout=30,
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
    )
    if result.returncode:
        raise AssertionError("Independent ACL inspection failed: " + result.stderr[-3000:])
    return result.stdout.strip()


class AuditPortabilityTests(unittest.TestCase):
    def test_rejects_mismatched_principal_before_repair(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "owned.jsonl"
            sink = JSONLAuditSink(path)
            sink.record(run_id="initial", event="test", status="ok")
            before = path.read_bytes()
            if os.name == "nt":
                principal, other = "affiliate_automation._windows_audit._user", "S-1-1-0"
                repair = "affiliate_automation._windows_audit._set_security"
            else:
                principal, other = "os.geteuid", os.geteuid() + 1
                repair = "os.fchmod"
            # Simulate only the caller identity. Read the real owner from disk.
            with patch(principal, return_value=other), patch(repair) as change:
                with self.assertRaises(PermissionError):
                    sink.record(run_id="forbidden", event="test", status="ok")
                change.assert_not_called()
            self.assertEqual(path.read_bytes(), before)
            assert_private(self, path)

    def test_default_owner_of_preexisting_file(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "default.jsonl"
            path.write_text("", encoding="utf-8")
            owner = "user"
            if os.name == "nt":
                owner = run_acl_check(path, """
$me = [System.Security.Principal.WindowsIdentity]::GetCurrent().User
$owner = $acl.GetOwner([System.Security.Principal.SecurityIdentifier])
if ($owner.Equals($me)) { 'user' }
elseif ($owner.IsWellKnown([System.Security.Principal.WellKnownSidType]::BuiltinAdministratorsSid)) {
    'administrators'
} else { 'other' }
""")
                self.assertIn(owner, {"user", "administrators", "other"})
                print("Default Windows owner class:", owner, flush=True)
            sink = JSONLAuditSink(path)
            if owner == "user":
                sink.record(run_id="accepted", event="test", status="ok")
                self.assertEqual(json.loads(path.read_bytes())["run_id"], "accepted")
                assert_private(self, path)
            else:
                with patch("affiliate_automation._windows_audit._set_security") as change:
                    with self.assertRaisesRegex(PermissionError, "outro titular"):
                        sink.record(run_id="denied", event="test", status="ok")
                    change.assert_not_called()
                self.assertEqual(path.read_bytes(), b"")

    def test_private_creation_reopen_and_nested_redaction(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "dados de teste" / "ação.jsonl"
            for i in range(2):
                JSONLAuditSink(path).record(
                    run_id=str(i), event="ação", status="ok",
                    details={"cookie": "synthetic-cookie", "items": [
                        {"password": "synthetic-pass", "text": "Bearer synthetic-value"},
                        "client_secret=synthetic-key", "visível",
                    ]},
                )
                assert_private(self, path)
            data = path.read_bytes()
            self.assertNotIn(b"synthetic-", data)
            self.assertNotIn(b"cookie", data)
            self.assertEqual(data.count(b"\n"), 2)
            records = [json.loads(line) for line in data.splitlines()]
            self.assertEqual([r["run_id"] for r in records], ["0", "1"])
            self.assertEqual(records[1]["details"]["items"][-1], "visível")
            self.assertEqual(records[0]["details"]["items"][0]["password"], "[REDACTED]")

    def test_refuses_hard_links_without_changing_contents(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "audit.jsonl"
            path.write_bytes(b"existing")
            os.link(path, path.with_suffix(".alias"))
            with self.assertRaises(OSError):
                JSONLAuditSink(path).record(run_id="r", event="test", status="ok")
            self.assertEqual(path.read_bytes(), b"existing")

    def test_short_writes_and_no_progress(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "audit.jsonl"
            sink = JSONLAuditSink(path)
            write = os.write
            with patch("os.write", side_effect=lambda fd, data: write(fd, data[:11])):
                sink.record(run_id="partial", event="test", status="ok")
            before = path.read_bytes()
            self.assertEqual(json.loads(before)["run_id"], "partial")
            with patch("os.write", return_value=0), self.assertRaises(OSError):
                sink.record(run_id="error", event="test", status="ok")
            self.assertEqual(path.read_bytes(), before)

    def test_protection_failure_prevents_append(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "audit.jsonl"
            sink = JSONLAuditSink(path)
            sink.record(run_id="first", event="test", status="ok")
            before = path.read_bytes()
            target = ("affiliate_automation._windows_audit._set_security"
                      if os.name == "nt" else "os.fchmod")
            with patch(target, side_effect=PermissionError("denied")), self.assertRaises(PermissionError):
                sink.record(run_id="second", event="test", status="ok")
            self.assertEqual(path.read_bytes(), before)
            path.rename(path.with_suffix(".closed"))

    if os.name == "nt":
        def test_windows_private_at_creation_even_before_repair(self):
            with tempfile.TemporaryDirectory() as temp:
                path = Path(temp) / "new.jsonl"
                with patch("affiliate_automation._windows_audit._set_security", return_value=5):
                    with self.assertRaises(OSError):
                        JSONLAuditSink(path).record(run_id="1", event="test", status="ok")
                self.assertEqual(path.read_bytes(), b"")
                assert_private(self, path)

        def test_windows_replaces_extra_ace_on_reopen(self):
            with tempfile.TemporaryDirectory() as temp:
                path = Path(temp) / "acl.jsonl"
                sink = JSONLAuditSink(path)
                sink.record(run_id="1", event="test", status="ok")
                assert_private(self, path)
                # Change only the disposable file's DACL. No owner, group or
                # audit policy update. Numeric SID works on localized Windows.
                icacls = Path(os.environ["SystemRoot"]) / "System32/icacls.exe"
                subprocess.run(
                    [str(icacls), str(path), "/grant", "*S-1-1-0:R"],
                    check=True, timeout=30,
                )
                # Independently verify the extra grant before exercising repair.
                run_acl_check(path, """
$sid = [System.Security.Principal.SecurityIdentifier]
$rules = @($acl.GetAccessRules($true, $true, $sid))
$read = [System.Security.AccessControl.FileSystemRights]::ReadData
$extra = @($rules | Where-Object {
    $_.IdentityReference.Value -eq 'S-1-1-0' -and
    !$_.IsInherited -and $_.AccessControlType -eq 'Allow' -and
    ($_.FileSystemRights -band $read) -eq $read
})
if ($rules.Count -ne 2 -or $extra.Count -ne 1) {
    throw 'Expected a second explicit Everyone read ACE before reopening'
}
""")
                JSONLAuditSink(path).record(run_id="2", event="test", status="ok")
                assert_private(self, path)
                records = [json.loads(line) for line in path.read_bytes().splitlines()]
                self.assertEqual([row["run_id"] for row in records], ["1", "2"])

        def test_windows_rejects_unverified_acl_before_write(self):
            with tempfile.TemporaryDirectory() as temp:
                path = Path(temp) / "acl.jsonl"
                with patch("affiliate_automation._windows_audit._control", return_value=True):
                    with self.assertRaises(PermissionError):
                        JSONLAuditSink(path).record(run_id="1", event="test", status="ok")
                self.assertEqual(path.read_bytes(), b"")
                assert_private(self, path)
    else:
        def test_posix_private_at_creation_even_before_repair(self):
            with tempfile.TemporaryDirectory() as temp:
                path = Path(temp) / "new.jsonl"
                with patch("os.fchmod", side_effect=PermissionError("denied")):
                    with self.assertRaises(PermissionError):
                        JSONLAuditSink(path).record(run_id="1", event="test", status="ok")
                self.assertEqual(path.read_bytes(), b"")
                self.assertEqual(path.stat().st_mode & 0o077, 0)

        def test_posix_repairs_mode_after_reopen(self):
            with tempfile.TemporaryDirectory() as temp:
                path = Path(temp) / "audit.jsonl"
                sink = JSONLAuditSink(path)
                sink.record(run_id="1", event="test", status="ok")
                os.chmod(path, 0o666)
                sink.record(run_id="2", event="test", status="ok")
                assert_private(self, path)
                self.assertEqual(len(path.read_bytes().splitlines()), 2)

        def test_posix_rejects_symlink_and_unverified_mode(self):
            with tempfile.TemporaryDirectory() as temp:
                path = Path(temp) / "audit.jsonl"
                path.write_bytes(b"existing")
                os.chmod(path, 0o644)
                alias = path.with_suffix(".alias")
                alias.symlink_to(path)
                with self.assertRaises(OSError):
                    JSONLAuditSink(alias).record(run_id="1", event="test", status="ok")
                with patch("os.fchmod"), self.assertRaises(PermissionError):
                    JSONLAuditSink(path).record(run_id="2", event="test", status="ok")
                self.assertEqual(path.read_bytes(), b"existing")

