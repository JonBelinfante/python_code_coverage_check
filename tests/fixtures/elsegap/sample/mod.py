# python-kind: library
"""Sample code for the fixture for branch gaps."""

from __future__ import annotations

__all__ = ["find", "settle"]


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


def settle(value: str) -> int:
    """Convert a value to a number.

    Args:
        value: The text to convert.

    Returns:
        The number, or 0 for "stop".
    """
    try:
        out = int(value)
    finally:
        if value == "stop":
            out = 0
    return out
