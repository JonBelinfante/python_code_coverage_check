# python-kind: library
"""Sample code for the fixture for the hook."""

__all__ = ["LIMIT", "limit"]

LIMIT = 1


def limit() -> int:
    """Give the limit.

    Returns:
        The current limit.
    """
    return LIMIT
