# python_code_coverage_check (covtrace)

A deterministic, mechanical check of **line and branch coverage** for Python code, with the standard library only. It runs a
`unittest` suite under a line trace and reports the executable lines that did not run and the branch arcs that were not taken. It
exits 1 if there is any, so it can be a release gate. It needs no third-party package, reads nothing from the environment to decide
the result, and gives the same report for the same code and tests.

```
python3 -B -m covtrace --package mypackage                 # from the project root; tests are in ./tests
python3 -B -m covtrace --package a --package b --tests test --jobs 4
```

```
4 possible branch arcs, 2 not taken: 50.0% branch coverage     # after the arcs not taken, one per line: file:from -> to
10 executable lines, 2 not run: 80.0% line coverage            # after the lines not run, one per line: file:line: not run
```

Run it with `PYTHONPATH=<folder that holds covtrace/>` (or from that folder). Python 3.9 or later.

## Options

| Option | What it does |
|---|---|
| `--package DIR` | A package directory to measure, relative to `--root`. Give it once for each package. Required. |
| `--tests DIR` | The unittest folder, relative to `--root` (default `tests`). |
| `--root DIR` | The project root: tests run there and it is put on `sys.path` (default: the current directory). |
| `--jobs N` | Worker processes (default 1, which runs everything in this process). |
| `--report lines` | Lines only. The default reports lines and arcs from the same run. |
| `--timings FILE` | The seconds each test class took, to balance the workers. With `--record`, the file is written. |
| `--hook MODULE:FUNCTION` | A function that returns a context manager. It is entered once tracing has begun (so the lines importing it runs are counted) and left when the suite has run. |
| `--exclude-abstract` | Do not count a function body that is only `raise NotImplementedError`. |

## How it works

- **Lines.** The executable lines of each file come from the compiled code objects (`dis.findlinestarts`). The lines that ran come from `sys.settrace`.
- **Arcs.** The possible arcs come from the syntax tree: from each `if`, `for` and `while` to its body, to its else (or the next statement), and each loop body back to its header. The taken arcs come from the same trace. Parts of a boolean expression and the paths of an exception are not counted, so the figures differ slightly from tools that count them.
- **Parallel.** The suite is divided into test classes. Each worker traces its share and writes what it saw to a file, and the parent takes the union. A union does not depend on order, so `--jobs 4` and `--jobs 1` give the same report. The shares come from the `--timings` table, longest class first, so the same classes always go to the same worker. A class that is missing from the table counts as the median.
- **Observability.** Standard error gets one line per class with the UTC time, the duration and the load average, a heartbeat every 30 seconds, and at the end a table of how each worker spent the run (expected and actual seconds, idle time at the end). These lines never reach standard output.
- **Time limits.** A trace makes code many times slower, so a test of a time limit can pass without a trace and fail under one. A test that fails under the trace is run again on its own; only a test that fails both ways is a problem. `--hook` is the way to raise such a limit while tracing.

## Limits

- `unittest` only. Subprocesses that a test starts are not traced. For that reason covtrace cannot measure its own test suite: see [Self-measurement](docs/test-strategy.md#self-measurement).
- Branch arcs are counted from each `if`, `for` and `while`. The way out of an `if` at the very end of a function (the fall-through to the implicit return) is not counted, so a function whose last statement is an `if` can read 100% branch coverage when one side never ran. The arcs out of the header of an `async for` are not counted either, because CPython 3.9 reports a stray line event when such a loop ends; the branches inside the loop are counted. `match` statements and `except*` blocks are not visited.
- It is built for the CPython 3.9 tracer, whose line events for `continue` and `while True` differ from later versions; the arc report accounts for both. No other Python version has been tested: see [Python versions](docs/test-strategy.md#python-versions).

## Using it in another repository

Copy the `covtrace/` folder into the project and record the commit it came from (a pinned copy needs no installation). The Deterministic Standards Checker keeps one in `vendor/` with a `SOURCE` file of SHA-256 digests that a test checks.

## One file, and a Claude Code plugin

Each [release](../../releases) carries `covtrace.pyz`, the whole tool as one file that needs only Python 3.9 or later, and its checksum file. Run it as `python3 covtrace.pyz --package mypackage`. The build is deterministic, so the same source always gives the same bytes: `python3 tools/build.py --out DIR` rebuilds it, and the SHA-256 in the release notes tells you whether your copy is the published one.

The [plugin](plugin/) bundles that file with a skill, `python-coverage`, that runs covtrace, reads the report and guides the tests that are missing. A wrapper (`plugin/bin/run.py`) refuses to run the file if it does not match its checksum. To install it from this repository:

```
/plugin marketplace add JonBelinfante/python_code_coverage_check
/plugin install covtrace@covtrace
```

After a change to `covtrace/`, run `python3 tools/build.py` to rebuild the copy in the plugin. A test fails until you do.

## Documentation

- [Product brief](docs/product-brief.md): context, added value, requirements, acceptance criteria and success metrics.
- [Solution design](docs/solution-design.md): the classes and modules, and the workflow, with Mermaid diagrams.
- [Test strategy](docs/test-strategy.md): how the tool is tested, the fixtures, and the known gaps.

Licence: Apache 2.0 (see `LICENSE` and `NOTICE`).
