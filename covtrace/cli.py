# python-kind: library
"""The entry point behind `python3 -B -m covtrace`."""

from __future__ import annotations

__all__ = ["main", "package_paths", "report", "tracer_factory"]

import argparse
from collections.abc import Callable
from pathlib import Path
import sys

from covtrace import arcs, lines, workers
from covtrace.options import parse
from covtrace.tracing import LineTracer

def package_paths(options: argparse.Namespace) -> list[str]:
    """Join each package to the project root.

    Args:
        options: The parsed command line.

    Returns:
        The package directories.
    """
    return [str(Path(options.root) / package) for package in options.package]


def tracer_factory(
    options: argparse.Namespace,
) -> Callable[[], LineTracer | arcs.ArcTracer]:
    """Choose the tracer for this run.

    Args:
        options: The parsed command line.

    Returns:
        A function that makes a tracer: one that records arcs and lines,
        or lines only.
    """
    packages = package_paths(options)
    if options.report == "lines":
        return lambda: LineTracer(packages)
    return lambda: arcs.ArcTracer(packages)


def report(
    options: argparse.Namespace,
    taken: set[tuple[str, int, int]],
    run: dict[str, set[int]],
) -> int:
    """Print the arc report (unless lines only) and the line report.

    Args:
        options: The parsed command line.
        taken: The arcs taken.
        run: The lines that ran, by file.

    Returns:
        0 if everything was covered, else 1.
    """
    packages = package_paths(options)
    missed_arcs = (
        0
        if options.report == "lines"
        else arcs.report(taken, packages, options.root)
    )
    missed_lines = lines.report(
        run,
        packages,
        options.root,
        exclude_abstract=options.exclude_abstract,
    )
    return 0 if missed_arcs == 0 and missed_lines == 0 else 1


def main(argv: list[str] | None = None) -> int:
    """Run the suite under a trace and report the coverage.

    Args:
        argv: The command line, without the program name.

    Returns:
        The exit status.
    """
    options = parse(argv)
    make = tracer_factory(options)
    if options.shard:
        return workers.work(options, make)
    taken, run, problems = workers.collect(options, make)
    if problems:
        sys.stdout.write("\n".join(problems) + "\n")
        sys.stdout.write(
            f"the tests failed: {len(problems)} tests fail with and "
            "without the trace\n"
        )
        return 1
    return report(options, taken, run)
