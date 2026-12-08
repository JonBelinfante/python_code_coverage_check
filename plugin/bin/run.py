#!/usr/bin/env python3
# python-kind: script
"""Run the bundled covtrace.pyz after checking its SHA-256.

The expected digest is written into this file by tools/build.py and must
also match covtrace.pyz.sha256 beside the archive, so replacing the
archive takes two changes. This catches damage and a careless swap; it
is not protection against someone who can rewrite this whole folder.

Usage:
    run.py [covtrace options]
        Run covtrace; its output and exit status pass through unchanged.
    run.py --verify SHA256
        Compare covtrace.pyz with the checksum in the GitHub Release
        notes.

Exit codes:
    0, 1 and 2 are covtrace's (0 every line and arc covered, 1 something
    missed or a test failed, 2 a usage error). 1 also means covtrace was
    stopped after four hours. With --jobs, this does not stop the
    workers, which may still be running. 3 means covtrace did not run
    because covtrace.pyz is missing or altered.
"""

from __future__ import annotations

import hashlib
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
PYZ = HERE / "covtrace.pyz"
CHECKSUM = HERE / "covtrace.pyz.sha256"
EXPECTED_SHA256 = (
    "1c74d486fffacdee6a77addab6afbfe676793e20e9d58a31a08c984e7c15c751"
)
DIGEST_LENGTH = 64
HEX_DIGITS = "0123456789abcdef"
NOT_RUN = 3
FAILED = 1
# Four hours, far longer than a traced suite is expected to take.
RUN_SECONDS = 14400


def _digest_of(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _is_intact() -> bool:
    try:
        actual = _digest_of(PYZ)
        beside = CHECKSUM.read_text(encoding="utf-8").split()[0]
    except (OSError, IndexError):
        return False
    return actual == beside == EXPECTED_SHA256


def _verify(arguments: list[str]) -> int:
    published = arguments[0].strip().lower() if len(arguments) == 1 else ""
    if len(published) != DIGEST_LENGTH or any(
        char not in HEX_DIGITS for char in published
    ):
        sys.stderr.write(
            "usage: run.py --verify SHA256   (64 hexadecimal digits, from "
            "the GitHub Release notes)\n"
        )
        return 2
    try:
        actual = _digest_of(PYZ)
    except OSError:
        sys.stderr.write("run.py: covtrace.pyz is missing\n")
        return NOT_RUN
    if actual != published:
        sys.stderr.write(
            f"run.py: covtrace.pyz is {actual}, not the published "
            f"{published}\n"
        )
        return NOT_RUN
    sys.stdout.write(f"covtrace.pyz matches the published SHA-256 {actual}\n")
    return 0


def main(arguments: list[str] | None = None) -> int:
    """Check the archive and run it.

    Args:
        arguments: The command line, without the program name.

    Returns:
        The exit status.
    """
    arguments = sys.argv[1:] if arguments is None else arguments
    if arguments[:1] == ["--verify"]:
        return _verify(arguments[1:])
    if not _is_intact():
        sys.stderr.write(
            "run.py: covtrace.pyz is missing or does not match its "
            "checksum; not running it\n"
        )
        return NOT_RUN
    command = [sys.executable, "-B", str(PYZ), *arguments]
    try:
        done = subprocess.run(command, check=False, timeout=RUN_SECONDS)
    except subprocess.TimeoutExpired:
        sys.stderr.write(
            f"run.py: covtrace did not finish in {RUN_SECONDS}s; stopped. "
            "Any --jobs workers may still be running\n"
        )
        return FAILED
    return done.returncode


if __name__ == "__main__":
    sys.exit(main())
