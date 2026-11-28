"""The command line: python3 -B -m covtrace --package NAME [--tests DIR] [--jobs N]"""
import os

from covtrace import arcs, lines, workers
from covtrace.options import parse
from covtrace.tracing import LineTracer


def package_paths(options) -> list:
    return [os.path.join(options.root, package) for package in options.package]


def tracer_factory(options):
    """A function that makes the tracer for this run: one that records arcs and lines, or lines only."""
    packages = package_paths(options)
    return (lambda: LineTracer(packages)) if options.report == "lines" else (lambda: arcs.ArcTracer(packages))


def report(options, taken: set, run: dict) -> int:
    """Print the arc report (unless lines only) and then the line report; 0 if everything was covered, else 1."""
    packages = package_paths(options)
    missed_arcs = 0 if options.report == "lines" else arcs.report(taken, packages, options.root)
    missed_lines = lines.report(run, packages, options.root, options.exclude_abstract)
    return 0 if missed_arcs == 0 and missed_lines == 0 else 1


def main(argv: list = None) -> int:
    options = parse(argv)
    make = tracer_factory(options)
    if options.shard:
        return workers.work(options, make)
    taken, run, problems = workers.collect(options, make)
    if problems:
        print("\n".join(problems))
        print(f"the tests failed: {len(problems)} tests fail with and without the trace")
        return 1
    return report(options, taken, run)
