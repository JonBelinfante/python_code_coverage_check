def sign(n):
    if n < 0:
        return -1
    return 1


def total(items):
    out = 0
    for item in items:
        out += item
    return out
