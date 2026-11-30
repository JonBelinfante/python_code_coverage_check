"""The single-file build and the plugin that carries it."""
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
PLUGIN_BIN = os.path.join(REPO, "plugin", "bin")
sys.path.insert(0, os.path.join(REPO, "tools"))
import build  # noqa: E402
from tests.linecount import lines  # noqa: E402


def run(script: str, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, "-B", script, *args], cwd=REPO, capture_output=True, text=True, check=False)


class ThePlugin(unittest.TestCase):
    def test_the_plugin_holds_the_build_of_the_current_source(self):
        """If this fails, covtrace/ changed and `python3 tools/build.py` was not run."""
        with tempfile.TemporaryDirectory() as folder:
            build.write(folder)
            with open(os.path.join(folder, "covtrace.pyz"), "rb") as built, \
                    open(os.path.join(PLUGIN_BIN, "covtrace.pyz"), "rb") as kept:
                self.assertEqual(built.read(), kept.read())

    def test_the_build_is_the_same_every_time(self):
        self.assertEqual(build.pyz_bytes(), build.pyz_bytes())

    def test_the_wrapper_and_the_checksum_file_hold_the_digest_of_the_archive(self):
        with open(os.path.join(PLUGIN_BIN, "covtrace.pyz"), "rb") as f:
            digest = hashlib.sha256(f.read()).hexdigest()
        with open(os.path.join(PLUGIN_BIN, "covtrace.pyz.sha256"), encoding="utf-8") as f:
            self.assertEqual(f.read(), f"{digest}  covtrace.pyz\n")
        with open(os.path.join(PLUGIN_BIN, "run.py"), encoding="utf-8") as f:
            self.assertEqual(re.search(r'^EXPECTED_SHA256 = "(.*)"$', f.read(), re.MULTILINE).group(1), digest)

    def test_the_versions_agree(self):
        import covtrace
        with open(os.path.join(REPO, "plugin", ".claude-plugin", "plugin.json"), encoding="utf-8") as f:
            self.assertEqual(json.load(f)["version"], covtrace.__version__)
        with open(os.path.join(REPO, "CHANGELOG.md"), encoding="utf-8") as f:
            self.assertIn(f"## {covtrace.__version__} ", f.read())

    def test_the_marketplace_points_at_the_plugin(self):
        with open(os.path.join(REPO, ".claude-plugin", "marketplace.json"), encoding="utf-8") as f:
            source = json.load(f)["plugins"][0]["source"]
        self.assertTrue(os.path.exists(os.path.join(REPO, source, ".claude-plugin", "plugin.json")))


class TheWrapper(unittest.TestCase):
    FULL = (0, "4 possible branch arcs, 0 not taken: 100.0% branch coverage\n"
               f"{lines(10, 0)}")

    def _run(self, *args: str) -> tuple:
        done = run(os.path.join(PLUGIN_BIN, "run.py"), "--root", os.path.join(HERE, "fixtures", "full"),
                   "--package", "sample", *args)
        return done.returncode, done.stdout

    def test_the_archive_gives_the_report_with_one_process_and_with_workers(self):
        self.assertEqual(self._run(), self.FULL)
        self.assertEqual(self._run("--jobs", "2"), self.FULL)

    def test_a_missed_line_gives_exit_one(self):
        done = run(os.path.join(PLUGIN_BIN, "run.py"), "--root", os.path.join(HERE, "fixtures", "gappy"), "--package", "sample")
        self.assertEqual(done.returncode, 1)

    def test_an_altered_archive_is_not_run(self):
        with tempfile.TemporaryDirectory() as folder:
            shutil.copytree(PLUGIN_BIN, os.path.join(folder, "bin"))
            with open(os.path.join(folder, "bin", "covtrace.pyz"), "ab") as f:
                f.write(b"x")
            done = run(os.path.join(folder, "bin", "run.py"), "--package", "sample")
        self.assertEqual((done.returncode, done.stdout), (3, ""))

    def test_verify_compares_with_a_published_checksum(self):
        with open(os.path.join(PLUGIN_BIN, "covtrace.pyz.sha256"), encoding="utf-8") as f:
            digest = f.read().split()[0]
        self.assertEqual(run(os.path.join(PLUGIN_BIN, "run.py"), "--verify", digest).returncode, 0)
        self.assertEqual(run(os.path.join(PLUGIN_BIN, "run.py"), "--verify", "0" * 64).returncode, 3)
        self.assertEqual(run(os.path.join(PLUGIN_BIN, "run.py"), "--verify", "nope").returncode, 2)


if __name__ == "__main__":
    unittest.main()
