"""Windows backend of PrivateRecords: same contract as the POSIX class, mechanisms in winfs.

Differences a reader must know:

* Names.  Record names are percent-encoded before they reach NTFS (``acl_policy.encode_name``):
  ``:`` would create an alternate data stream, case folding would alias names, device names
  and trailing dots are special.  ``listdir`` returns the logical names again.
* No descriptor-relative opens.  The directory chain is pinned instead: every component stays
  open without ``FILE_SHARE_DELETE`` for the lifetime of the object, so no component can be
  renamed or replaced by a link while records are read or written.
* Publishing.  ``create`` renames a synced temporary to the final name with
  ``MoveFileExW(WRITE_THROUGH)`` and no replace flag: atomic, never overwrites, leaves no
  second link behind after a crash (the POSIX version needs link() + unlink()).
* Ownership and mode.  Owner SID and DACL replace ``st_uid`` and the 0700/0600 mode bits.
"""

import errno
import hashlib
import msvcrt
import os
import secrets
import time
from contextlib import contextmanager

from . import acl_policy, winfs

MAX_RECORD = 4 * 1024 * 1024
_BUSY_ERRNOS = {errno.EACCES, errno.EDEADLK, errno.EAGAIN}
_SHARING_RETRY = 40  # x 50 ms: antivirus and indexers briefly open fresh files


class RecordError(ValueError):
    """Value-free record failure."""


def _retry_sharing(operation):
    for attempt in range(_SHARING_RETRY):
        try:
            return operation()
        except PermissionError:
            if attempt == _SHARING_RETRY - 1:
                raise
            time.sleep(0.05)


def _acl_ok(sddl, *, require_protected=False):
    return not acl_policy.private_acl_problems(
        sddl,
        winfs.current_user_sid(),
        elevated=winfs.is_elevated(),
        require_protected=require_protected,
    )


def _file_ok(info, sddl):
    """Regular file, no link, exactly one name, readable by nobody but the account."""
    return not (info.is_dir or info.is_reparse or info.links != 1) and _acl_ok(sddl)


def _within(trusted, current):
    """True when ``current`` is ``trusted`` or one of its ancestors."""
    trusted, current = os.path.normcase(trusted), os.path.normcase(current)
    return trusted == current or trusted.startswith(current.rstrip("\\") + "\\")


class PrivateRecords:
    """A directory owned by the executing account, never a link, pinned while in use."""

    def __init__(self, path, *, trusted_prefix=None):
        text = os.fspath(path)
        if not os.path.isabs(text) or text.startswith("\\\\"):
            raise RecordError("unsafe_directory")
        text = os.path.abspath(text)
        drive, rest = os.path.splitdrive(text)
        parts = [part for part in rest.split("\\") if part]
        if not parts:
            raise RecordError("unsafe_directory")
        trusted = os.path.abspath(os.fspath(trusted_prefix)) if trusted_prefix else None
        pins = []
        try:
            try:
                pins.append(winfs.open_dir_pin(drive + "\\", allow_reparse=True))
                current = drive + "\\"
                for index, part in enumerate(parts):
                    current = os.path.join(current, part)
                    trusted_link = (
                        trusted is not None
                        and index < len(parts) - 1
                        and _within(trusted, current)
                    )
                    try:
                        pin = winfs.open_dir_pin(current, allow_reparse=trusted_link)
                    except FileNotFoundError:
                        try:
                            winfs.create_private_dir(current)
                        except FileExistsError:
                            pass
                        pin = winfs.open_dir_pin(current, allow_reparse=trusted_link)
                    pins.append(pin)
            except (winfs.ReparsePointError, NotADirectoryError, ValueError):
                raise RecordError("unsafe_directory") from None
            except OSError as error:
                if str(error).startswith("not a local drive path"):
                    raise RecordError("unsafe_directory") from None
                raise
            leaf = pins[-1]
            if leaf.info.is_reparse or not _acl_ok(
                winfs.sddl_of_handle(leaf.handle), require_protected=True
            ):
                raise RecordError("unsafe_directory")
            self._pins = pins
            self.path = text
            self._lock = None
            self._check_root()
        except BaseException:
            for pin in reversed(pins):
                pin.close()
            raise

    def close(self):
        pins, self._pins = getattr(self, "_pins", []), []
        for pin in reversed(pins):
            pin.close()

    # ------------------------------------------------------------------ checks

    def _check_root(self):
        leaf = self._pins[-1]
        try:
            entry = winfs.stat_nofollow(self.path)
        except OSError:
            raise RecordError("directory_changed") from None
        if entry.is_reparse or not entry.is_dir or entry.identity != leaf.info.identity:
            raise RecordError("directory_changed")
        if not _acl_ok(winfs.sddl_of_handle(leaf.handle), require_protected=True):
            raise RecordError("unsafe_directory")

    @staticmethod
    def _name(name):
        if (
            not isinstance(name, str)
            or not name
            or "/" in name
            or "\\" in name
            or "\x00" in name
            or name in (".", "..")
        ):
            raise RecordError("invalid_record")
        if len(acl_policy.encode_name(name)) > acl_policy.MAX_ENCODED_NAME:
            raise RecordError("invalid_record")
        return name

    def _file(self, name):
        return os.path.join(self.path, acl_policy.encode_name(self._name(name)))

    def _check_fd(self, fd):
        if not _file_ok(winfs.fd_info(fd), winfs.fd_sddl(fd)):
            raise RecordError("unsafe_record")

    # ------------------------------------------------------------------ lock

    @contextmanager
    def lock(self, key, timeout=None):
        """Exclusive lock; with timeout (seconds) a busy lock is lock_busy."""
        self._check_root()
        name = ".lock-" + hashlib.sha256(key.encode("utf-8")).hexdigest()
        path = os.path.join(self.path, name)
        descriptor = winfs.open_lock_file(path)
        try:
            self._check_fd(descriptor)
            deadline = None if timeout is None else time.monotonic() + timeout
            while True:
                try:
                    msvcrt.locking(descriptor, msvcrt.LK_NBLCK, 1)
                    break
                except OSError as error:
                    if error.errno not in _BUSY_ERRNOS:
                        raise
                    if deadline is not None and time.monotonic() >= deadline:
                        raise RecordError("lock_busy") from None
                    time.sleep(0.05)
            self._lock = (name, descriptor, path)
            self._check_lock()
            yield
        finally:
            self._lock = None
            try:
                os.lseek(descriptor, 0, os.SEEK_SET)
                msvcrt.locking(descriptor, msvcrt.LK_UNLCK, 1)
            except OSError:
                pass
            os.close(descriptor)

    def _check_lock(self):
        self._check_root()
        if self._lock is None:
            return
        _, descriptor, path = self._lock
        opened = winfs.fd_info(descriptor)
        try:
            entry = winfs.stat_nofollow(path)
        except OSError:
            raise RecordError("lock_changed") from None
        if (
            not _file_ok(opened, winfs.fd_sddl(descriptor))
            or entry.is_dir
            or entry.is_reparse
        ):
            raise RecordError("unsafe_record")
        if opened.identity != entry.identity:
            raise RecordError("lock_changed")

    # ------------------------------------------------------------------ records

    def read(self, name, limit=MAX_RECORD):
        self._check_lock()
        path = self._file(name)
        try:
            fd = winfs.open_existing_file(path)
        except FileNotFoundError:
            return None
        try:
            self._check_fd(fd)
            before = winfs.fd_info(fd)
            if before.size > limit:
                raise RecordError("record_too_large")
            chunks, total = [], 0
            while True:
                part = os.read(fd, min(65536, limit + 1 - total))
                if not part:
                    break
                chunks.append(part)
                total += len(part)
                if total > limit:
                    raise RecordError("record_too_large")
            after = winfs.fd_info(fd)
            try:
                entry = winfs.stat_nofollow(path)
            except OSError:
                raise RecordError("record_changed") from None
            if (
                before.stable_fields() != after.stable_fields()
                or after.stable_fields() != entry.stable_fields()
                or total != after.size
            ):
                raise RecordError("record_changed")
            self._check_lock()
            return b"".join(chunks)
        finally:
            os.close(fd)

    def listdir(self):
        """Logical record names (and bookkeeping files) in the directory."""
        self._check_root()
        return [acl_policy.decode_name(name) for name in os.listdir(self.path)]

    def unlink(self, name):
        """Remove one entry of this directory; a missing entry is not an error."""
        self._check_root()
        path = self._file(name)
        try:
            entry = winfs.stat_nofollow(path)
        except FileNotFoundError:
            return
        if entry.is_dir:
            raise RecordError("unsafe_record")
        try:
            _retry_sharing(lambda: os.unlink(path))
        except FileNotFoundError:
            pass

    def remove_temporaries(self):
        """Drop temporaries a crashed writer left; call only while holding the lock."""
        self._check_lock()
        for name in os.listdir(self.path):
            if name.startswith(".tmp-"):
                path = os.path.join(self.path, name)
                try:
                    if not winfs.stat_nofollow(path).is_dir:
                        os.unlink(path)
                except OSError:
                    pass

    def _write_temporary(self, raw):
        temp = os.path.join(self.path, ".tmp-" + secrets.token_hex(16))
        descriptor = winfs.create_new_file(temp)
        try:
            view = memoryview(raw)
            while view:
                view = view[os.write(descriptor, view) :]
            os.fsync(descriptor)
        except BaseException:
            os.close(descriptor)
            self._discard(temp)
            raise
        os.close(descriptor)
        return temp

    @staticmethod
    def _discard(temp):
        try:
            os.unlink(temp)
        except OSError:
            pass

    def create(self, name, raw):
        """Create an immutable record once; True if created, False on an identical replay.

        The bytes are complete before the name appears (rename of a synced temporary), and
        an existing record is never replaced: different bytes raise record_conflict.
        """
        self._check_lock()
        final = self._file(name)
        if not isinstance(raw, bytes) or len(raw) > MAX_RECORD:
            raise RecordError("invalid_record")
        temp = self._write_temporary(raw)
        try:
            self._check_lock()
            try:
                _retry_sharing(lambda: winfs.move_file(temp, final, replace=False))
            except FileExistsError:
                pass
            else:
                self._check_lock()
                return True
        finally:
            self._discard(temp)
        if self.read(name) != raw:
            raise RecordError("record_conflict")
        return False

    def write(self, name, raw):
        self._check_lock()
        final = self._file(name)
        if not isinstance(raw, bytes) or len(raw) > MAX_RECORD:
            raise RecordError("invalid_record")
        # Never replace an unsafe existing path.
        try:
            existing = winfs.open_existing_file(final)
        except FileNotFoundError:
            pass
        else:
            try:
                self._check_fd(existing)
            finally:
                os.close(existing)
        temp = self._write_temporary(raw)
        try:
            self._check_lock()
            _retry_sharing(lambda: winfs.move_file(temp, final, replace=True))
            self._check_lock()
        finally:
            self._discard(temp)
