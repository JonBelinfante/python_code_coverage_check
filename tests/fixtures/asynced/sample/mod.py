import contextlib


async def pick(n):
    if n:
        return 1
    return 0


async def numbers(items):
    for item in items:
        yield item


async def small(items):
    out = []
    async for item in numbers(items):
        if item > 1:
            continue
        out.append(item)
    return out


@contextlib.asynccontextmanager
async def guard():
    yield


async def guarded(n):
    async with guard():
        if n:
            return n
        return 0
