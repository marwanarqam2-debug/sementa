"""Owner-only file writing and the store's timestamp source.

Split from store.py: collection data leaves through files created
0600 from the first byte, and every audit/created timestamp comes
from utc_now so the format is generated in exactly one place.
"""

import datetime
import os
import pathlib


def utc_now() -> str:
    """Timestamp for audit/created rows; seconds precision, UTC, ISO."""
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def create_owner_only_file(path: pathlib.Path) -> None:
    """Create ``path`` empty with mode 0600, refusing if it exists.

    Creating with the final mode (rather than chmod after writing)
    leaves no window where collection data sits world-readable.
    """
    descriptor = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    os.close(descriptor)


def write_owner_only_text(path: pathlib.Path, text: str) -> int:
    """Write text to ``path`` owner-only from the first byte.

    An existing file is tightened before truncation, so a loose
    pre-existing export target never holds new data at loose modes.
    Returns the byte count written.
    """
    descriptor = os.open(path, os.O_CREAT | os.O_WRONLY, 0o600)
    try:
        os.fchmod(descriptor, 0o600)
        os.ftruncate(descriptor, 0)
        data = text.encode("utf-8")
        view = memoryview(data)
        while view:  # os.write may accept only part of the buffer
            view = view[os.write(descriptor, view) :]
        return len(data)
    finally:
        os.close(descriptor)
