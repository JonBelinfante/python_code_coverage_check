# python-kind: library
"""Sample code for the fixture for each kind of flow."""

__all__ = ["first_big", "parse", "skip_odd", "wrapped"]

import contextlib

_BIG = 10


def skip_odd(items: list[int]) -> list[int]:
    """Keep the even items.

    Args:
        items: The numbers.

    Returns:
        The even ones.
    """
    out = []
    for item in items:
        if item % 2:
            continue
        out.append(item)
    return out


def first_big(items: list[int]) -> int:
    """Find the first number over ten.

    Args:
        items: The numbers.

    Returns:
        That number.
    """
    index = 0
    while True:
        if items[index] > _BIG:
            break
        index += 1
    return items[index]


def parse(text: str) -> int:
    """Read a whole number.

    Args:
        text: The text.

    Returns:
        The number, or -1 if it is not one.
    """
    try:
        return int(text)
    except ValueError:
        return -1


def wrapped(value: int) -> dict[str, int]:
    """Build a dictionary inside a `with`.

    Args:
        value: The first value.

    Returns:
        The values under "a" and "b".
    """
    with contextlib.nullcontext():
        return {
            "a": value,
            "b": value + 1,
        }
