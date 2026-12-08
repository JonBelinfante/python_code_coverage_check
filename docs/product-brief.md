# Product brief

## Context

Teams that gate a release on coverage usually depend on a third-party coverage package. That brings an install step, a configuration file, a data file written to disk, and a result that can differ between machines. The environment variables that change the configuration add a further source of difference. A project that must show a reviewer or auditor that its checks are repeatable does not want these moving parts. This tool was taken from the coverage tools of the Deterministic Standards Checker. It was made independent of any one project so that other repositories can use the same gate.

## Added value

- **Nothing to install.** The tool uses the standard library only. The folder can be copied into a repository and pinned to a commit.
- **Repeatable.** The code and the tests alone decide the result, not the environment, the clock or the network. The same input gives the same report, whatever the number of workers.
- **A gate, not a dashboard.** The tool prints one plain-text report and an exit code of 0 or 1. It fits into a release script or a continuous integration (CI) job.
- **Fast enough to use.** Lines and branch arcs come from one traced run. The suite can be spread over several processes with balanced shares.
- **Honest about slow runs.** A test that fails only because tracing slowed it down does not fail the gate. The run logs when that happened.

## Requirements

| # | Requirement |
|---|---|
| R1 | Report each executable line of the chosen packages that no test ran, and the percentage of lines that ran. |
| R2 | Report each branch arc (`if`, `for`, `while`) that no test took, and the percentage of arcs taken, from the same run as R1. |
| R3 | Exit with status 1 if any line or arc is missed or if the suite fails. Otherwise exit with status 0. |
| R4 | Use the standard library only. Read nothing from the environment, the clock or the network to decide the result. |
| R5 | Run the suite on a chosen number of worker processes, and give exactly the report that one process gives. |
| R6 | Balance the workers using recorded class timings. The same timings must give the same shares. |
| R7 | Do not fail the gate for a test that passes without the trace, for example because of a time or depth limit. Allow a hook to run the suite inside a context manager. |
| R8 | Let a project leave out docstrings and `raise NotImplementedError` bodies. |
| R9 | Write progress to standard error only, never to standard output. |
| R10 | Support CPython 3.9 or later (the reference implementation of Python) and `unittest` suites. |

## Acceptance criteria

| Requirement | Accepted when | Checked by |
|---|---|---|
| R1, R2 | On a fully tested package, the output is exactly `4 possible branch arcs, 0 not taken: 100.0% branch coverage` and `13 executable lines, 0 not run: 100.0% line coverage`, and the exit status is 0. | `TheReport.test_full_coverage_passes` |
| R1, R2, R3 | On a package with gaps, the output lists each missed arc (`file:from -> to`) and each missed line (`file:line: not run`). The percentages are correct and the exit status is 1. | `TheReport.test_the_gaps_are_listed_and_the_exit_code_is_one` |
| R2 | The option `--report lines` prints the line report only. | `TheReport.test_lines_only_leaves_out_the_arcs` |
| R8 | An abstract body counts as not run unless `--exclude-abstract` is given. A package with no decisions reports 100%. | The abstract tests in `TheReport` |
| R3, R7 | A test that fails with and without the trace is reported and the exit status is 1. A test that fails only under the trace is not a problem. | `TheTests` |
| R7 | The suite runs inside the hook, and a time limit raised by the hook lets the suite pass. | `TheHook` |
| R5 | The options `--jobs 2` and `--jobs 6` give the same output and exit status as `--jobs 1`. | `TheWorkers` |
| R6 | Every class goes to exactly one worker and the loads are balanced. The shares do not depend on input order, and an unrecorded class counts as the median. | `TheShares` |
| R5 | The union of the worker files is the same in any order. | `TheWorkerFiles` |
| R9 | Logged times are in Coordinated Universal Time (UTC), to the millisecond. | `TheLog` |

## Success metrics

These are targets for judging adoption and fitness. They are not measurements already taken.

| Metric | Target |
|---|---|
| Repeatability: reports for the same commit across machines and `--jobs` values | The standard output is identical, byte for byte. |
| Setup cost in a new repository | Copy one folder. There is no install step and no configuration file. |
| Third-party dependencies | 0 |
| Wall-clock time of the traced run with `--jobs N` and recorded timings | The time falls as N rises. Worker idle time at the end stays below about 20%, and the run prints this figure. |
| False gate failures caused by trace slowdown | 0. Each such test is retried without the trace and logged as a note. |
| Own test suite | The suite passes on every change. A test covers each acceptance criterion above. |
