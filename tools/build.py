"""Build covtrace.pyz, the single-file form of covtrace, and put it in the plugin.

    python3 tools/build.py            write plugin/bin/covtrace.pyz, its .sha256 file, and the digest into plugin/bin/run.py
    python3 tools/build.py --out DIR  write only covtrace.pyz and its .sha256 file to DIR (the files a GitHub Release carries)

The build is deterministic: the same source gives the same bytes, so the digest identifies a version. A test builds again and
compares the result with the copy in the plugin, so changing covtrace/ without running this script fails the tests.
"""
import argparse
import hashlib
import io
import os
import re
import sys
import zipfile

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLUGIN_BIN = os.path.join(REPO, "plugin", "bin")
SHEBANG = b"#!/usr/bin/env python3\n"
ENTRY = "import sys\n\nfrom covtrace.cli import main\n\nsys.exit(main(sys.argv[1:]))\n"
FIXED_TIME = (1980, 1, 1, 0, 0, 0)


def source_files() -> list:
    """The package files in a fixed order, as (name inside the archive, bytes)."""
    folder = os.path.join(REPO, "covtrace")
    found = []
    for name in sorted(os.listdir(folder)):
        if name.endswith(".py"):
            with open(os.path.join(folder, name), "rb") as f:
                found.append((f"covtrace/{name}", f.read()))
    return found


def pyz_bytes() -> bytes:
    """The archive: a shebang line, then a zip holding __main__.py and the covtrace package."""
    buffer = io.BytesIO()
    buffer.write(SHEBANG)
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for name, data in [("__main__.py", ENTRY.encode("utf-8"))] + source_files():
            info = zipfile.ZipInfo(name, FIXED_TIME)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.create_system = 3
            info.external_attr = 0o644 << 16
            archive.writestr(info, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    return buffer.getvalue()


def write(folder: str) -> str:
    """Write covtrace.pyz and covtrace.pyz.sha256 to the folder; return the SHA-256 digest."""
    data = pyz_bytes()
    digest = hashlib.sha256(data).hexdigest()
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, "covtrace.pyz")
    with open(path, "wb") as f:
        f.write(data)
    os.chmod(path, 0o755)
    with open(path + ".sha256", "w", encoding="utf-8", newline="\n") as f:
        f.write(f"{digest}  covtrace.pyz\n")
    return digest


def stamp_wrapper(digest: str) -> None:
    """Write the digest into the wrapper, which refuses to run a covtrace.pyz that does not match it."""
    path = os.path.join(PLUGIN_BIN, "run.py")
    with open(path, encoding="utf-8") as f:
        text = f.read()
    text, count = re.subn(r'^EXPECTED_SHA256 = ".*"$', f'EXPECTED_SHA256 = "{digest}"', text, flags=re.MULTILINE)
    if count != 1:
        raise SystemExit("tools/build.py: EXPECTED_SHA256 line not found exactly once in plugin/bin/run.py")
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def main(argv: list) -> int:
    parser = argparse.ArgumentParser(description="Build covtrace.pyz.")
    parser.add_argument("--out", help="write only the .pyz and its checksum here, and leave the plugin alone")
    options = parser.parse_args(argv)
    if options.out:
        print(write(options.out))
        return 0
    digest = write(PLUGIN_BIN)
    stamp_wrapper(digest)
    print(f"plugin/bin/covtrace.pyz  sha256 {digest}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
