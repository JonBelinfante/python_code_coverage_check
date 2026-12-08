# python-kind: library
"""Sample code for the fixture for a sibling module."""

__all__ = ["two"]


def two() -> int:
    """Give the number two.

    Returns:
        The number 2.
    """
    return 2
