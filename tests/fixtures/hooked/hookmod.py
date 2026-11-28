import contextlib


@contextlib.contextmanager
def raised():
    from sample import mod
    saved = mod.LIMIT
    mod.LIMIT = 5
    try:
        yield
    finally:
        mod.LIMIT = saved
