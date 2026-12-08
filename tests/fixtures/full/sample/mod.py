# python-kind: library
"""Sample code for the fixture for full coverage."""

__all__ = ["sign", "total"]


def sign(number: int) -> int:
    """Give the sign of a number.

    Args:
        number: The number.

    Returns:
        -1 if negative, else 1.
    """
    if number < 0:
        return -1
    return 1


def total(items: list[int]) -> int:
    """Add up the items.

    Args:
        items: The numbers.

    Returns:
        The sum.
    """
    out = 0
    for item in items:
        out += item
    return out
