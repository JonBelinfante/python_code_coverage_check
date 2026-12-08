#!/usr/bin/env python3
# python-kind: script
"""Run covtrace as `python3 -m covtrace`.

Usage:
    python3 -B -m covtrace --package NAME [--tests DIR] [--jobs N]

Exit codes:
    0 if every line and arc was covered, 1 if something was missed or a
    test failed, and 2 for a usage error.
"""

import sys

from covtrace import cli


def main() -> int:
    """Pass the command line to covtrace.

    Returns:
        The exit status.
    """
    return cli.main(sys.argv[1:])


if __name__ == "__main__":
    sys.exit(main())
