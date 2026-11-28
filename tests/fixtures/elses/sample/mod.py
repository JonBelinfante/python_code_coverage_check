def find(items, want):
    for item in items:
        if item == want:
            return True
    else:
        if want:
            return False
        return None


def settle(value):
    out = []
    try:
        out.append(int(value))
    except ValueError:
        out.append(-1)
    else:
        if out[0] > 5:
            out.append(5)
    finally:
        if value == "stop":
            out.append(0)
    return out
