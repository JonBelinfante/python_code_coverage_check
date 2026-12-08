# python-kind: test
"""The single-file build and the plugin that carries it."""

import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

import covtrace
from tests.linecount import lines
from tools import build

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
PLUGIN_BIN = REPO / "plugin" / "bin"
WRAPPER = str(PLUGIN_BIN / "run.py")
TIMEOUT_SECONDS = 300


def run(script: str, *args: str) -> subprocess.CompletedProcess[str]:
    """Run a Python script from the repository root.

    Args:
        script: The script.
        *args: Its arguments.

    Returns:
        The finished process, whatever its exit status.
    """
    try:
        return subprocess.run(
            [sys.executable, "-B", script, *args],
            cwd=REPO,
            capture_output=True,
            text=True,
            check=True,
            timeout=TIMEOUT_SECONDS,
        )
    except subprocess.CalledProcessError as error:
        return subprocess.CompletedProcess(
            error.cmd, error.returncode, error.stdout, error.stderr
        )


class ThePlugin(unittest.TestCase):
    def test_the_plugin_holds_the_build_of_the_current_source(self):
        """If this fails, run `python3 tools/build.py`."""
        with tempfile.TemporaryDirectory() as folder:
            build.write(folder)
            self.assertEqual(
                (Path(folder) / "covtrace.pyz").read_bytes(),
                (PLUGIN_BIN / "covtrace.pyz").read_bytes(),
            )

    def test_the_build_is_the_same_every_time(self):
        self.assertEqual(build.pyz_bytes(), build.pyz_bytes())

    def test_the_wrapper_and_the_checksum_file_hold_the_digest_of_the_archive(
        self,
    ):
        archive = (PLUGIN_BIN / "covtrace.pyz").read_bytes()
        digest = hashlib.sha256(archive).hexdigest()
        checksum = PLUGIN_BIN / "covtrace.pyz.sha256"
        self.assertEqual(
            checksum.read_text(encoding="utf-8"), f"{digest}  covtrace.pyz\n"
        )
        found = re.search(
            r'^EXPECTED_SHA256 = \(\n    "(.*)"\n\)$',
            Path(WRAPPER).read_text(encoding="utf-8"),
            re.MULTILINE,
        )
        self.assertEqual(found.group(1), digest)

    def test_the_versions_agree(self):
        manifest = REPO / "plugin" / ".claude-plugin" / "plugin.json"
        self.assertEqual(
            json.loads(manifest.read_text(encoding="utf-8"))["version"],
            covtrace.__version__,
        )
        changelog = (REPO / "CHANGELOG.md").read_text(encoding="utf-8")
        self.assertIn(f"## {covtrace.__version__} ", changelog)

    def test_the_marketplace_points_at_the_plugin(self):
        marketplace = REPO / ".claude-plugin" / "marketplace.json"
        listing = json.loads(marketplace.read_text(encoding="utf-8"))
        source = listing["plugins"][0]["source"]
        self.assertTrue(
            (REPO / source / ".claude-plugin" / "plugin.json").exists()
        )


class TheWrapper(unittest.TestCase):
    FULL = (
        0,
        "4 possible branch arcs, 0 not taken: 100.0% branch coverage\n"
        f"{lines(13, 0)}",
    )

    def _run(self, *args: str) -> tuple[int, str]:
        done = run(
            WRAPPER,
            "--root",
            str(HERE / "fixtures" / "full"),
            "--package",
            "sample",
            *args,
        )
        return done.returncode, done.stdout

    def test_the_archive_gives_the_report_with_one_process_and_with_workers(
        self,
    ):
        self.assertEqual(self._run(), self.FULL)
        self.assertEqual(self._run("--jobs", "2"), self.FULL)

    def test_a_missed_line_gives_exit_one(self):
        done = run(
            WRAPPER,
            "--root",
            str(HERE / "fixtures" / "gappy"),
            "--package",
            "sample",
        )
        self.assertEqual(done.returncode, 1)

    def test_an_altered_archive_is_not_run(self):
        with tempfile.TemporaryDirectory() as folder:
            copy = Path(folder) / "bin"
            shutil.copytree(PLUGIN_BIN, copy)
            with (copy / "covtrace.pyz").open("ab") as f:
                f.write(b"x")
            done = run(str(copy / "run.py"), "--package", "sample")
        self.assertEqual((done.returncode, done.stdout), (3, ""))

    def test_verify_compares_with_a_published_checksum(self):
        checksum = PLUGIN_BIN / "covtrace.pyz.sha256"
        digest = checksum.read_text(encoding="utf-8").split()[0]
        self.assertEqual(run(WRAPPER, "--verify", digest).returncode, 0)
        self.assertEqual(run(WRAPPER, "--verify", "0" * 64).returncode, 3)
        self.assertEqual(run(WRAPPER, "--verify", "nope").returncode, 2)
