# ICS local SQLite — Windows ACL policy

Status: approved by the repository owner on 15/12/2026.

## Exact access-control policy

The dedicated `%LOCALAPPDATA%\\ICS-Studio` directory and the SQLite database/backup files are owned by the SID of the Windows account running the ICS process.

The only allowed DACL principals are:

| Principal | SID | Directory rights | File rights |
|---|---|---|---|
| Current operator | Resolved from the process token at runtime | Full control; object/container inheritance | Full control |
| `NT AUTHORITY\\SYSTEM` | `S-1-5-18` | Full control; object/container inheritance | Full control |
| Everyone | `S-1-1-0` | No ACE | No ACE |
| BUILTIN\\Users | `S-1-5-32-545` | No ACE | No ACE |
| Authenticated Users | `S-1-5-11` | No ACE | No ACE |
| BUILTIN\\Administrators | `S-1-5-32-544` | No explicit ACE | No explicit ACE |

The DACL is protected from parent inheritance. The directory's two allowed ACEs carry `OBJECT_INHERIT_ACE` and `CONTAINER_INHERIT_ACE`, so SQLite sidecar files such as `-wal` and `-shm` inherit the same two principals. Database and backup files receive their own protected DACLs with exactly two non-inheritable ACEs.

The implementation verifies the owner SID, the protected-DACL control bit, the exact ACE count, ACE type, access mask, inheritance flags, and both SIDs. Any additional or missing ACE fails closed. No ACE is created for Administrators, Users, Everyone, or Authenticated Users.

**Scope clarification:** the absence of an Administrators ACE is not a claim that a Windows local administrator is technically unable to take ownership or exercise OS-level administrative privileges. The policy controls explicit object DACL grants.

## Path policy

- The default app directory may be created securely or have its DACL repaired to this policy only when its existing owner is already the current operator. If the owner is another SID, the operation fails closed; it does not take ownership.
- A custom directory is never modified; it must already have the exact protected DACL and operator ownership.
- Existing default database files may have their DACL repaired only when already owned by the operator. Existing custom database/backup files must already have the exact protected DACL. New database and backup files are created with an explicit owner and protected DACL using `CreateFileW(CREATE_NEW)` before SQLite opens them.
- UNC paths, mapped/network drives, removable drives, non-NTFS/ReFS volumes, symbolic links, junctions, non-regular files, and multiply-linked database files are rejected.
- Existing database data is not migrated, copied, or deleted by ACL enforcement.
- The parent `%LOCALAPPDATA%` directory is not modified.

## Implementation

The Win32 implementation uses `OpenProcessToken` and `GetTokenInformation` to resolve the current operator SID, `ConvertStringSidToSidW` for SYSTEM, `CreateDirectoryW` with a protected security descriptor for directory creation, `CreateFileW(CREATE_NEW)` with an explicit protected security descriptor for new SQLite/backup files, and `SetNamedSecurityInfoW` / `GetNamedSecurityInfoW` for applying and verifying existing object DACLs. The DACL is validated with `GetSecurityDescriptorControl`, `GetAclInformation`, `GetAce`, and `EqualSid`.

Microsoft API references:
- [SetNamedSecurityInfoW](https://learn.microsoft.com/en-us/windows/win32/api/aclapi/nf-aclapi-setnamedsecurityinfow)
- [GetNamedSecurityInfoW](https://learn.microsoft.com/en-us/windows/win32/api/aclapi/nf-aclapi-getnamedsecurityinfow)
- [Security descriptor operations](https://learn.microsoft.com/en-us/windows/win32/secauthz/security-descriptor-operations)
- [SECURITY_DESCRIPTOR_CONTROL](https://learn.microsoft.com/en-us/windows/win32/SecAuthZ/security-descriptor-control)

## Verification

Windows-only unit tests run on the Windows CI matrix. They verify that the default dedicated directory is repaired to the exact DACL, that database and backup files are protected, that inherited-only file ACLs are not mistaken for protected database ACLs, and that custom directories or existing custom databases with noncompliant ACLs are rejected without modifying the file. Linux retains the POSIX mode/ownership tests.
