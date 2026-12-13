"""Private JSONL files on Windows. Only imported by the Windows writer."""

from __future__ import annotations

import ctypes as ct
import msvcrt
import os
from ctypes.wintypes import BOOL, DWORD, HANDLE, LPCWSTR, LPWSTR, WORD
from pathlib import Path

P = ct.c_void_p
OUT = ct.POINTER(P)
kernel = ct.WinDLL("kernel32", use_last_error=True)
advapi = ct.WinDLL("advapi32", use_last_error=True)


class SecurityAttributes(ct.Structure):
    _fields_ = [("size", DWORD), ("descriptor", P), ("inherit", BOOL)]


class FileInfo(ct.Structure):
    # BY_HANDLE_FILE_INFORMATION: attributes, three FILETIMEs, volume, size,
    # hard link count and file index. All fields have DWORD alignment.
    _fields_ = [
        ("attributes", DWORD),
        ("times", DWORD * 6),
        ("volume", DWORD),
        ("size", DWORD * 2),
        ("links", DWORD),
        ("index", DWORD * 2),
    ]


def _api(library, name, result, *args):
    fn = getattr(library, name)
    fn.argtypes = args
    fn.restype = result
    return fn


_current = _api(kernel, "GetCurrentProcess", HANDLE)
_close = _api(kernel, "CloseHandle", BOOL, HANDLE)
_free = _api(kernel, "LocalFree", P, P)
_open_token = _api(advapi, "OpenProcessToken", BOOL, HANDLE, DWORD, OUT)
_token_info = _api(advapi, "GetTokenInformation", BOOL, HANDLE, DWORD, P, DWORD, P)
_sid_string = _api(advapi, "ConvertSidToStringSidW", BOOL, P, OUT)
_from_sddl = _api(
    advapi,
    "ConvertStringSecurityDescriptorToSecurityDescriptorW",
    BOOL,
    LPCWSTR,
    DWORD,
    OUT,
    P,
)
_create = _api(
    kernel,
    "CreateFileW",
    HANDLE,
    LPCWSTR,
    DWORD,
    DWORD,
    ct.POINTER(SecurityAttributes),
    DWORD,
    DWORD,
    HANDLE,
)
_file_info = _api(
    kernel, "GetFileInformationByHandle", BOOL, HANDLE, ct.POINTER(FileInfo)
)
_volume = _api(
    kernel,
    "GetVolumeInformationByHandleW",
    BOOL,
    HANDLE,
    LPWSTR,
    DWORD,
    P,
    P,
    P,
    LPWSTR,
    DWORD,
)
_read_security = _api(
    advapi, "GetSecurityInfo", DWORD, HANDLE, DWORD, DWORD, OUT, OUT, OUT, OUT, OUT
)
_control = _api(advapi, "GetSecurityDescriptorControl", BOOL, P, P, P)
_dacl = _api(advapi, "GetSecurityDescriptorDacl", BOOL, P, P, OUT, P)
_set_security = _api(advapi, "SetSecurityInfo", DWORD, HANDLE, DWORD, DWORD, P, P, P, P)
_ace = _api(advapi, "GetAce", BOOL, P, DWORD, OUT)

SE_FILE_OBJECT = 1
OWNER_SECURITY_INFORMATION = 1
DACL_SECURITY_INFORMATION = 4
PROTECTED_DACL_SECURITY_INFORMATION = 0x80000000
SE_DACL_PROTECTED = 0x1000
FILE_PERSISTENT_ACLS = 0x08
FILE_ATTRIBUTE_REPARSE_POINT = 0x400
FILE_ATTRIBUTE_DIRECTORY = 0x10
OPEN_ALWAYS = 4
FILE_FLAG_OPEN_REPARSE_POINT = 0x00200000
GENERIC_WRITE = 0x40000000
FILE_READ_ATTRIBUTES = 0x80
READ_CONTROL = 0x20000
WRITE_DAC = 0x40000


def _check(ok):
    if not ok:
        raise ct.WinError(ct.get_last_error())


def _sid_text(sid):
    result = P()
    _check(_sid_string(sid, ct.byref(result)))
    try:
        return ct.wstring_at(result)
    finally:
        _free(result)


def _user():
    token = HANDLE()
    _check(_open_token(_current(), 8, ct.byref(token)))  # TOKEN_QUERY
    try:
        size = DWORD()
        _token_info(token, 1, None, 0, ct.byref(size))  # TokenUser
        _check(size.value)
        buffer = ct.create_string_buffer(size.value)
        _check(_token_info(token, 1, buffer, size, ct.byref(size)))
        # TOKEN_USER starts with SID_AND_ATTRIBUTES.Sid.
        return _sid_text(P.from_buffer(buffer))
    finally:
        _close(token)


def _sole_ace(acl):
    # ACL.AceCount is a WORD at offset 4. Compare the complete ACE including
    # its type, flags, access mask and SID against our OS-built descriptor.
    if not acl or WORD.from_address(acl.value + 4).value != 1:
        raise PermissionError("DACL ausente ou com permissões adicionais")
    entry = P()
    _check(_ace(acl, 0, ct.byref(entry)))
    return ct.string_at(entry, WORD.from_address(entry.value + 2).value)


def _inspect(handle, user, expected=None):
    owner, acl, descriptor = P(), P(), P()
    error = _read_security(
        handle,
        SE_FILE_OBJECT,
        OWNER_SECURITY_INFORMATION | DACL_SECURITY_INFORMATION,
        ct.byref(owner),
        None,
        ct.byref(acl),
        None,
        ct.byref(descriptor),
    )
    if error:
        raise ct.WinError(error)
    try:
        if not owner or _sid_text(owner) != user:
            raise PermissionError("Arquivo de auditoria de outro titular")
        if expected is not None:
            flags = WORD()
            _check(_control(descriptor, ct.byref(flags), ct.byref(DWORD())))
            if not flags.value & SE_DACL_PROTECTED or _sole_ace(acl) != expected:
                raise PermissionError("A proteção da auditoria não foi confirmada")
    finally:
        _free(descriptor)


def _secure(handle, user, descriptor):
    info = FileInfo()
    _check(_file_info(handle, ct.byref(info)))
    if info.links != 1 or info.attributes & (
        FILE_ATTRIBUTE_REPARSE_POINT | FILE_ATTRIBUTE_DIRECTORY
    ):
        raise PermissionError("A auditoria exige arquivo regular sem links")
    flags = DWORD()
    _check(_volume(handle, None, 0, None, None, ct.byref(flags), None, 0))
    if not flags.value & FILE_PERSISTENT_ACLS:
        raise PermissionError("O volume não oferece ACLs persistentes")
    _inspect(handle, user)
    present, acl = BOOL(), P()
    _check(_dacl(descriptor, ct.byref(present), ct.byref(acl), ct.byref(BOOL())))
    if not present:
        raise PermissionError("DACL obrigatória")
    expected = _sole_ace(acl)
    error = _set_security(
        handle,
        SE_FILE_OBJECT,
        PROTECTED_DACL_SECURITY_INFORMATION | DACL_SECURITY_INFORMATION,
        None,
        None,
        acl,
        None,
    )
    if error:
        raise ct.WinError(error)
    _inspect(handle, user, expected)


def open_private(path: Path) -> int:
    """Install the DACL at creation, harden existing files and verify the same handle."""
    full = os.path.abspath(path)
    if full.startswith("\\\\") or ":" in os.path.splitdrive(full)[1]:
        raise PermissionError("Use um arquivo local sem fluxos alternativos")
    user = _user()
    descriptor = P()
    # Explicit owner (also for elevated processes), protected DACL, file full
    # access for this SID only. Never grant a group or use a NULL DACL.
    _check(_from_sddl(f"O:{user}D:P(A;;FA;;;{user})", 1, ct.byref(descriptor), None))
    try:
        attrs = SecurityAttributes(ct.sizeof(SecurityAttributes), descriptor, False)
        handle = _create(
            full,
            GENERIC_WRITE | FILE_READ_ATTRIBUTES | READ_CONTROL | WRITE_DAC,
            0,
            ct.byref(attrs),
            OPEN_ALWAYS,
            FILE_FLAG_OPEN_REPARSE_POINT,
            None,
        )
        _check(handle != P(-1).value)
        try:
            _secure(handle, user, descriptor)
            # The CRT takes ownership only on successful conversion.
            return msvcrt.open_osfhandle(
                handle, os.O_WRONLY | os.O_APPEND | os.O_BINARY
            )
        except BaseException:
            _close(handle)
            raise
    finally:
        _free(descriptor)
