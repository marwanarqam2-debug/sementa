"""The migration record shape shared by every schema era module."""

Migration = tuple[int, str, tuple[str, ...]]
