import contextlib


def skip_odd(items):
    out = []
    for item in items:
        if item % 2:
            continue
        out.append(item)
    return out


def first_big(items):
    index = 0
    while True:
        if items[index] > 10:
            break
        index += 1
    return items[index]


def parse(text):
    try:
        return int(text)
    except ValueError:
        return -1


def wrapped(value):
    with contextlib.nullcontext():
        return {
            "a": value,
            "b": value + 1,
        }
