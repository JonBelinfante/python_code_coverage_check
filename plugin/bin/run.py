#!/usr/bin/env python3
"""Run the bundled covtrace.pyz after checking its SHA-256.

    run.py [covtrace options]        run covtrace; its output and exit status pass through unchanged
    run.py --verify SHA256           compare covtrace.pyz with the checksum in the GitHub Release notes

Exit status 0, 1 and 2 are covtrace's (0 every line and arc covered, 1 something missed or a test failed, 2 a usage error). 3
means covtrace did not run because covtrace.pyz is missing or altered. The expected digest is written into this file by
tools/build.py and must also match covtrace.pyz.sha256 beside the archive, so replacing the archive takes two changes. This
catches damage and a careless swap; it is not protection against someone who can rewrite this whole folder.
"""
import hashlib
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PYZ = os.path.join(HERE, "covtrace.pyz")
EXPECTED_SHA256 = "4a7f2e493405a7848a0ceff0819eb80ece138d5d9017b59622ec587b6dff15d7"


def digest_of(path: str) -> str:
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def is_intact() -> bool:
    try:
        actual = digest_of(PYZ)
        with open(PYZ + ".sha256", encoding="utf-8") as f:
            beside = f.read().split()[0]
    except (OSError, IndexError):
        return False
    return actual == beside == EXPECTED_SHA256


def verify(arguments: list) -> int:
    published = arguments[0].strip().lower() if len(arguments) == 1 else ""
    if len(published) != 64 or any(c not in "0123456789abcdef" for c in published):
        sys.stderr.write("usage: run.py --verify SHA256   (64 hexadecimal digits, from the GitHub Release notes)\n")
        return 2
    try:
        actual = digest_of(PYZ)
    except OSError:
        sys.stderr.write("run.py: covtrace.pyz is missing\n")
        return 3
    if actual != published:
        sys.stderr.write(f"run.py: covtrace.pyz is {actual}, not the published {published}\n")
        return 3
    sys.stdout.write(f"covtrace.pyz matches the published SHA-256 {actual}\n")
    return 0


def main(arguments: list) -> int:
    if arguments[:1] == ["--verify"]:
        return verify(arguments[1:])
    if not is_intact():
        sys.stderr.write("run.py: covtrace.pyz is missing or does not match its checksum; not running it\n")
        return 3
    return subprocess.run([sys.executable, "-B", PYZ, *arguments], check=False).returncode


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
