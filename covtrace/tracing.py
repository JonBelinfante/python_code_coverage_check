"""Run the unittest suite under a line trace.

A trace slows the code, so a test of a time limit can pass without a trace and fail under one. A test that fails under the
trace is therefore run again on its own, without the trace. Only a test that also fails then is a problem. The pass or fail of
the suite is judged by running it without a trace; the trace is only the record of which lines and arcs ran.

The classes are found, and the hook is entered, after tracing has begun, so the lines that importing them runs are counted.
"""
import contextlib
import importlib
import os
import subprocess
import sys
import time
import unittest

from covtrace import units
from covtrace.log import clock, load_now, say

TIMES: dict = {}  # the seconds each class took in this process, for --record


class LineTracer:
    """A line trace of the packages that records the lines that ran. It records no arcs."""

    def __init__(self, packages: list) -> None:
        self.packages = tuple(package.rstrip(os.sep) + os.sep for package in packages)  # `sample/` must not match `sample_x.py`
        self.taken: set = set()
        self.run: dict = {}

    def __call__(self, frame, event, arg):
        path = frame.f_code.co_filename
        if not path.startswith(self.packages):
            return None
        if event == "line":
            self.run.setdefault(path, set()).add(frame.f_lineno)
        return self


def hook_context(spec: str):
    """The context manager that `--hook module:function` names, or one that does nothing."""
    if not spec:
        return contextlib.nullcontext()
    module, name = spec.split(":")
    return getattr(importlib.import_module(module), name)()


def chosen_units(options, shard: tuple = None) -> list:
    """All the test classes, or the share (number from 1, count) of them that one worker runs."""
    names = units.unit_names(options.root, options.tests)
    if shard is None:
        return names
    return units.shares(names, shard[1], units.recorded_seconds(options.timings))[shard[0] - 1]


def run_units(names: list, label: str = "") -> list:
    """Run each named test class in this process and log it. Returns the ids of the tests that failed or erred."""
    runner = unittest.TextTestRunner(stream=open(os.devnull, "w"))
    failed = []
    started = time.monotonic()
    for number, name in enumerate(names, 1):
        before, began = time.monotonic(), time.time()
        result = runner.run(unittest.defaultTestLoader.loadTestsFromName(name))
        TIMES[name] = round(time.monotonic() - before, 1)
        failed += [getattr(test, "test_case", test).id() for test, _ in result.failures + result.errors]
        say(f"{label}[{number}/{len(names)}] {name}: {result.testsRun} tests, {TIMES[name]:.1f}s, started {clock(began)}, "
            f"{time.monotonic() - started:.0f}s into the share, {load_now()}")
    return failed


def run_traced(tracer, options, shard: tuple = None, label: str = "") -> list:
    """Run the classes (all, or one worker's share) in this process under `tracer` and return the problems: the failing
    tests that also fail without a trace."""
    os.chdir(options.root)
    sys.path.insert(0, options.root)
    sys.settrace(tracer)
    try:
        with hook_context(options.hook):
            failed = run_units(chosen_units(options, shard), label)
    finally:
        sys.settrace(None)
    return untraced_problems(sorted(set(failed)), options.root)


def untraced_problems(failed: list, root: str) -> list:
    """Run each failed test again without the trace; only one that fails there too is a problem."""
    problems = []
    for name in failed:
        done = subprocess.run([sys.executable, "-B", "-m", "unittest", name], cwd=root,
                              capture_output=True, text=True, check=False)
        if done.returncode != 0:
            problems.append(f"{name} fails with and without the trace")
        else:
            say(f"note: {name} fails under the trace and passes without it (a time or depth limit, for example)")
    return problems
