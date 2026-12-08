# python-kind: library
"""Sample code for the fixture for the hook."""

__all__ = ["raised"]

from collections.abc import Iterator
import contextlib
from unittest import mock

from sample import mod

_RAISED_LIMIT = 5


@contextlib.contextmanager
def raised() -> Iterator[None]:
    """Raise the limit while the suite runs.

    Yields:
        Nothing.
    """
    with mock.patch.object(mod, "LIMIT", _RAISED_LIMIT):
        yield
