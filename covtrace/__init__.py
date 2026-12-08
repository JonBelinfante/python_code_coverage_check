# python-kind: library
"""Line and branch (arc) coverage of Python packages.

It uses the standard library only. Run `python3 -B -m covtrace --package
NAME [--tests DIR] [--jobs N]` from the project root. The test suite
(unittest) is run under a line trace. The tool reports the executable
lines that did not run and the branch arcs that were not taken, and
exits 1 if there are any. Nothing is read from the environment, the
clock or the network to decide the result: the same code and tests give
the same report.
"""

__all__ = ["__version__"]

__version__ = "1.0.1"
