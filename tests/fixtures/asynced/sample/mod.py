# python-kind: library
"""Sample code for the fixture for asynchronous code."""

__all__ = ["guard", "guarded", "numbers", "pick", "small"]

from collections.abc import AsyncIterator
import contextlib


async def pick(value: int) -> int:
    """Pick one or zero.

    Args:
        value: The value tested.

    Returns:
        1 if `value` is true, else 0.
    """
    if value:
        return 1
    return 0


async def numbers(items: list[int]) -> AsyncIterator[int]:
    """Pass the items on, one at a time.

    Args:
        items: The numbers.

    Yields:
        Each item in turn.
    """
    for item in items:
        yield item


async def small(items: list[int]) -> list[int]:
    """Keep the items that are at most one.

    Args:
        items: The numbers.

    Returns:
        The items kept.
    """
    out = []
    async for item in numbers(items):
        if item > 1:
            continue
        out.append(item)
    return out


@contextlib.asynccontextmanager
async def guard() -> AsyncIterator[None]:
    """Wrap a block and do nothing.

    Yields:
        Nothing.
    """
    yield


async def guarded(value: int) -> int:
    """Return a value from inside the guard.

    Args:
        value: The value tested.

    Returns:
        `value` if it is true, else 0.
    """
    async with guard():
        if value:
            return value
        return 0
