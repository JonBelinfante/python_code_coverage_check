# Changelog

## 1.2.0 (2026-12-08)

The tool behaves as in 1.1.0. Only its version number has changed.

- Only collaborators can open a pull request. The README and the contributing policy now say so.
- Private vulnerability reporting is on, as the security policy describes.

## 1.1.0 (2026-12-08)

Tidy-ups against gaps that the Python standard checker identified (the house standard, version 2). All `.py` files now conform to it. The wider tidy-up also changes docstrings, type annotations and layout.

| Gap | Tidy-up |
|---|---|
| `PYT-DYN-001`: code compiled with `compile`. | The line report uses `InspectLoader.source_to_code`, which still compiles the source without running it. The test writes a file and reads its lines. |
| `PYT-DYN-002` and `PYT-DYN-003`: the hook was loaded by a name built at run time. | The hook is resolved with `pkgutil.resolve_name`. |
| `PYT-DYN-004`: a test fixture assigned to an imported module. | The fixture uses `mock.patch.object`. |
| `PYT-DYN-007`: the tool changed `sys.path` itself. | The `unittest` loader adds the project root as it finds the tests. |
| `PYT-CLS-009`: a fixture raised `NotImplementedError` as a signal. | The fixture uses `ABC` and `@abstractmethod`. A test writes the raising form to a temporary project. |
| `PYT-FLOW-007`: two fixtures had a loop with `else`. | The fixtures no longer use it. A test writes a loop with `else` to a temporary project. |
| `PYT-IO-003`: two processes ran with no time limit. | A rerun of a failed test stops after 600 seconds. The plugin's wrapper stops a run after four hours. |

The repository now carries a citation file, a contributing policy, a security policy and a form for concerns about a report.

Changes in behaviour:

- The hook is now entered after the test modules have been imported, not before. A hook that changes a value read at import time now acts too late.
- A test whose rerun takes more than 600 seconds is reported as a problem.
- The plugin's wrapper exits with status 1 if a run takes more than four hours.
- A package given as an absolute path outside the project root is now shown in full, not as a relative path.
- A project root that is already on the import path is no longer moved to the front of it.
- Code that imports `lines_of` or `report` from `covtrace.lines` must now pass `exclude_abstract` by name.

Gaps still open:

- The four-hour limit does not stop the workers that `--jobs` starts, and no test covers the limit.
- After a rerun reaches its limit, the summary line still says that the test fails with and without the trace.
- No test covers a hook that must act before the test modules are imported.
- The checker does not read source held in a string, so it does not judge the code that the temporary projects hold.
- The tests have not been run on Python 3.10 or 3.11.

## 1.0.1 (2026-11-30)

Python 3.12, 3.13 and 3.14 now work. Python 3.9 gives the same results as before.

- From Python 3.12 the compiler reports line 0 (and from 3.13, `None`) for code it makes itself. Line 0 showed as a phantom "not run" line, so a fully tested module could not reach 100 per cent, and `None` made the report crash on 3.13 and 3.14. These are no longer counted as executable lines.
- The tests no longer assume that an empty module has one executable line. Python 3.9 to 3.11 give it one, and 3.12 and later give it none, so the expected counts are worked out for the interpreter that runs the tests (`tests/linecount.py`).

## 1.0.0 (2026-11-28)

The first version, taken from the coverage tools of the Deterministic Standards Checker and made independent of any one project.

- Line and branch (arc) coverage of one or more packages from one traced run of a `unittest` suite, standard library only.
- `--jobs N` shares the test classes among worker processes and takes the union, so the report is the same as one process gives. `--timings FILE` balances the shares by the seconds each class took; `--record` refreshes the table.
- A progress line for every class (UTC time, duration, load average), a heartbeat, and a table of how each worker spent the run.
- `--hook MODULE:FUNCTION` runs the suite inside a context manager entered once tracing has begun (to raise a time limit that a trace would trip).
- `--exclude-abstract` leaves out a function body that is only `raise NotImplementedError`.
- A test that fails under the trace is run again without it; only one that fails both ways is a problem.
- A file whose path merely starts like a package path (`sample_extra.py` beside `sample/`) is no longer traced as part of it; before, the arc tracer failed on it and tracing stopped for the rest of the run.
- Branch arcs are counted inside the `else` of a loop and the `else` and `finally` of a `try`, and the arc out of a loop header goes to the loop's `else`.
- Branch arcs are counted inside `async def`, `async with` and the body of `async for`. The arcs out of an `async for` header are not counted.
