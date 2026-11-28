def find(items, want):
    for item in items:
        if item == want:
            return True
    else:
        if want:
            return False
        return None


def settle(value):
    try:
        out = int(value)
    finally:
        if value == "stop":
            out = 0
    return out
