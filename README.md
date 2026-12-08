# python_code_coverage_check (covtrace)

A deterministic, mechanical check of **line and branch coverage** for Python code, with the standard library only. It runs a
`unittest` suite under a line trace and reports the executable lines that did not run and the branch arcs that were not taken. It
exits with status 1 if there is any, so it can be a release gate. It needs no third-party package and reads nothing from the
environment to decide the result. It gives the same report for the same code and tests.

```
python3 -B -m covtrace --package mypackage                 # from the project root; tests are in ./tests
python3 -B -m covtrace --package a --package b --tests test --jobs 4
```

```
4 possible branch arcs, 2 not taken: 50.0% branch coverage     # after the arcs not taken, one per line: file:from -> to
10 executable lines, 2 not run: 80.0% line coverage            # after the lines not run, one per line: file:line: not run
```

Run it with `PYTHONPATH=<folder that holds covtrace/>`, or from that folder. It needs Python 3.9 or later.

## Options

| Option | What it does |
|---|---|
| `--package DIR` | A package directory to measure, relative to `--root`. Give it once for each package. Required. |
| `--tests DIR` | The unittest folder, relative to `--root` (default `tests`). |
| `--root DIR` | The project root: tests run there and it is put on `sys.path` (default: the current directory). |
| `--jobs N` | Worker processes (default 1, which runs everything in this process). |
| `--report lines` | Lines only. The default reports lines and arcs from the same run. |
| `--timings FILE` | The seconds each test class took, to balance the workers. With `--record`, the file is written. |
| `--hook MODULE:FUNCTION` | A function that returns a context manager. It is entered after tracing has begun and the test modules have been imported. It is left when the suite has run. Lines that run when the hook's module is first imported are counted. |
| `--exclude-abstract` | Do not count a function body that is only `raise NotImplementedError`. |

## How it works

- **Lines.** The executable lines of each file come from the compiled code objects (`dis.findlinestarts`). The lines that ran come from `sys.settrace`.
- **Arcs.** The possible arcs come from the syntax tree: from each `if`, `for` and `while` to its body, to its else (or the next statement), and each loop body back to its header. The taken arcs come from the same trace. Parts of a boolean expression and the paths of an exception are not counted. The figures therefore differ slightly from tools that count them.
- **Parallel.** The suite is divided into test classes. Each worker traces its share and writes what it saw to a file. The parent takes the union, which does not depend on order, so `--jobs 4` and `--jobs 1` give the same report. The shares come from the `--timings` table, longest class first, so the same classes always go to the same worker. A class that is missing from the table counts as the median.
- **Observability.** Standard error gets one line per class with the time in Coordinated Universal Time (UTC), the duration and the load average. It also gets a heartbeat every 30 seconds. At the end it gets a table of how each worker spent the run, with the expected and actual seconds and the idle time. None of these lines reaches standard output.
- **Time limits.** A trace makes code many times slower, so a test of a time limit can pass without a trace and fail under one. A test that fails under the trace is run again on its own. A test that fails both ways is a problem. So is a test whose second run takes more than 600 seconds. The plugin's wrapper stops a run after four hours. With `--jobs`, this does not stop the workers. `--hook` is the way to raise such a limit while tracing.

## Limits

- `unittest` only. Subprocesses that a test starts are not traced. For that reason covtrace cannot measure its own test suite: see [Self-measurement](docs/test-strategy.md#self-measurement).
- Branch arcs are counted from each `if`, `for` and `while`.
- The way out of an `if` at the very end of a function is not counted. This is the fall-through to the implicit return. A function whose last statement is an `if` can therefore read 100% branch coverage when one side never ran.
- The arcs out of the header of an `async for` are not counted, because CPython 3.9 (the reference implementation of Python) reports a stray line event when such a loop ends. The branches inside the loop are counted.
- `match` statements and `except*` blocks are not visited.
- The tool is built for the CPython 3.9 tracer, whose line events for `continue` and `while True` differ from later versions. The arc report accounts for both. It has been tested on Python 3.9 and 3.12 to 3.14, but not on 3.10 or 3.11: see [Python versions](docs/test-strategy.md#python-versions).

## Using it in another repository

Copy the `covtrace/` folder into the project and record the commit it came from (a pinned copy needs no installation). The Deterministic Standards Checker keeps one in `vendor/` with a `SOURCE` file of Secure Hash Algorithm 256-bit (SHA-256) digests that a test checks.

## One file, and a Claude Code plugin

Each [release](../../releases) carries `covtrace.pyz` and its checksum file. The `.pyz` file is the whole tool as one file, and it needs only Python 3.9 or later. Run it as `python3 covtrace.pyz --package mypackage`. The build is deterministic, so the same source always gives the same bytes. The command `python3 tools/build.py --out DIR` rebuilds the file. The SHA-256 digest in the release notes shows whether your copy is the published one.

The [plugin](plugin/) bundles that file with a skill called `python-coverage`. The skill runs covtrace, reads the report and guides the tests that are missing. A wrapper, `plugin/bin/run.py`, refuses to run the file if it does not match its checksum. To install the plugin from this repository, run:

```
/plugin marketplace add JonBelinfante/python_code_coverage_check
/plugin install covtrace@covtrace
```

After a change to `covtrace/`, run `python3 tools/build.py` to rebuild the copy in the plugin. A test fails until you do.

## Documentation

- [Product brief](docs/product-brief.md): context, added value, requirements, acceptance criteria and success metrics.
- [Solution design](docs/solution-design.md): the classes and modules, and the workflow, with Mermaid diagrams.
- [Test strategy](docs/test-strategy.md): how the tool is tested, the fixtures, and the known gaps.

## Questions, feedback and contributions

Feedback and suggestions are welcome. For a concern about a report, open an issue (there is a form for it). For questions, ideas and general feedback, start a [discussion](https://github.com/JonBelinfante/python_code_coverage_check/discussions). The maintainer reads both, and a change to the tool is the maintainer's decision.

Changes are not accepted at this point. A pull request may be closed without comment. The project is under the Apache License 2.0, so anyone may clone it, fork it and change their copy. [CONTRIBUTING.md](CONTRIBUTING.md) says the same. To report a vulnerability, see [SECURITY.md](SECURITY.md).

The history was scanned for secrets with gitleaks 8.30.1 on 8 December 2026 and no leaks were found.

## Authorship and citation

This project is designed and directed by Jon Belinfante. The idea, the requirements and every decision are his. The code is written by Claude (Anthropic) as a coding assistant, working to that design and under his review.

To cite the project, use [CITATION.cff](CITATION.cff). GitHub shows it as "Cite this repository".

## Licence

The tool is open source under the [Apache License 2.0](LICENSE). Anyone may use, modify and redistribute it, including commercially, under the terms of the licence. Keep the [NOTICE](NOTICE) file when you share it.
