# Test strategy

## Approach

The tool is tested as a black box. Each test starts the tool as a subprocess on a small fixture project in [tests/fixtures](../tests/fixtures). It then checks the exact standard output and the exit status. Pure functions that need no process are tested directly, namely sharing, merging, formatting and option handling. All tests are in [tests/test_covtrace.py](../tests/test_covtrace.py) and use `unittest`.

```
python3 -B -m unittest discover tests      # from the repository root
```

## Fixtures

Each fixture is a small project, with a `sample/` package and a `tests/` folder, built to produce one known result.

| Fixture | Purpose |
|---|---|
| `full` | Everything is covered: 10 lines, 4 arcs and three test classes. The worker and timing tests also use it. |
| `gappy` | Two known gaps: arcs `2 -> 3` and `9 -> 10`, and lines 3 and 10. |
| `abstract` | A `raise NotImplementedError` body for `--exclude-abstract`, and a package with no decisions. |
| `hooked` | A test that fails unless the hook (`hookmod:raised`) is active. |
| `failing` | A test that fails with and without a trace. |
| `traced` | A test that fails only under the trace. |
| `flow` | A loop with `continue`, a `while True:` loop with `break`, `try`/`except`, `with`, and a multi-line dictionary literal. All are covered. |
| `multi` | Two packages, `sample` and `other`, with one gap in `sample`. |
| `sibling` | A module, `sample_extra.py`, whose path starts like the package `sample/` but lies outside it. |
| `elses` | A `for` loop with `else`, and a `try` with `except`, `else` and `finally`. All are covered. |
| `elsegap` | The same constructs with three known gaps: arcs `3 -> 4`, `6 -> 8` and `15 -> 16`. |
| `asynced` | An `async def`, an `async with` and an `async for` that holds a `continue` and an `if`. All are covered. |
| `crashing` | A test that ends its own process with status 3, to stop a worker. |

## Test levels

| Level | Test classes | What they establish |
|---|---|---|
| End to end | `TheReport`, `TheHook`, `TheTests`, `TheCrash` | The exact report text, the percentages, the exit statuses, the hook, the treatment of failing tests, the control-flow cases, several packages and a worker that dies. |
| Equivalence | `TheWorkers` | The options `--jobs 2` and `--jobs 6` match `--jobs 1`. Recording writes every class, and a later run can use the table. |
| Unit | `TheShares`, `TheWorkerFiles`, `TheLog`, `TheOptions` | Sharing is complete, balanced and deterministic, and it handles unknown classes. The union of worker files is independent of order. The worker table, the time format and the option rules are correct. |

## What is checked on every change

- **The report is exact.** Tests compare the full output, so a change in wording, order or arithmetic fails a test.
- **The result is deterministic.** Parallel and single-process runs are compared on the same fixtures. Shares are compared across input orders.
- **Both outcomes of the gate are covered.** Some fixtures must exit with status 0 and others with status 1.

## Self-measurement

The tool cannot give a meaningful coverage figure for its own code, and no part of the release process relies on one.

**Why.** Almost every end-to-end test starts the tool as a subprocess, and the tool does not trace subprocesses. Only the tests that call functions directly are traced, namely `TheShares`, `TheWorkerFiles`, `TheLog` and `TheOptions`. The command `python3 -B -m covtrace --package covtrace` therefore reports lines as unrun when the tests do exercise them.

**Evidence.** On the current code, that command reported 364 of 457 executable lines as not run, which is 20.4% line coverage, and exited with status 1. The figure measures how much code the unit tests reach in-process. It does not measure how much the suite exercises.

**What to rely on instead.** The acceptance criteria in the [product brief](product-brief.md) each name a test, and the fixtures check the exact report. Reading the list of unrun lines can still help when writing a new unit test, but the list must not be used as a gate.

**What would change this.** Tracing subprocesses, or running the end-to-end cases in-process, would make the figure meaningful. Neither is planned, because both would change the design in the [solution design](solution-design.md).

## Python versions

**Current position.** The tool is built for CPython 3.9 (the reference implementation of Python), and the suite has been run only on 3.9.6. The README states that 3.9 or later is supported, but no other version has been tested, so support for later versions is unverified.

**Why versions can differ.** The tool depends on three behaviours that the Python project does not promise to keep stable:

- The line events that the trace function receives, for `continue` and `while True:`. The `ArcTracer` adjustments exist for 3.9.
- The line numbers that `dis.findlinestarts` reports for compiled code.
- The line numbers that CPython attributes to the parts of a multi-line statement.

**Constructs not handled.** The arc collector visits `if`, `for`, `while` (with their `else` clauses), functions, `async def`, classes, `try` (with its handlers, `else` and `finally`), `with` and `async with`. It visits the body of an `async for` but does not count the arcs out of its header, because CPython 3.9 reports a stray line event of the body when the loop ends. By reading the code, `match` statements and `except*` blocks are not visited, so their arcs are not counted. Both need a newer Python than the one used so far, so neither has been run.

**Proposed matrix.** Run the whole suite on each version and compare the results with the fixture outputs, which are exact.

| Version | Status | Signal to watch |
|---|---|---|
| 3.9 | Tested. | None. This is the reference. |
| 3.10 | Untested. | The `flow` fixture, for `continue` and `while True:`. |
| 3.11 | Untested. | The `flow` and `gappy` fixtures, for changed line numbers. |
| 3.12 | Untested. | The same fixtures, and the `crashing` fixture for process handling. |
| 3.13 | Untested. | The same fixtures. |

Each run uses the command `python3.X -B -m unittest discover tests` from the repository root. A version is supported only when every test passes without changing an expected output. A fixture that differs shows which behaviour moved, and that is the point at which the tracer needs a version-specific adjustment. There is no automated job yet, so each run is manual until continuous integration is added.

## Known gaps

These gaps are stated plainly so that they can be closed.

- The arc fixtures cover each construct once. They do not cover nested loops, `while` loops with `else`, or a `continue` inside a `while True:` loop. Each is a candidate for a further fixture.
- No test asserts the heartbeat or the note about a test retried without the trace. Both are written to standard error and never change a result.
- Self-measurement and the Python version matrix are described above. Neither is closed.

The first gap is the next step with the best return.
