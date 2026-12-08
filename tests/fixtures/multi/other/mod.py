# python-kind: library
"""Sample code for the fixture for two packages."""

__all__ = ["two"]


def two(value: int) -> int:
    """Give two or zero.

    Args:
        value: The value tested.

    Returns:
        2 if `value` is true, else 0.
    """
    if value:
        return 2
    return 0
