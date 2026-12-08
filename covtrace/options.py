# python-kind: library
"""The command-line options."""

from __future__ import annotations

__all__ = ["parse", "worker_args"]

import argparse
from pathlib import Path

DESCRIPTION = (
    "Line and branch coverage of Python packages from one traced run of "
    "the unittest suite (standard library only)."
)
DIRECTORY = "DIR"


def parse(argv: list[str] | None = None) -> argparse.Namespace:
    """Parse the command line.

    `--shard` and `--out` are what a worker process is started with; a
    person does not give them.

    Args:
        argv: The command line, without the program name.

    Returns:
        The options.
    """
    parser = argparse.ArgumentParser(prog="covtrace", description=DESCRIPTION)
    _add_measurement_options(parser)
    _add_run_options(parser)
    options = parser.parse_args(argv)
    # Resolved, so that no `..` is left to stop traced paths matching.
    options.root = str(Path(options.root).resolve())
    if options.record and not options.timings:
        parser.error("--record needs --timings FILE")
    return options


def _add_measurement_options(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--package",
        action="append",
        required=True,
        metavar=DIRECTORY,
        help="a package directory to measure, relative to --root "
        "(give it once for each package)",
    )
    parser.add_argument(
        "--tests",
        default="tests",
        metavar=DIRECTORY,
        help="the unittest folder, relative to --root (default: tests)",
    )
    parser.add_argument(
        "--root",
        default=".",
        metavar=DIRECTORY,
        help="the project root: tests run there and it is put on sys.path",
    )


def _add_run_options(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--jobs",
        type=int,
        default=1,
        metavar="N",
        help="worker processes; 1 runs everything in this process",
    )
    parser.add_argument(
        "--report",
        choices=("all", "lines"),
        default="all",
        help="lines only, or lines and branch arcs",
    )
    parser.add_argument(
        "--hook",
        metavar="MODULE:FUNCTION",
        help="a function that returns a context manager, entered once "
        "tracing has begun and left when the suite has run (to raise a "
        "time limit that a trace would trip, for example)",
    )
    parser.add_argument(
        "--exclude-abstract",
        action="store_true",
        help="do not count a function body that is only "
        "`raise NotImplementedError`",
    )
    parser.add_argument(
        "--timings",
        metavar="FILE",
        help="the seconds each test class took, to balance the workers",
    )
    parser.add_argument(
        "--record",
        action="store_true",
        help="write the seconds each class took to --timings",
    )
    parser.add_argument("--shard", help=argparse.SUPPRESS)
    parser.add_argument("--out", help=argparse.SUPPRESS)


def worker_args(options: argparse.Namespace) -> list[str]:
    """Give the options a worker is started with.

    It is the same measurement, with one job and no recording.

    Args:
        options: The parsed command line.

    Returns:
        The arguments.
    """
    args = [
        "--root",
        options.root,
        "--tests",
        options.tests,
        "--report",
        options.report,
    ]
    for package in options.package:
        args += ["--package", package]
    for flag, value in (
        ("--hook", options.hook),
        ("--timings", options.timings),
    ):
        args += [flag, value] if value else []
    return args + (["--exclude-abstract"] if options.exclude_abstract else [])
