"""covtrace on small fixture projects (tests/fixtures): the exact report, the exit code, and that workers give the same report."""
import json
import os
import subprocess
import sys
import tempfile
import unittest

from covtrace import lines as lines_module
from covtrace import log, options, units, workers

from tests.linecount import lines

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
FIXTURES = os.path.join(HERE, "fixtures")


def covtrace(fixture: str, *args: str) -> tuple:
    """(exit code, standard output) of covtrace on a fixture project."""
    env = dict(os.environ, PYTHONPATH=REPO)
    done = subprocess.run([sys.executable, "-B", "-m", "covtrace", "--root", os.path.join(FIXTURES, fixture),
                           "--package", "sample", *args], cwd=REPO, env=env, capture_output=True, text=True, check=False)
    return done.returncode, done.stdout


class TheReport(unittest.TestCase):
    def test_full_coverage_passes(self):
        self.assertEqual(covtrace("full"), (0, "4 possible branch arcs, 0 not taken: 100.0% branch coverage\n"
                                              f"{lines(10, 0)}"))

    def test_the_gaps_are_listed_and_the_exit_code_is_one(self):
        self.assertEqual(covtrace("gappy"), (1, "sample/mod.py:2 -> 3\n"
                                                "sample/mod.py:9 -> 10\n"
                                                "4 possible branch arcs, 2 not taken: 50.0% branch coverage\n"
                                                "sample/mod.py:3: not run\n"
                                                "sample/mod.py:10: not run\n"
                                                f"{lines(10, 2)}"))

    def test_lines_only_leaves_out_the_arcs(self):
        self.assertEqual(covtrace("full", "--report", "lines"), (0, f"{lines(10, 0)}"))

    def test_an_abstract_body_counts_unless_it_is_excluded(self):
        code, out = covtrace("abstract")
        self.assertEqual(code, 1)
        self.assertIn("sample/mod.py:3: not run", out)
        self.assertEqual(covtrace("abstract", "--exclude-abstract"),
                         (0, "0 possible branch arcs, 0 not taken: 100.0% branch coverage\n"
                             f"{lines(6, 0)}"))

    def test_every_kind_of_flow_is_counted_and_covered(self):
        """continue, `while True:` with break, try/except, with, and a multi-line literal."""
        # On Python 3.12 and later the empty module has no line, but this fixture's `while True:` gains one, so the count is the same.
        flow = (0, "6 possible branch arcs, 0 not taken: 100.0% branch coverage\n"
                   f"{lines(25, 0, empties=0)}")
        self.assertEqual(covtrace("flow"), flow)
        self.assertEqual(covtrace("flow", "--jobs", "2"), flow)

    def test_every_package_given_is_measured(self):
        self.assertEqual(covtrace("multi", "--package", "other"),
                         (1, "sample/mod.py:2 -> 4\n"
                             "4 possible branch arcs, 1 not taken: 75.0% branch coverage\n"
                             "sample/mod.py:4: not run\n"
                             f"{lines(10, 1, empties=2)}"))

    def test_a_module_named_like_the_package_but_outside_it_is_not_measured(self):
        """`sample_extra.py` starts with the path of `sample/`; tracing it once crashed the tracer and lost lines."""
        self.assertEqual(covtrace("sibling"), (0, "0 possible branch arcs, 0 not taken: 100.0% branch coverage\n"
                                                  f"{lines(3, 0)}"))

    def test_the_else_of_a_loop_and_the_else_and_finally_of_a_try_are_counted(self):
        self.assertEqual(covtrace("elses"), (0, "10 possible branch arcs, 0 not taken: 100.0% branch coverage\n"
                                                f"{lines(19, 0)}"))
        self.assertEqual(covtrace("elsegap"), (1, "sample/mod.py:3 -> 4\n"
                                                  "sample/mod.py:6 -> 8\n"
                                                  "sample/mod.py:15 -> 16\n"
                                                  "8 possible branch arcs, 3 not taken: 62.5% branch coverage\n"
                                                  "sample/mod.py:4: not run\n"
                                                  "sample/mod.py:8: not run\n"
                                                  "sample/mod.py:16: not run\n"
                                                  f"{lines(14, 3)}"))

    def test_the_branches_inside_async_code_are_counted(self):
        """async def, async with, and the branches inside an async for (not the arcs out of its own header)."""
        self.assertEqual(covtrace("asynced"), (0, "7 possible branch arcs, 0 not taken: 100.0% branch coverage\n"
                                                  f"{lines(24, 0)}"))

    def test_a_package_with_no_decision_is_fully_covered(self):
        self.assertEqual(covtrace("abstract", "--exclude-abstract")[0], 0)


class TheExecutableLines(unittest.TestCase):
    def test_the_lines_the_compiler_makes_for_itself_are_not_counted(self):
        """Python 3.12 and later report line 0 (3.13 and later also `None`) for the start of every module and function."""
        for source in ("", "x = 1\n", "def f():\n    return 1\n", "class C:\n    pass\n"):
            with self.subTest(source=source):
                found = lines_module.executable_lines(compile(source, "m.py", "exec"), set())
                self.assertTrue(all(isinstance(line, int) and line > 0 for line in found), found)


class TheHook(unittest.TestCase):
    def test_the_suite_runs_inside_the_hook(self):
        self.assertEqual(covtrace("hooked")[0], 1)
        self.assertEqual(covtrace("hooked", "--hook", "hookmod:raised"),
                         (0, "0 possible branch arcs, 0 not taken: 100.0% branch coverage\n"
                             f"{lines(4, 0)}"))


class TheTests(unittest.TestCase):
    def test_a_test_that_fails_with_and_without_the_trace_is_a_problem(self):
        self.assertEqual(covtrace("failing"), (1, "tests.test_mod.Broken.test_it_fails fails with and without the trace\n"
                                                  "the tests failed: 1 tests fail with and without the trace\n"))

    def test_a_test_that_fails_only_under_the_trace_is_not(self):
        self.assertEqual(covtrace("traced")[0], 0)


class TheWorkers(unittest.TestCase):
    def test_workers_give_the_same_report_as_one_process(self):
        for fixture in ("full", "gappy"):
            with self.subTest(fixture=fixture):
                self.assertEqual(covtrace(fixture, "--jobs", "2"), covtrace(fixture, "--jobs", "1"))

    def test_more_workers_than_classes_still_gives_the_same_report(self):
        self.assertEqual(covtrace("full", "--jobs", "6"), covtrace("full"))

    def test_recording_writes_the_seconds_of_every_class_and_a_run_can_use_them(self):
        with tempfile.TemporaryDirectory() as folder:
            table = os.path.join(folder, "seconds.json")
            self.assertEqual(covtrace("full", "--jobs", "2", "--timings", table, "--record")[0], 0)
            with open(table, encoding="utf-8") as f:
                self.assertEqual(sorted(json.load(f)), ["tests.test_mod.Empty", "tests.test_mod.Sign", "tests.test_mod.Total"])
            self.assertEqual(covtrace("full", "--jobs", "2", "--timings", table), covtrace("full"))


class TheCrash(unittest.TestCase):
    def test_a_worker_that_dies_fails_the_gate_and_is_named(self):
        self.assertEqual(covtrace("crashing", "--jobs", "2"),
                         (1, "worker 1 exited with status 3\n"
                             "the tests failed: 1 tests fail with and without the trace\n"))


class TheShares(unittest.TestCase):
    SECONDS = {"a": 90.0, "b": 50.0, "c": 40.0, "d": 30.0, "e": 20.0, "f": 10.0}

    def _loads(self, jobs):
        return [sum(self.SECONDS[n] for n in each) for each in units.shares(list(self.SECONDS), jobs, self.SECONDS)]

    def test_every_class_goes_to_exactly_one_worker(self):
        for jobs in (1, 2, 3, 4, 7):
            given = units.shares(list(self.SECONDS), jobs, self.SECONDS)
            self.assertEqual(len(given), jobs)
            self.assertEqual(sorted(name for each in given for name in each), sorted(self.SECONDS))

    def test_they_are_balanced_by_the_recorded_seconds(self):
        self.assertEqual(self._loads(2), [120.0, 120.0])

    def test_the_same_classes_always_go_to_the_same_worker(self):
        names = list(self.SECONDS)
        self.assertEqual(units.shares(names, 3, self.SECONDS), units.shares(list(reversed(names)), 3, self.SECONDS))

    def test_a_class_with_no_recorded_time_counts_as_the_median(self):
        given = units.shares(["a", "b", "new"], 2, {"a": 10.0, "b": 10.0, "c": 10.0})
        self.assertEqual(sorted(len(each) for each in given), [1, 2])

    def test_with_no_table_the_classes_are_shared_evenly(self):
        self.assertEqual([len(each) for each in units.shares(["a", "b", "c", "d"], 2)], [2, 2])


class TheWorkerFiles(unittest.TestCase):
    class _Found:
        def __init__(self, taken, run):
            self.taken, self.run = taken, run

    def test_the_union_of_two_workers_holds_everything_of_both_in_any_order(self):
        with tempfile.TemporaryDirectory() as folder:
            one, two = os.path.join(folder, "1.json"), os.path.join(folder, "2.json")
            workers.save(one, self._Found({("a.py", 1, 2)}, {"a.py": {1, 2}}), ["t1"])
            workers.save(two, self._Found({("a.py", 2, 3), ("a.py", 1, 2)}, {"a.py": {2, 3}, "b.py": {7}}), ["t0"])
            taken, run, problems = workers.load([one, two])
            self.assertEqual(workers.load([two, one]), (taken, run, problems))
        self.assertEqual(taken, {("a.py", 1, 2), ("a.py", 2, 3)})
        self.assertEqual(run, {"a.py": {1, 2, 3}, "b.py": {7}})
        self.assertEqual(problems, ["t0", "t1"])

    def test_the_table_of_workers_shows_the_idle_time_at_the_end(self):
        with tempfile.TemporaryDirectory() as folder:
            paths = []
            for number, (began, finished) in enumerate([(100.0, 130.0), (100.0, 160.0)], 1):
                path = os.path.join(folder, f"{number}.json")
                with open(path, "w", encoding="utf-8") as f:
                    json.dump({"timing": {"worker": number, "began": began, "finished": finished, "classes": 5,
                                          "busy": 28.0, "expected": 30.0}}, f)
                paths.append(path)
            lines = workers.worker_report(paths, 99.0)
        self.assertTrue(lines[1].rstrip().endswith("30s"))
        self.assertEqual(lines[3], "the run took 61s; the workers sat idle for 30s of 122s (25%)")


class TheLog(unittest.TestCase):
    def test_the_clock_is_utc_to_the_millisecond(self):
        self.assertEqual(log.clock(0.0), "00:00:00.000Z")
        self.assertEqual(log.clock(3661.482), "01:01:01.482Z")


class TheOptions(unittest.TestCase):
    def test_recording_needs_a_table(self):
        with self.assertRaises(SystemExit):
            options.parse(["--package", "p", "--record"])

    def test_a_worker_is_started_with_the_same_measurement_and_one_job(self):
        given = options.parse(["--package", "p", "--package", "q", "--exclude-abstract", "--hook", "m:f", "--jobs", "4"])
        args = options.worker_args(given)
        self.assertEqual([args[i + 1] for i, a in enumerate(args) if a == "--package"], ["p", "q"])
        self.assertIn("--exclude-abstract", args)
        self.assertNotIn("--jobs", args)
        self.assertNotIn("--record", args)


if __name__ == "__main__":
    unittest.main()
