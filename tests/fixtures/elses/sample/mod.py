# python-kind: library
"""Sample code for the fixture for `else` and `finally`."""

from __future__ import annotations

__all__ = ["find", "settle"]

_CAP = 5


def find(items: list[int], want: int) -> bool | None:
    """Look for an item.

    Args:
        items: The items to search.
        want: The item wanted.

    Returns:
        True if found; else False, or None if `want` is false.
    """
    for item in items:
        if item == want:
            return True
    if want:
        return False
    return None


def settle(value: str) -> list[int]:
    """Convert a value and note what happened.

    Args:
        value: The text to convert.

    Returns:
        The numbers noted.
    """
    out = []
    try:
        out.append(int(value))
    except ValueError:
        out.append(-1)
    else:
        if out[0] > _CAP:
            out.append(_CAP)
    finally:
        if value == "stop":
            out.append(0)
    return out
