"""Private, bounded records with per-key process locks and atomic replacement.

One public API, two backends: the original POSIX implementation (unchanged apart from the
``listdir``/``unlink`` methods the callers now use instead of raw descriptors) and a Windows
implementation with the same guarantees (see ``winfs``).
"""

import os

if os.name == "nt":
    from ._private_records_nt import MAX_RECORD, PrivateRecords, RecordError
else:
    from ._private_records_posix import MAX_RECORD, PrivateRecords, RecordError

__all__ = ["MAX_RECORD", "PrivateRecords", "RecordError"]
