#!/usr/bin/env python3
# python-kind: script
"""Build covtrace.pyz, the one-file covtrace, and put it in the plugin.

The build is deterministic: the same source gives the same bytes, so the
digest identifies a version. A test builds again and compares the result
with the copy in the plugin, so changing covtrace/ without running this
script fails the tests.

Usage:
    python3 tools/build.py
        Write plugin/bin/covtrace.pyz, its .sha256 file, and the digest
        into plugin/bin/run.py.
    python3 tools/build.py --out DIR
        Write only covtrace.pyz and its .sha256 file to DIR (the files a
        GitHub Release carries).

Exit codes:
    0 when the files are written, 1 when the digest line is not found in
    plugin/bin/run.py, and 2 for a usage error.
"""

from __future__ import annotations

import argparse
import hashlib
import io
from pathlib import Path
import re
import sys
import zipfile

REPO = Path(__file__).resolve().parent.parent
PLUGIN_BIN = REPO / "plugin" / "bin"
ARCHIVE = "covtrace.pyz"
ENCODING = "utf-8"
NEWLINE = "\n"
WRITE = "w"
SHEBANG = b"#!/usr/bin/env python3\n"
ENTRY = (
    "import sys\n\n"
    "from covtrace.cli import main\n\n"
    "sys.exit(main(sys.argv[1:]))\n"
)
FIXED_TIME = (1980, 1, 1, 0, 0, 0)
COMPRESSION_LEVEL = 9
UNIX = 3
FILE_MODE = 0o644 << 16
PROGRAM_MODE = 0o755
DIGEST_LINE = re.compile(
    r'^EXPECTED_SHA256 = \(\n    ".*"\n\)$', re.MULTILINE
)


def source_files() -> list[tuple[str, bytes]]:
    """Read the package files in a fixed order.

    Returns:
        A (name inside the archive, bytes) pair for each file.
    """
    return [
        (f"covtrace/{path.name}", path.read_bytes())
        for path in sorted((REPO / "covtrace").glob("*.py"))
    ]


def pyz_bytes() -> bytes:
    """Make the archive.

    It is a shebang line, then a zip holding __main__.py and the
    covtrace package.

    Returns:
        The bytes of the archive.
    """
    buffer = io.BytesIO()
    buffer.write(SHEBANG)
    with zipfile.ZipFile(
        buffer,
        WRITE,
        zipfile.ZIP_DEFLATED,
        compresslevel=COMPRESSION_LEVEL,
    ) as archive:
        entry = ("__main__.py", ENTRY.encode(ENCODING))
        for name, data in [entry, *source_files()]:
            info = zipfile.ZipInfo(name, FIXED_TIME)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.create_system = UNIX
            info.external_attr = FILE_MODE
            archive.writestr(
                info,
                data,
                compress_type=zipfile.ZIP_DEFLATED,
                compresslevel=COMPRESSION_LEVEL,
            )
    return buffer.getvalue()


def write(folder: str) -> str:
    """Write covtrace.pyz and covtrace.pyz.sha256 to the folder.

    Args:
        folder: Where to write them.

    Returns:
        The SHA-256 digest of the archive.
    """
    data = pyz_bytes()
    digest = hashlib.sha256(data).hexdigest()
    target = Path(folder)
    target.mkdir(parents=True, exist_ok=True)
    path = target / ARCHIVE
    path.write_bytes(data)
    path.chmod(PROGRAM_MODE)
    checksum = target / f"{ARCHIVE}.sha256"
    with checksum.open(WRITE, encoding=ENCODING, newline=NEWLINE) as f:
        f.write(f"{digest}  {ARCHIVE}\n")
    return digest


def stamp_wrapper(digest: str) -> None:
    """Write the digest into the wrapper.

    The wrapper refuses to run a covtrace.pyz that does not match it.

    Args:
        digest: The SHA-256 digest of the archive.

    Raises:
        ValueError: The digest line is not in the wrapper exactly once.
    """
    path = PLUGIN_BIN / "run.py"
    text, count = DIGEST_LINE.subn(
        f'EXPECTED_SHA256 = (\n    "{digest}"\n)',
        path.read_text(encoding=ENCODING),
    )
    if count != 1:
        message = (
            "tools/build.py: EXPECTED_SHA256 line not found exactly once "
            "in plugin/bin/run.py"
        )
        raise ValueError(message)
    with path.open(WRITE, encoding=ENCODING, newline=NEWLINE) as f:
        f.write(text)


def main(argv: list[str] | None = None) -> int:
    """Build the archive.

    Args:
        argv: The command line, without the program name.

    Returns:
        The exit status.
    """
    parser = argparse.ArgumentParser(description="Build covtrace.pyz.")
    parser.add_argument(
        "--out",
        help="write only the .pyz and its checksum here, and leave the "
        "plugin alone",
    )
    options = parser.parse_args(argv)
    if options.out:
        sys.stdout.write(f"{write(options.out)}\n")
        return 0
    digest = write(str(PLUGIN_BIN))
    try:
        stamp_wrapper(digest)
    except ValueError as error:
        sys.stderr.write(f"{error}\n")
        return 1
    sys.stdout.write(f"plugin/bin/{ARCHIVE}  sha256 {digest}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
