"""Exact, fail-closed Windows DACL policy for the local ICS SQLite store.

The policy grants FILE_ALL_ACCESS only to the current operator SID and
NT AUTHORITY\\SYSTEM. Dedicated directories carry inheritable ACEs; SQLite
files and backups receive their own protected DACLs.
"""
from __future__ import annotations

import ctypes
import os
import stat
from pathlib import Path


_FILE_ALL_ACCESS = 0x001F01FF
_SE_FILE_OBJECT = 1
_OWNER_SECURITY_INFORMATION = 0x00000001
_DACL_SECURITY_INFORMATION = 0x00000004
_PROTECTED_DACL_SECURITY_INFORMATION = 0x80000000
_SE_DACL_PROTECTED = 0x1000
_ACL_REVISION = 2
_ACCESS_ALLOWED_ACE_TYPE = 0
_OBJECT_INHERIT_ACE = 0x01
_CONTAINER_INHERIT_ACE = 0x02
_INHERITED_ACE = 0x10
_TOKEN_QUERY = 0x0008
_TOKEN_USER_CLASS = 1
_ACL_SIZE_INFORMATION_CLASS = 2
_SECURITY_DESCRIPTOR_REVISION = 1
_ERROR_ALREADY_EXISTS = 183
_ERROR_FILE_EXISTS = 80
_DRIVE_FIXED = 3
_GENERIC_READ_WRITE = 0xC0000000
_FILE_SHARE_ALL = 0x00000007
_CREATE_NEW = 1
_FILE_ATTRIBUTE_NORMAL = 0x00000080
_FILE_ATTRIBUTE_DIRECTORY = 0x10
_FILE_ATTRIBUTE_REPARSE_POINT = 0x400
_SYSTEM_SID = "S-1-5-18"


def _require_windows():
    if os.name != "nt":
        raise OSError("A política de ACL Win32 só está disponível no Windows.")


def _api():
    _require_windows()
    from ctypes import wintypes

    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    advapi32 = ctypes.WinDLL("advapi32", use_last_error=True)

    kernel32.GetCurrentProcess.restype = wintypes.HANDLE
    kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
    kernel32.CloseHandle.restype = wintypes.BOOL
    kernel32.LocalFree.argtypes = [wintypes.HLOCAL]
    kernel32.LocalFree.restype = wintypes.HLOCAL
    kernel32.CreateDirectoryW.argtypes = [wintypes.LPCWSTR, wintypes.LPVOID]
    kernel32.CreateDirectoryW.restype = wintypes.BOOL
    kernel32.CreateFileW.argtypes = [
        wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, wintypes.LPVOID,
        wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE,
    ]
    kernel32.CreateFileW.restype = wintypes.HANDLE
    kernel32.GetDriveTypeW.argtypes = [wintypes.LPCWSTR]
    kernel32.GetDriveTypeW.restype = wintypes.UINT
    kernel32.GetVolumeInformationW.argtypes = [
        wintypes.LPCWSTR, wintypes.LPWSTR, wintypes.DWORD,
        ctypes.POINTER(wintypes.DWORD), ctypes.POINTER(wintypes.DWORD),
        ctypes.POINTER(wintypes.DWORD), wintypes.LPWSTR, wintypes.DWORD,
    ]
    kernel32.GetVolumeInformationW.restype = wintypes.BOOL
    kernel32.GetFileAttributesW.argtypes = [wintypes.LPCWSTR]
    kernel32.GetFileAttributesW.restype = wintypes.DWORD

    advapi32.OpenProcessToken.argtypes = [wintypes.HANDLE, wintypes.DWORD, ctypes.POINTER(wintypes.HANDLE)]
    advapi32.OpenProcessToken.restype = wintypes.BOOL
    advapi32.GetTokenInformation.argtypes = [wintypes.HANDLE, wintypes.DWORD, wintypes.LPVOID, wintypes.DWORD, ctypes.POINTER(wintypes.DWORD)]
    advapi32.GetTokenInformation.restype = wintypes.BOOL
    advapi32.ConvertStringSidToSidW.argtypes = [wintypes.LPCWSTR, ctypes.POINTER(wintypes.LPVOID)]
    advapi32.ConvertStringSidToSidW.restype = wintypes.BOOL
    advapi32.InitializeAcl.argtypes = [wintypes.LPVOID, wintypes.DWORD, wintypes.DWORD]
    advapi32.InitializeAcl.restype = wintypes.BOOL
    advapi32.AddAccessAllowedAceEx.argtypes = [wintypes.LPVOID, wintypes.DWORD, wintypes.DWORD, wintypes.DWORD, wintypes.LPVOID]
    advapi32.AddAccessAllowedAceEx.restype = wintypes.BOOL
    advapi32.InitializeSecurityDescriptor.argtypes = [wintypes.LPVOID, wintypes.DWORD]
    advapi32.InitializeSecurityDescriptor.restype = wintypes.BOOL
    advapi32.SetSecurityDescriptorOwner.argtypes = [wintypes.LPVOID, wintypes.LPVOID, wintypes.BOOL]
    advapi32.SetSecurityDescriptorOwner.restype = wintypes.BOOL
    advapi32.SetSecurityDescriptorDacl.argtypes = [wintypes.LPVOID, wintypes.BOOL, wintypes.LPVOID, wintypes.BOOL]
    advapi32.SetSecurityDescriptorDacl.restype = wintypes.BOOL
    advapi32.SetSecurityDescriptorControl.argtypes = [wintypes.LPVOID, wintypes.WORD, wintypes.WORD]
    advapi32.SetSecurityDescriptorControl.restype = wintypes.BOOL
    advapi32.SetNamedSecurityInfoW.argtypes = [
        wintypes.LPWSTR, wintypes.DWORD, wintypes.DWORD,
        wintypes.LPVOID, wintypes.LPVOID, wintypes.LPVOID, wintypes.LPVOID,
    ]
    advapi32.SetNamedSecurityInfoW.restype = wintypes.DWORD
    advapi32.GetNamedSecurityInfoW.argtypes = [
        wintypes.LPWSTR, wintypes.DWORD, wintypes.DWORD,
        ctypes.POINTER(wintypes.LPVOID), ctypes.POINTER(wintypes.LPVOID),
        ctypes.POINTER(wintypes.LPVOID), ctypes.POINTER(wintypes.LPVOID),
        ctypes.POINTER(wintypes.LPVOID),
    ]
    advapi32.GetNamedSecurityInfoW.restype = wintypes.DWORD
    advapi32.GetSecurityDescriptorControl.argtypes = [
        wintypes.LPVOID, ctypes.POINTER(wintypes.WORD), ctypes.POINTER(wintypes.DWORD),
    ]
    advapi32.GetSecurityDescriptorControl.restype = wintypes.BOOL
    advapi32.GetAclInformation.argtypes = [wintypes.LPVOID, wintypes.LPVOID, wintypes.DWORD, wintypes.DWORD]
    advapi32.GetAclInformation.restype = wintypes.BOOL
    advapi32.GetAce.argtypes = [wintypes.LPVOID, wintypes.DWORD, ctypes.POINTER(wintypes.LPVOID)]
    advapi32.GetAce.restype = wintypes.BOOL
    advapi32.EqualSid.argtypes = [wintypes.LPVOID, wintypes.LPVOID]
    advapi32.EqualSid.restype = wintypes.BOOL
    return kernel32, advapi32, wintypes


class _SID_AND_ATTRIBUTES(ctypes.Structure):
    _fields_ = [("Sid", ctypes.c_void_p), ("Attributes", ctypes.c_uint32)]


class _TOKEN_USER_STRUCT(ctypes.Structure):
    _fields_ = [("User", _SID_AND_ATTRIBUTES)]


class _SECURITY_ATTRIBUTES(ctypes.Structure):
    _fields_ = [
        ("nLength", ctypes.c_uint32),
        ("lpSecurityDescriptor", ctypes.c_void_p),
        ("bInheritHandle", ctypes.c_int),
    ]


class _ACL_SIZE_INFORMATION(ctypes.Structure):
    # Win32 ACL_SIZE_INFORMATION order is AceCount, AclBytesInUse, AclBytesFree.
    _fields_ = [
        ("AceCount", ctypes.c_uint32),
        ("AclBytesInUse", ctypes.c_uint32),
        ("AclBytesFree", ctypes.c_uint32),
    ]


class _ACE_HEADER(ctypes.Structure):
    _fields_ = [
        ("AceType", ctypes.c_ubyte),
        ("AceFlags", ctypes.c_ubyte),
        ("AceSize", ctypes.c_uint16),
    ]


def _win_error(message: str, code: int | None = None) -> OSError:
    if code is None:
        code = ctypes.get_last_error()
    return OSError(code, f"{message} (Win32={code})")


def _operator_sid(advapi32, kernel32, wintypes):
    token = wintypes.HANDLE()
    if not advapi32.OpenProcessToken(kernel32.GetCurrentProcess(), _TOKEN_QUERY, ctypes.byref(token)):
        raise _win_error("Não foi possível consultar o token do operador")
    try:
        needed = wintypes.DWORD()
        advapi32.GetTokenInformation(token, _TOKEN_USER_CLASS, None, 0, ctypes.byref(needed))
        if not needed.value:
            raise _win_error("Não foi possível dimensionar o SID do operador")
        buffer = ctypes.create_string_buffer(needed.value)
        if not advapi32.GetTokenInformation(token, _TOKEN_USER_CLASS, buffer, needed.value, ctypes.byref(needed)):
            raise _win_error("Não foi possível ler o SID do operador")
        user = ctypes.cast(buffer, ctypes.POINTER(_TOKEN_USER_STRUCT)).contents
        return buffer, user.User.Sid
    finally:
        kernel32.CloseHandle(token)


def _system_sid(advapi32, kernel32, wintypes):
    sid = wintypes.LPVOID()
    if not advapi32.ConvertStringSidToSidW(_SYSTEM_SID, ctypes.byref(sid)):
        raise _win_error("Não foi possível resolver o SID SYSTEM")
    return sid


def _build_acl(advapi32, operator_sid, system_sid, *, directory: bool):
    buffer = ctypes.create_string_buffer(4096)
    acl = ctypes.cast(buffer, ctypes.c_void_p)
    if not advapi32.InitializeAcl(acl, len(buffer), _ACL_REVISION):
        raise _win_error("Não foi possível inicializar a DACL")
    flags = (_OBJECT_INHERIT_ACE | _CONTAINER_INHERIT_ACE) if directory else 0
    for sid in (operator_sid, system_sid):
        if not advapi32.AddAccessAllowedAceEx(acl, _ACL_REVISION, flags, _FILE_ALL_ACCESS, sid):
            raise _win_error("Não foi possível adicionar ACE à DACL")
    return buffer, acl


def _owner_is_operator(path: Path, advapi32, operator_sid, kernel32, wintypes) -> bool:
    owner = wintypes.LPVOID()
    descriptor = wintypes.LPVOID()
    result = advapi32.GetNamedSecurityInfoW(
        str(path), _SE_FILE_OBJECT, _OWNER_SECURITY_INFORMATION,
        ctypes.byref(owner), None, None, None, ctypes.byref(descriptor),
    )
    if result:
        raise _win_error(f"Não foi possível conferir o proprietário de {path}", result)
    try:
        return bool(owner.value and advapi32.EqualSid(owner, operator_sid))
    finally:
        if descriptor.value:
            kernel32.LocalFree(descriptor)


def _set_exact_acl(path: Path, *, directory: bool) -> None:
    kernel32, advapi32, wintypes = _api()
    operator_buffer, operator_sid = _operator_sid(advapi32, kernel32, wintypes)
    system_sid = _system_sid(advapi32, kernel32, wintypes)
    acl_buffer, acl = _build_acl(advapi32, operator_sid, system_sid, directory=directory)
    try:
        if not _owner_is_operator(path, advapi32, operator_sid, kernel32, wintypes):
            raise PermissionError(
                f"O proprietário de {path} não é o operador atual; a ACL não será alterada."
            )
        # Keep the existing verified owner. Reassigning OWNER would require
        # WRITE_OWNER/SeTakeOwnership and is unnecessary for an owned object.
        security_info = _DACL_SECURITY_INFORMATION | _PROTECTED_DACL_SECURITY_INFORMATION
        result = advapi32.SetNamedSecurityInfoW(
            str(path), _SE_FILE_OBJECT, security_info,
            None, None, acl, None,
        )
        if result:
            raise _win_error(f"Não foi possível aplicar a ACL em {path}", result)
    finally:
        kernel32.LocalFree(system_sid)
    # Keep token and ACL buffers alive until SetNamedSecurityInfoW returns.
    _ = operator_buffer, acl_buffer


def verify_private_acl(path, *, directory: bool, return_reason: bool = False) -> bool | str:
    """Return True only for the exact protected two-SID DACL and owner policy."""
    kernel32, advapi32, wintypes = _api()
    operator_buffer, operator_sid = _operator_sid(advapi32, kernel32, wintypes)
    system_sid = _system_sid(advapi32, kernel32, wintypes)
    owner = wintypes.LPVOID()
    dacl = wintypes.LPVOID()
    descriptor = wintypes.LPVOID()
    try:
        result = advapi32.GetNamedSecurityInfoW(
            str(Path(path)), _SE_FILE_OBJECT,
            _OWNER_SECURITY_INFORMATION | _DACL_SECURITY_INFORMATION,
            ctypes.byref(owner), None, ctypes.byref(dacl), None,
            ctypes.byref(descriptor),
        )
        if result:
            raise _win_error(f"Não foi possível ler a ACL de {path}", result)
        if not owner.value or not dacl.value:
            return "owner SID or DACL is absent" if return_reason else False
        if not advapi32.EqualSid(owner, operator_sid):
            return "owner SID is not the current operator" if return_reason else False

        control = wintypes.WORD()
        revision = wintypes.DWORD()
        if not advapi32.GetSecurityDescriptorControl(descriptor, ctypes.byref(control), ctypes.byref(revision)):
            raise _win_error("Não foi possível ler os controles do descritor de segurança")
        if not (control.value & _SE_DACL_PROTECTED):
            return "DACL is not protected" if return_reason else False

        info = _ACL_SIZE_INFORMATION()
        if not advapi32.GetAclInformation(dacl, ctypes.byref(info), ctypes.sizeof(info), _ACL_SIZE_INFORMATION_CLASS):
            raise _win_error("Não foi possível ler a quantidade de ACEs")
        if info.AceCount != 2:
            return f"expected exactly 2 ACEs, found {info.AceCount}" if return_reason else False

        expected_flags = (_OBJECT_INHERIT_ACE | _CONTAINER_INHERIT_ACE) if directory else 0
        found_operator = False
        found_system = False
        for index in range(info.AceCount):
            ace = wintypes.LPVOID()
            if not advapi32.GetAce(dacl, index, ctypes.byref(ace)):
                raise _win_error("Não foi possível ler uma ACE")
            address = ctypes.cast(ace, ctypes.c_void_p).value
            header = ctypes.cast(ace, ctypes.POINTER(_ACE_HEADER)).contents
            if header.AceType != _ACCESS_ALLOWED_ACE_TYPE or header.AceFlags != expected_flags:
                return (f"ACE {index} type/flags mismatch: type={header.AceType}, "
                        f"flags=0x{header.AceFlags:02x}, expected_flags=0x{expected_flags:02x}") if return_reason else False
            mask = ctypes.c_uint32.from_address(address + 4).value
            if mask != _FILE_ALL_ACCESS:
                return f"ACE {index} mask mismatch: 0x{mask:08x}" if return_reason else False
            sid_pointer = ctypes.c_void_p(address + 8)
            if advapi32.EqualSid(sid_pointer, operator_sid):
                if found_operator:
                    return "duplicate operator ACE" if return_reason else False
                found_operator = True
            elif advapi32.EqualSid(sid_pointer, system_sid):
                if found_system:
                    return "duplicate SYSTEM ACE" if return_reason else False
                found_system = True
            else:
                # Reject all additional principals, including Administrators,
                # Users, Everyone, and Authenticated Users.
                return "unexpected principal SID in DACL" if return_reason else False
        if not found_operator or not found_system:
            return "operator or SYSTEM ACE is missing" if return_reason else False
        return True
    finally:
        if descriptor.value:
            kernel32.LocalFree(descriptor)
        kernel32.LocalFree(system_sid)
        _ = operator_buffer


def _assert_local_ntfs(path: Path) -> None:
    kernel32, _, wintypes = _api()
    absolute = Path(os.path.abspath(path))
    root = absolute.anchor
    if not root or root.startswith("\\\\"):
        raise PermissionError("O SQLite deve estar em volume local NTFS/ReFS; caminhos UNC/rede são rejeitados.")
    if kernel32.GetDriveTypeW(root) != _DRIVE_FIXED:
        raise PermissionError("O SQLite deve estar em disco local fixo; unidades de rede/removíveis são rejeitadas.")
    fs_name = ctypes.create_unicode_buffer(32)
    serial = wintypes.DWORD()
    max_component = wintypes.DWORD()
    flags = wintypes.DWORD()
    if not kernel32.GetVolumeInformationW(
        root, None, 0, ctypes.byref(serial), ctypes.byref(max_component),
        ctypes.byref(flags), fs_name, len(fs_name),
    ):
        raise _win_error("Não foi possível verificar o sistema de arquivos do volume")
    if fs_name.value.upper() not in {"NTFS", "REFS"}:
        raise PermissionError("O SQLite exige NTFS ou ReFS para aplicar e validar DACLs do Windows.")


def _assert_no_reparse_components(path: Path) -> None:
    absolute = Path(os.path.abspath(path))
    for candidate in reversed((absolute, *absolute.parents)):
        try:
            info = candidate.lstat()
        except FileNotFoundError:
            continue
        attributes = getattr(info, "st_file_attributes", 0)
        if attributes & _FILE_ATTRIBUTE_REPARSE_POINT:
            raise PermissionError(f"Links simbólicos/junctions não são aceitos no caminho do SQLite: {candidate}")


def _object_security_descriptor(advapi32, operator_sid, acl):
    descriptor_buffer = ctypes.create_string_buffer(1024)
    descriptor = ctypes.cast(descriptor_buffer, ctypes.c_void_p)
    if not advapi32.InitializeSecurityDescriptor(descriptor, _SECURITY_DESCRIPTOR_REVISION):
        raise _win_error("Não foi possível inicializar o descritor de segurança")
    if not advapi32.SetSecurityDescriptorOwner(descriptor, operator_sid, False):
        raise _win_error("Não foi possível definir o proprietário do diretório")
    if not advapi32.SetSecurityDescriptorDacl(descriptor, True, acl, False):
        raise _win_error("Não foi possível definir a DACL do diretório")
    if not advapi32.SetSecurityDescriptorControl(descriptor, _SE_DACL_PROTECTED, _SE_DACL_PROTECTED):
        raise _win_error("Não foi possível proteger a DACL do diretório")
    return descriptor_buffer, descriptor


def ensure_private_directory(path, *, create: bool, repair: bool) -> None:
    """Create or validate a dedicated folder; custom folders are never repaired."""
    target = Path(path)
    _assert_local_ntfs(target)
    _assert_no_reparse_components(target)
    if not target.exists():
        if not create:
            raise PermissionError("Diretório customizado não existe; crie-o e aplique a ACL aprovada antes de usar.")
        if not target.parent.is_dir():
            raise PermissionError("O diretório pai do ICS-Studio precisa existir antes da criação segura.")
        kernel32, advapi32, wintypes = _api()
        operator_buffer, operator_sid = _operator_sid(advapi32, kernel32, wintypes)
        system_sid = _system_sid(advapi32, kernel32, wintypes)
        acl_buffer, acl = _build_acl(advapi32, operator_sid, system_sid, directory=True)
        descriptor_buffer, descriptor = _object_security_descriptor(advapi32, operator_sid, acl)
        attributes = _SECURITY_ATTRIBUTES(
            ctypes.sizeof(_SECURITY_ATTRIBUTES), descriptor, False,
        )
        try:
            created = kernel32.CreateDirectoryW(str(target), ctypes.byref(attributes))
            if not created:
                error = ctypes.get_last_error()
                if error != _ERROR_ALREADY_EXISTS:
                    raise _win_error(f"Não foi possível criar o diretório privado {target}", error)
        finally:
            kernel32.LocalFree(system_sid)
            _ = operator_buffer, acl_buffer, descriptor_buffer
    if not target.is_dir():
        raise PermissionError("O caminho do SQLite não é um diretório.")
    if repair:
        _set_exact_acl(target, directory=True)
    reason = verify_private_acl(target, directory=True, return_reason=True)
    if reason is not True:
        raise PermissionError(
            "ACL customizada inválida: exige DACL protegida, proprietário operador e somente "
            f"operador + SYSTEM com controle total. Diagnóstico: {reason}."
        )




def create_private_database_file(path) -> bool:
    """Create a new SQLite/backup file with operator-owned protected DACL.

    Returns False when another actor created the path first; callers must then
    validate the existing object's owner and ACL instead of replacing it.
    """
    target = Path(os.path.abspath(path))
    _assert_local_ntfs(target)
    _assert_no_reparse_components(target)
    if not target.parent.is_dir():
        raise PermissionError("O diretório pai do SQLite precisa existir antes da criação segura.")
    if target.exists():
        return False

    kernel32, advapi32, wintypes = _api()
    operator_buffer, operator_sid = _operator_sid(advapi32, kernel32, wintypes)
    system_sid = _system_sid(advapi32, kernel32, wintypes)
    acl_buffer, acl = _build_acl(advapi32, operator_sid, system_sid, directory=False)
    descriptor_buffer, descriptor = _object_security_descriptor(advapi32, operator_sid, acl)
    attributes = _SECURITY_ATTRIBUTES(
        ctypes.sizeof(_SECURITY_ATTRIBUTES), descriptor, False,
    )
    try:
        handle = kernel32.CreateFileW(
            str(target), _GENERIC_READ_WRITE, _FILE_SHARE_ALL,
            ctypes.byref(attributes), _CREATE_NEW, _FILE_ATTRIBUTE_NORMAL, None,
        )
        invalid_handle = ctypes.c_void_p(-1).value
        if handle == invalid_handle:
            error = ctypes.get_last_error()
            if error in (_ERROR_FILE_EXISTS, _ERROR_ALREADY_EXISTS):
                return False
            raise _win_error(f"Não foi possível criar o arquivo SQLite privado {target}", error)
        kernel32.CloseHandle(handle)
    finally:
        kernel32.LocalFree(system_sid)
        _ = operator_buffer, acl_buffer, descriptor_buffer
    reason = verify_private_acl(target, directory=False, return_reason=True)
    if reason is not True:
        raise PermissionError(
            "O arquivo SQLite recém-criado não recebeu a DACL protegida aprovada. "
            f"Diagnóstico: {reason}."
        )
    return True


def protect_database_file(path, *, repair: bool) -> None:
    """Protect an owned regular SQLite/backup file or reject a noncompliant custom file."""
    target = Path(path)
    try:
        info = target.lstat()
    except FileNotFoundError:
        return
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
        raise PermissionError("SQLite/backup deve ser arquivo regular, sem links e pertencente à conta atual.")
    attributes = getattr(info, "st_file_attributes", 0)
    if attributes & (_FILE_ATTRIBUTE_REPARSE_POINT | _FILE_ATTRIBUTE_DIRECTORY):
        raise PermissionError("SQLite/backup não pode ser link simbólico, junction ou diretório.")
    if repair:
        _set_exact_acl(target, directory=False)
    reason = verify_private_acl(target, directory=False, return_reason=True)
    if reason is not True:
        raise PermissionError(
            "ACL do SQLite/backup inválida: exige DACL protegida, proprietário operador e "
            f"somente operador + SYSTEM com controle total. Diagnóstico: {reason}."
        )
