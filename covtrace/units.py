"""The units a worker runs (every test class), how they are shared among workers, and the table of how long each took."""
import json
import os
import unittest


def unit_names(root: str, tests: str) -> list:
    """Every test class of the suite as `module.Class`, sorted, as the loader finds them."""
    found = set()

    def visit(item) -> None:
        for test in item:
            if isinstance(test, unittest.TestSuite):
                visit(test)
            else:
                found.add(f"{type(test).__module__}.{type(test).__qualname__}")

    visit(unittest.defaultTestLoader.discover(os.path.join(root, tests), top_level_dir=root))
    return sorted(found)


def recorded_seconds(path: str = None) -> dict:
    """The seconds each class took in an earlier traced run (empty when there is no table)."""
    if not path or not os.path.exists(path):
        return {}
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def write_seconds(seconds: dict, path: str) -> None:
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(dict(sorted(seconds.items())), f, indent=1)
        f.write("\n")


def shares(names: list, jobs: int, seconds: dict = None) -> list:
    """The classes shared among `jobs` workers: longest first, each to the worker with the least so far. A class with no
    recorded time counts as the median. Fixed by the table and the names alone."""
    seconds = seconds or {}
    known = sorted(seconds.values())
    typical = known[len(known) // 2] if known else 1.0
    weight = {name: seconds.get(name, typical) for name in names}
    loads = [0.0] * jobs
    given = [[] for _ in range(jobs)]
    for name in sorted(names, key=lambda n: (-weight[n], n)):
        lightest = loads.index(min(loads))
        given[lightest].append(name)
        loads[lightest] += weight[name]
    return [sorted(each) for each in given]
