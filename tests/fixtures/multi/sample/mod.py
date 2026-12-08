# python-kind: library
"""Sample code for the fixture for two packages."""

__all__ = ["one"]


def one(value: int) -> int:
    """Give one or zero.

    Args:
        value: The value tested.

    Returns:
        1 if `value` is true, else 0.
    """
    if value:
        return 1
    return 0
