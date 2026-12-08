# python-kind: library
"""Sample code for the fixture for a dead worker."""

__all__ = ["one"]


def one() -> int:
    """Give the number one.

    Returns:
        The number 1.
    """
    return 1
