---
name: python-coverage
description: Measure line and branch coverage of a Python package with covtrace and add tests for what no test ran. Use when asked for the coverage of a Python project, to find untested lines or branches, to gate a release on coverage, or after adding code that needs tests. Works on unittest suites only.
---

# Measuring Python coverage with covtrace

The tool runs a `unittest` suite once under a line trace. It reports the executable lines that did not run and the branch arcs that were not taken. It uses the standard library only and reads nothing from the environment to decide the result. It gives the same report for the same code and tests, and it never edits a file.

## Run it

```
python3 -B "${CLAUDE_PLUGIN_ROOT}/bin/run.py" --package mypackage
```

- Run the command from the project root, or pass `--root DIR`. The tests must be in `tests/` under the root, or you must pass `--tests DIR`.
- Give `--package DIR` once for each package to measure. The path is relative to the root.
- Use `--jobs 4` to spread the test classes over four processes. The report is the same as with one process.
- Use `--report lines` for lines only, and `--exclude-abstract` to leave out docstrings and bodies that only `raise NotImplementedError`.
- Use `--hook MODULE:FUNCTION` when a test of a time limit fails only because the trace slows the code. The function returns a context manager that raises the limit while the trace runs.
- Progress goes to standard error. The report goes to standard output.

## Read the result

Exit status 0 means every line ran and every arc was taken. Status 1 means something was missed, or a test fails with and without the trace. It also means a time limit was reached: 600 seconds for a test run again, or four hours for a whole run. Status 2 is a usage error. Status 3 means the tool did not run because its file is missing or does not match its checksum. Stop and report that.

The report has two parts, arcs first and then lines. Each arc not taken appears as `file:from -> to`, and each line not run appears as `file:line: not run`. The last line of each part gives the percentage.

If the output says `the tests failed`, the suite itself fails. Fix that first, because no coverage figure is reported until the suite passes.

## Add the tests that are missing

1. Read the code at each reported line or arc. An arc `12 -> 14` on an `if` at line 12 means that the branch to line 14 never ran.
2. Write a test that reaches that branch through the public behaviour of the code. Do not call a private function only to touch a line.
3. Run the tool again and work down the list. A new test can cover several entries.
4. Stop when the report is clean, or when the remaining entries need a decision from the user, such as code that cannot be reached. Ask before deleting code or adding an exclusion.

Never edit code, add `pragma` comments or write assertion-free tests only to raise the number. A figure reached that way is false.

## What the report does not count

Tell the user about these when they matter to the decision.

- Only `unittest` suites run. A pytest suite is not run unless its tests are `unittest` classes.
- Subprocesses that a test starts are not traced, so code that runs only in a child process shows as not run.
- The fall-through of an `if` at the very end of a function is not counted, so a final `if` can read 100% when one side never ran.
- The parts of a boolean expression and the paths of an exception are not counted.
- The arcs out of the header of an `async for` are not counted. `match` statements and `except*` blocks are not visited.
- The tool is built for the CPython 3.9 tracer (the reference implementation of Python). It has been tested on Python 3.9 and 3.12 to 3.14, but not on 3.10 or 3.11.

## Check the file

The command `python3 "${CLAUDE_PLUGIN_ROOT}/bin/run.py" --verify SHA256` compares the bundled file with the Secure Hash Algorithm 256-bit (SHA-256) checksum printed in the GitHub Release notes for the version.
