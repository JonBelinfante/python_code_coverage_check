# python-kind: library
"""The units a worker runs, how they are shared, and how long each took.

A unit is one test class.
"""

from __future__ import annotations

__all__ = ["recorded_seconds", "shares", "unit_names", "write_seconds"]

import json
from pathlib import Path
import unittest

def unit_names(root: str, tests: str) -> list[str]:
    """Find every test class of the suite, as the loader finds them.

    Args:
        root: The project root.
        tests: The test folder, relative to the root.

    Returns:
        The names as `module.Class`, sorted.
    """
    found = set()

    def visit(item: unittest.TestSuite) -> None:
        for test in item:
            if isinstance(test, unittest.TestSuite):
                visit(test)
            else:
                kind = type(test)
                found.add(f"{kind.__module__}.{kind.__qualname__}")

    visit(
        unittest.defaultTestLoader.discover(
            str(Path(root) / tests), top_level_dir=root
        )
    )
    return sorted(found)


def recorded_seconds(path: str | None = None) -> dict[str, float]:
    """Read the seconds each class took in an earlier traced run.

    Args:
        path: The table, if there is one.

    Returns:
        The seconds by class; empty when there is no table.
    """
    if not path or not Path(path).exists():
        return {}
    return json.loads(Path(path).read_text(encoding="utf-8"))


def write_seconds(seconds: dict[str, float], path: str) -> None:
    """Write the table of seconds by class.

    Args:
        seconds: The seconds by class.
        path: The file to write.
    """
    with Path(path).open("w", encoding="utf-8", newline="\n") as f:
        json.dump(dict(sorted(seconds.items())), f, indent=1)
        f.write("\n")


def shares(
    names: list[str], jobs: int, seconds: dict[str, float] | None = None
) -> list[list[str]]:
    """Share the classes among the workers.

    The longest goes first, each to the worker with the least so far. A
    class with no recorded time counts as the median. The result is
    fixed by the table and the names alone.

    Args:
        names: The classes.
        jobs: The number of workers.
        seconds: The recorded seconds by class.

    Returns:
        The classes of each worker, sorted.
    """
    seconds = seconds or {}
    known = sorted(seconds.values())
    typical = known[len(known) // 2] if known else 1.0
    weight = {name: seconds.get(name, typical) for name in names}
    loads = [0.0] * jobs
    given = [[] for _ in range(jobs)]
    for name in sorted(names, key=lambda each: (-weight[each], each)):
        lightest = loads.index(min(loads))
        given[lightest].append(name)
        loads[lightest] += weight[name]
    return [sorted(each) for each in given]
