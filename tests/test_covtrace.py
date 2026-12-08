# python-kind: test
"""covtrace on small fixture projects (tests/fixtures).

The tests check the exact report, the exit code, and that workers give
the same report.
"""

import itertools
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

from covtrace import lines as lines_module
from covtrace import log, options, tracing, units, workers
from tests.linecount import lines

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
FIXTURES = HERE / "fixtures"
TIMEOUT_SECONDS = 300
# The standard does not allow these two in a file here, and covtrace
# must still handle them, so a test writes them to a temporary project.
RAISING_BASE = """class Base:
    def run(self):
        raise NotImplementedError


class Child(Base):
    def run(self):
        return 1
"""
RAISING_BASE_TEST = """import unittest

from sample.mod import Child


class Run(unittest.TestCase):
    def test_child(self):
        self.assertEqual(Child().run(), 1)
"""
LOOP_ELSE = """def find(items, want):
    for item in items:
        if item == want:
            break
    else:
        if want:
            return False
        return None
    return True
"""
LOOP_ELSE_TEST = """import unittest

from sample.mod import find


class Find(unittest.TestCase):
    def test_absent(self):
        self.assertFalse(find([1], 2))
"""
SECONDS_BY_CLASS = {
    "a": 90.0,
    "b": 50.0,
    "c": 40.0,
    "d": 30.0,
    "e": 20.0,
    "f": 10.0,
}


def covtrace(fixture: str, *args: str) -> tuple[int, str]:
    """Run covtrace on a fixture project.

    Args:
        fixture: The name of the fixture.
        *args: Further options.

    Returns:
        The exit code and the standard output.
    """
    env = dict(os.environ, PYTHONPATH=str(REPO))
    command = [
        sys.executable,
        "-B",
        "-m",
        "covtrace",
        "--root",
        str(FIXTURES / fixture),
        "--package",
        "sample",
        *args,
    ]
    try:
        done = subprocess.run(
            command,
            cwd=REPO,
            env=env,
            capture_output=True,
            text=True,
            check=True,
            timeout=TIMEOUT_SECONDS,
        )
    except subprocess.CalledProcessError as error:
        return error.returncode, error.stdout
    return done.returncode, done.stdout


def write_project(folder: str, module: str, test: str) -> None:
    """Write a project of one module and one test file.

    Args:
        folder: The project root.
        module: The source of sample/mod.py.
        test: The source of tests/test_mod.py.
    """
    files = {
        "sample/__init__.py": '"""Sample."""\n',
        "sample/mod.py": module,
        "tests/__init__.py": "",
        "tests/test_mod.py": test,
    }
    for name, source in files.items():
        path = Path(folder) / name
        path.parent.mkdir(exist_ok=True)
        path.write_text(source, encoding="utf-8")


class TheReport(unittest.TestCase):
    def test_full_coverage_passes(self):
        report = (
            "4 possible branch arcs, 0 not taken: 100.0% branch coverage\n"
            f"{lines(13, 0)}"
        )
        self.assertEqual(covtrace("full"), (0, report))

    def test_the_gaps_are_listed_and_the_exit_code_is_one(self):
        report = (
            "sample/mod.py:16 -> 17\n"
            "sample/mod.py:31 -> 32\n"
            "4 possible branch arcs, 2 not taken: 50.0% branch coverage\n"
            "sample/mod.py:17: not run\n"
            "sample/mod.py:32: not run\n"
            f"{lines(13, 2)}"
        )
        self.assertEqual(covtrace("gappy"), (1, report))

    def test_lines_only_leaves_out_the_arcs(self):
        self.assertEqual(
            covtrace("full", "--report", "lines"), (0, f"{lines(13, 0)}")
        )

    def test_an_abstract_body_counts_unless_it_is_excluded(self):
        with tempfile.TemporaryDirectory() as folder:
            write_project(folder, RAISING_BASE, RAISING_BASE_TEST)
            code, out = covtrace(folder)
            self.assertEqual(code, 1)
            self.assertIn("sample/mod.py:3: not run", out)
            report = (
                "0 possible branch arcs, 0 not taken: "
                "100.0% branch coverage\n"
                f"{lines(5, 0)}"
            )
            self.assertEqual(
                covtrace(folder, "--exclude-abstract"), (0, report)
            )

    def test_an_abstract_method_with_only_a_docstring_is_excluded(self):
        report = (
            "0 possible branch arcs, 0 not taken: 100.0% branch coverage\n"
            f"{lines(9, 0)}"
        )
        self.assertEqual(
            covtrace("abstract", "--exclude-abstract"), (0, report)
        )

    def test_every_kind_of_flow_is_counted_and_covered(self):
        """continue, `while True:`, try/except, with, a long literal."""
        # From Python 3.12 this fixture's `while True:` gains a line.
        total = 30 if sys.version_info >= (3, 12) else 29
        flow = (
            0,
            "6 possible branch arcs, 0 not taken: 100.0% branch coverage\n"
            f"{lines(total, 0)}",
        )
        self.assertEqual(covtrace("flow"), flow)
        self.assertEqual(covtrace("flow", "--jobs", "2"), flow)

    def test_every_package_given_is_measured(self):
        report = (
            "sample/mod.py:16 -> 18\n"
            "4 possible branch arcs, 1 not taken: 75.0% branch coverage\n"
            "sample/mod.py:18: not run\n"
            f"{lines(16, 1)}"
        )
        self.assertEqual(
            covtrace("multi", "--package", "other"), (1, report)
        )

    def test_a_module_named_like_the_package_but_outside_it_is_not_measured(
        self,
    ):
        """Tracing `sample_extra.py` once crashed the tracer."""
        report = (
            "0 possible branch arcs, 0 not taken: 100.0% branch coverage\n"
            f"{lines(6, 0)}"
        )
        self.assertEqual(covtrace("sibling"), (0, report))

    def test_the_else_and_finally_of_a_try_are_counted(self):
        covered = (
            "10 possible branch arcs, 0 not taken: 100.0% branch coverage\n"
            f"{lines(24, 0)}"
        )
        self.assertEqual(covtrace("elses"), (0, covered))
        gaps = (
            "sample/mod.py:20 -> 21\n"
            "sample/mod.py:22 -> 24\n"
            "sample/mod.py:39 -> 40\n"
            "8 possible branch arcs, 3 not taken: 62.5% branch coverage\n"
            "sample/mod.py:21: not run\n"
            "sample/mod.py:24: not run\n"
            "sample/mod.py:40: not run\n"
            f"{lines(18, 3)}"
        )
        self.assertEqual(covtrace("elsegap"), (1, gaps))

    def test_the_else_of_a_loop_is_counted(self):
        report = (
            "sample/mod.py:3 -> 4\n"
            "sample/mod.py:6 -> 8\n"
            "6 possible branch arcs, 2 not taken: 66.7% branch coverage\n"
            "sample/mod.py:4: not run\n"
            "sample/mod.py:8: not run\n"
            "sample/mod.py:9: not run\n"
            f"{lines(9, 3)}"
        )
        with tempfile.TemporaryDirectory() as folder:
            write_project(folder, LOOP_ELSE, LOOP_ELSE_TEST)
            self.assertEqual(covtrace(folder), (1, report))

    def test_the_branches_inside_async_code_are_counted(self):
        """The arcs out of an `async for` header are not counted."""
        report = (
            "7 possible branch arcs, 0 not taken: 100.0% branch coverage\n"
            f"{lines(28, 0)}"
        )
        self.assertEqual(covtrace("asynced"), (0, report))


class TheExecutableLines(unittest.TestCase):
    def test_the_lines_the_compiler_makes_for_itself_are_not_counted(self):
        """Python 3.12 and later report line 0, or `None`, for them."""
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "m.py"
            for source in (
                "",
                "x = 1\n",
                "def f():\n    return 1\n",
                "class C:\n    pass\n",
            ):
                with self.subTest(source=source):
                    path.write_text(source, encoding="utf-8")
                    found = lines_module.lines_of(
                        str(path), exclude_abstract=False
                    )
                    self.assertTrue(
                        all(
                            isinstance(line, int) and line > 0
                            for line in found
                        ),
                        found,
                    )


class TheHook(unittest.TestCase):
    def test_the_suite_runs_inside_the_hook(self):
        self.assertEqual(covtrace("hooked")[0], 1)
        report = (
            "0 possible branch arcs, 0 not taken: 100.0% branch coverage\n"
            f"{lines(7, 0)}"
        )
        self.assertEqual(
            covtrace("hooked", "--hook", "hookmod:raised"), (0, report)
        )


class TheTests(unittest.TestCase):
    def test_a_test_that_fails_with_and_without_the_trace_is_a_problem(self):
        report = (
            "tests.test_mod.Broken.test_it_fails fails with and without "
            "the trace\n"
            "the tests failed: 1 tests fail with and without the trace\n"
        )
        self.assertEqual(covtrace("failing"), (1, report))

    def test_a_test_that_fails_only_under_the_trace_is_not(self):
        self.assertEqual(covtrace("traced")[0], 0)


class TheRerun(unittest.TestCase):
    def test_a_rerun_that_does_not_finish_is_a_problem(self):
        expired = subprocess.TimeoutExpired("unittest", 1)
        with mock.patch.object(subprocess, "run", side_effect=expired):
            problems = tracing.untraced_problems(["a.B.test_c"], str(REPO))
        self.assertEqual(
            problems,
            [
                "a.B.test_c did not finish without the trace in "
                f"{tracing.RERUN_SECONDS}s"
            ],
        )


class TheWorkers(unittest.TestCase):
    def test_workers_give_the_same_report_as_one_process(self):
        for fixture in ("full", "gappy"):
            with self.subTest(fixture=fixture):
                self.assertEqual(
                    covtrace(fixture, "--jobs", "2"),
                    covtrace(fixture, "--jobs", "1"),
                )

    def test_more_workers_than_classes_still_gives_the_same_report(self):
        self.assertEqual(covtrace("full", "--jobs", "6"), covtrace("full"))

    def test_recording_writes_every_class_and_a_run_can_use_them(self):
        with tempfile.TemporaryDirectory() as folder:
            table = str(Path(folder) / "seconds.json")
            recording = covtrace(
                "full", "--jobs", "2", "--timings", table, "--record"
            )
            self.assertEqual(recording[0], 0)
            written = json.loads(Path(table).read_text(encoding="utf-8"))
            self.assertEqual(
                sorted(written),
                [
                    "tests.test_mod.Empty",
                    "tests.test_mod.Sign",
                    "tests.test_mod.Total",
                ],
            )
            self.assertEqual(
                covtrace("full", "--jobs", "2", "--timings", table),
                covtrace("full"),
            )


class TheCrash(unittest.TestCase):
    def test_a_worker_that_dies_fails_the_gate_and_is_named(self):
        report = (
            "worker 1 exited with status 3\n"
            "the tests failed: 1 tests fail with and without the trace\n"
        )
        self.assertEqual(covtrace("crashing", "--jobs", "2"), (1, report))


class TheShares(unittest.TestCase):
    def _loads(self, jobs):
        given = units.shares(list(SECONDS_BY_CLASS), jobs, SECONDS_BY_CLASS)
        return [sum(SECONDS_BY_CLASS[name] for name in each) for each in given]

    def test_every_class_goes_to_exactly_one_worker(self):
        for jobs in (1, 2, 3, 4, 7):
            given = units.shares(
                list(SECONDS_BY_CLASS), jobs, SECONDS_BY_CLASS
            )
            self.assertEqual(len(given), jobs)
            self.assertEqual(
                sorted(itertools.chain.from_iterable(given)),
                sorted(SECONDS_BY_CLASS),
            )

    def test_they_are_balanced_by_the_recorded_seconds(self):
        self.assertEqual(self._loads(2), [120.0, 120.0])

    def test_the_same_classes_always_go_to_the_same_worker(self):
        names = list(SECONDS_BY_CLASS)
        self.assertEqual(
            units.shares(names, 3, SECONDS_BY_CLASS),
            units.shares(list(reversed(names)), 3, SECONDS_BY_CLASS),
        )

    def test_a_class_with_no_recorded_time_counts_as_the_median(self):
        seconds = {"a": 10.0, "b": 10.0, "c": 10.0}
        given = units.shares(["a", "b", "new"], 2, seconds)
        self.assertEqual(sorted(len(each) for each in given), [1, 2])

    def test_with_no_table_the_classes_are_shared_evenly(self):
        given = units.shares(["a", "b", "c", "d"], 2)
        self.assertEqual([len(each) for each in given], [2, 2])


class TheWorkerFiles(unittest.TestCase):
    class _Found:
        """A stand-in for a tracer.

        Attributes:
            taken: The arcs taken.
            run: The lines run.
        """

        def __init__(self, taken, run):
            self.taken, self.run = taken, run

    def test_the_union_of_two_workers_holds_everything_of_both_in_any_order(
        self,
    ):
        with tempfile.TemporaryDirectory() as folder:
            one = str(Path(folder) / "1.json")
            two = str(Path(folder) / "2.json")
            first = self._Found({("a.py", 1, 2)}, {"a.py": {1, 2}})
            workers.save(one, first, ["t1"])
            second = self._Found(
                {("a.py", 2, 3), ("a.py", 1, 2)},
                {"a.py": {2, 3}, "b.py": {7}},
            )
            workers.save(two, second, ["t0"])
            taken, run, problems = workers.load([one, two])
            self.assertEqual(workers.load([two, one]), (taken, run, problems))
        self.assertEqual(taken, {("a.py", 1, 2), ("a.py", 2, 3)})
        self.assertEqual(run, {"a.py": {1, 2, 3}, "b.py": {7}})
        self.assertEqual(problems, ["t0", "t1"])

    def test_the_table_of_workers_shows_the_idle_time_at_the_end(self):
        with tempfile.TemporaryDirectory() as folder:
            paths = []
            spans = [(100.0, 130.0), (100.0, 160.0)]
            for number, (began, finished) in enumerate(spans, 1):
                path = Path(folder) / f"{number}.json"
                timing = {
                    "worker": number,
                    "began": began,
                    "finished": finished,
                    "classes": 5,
                    "busy": 28.0,
                    "expected": 30.0,
                }
                path.write_text(
                    json.dumps({"timing": timing}), encoding="utf-8"
                )
                paths.append(str(path))
            table = workers.worker_report(paths, 99.0)
        self.assertTrue(table[1].rstrip().endswith("30s"))
        self.assertEqual(
            table[3],
            "the run took 61s; the workers sat idle for 30s of 122s (25%)",
        )


class TheLog(unittest.TestCase):
    def test_the_clock_is_utc_to_the_millisecond(self):
        self.assertEqual(log.clock(0.0), "00:00:00.000Z")
        self.assertEqual(log.clock(3661.482), "01:01:01.482Z")


class TheOptions(unittest.TestCase):
    def test_recording_needs_a_table(self):
        with self.assertRaises(SystemExit):
            options.parse(["--package", "p", "--record"])

    def test_a_worker_is_started_with_the_same_measurement_and_one_job(self):
        command = ["--package", "p", "--package", "q", "--exclude-abstract"]
        given = options.parse([*command, "--hook", "m:f", "--jobs", "4"])
        args = options.worker_args(given)
        packages = [
            args[i + 1] for i, arg in enumerate(args) if arg == "--package"
        ]
        self.assertEqual(packages, ["p", "q"])
        self.assertIn("--exclude-abstract", args)
        self.assertNotIn("--jobs", args)
        self.assertNotIn("--record", args)
