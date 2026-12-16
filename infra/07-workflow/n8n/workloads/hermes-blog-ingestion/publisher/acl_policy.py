"""Platform-neutral policy helpers for the Windows port (pure functions, no OS calls).

They live apart from the ctypes code so the same decisions can be unit-tested on any host.

* SDDL parsing and the "private to this account" ACL decision, the Windows meaning of the
  POSIX checks ``st_uid == geteuid()`` and ``mode == 0o700 / 0o600``.
* Reversible record-name encoding.  NTFS treats ``:`` as an alternate-data-stream separator
  and folds case, so ``<job>:<key>.json`` (the outbox record name) must not reach the
  filesystem verbatim, and two logical names must never alias one file.
* Reserved device names and MSYS path conversion for report paths.
"""

from __future__ import annotations

import re

# ---------------------------------------------------------------------------- SDDL / ACL

SID_SYSTEM = "S-1-5-18"
SID_ADMINISTRATORS = "S-1-5-32-544"
SID_OWNER_RIGHTS = "S-1-3-4"
SID_CREATOR_OWNER = "S-1-3-0"

_ALIASES = {
    "SY": SID_SYSTEM,
    "BA": SID_ADMINISTRATORS,
    "OW": SID_OWNER_RIGHTS,
    "CO": SID_CREATOR_OWNER,
    # Broad principals: listed so a rejection names them; never allowed.
    "WD": "S-1-1-0",  # Everyone
    "AU": "S-1-5-11",  # Authenticated Users
    "BU": "S-1-5-32-545",  # Users
    "IU": "S-1-5-4",  # Interactive
    "AN": "S-1-5-7",  # Anonymous
    "NU": "S-1-5-2",  # Network
    "LS": "S-1-5-19",
    "NS": "S-1-5-20",
}

_SID_RE = re.compile(r"S-1-\d+(?:-\d+)+")


class SddlError(ValueError):
    """The descriptor text does not have the expected SDDL shape."""


def _split_aces(text: str) -> list[str]:
    aces, depth, start = [], 0, None
    for index, char in enumerate(text):
        if char == "(":
            if depth == 0:
                start = index + 1
            depth += 1
        elif char == ")":
            depth -= 1
            if depth < 0:
                raise SddlError("unbalanced")
            if depth == 0 and start is not None:
                aces.append(text[start:index])
        elif depth == 0:  # Windows prints nothing between or after the entries
            raise SddlError("text outside an ace")
    if depth != 0:
        raise SddlError("unbalanced")
    return aces


# SE_DACL_PROTECTED, SE_DACL_AUTO_INHERIT_REQ, SE_DACL_AUTO_INHERITED, NULL DACL.
_DACL_FLAGS = ("NO_ACCESS_CONTROL", "AR", "AI", "P")
# Entry types a DACL can hold; audit, alarm and label entries belong in the SACL.
_DACL_ACE_TYPES = frozenset({"A", "D", "OA", "OD", "XA", "XD", "ZA"})


def parse_sddl(sddl: str) -> dict:
    """Parse ``O:..G:..D:flags(ace)(ace)`` into owner, DACL flags and ACEs.

    ``aces`` is ``None`` when the descriptor has no DACL section or its flags say
    NO_ACCESS_CONTROL: a NULL DACL grants everyone full access, which the policy refuses.
    Unknown DACL flags raise ``SddlError``.
    """
    if not isinstance(sddl, str) or not sddl.startswith("O:"):
        raise SddlError("no owner")
    owner_end = len(sddl)
    for marker in ("G:", "D:", "S:"):
        position = sddl.find(marker, 2)
        if position != -1:
            owner_end = min(owner_end, position)
    owner = sddl[2:owner_end]
    owner = _ALIASES.get(owner, owner)
    result = {"owner": owner, "dacl_flags": None, "aces": None}
    dacl_at = sddl.find("D:", owner_end)
    if dacl_at == -1:
        return result
    body = sddl[dacl_at + 2 :]
    sacl_at = body.find("S:")
    if sacl_at != -1:
        body = body[:sacl_at]
    first = body.find("(")
    flags = body if first == -1 else body[:first]
    rest, seen = flags, set()
    while rest:  # fail closed: a flag this parser does not know is never ignored
        token = next((t for t in _DACL_FLAGS if rest.startswith(t)), None)
        if token is None or token in seen:
            raise SddlError("unknown or repeated dacl flag")
        seen.add(token)
        rest = rest[len(token) :]
    result["dacl_flags"] = flags
    if "NO_ACCESS_CONTROL" in flags:
        return result  # a NULL DACL: everyone has full access; aces stay None
    aces = []
    for raw in _split_aces("" if first == -1 else body[first:]):
        fields = raw.split(";")
        if len(fields) < 6:
            raise SddlError("short ace")
        if fields[0] not in _DACL_ACE_TYPES:
            raise SddlError("not a dacl ace")
        trustee = fields[5]
        aces.append(
            {
                "type": fields[0],
                "flags": fields[1],
                "rights": fields[2],
                "trustee": _ALIASES.get(trustee, trustee),
            }
        )
    result["aces"] = aces
    return result


def private_acl_problems(
    sddl: str,
    user_sid: str,
    *,
    elevated: bool = False,
    require_protected: bool = False,
) -> list[str]:
    """Why ``sddl`` is not private to ``user_sid`` (empty list = private).

    Private means: owned by the account (or, in an elevated token, by Administrators), a real
    DACL, and no ALLOW entry for anyone but the account, SYSTEM, Administrators, and the
    OWNER RIGHTS / CREATOR OWNER placeholders.  Administrators and SYSTEM can always take over
    a file, exactly as root can ignore mode 0700, so they are not a new party.  A directory
    that this code creates must also be protected so a later change to a parent's ACL cannot
    widen it by inheritance.
    """
    try:
        parsed = parse_sddl(sddl)
    except SddlError as error:
        return [f"unparseable descriptor ({error})"]
    problems = []
    owners = {user_sid}
    if elevated:
        owners.add(SID_ADMINISTRATORS)
    if parsed["owner"] not in owners:
        problems.append(f"owner {parsed['owner']} is not the executing account")
    if parsed["aces"] is None:
        return [*problems, "NULL DACL (everyone has access)"]
    trusted = {
        user_sid,
        SID_SYSTEM,
        SID_ADMINISTRATORS,
        SID_OWNER_RIGHTS,
        SID_CREATOR_OWNER,
    }
    for ace in parsed["aces"]:
        # A = access allowed; OA = object allowed; XA / ZA = callback / compound allowed.
        if ace["type"] in ("A", "OA", "XA", "ZA") and ace["trustee"] not in trusted:
            problems.append(f"access granted to {ace['trustee']}")
    if require_protected and "P" not in parsed["dacl_flags"]:
        problems.append("DACL is not protected from inheritance")
    return problems


_RIGHT_TOKENS = {
    "GA": 0x10000000,
    "GR": 0x80000000,
    "GW": 0x40000000,
    "GX": 0x20000000,
    "FA": 0x1F01FF,
    "FR": 0x120089,
    "FW": 0x120116,
    "FX": 0x1200A0,
    "RC": 0x20000,
    "SD": 0x10000,
    "WD": 0x40000,
    "WO": 0x80000,
}
# FILE_WRITE_DATA, APPEND_DATA, WRITE_EA, DELETE_CHILD, WRITE_ATTRIBUTES, DELETE, WRITE_DAC,
# WRITE_OWNER, GENERIC_WRITE, GENERIC_ALL
_WRITE_BITS = (
    0x2
    | 0x4
    | 0x10
    | 0x40
    | 0x100
    | 0x10000
    | 0x40000
    | 0x80000
    | 0x40000000
    | 0x10000000
)


def _grants_write(rights: str) -> bool:
    if rights.lower().startswith("0x"):
        try:
            return bool(int(rights, 16) & _WRITE_BITS)
        except ValueError:
            return True
    mask = 0
    for index in range(0, len(rights), 2):
        token = rights[index : index + 2]
        if token not in _RIGHT_TOKENS:
            return True  # unknown right: fail closed
        mask |= _RIGHT_TOKENS[token]
    return bool(mask & _WRITE_BITS)


def write_access_problems(
    sddl: str, user_sid: str, *, elevated: bool = False
) -> list[str]:
    """Why other accounts could change a file read as operator policy (the 0o022 check).

    Reading is not restricted (the policy file is not secret); changing or replacing it is.
    """
    try:
        parsed = parse_sddl(sddl)
    except SddlError as error:
        return [f"unparseable descriptor ({error})"]
    problems = []
    owners = {user_sid} | ({SID_ADMINISTRATORS} if elevated else set())
    if parsed["owner"] not in owners:
        problems.append(f"owner {parsed['owner']} is not the executing account")
    if parsed["aces"] is None:
        return [*problems, "NULL DACL (everyone has access)"]
    trusted = {
        user_sid,
        SID_SYSTEM,
        SID_ADMINISTRATORS,
        SID_OWNER_RIGHTS,
        SID_CREATOR_OWNER,
    }
    for ace in parsed["aces"]:
        if (
            ace["type"] in ("A", "OA", "XA", "ZA")
            and ace["trustee"] not in trusted
            and _grants_write(ace["rights"])
        ):
            problems.append(f"write access granted to {ace['trustee']}")
    return problems


def private_dir_sddl(user_sid: str) -> str:
    """The descriptor a directory created by this code receives (protected, inheriting)."""
    if not _SID_RE.fullmatch(user_sid):
        raise ValueError("invalid sid")
    return f"D:P(A;OICI;FA;;;{user_sid})(A;OICI;FA;;;SY)(A;OICI;FA;;;BA)"


# ---------------------------------------------------------------------------- names

_RESERVED = {
    "CON",
    "PRN",
    "AUX",
    "NUL",
    *(f"COM{i}" for i in range(1, 10)),
    *(f"LPT{i}" for i in range(1, 10)),
}
MAX_ENCODED_NAME = 200


def is_reserved_name(name: str) -> bool:
    """Legacy DOS device names are reserved with or without an extension."""
    base = name.split(".", 1)[0].rstrip(" ").upper()
    return base in _RESERVED or base in {
        "COM\u00b9",
        "COM\u00b2",
        "COM\u00b3",
        "LPT\u00b9",
        "LPT\u00b2",
        "LPT\u00b3",
    }


_SAFE = frozenset("abcdefghijklmnopqrstuvwxyz0123456789._-")


def encode_name(name: str) -> str:
    """Reversible, case-preserving file name for a logical record name.

    Lower-case letters, digits and ``._-`` stay; everything else, including ``:``, upper-case
    letters, ``%`` and non-ASCII, becomes ``%XX`` per UTF-8 byte.  A trailing dot or space
    (silently stripped by Win32) and a reserved device name are escaped too.
    """
    out = []
    for char in name:
        if char in _SAFE:
            out.append(char)
        else:
            out.extend(f"%{byte:02X}" for byte in char.encode("utf-8"))
    encoded = "".join(out)
    if encoded.endswith("."):
        encoded = encoded[:-1] + "%2E"
    if is_reserved_name(encoded):
        encoded = "%" + f"{ord(encoded[0]):02X}" + encoded[1:]
    return encoded


_PCT = re.compile(r"%([0-9A-F]{2})")


def decode_name(encoded: str) -> str:
    """Inverse of :func:`encode_name`; a name this code did not write is returned unchanged."""
    if "%" not in encoded:
        return encoded
    if re.search(r"%(?![0-9A-F]{2})", encoded):
        return encoded
    raw = bytearray()
    for part in re.split(r"(%[0-9A-F]{2})", encoded):
        if _PCT.fullmatch(part):
            raw.append(int(part[1:], 16))
        else:
            raw.extend(part.encode("utf-8"))
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        return encoded


# ---------------------------------------------------------------------------- paths

_MSYS_DRIVE = re.compile(r"^/([A-Za-z])(?:/(.*))?$")


def msys_to_windows(path: str) -> str:
    """``/c/Users/x`` (Git Bash) to ``C:\\Users\\x``; any other input is returned unchanged.

    ``/tmp`` is deliberately not mapped: its target depends on the MSYS mount table.  The cron
    prompt must pass ``cygpath -w`` output for such paths.
    """
    match = _MSYS_DRIVE.match(path)
    if not match:
        return path
    rest = (match.group(2) or "").replace("/", "\\")
    return f"{match.group(1).upper()}:\\{rest}"
