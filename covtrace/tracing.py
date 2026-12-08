# python-kind: library
"""Run the unittest suite under a line trace.

A trace slows the code, so a test of a time limit can pass without a
trace and fail under one. A test that fails under the trace is therefore
run again on its own, without the trace. Only a test that also fails
then is a problem. The pass or fail of the suite is judged by running it
without a trace; the trace is only the record of which lines and arcs
ran.

The classes are found, and the hook is entered, after tracing has begun,
so the lines that importing them runs are counted.
"""

from __future__ import annotations

__all__ = [
    "RERUN_SECONDS",
    "TIMES",
    "LineTracer",
    "chosen_units",
    "hook_context",
    "run_traced",
    "run_units",
    "untraced_problems",
]

import argparse
import contextlib
import os
from pathlib import Path
import pkgutil
import subprocess
import sys
import time
import types
import unittest

from covtrace import units
from covtrace.arcs import ArcTracer
from covtrace.log import clock, load_now, say

# The most seconds one test may take when it is run again.
RERUN_SECONDS = 600
# The seconds each class took in this process, for --record.
TIMES: dict[str, float] = {}


class LineTracer:
    """A line trace that records the lines that ran, and no arcs.

    Attributes:
        packages: The path prefixes of the packages traced.
        taken: Always empty, so that it reads like an arc tracer.
        run: The lines that ran, by file.
    """

    def __init__(self, packages: list[str]) -> None:
        """Set up the record.

        Args:
            packages: The package directories.
        """
        # `sample/` must not match `sample_x.py`.
        self.packages = tuple(
            package.rstrip(os.sep) + os.sep for package in packages
        )
        self.taken: set[tuple[str, int, int]] = set()
        self.run: dict[str, set[int]] = {}

    def __call__(
        self, frame: types.FrameType, event: str, arg: object
    ) -> LineTracer | None:
        """Record one trace event.

        Args:
            frame: The frame that is running.
            event: The kind of event.
            arg: The value that goes with the event; not used.

        Returns:
            This tracer, or None for a frame outside the packages.
        """
        path = frame.f_code.co_filename
        if not path.startswith(self.packages):
            return None
        if event == "line":
            self.run.setdefault(path, set()).add(frame.f_lineno)
        return self


def hook_context(
    spec: str | None,
) -> contextlib.AbstractContextManager[object]:
    """Make the context manager that `--hook module:function` names.

    Args:
        spec: The `module:function` text, or nothing.

    Returns:
        The context manager, or one that does nothing.
    """
    if not spec:
        return contextlib.nullcontext()
    return pkgutil.resolve_name(spec)()


def chosen_units(
    options: argparse.Namespace, shard: tuple[int, int] | None = None
) -> list[str]:
    """Choose the test classes to run.

    Args:
        options: The parsed command line.
        shard: One worker's (number from 1, count), or nothing for all.

    Returns:
        All the class names, or that worker's share of them.
    """
    names = units.unit_names(options.root, options.tests)
    if shard is None:
        return names
    seconds = units.recorded_seconds(options.timings)
    return units.shares(names, shard[1], seconds)[shard[0] - 1]


def run_units(names: list[str], label: str = "") -> list[str]:
    """Run each named test class in this process and log it.

    Args:
        names: The classes, as `module.Class`.
        label: The text that starts each log line.

    Returns:
        The ids of the tests that failed or erred.
    """
    failed = []
    started = time.monotonic()
    with Path(os.devnull).open("w", encoding="utf-8") as stream:
        runner = unittest.TextTestRunner(stream=stream)
        for number, name in enumerate(names, 1):
            before, began = time.monotonic(), time.time()
            suite = unittest.defaultTestLoader.loadTestsFromName(name)
            result = runner.run(suite)
            TIMES[name] = round(time.monotonic() - before, 1)
            failed += [
                getattr(test, "test_case", test).id()
                for test, _ in result.failures + result.errors
            ]
            say(
                f"{label}[{number}/{len(names)}] {name}: "
                f"{result.testsRun} tests, {TIMES[name]:.1f}s, "
                f"started {clock(began)}, "
                f"{time.monotonic() - started:.0f}s into the share, "
                f"{load_now()}"
            )
    return failed


def run_traced(
    tracer: LineTracer | ArcTracer,
    options: argparse.Namespace,
    shard: tuple[int, int] | None = None,
    label: str = "",
) -> list[str]:
    """Run the test classes in this process under the tracer.

    Args:
        tracer: The trace function.
        options: The parsed command line.
        shard: One worker's (number from 1, count), or nothing for all.
        label: The text that starts each log line.

    Returns:
        The problems: the failing tests that also fail without a trace.
    """
    os.chdir(options.root)
    sys.settrace(tracer)
    try:
        # Finding the classes also puts the root on the import path,
        # which the hook's module may need.
        names = chosen_units(options, shard)
        with hook_context(options.hook):
            failed = run_units(names, label)
    finally:
        sys.settrace(None)
    return untraced_problems(sorted(set(failed)), options.root)


def untraced_problems(failed: list[str], root: str) -> list[str]:
    """Run each failed test again without the trace.

    Args:
        failed: The ids of the tests that failed under the trace.
        root: The project root.

    Returns:
        A line for each test that fails there too.
    """
    problems = []
    for name in failed:
        try:
            done = subprocess.run(
                [sys.executable, "-B", "-m", "unittest", name],
                cwd=root,
                capture_output=True,
                text=True,
                check=False,
                timeout=RERUN_SECONDS,
            )
        except subprocess.TimeoutExpired:
            problems.append(
                f"{name} did not finish without the trace in {RERUN_SECONDS}s"
            )
            continue
        if done.returncode != 0:
            problems.append(f"{name} fails with and without the trace")
        else:
            say(
                f"note: {name} fails under the trace and passes without it "
                "(a time or depth limit, for example)"
            )
    return problems
