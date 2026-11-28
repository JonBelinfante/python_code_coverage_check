# Changelog

## 0.1.0 (unreleased)

The first version, taken from the coverage tools of the Deterministic Standards Checker and made independent of any one project.

- Line and branch (arc) coverage of one or more packages from one traced run of a `unittest` suite, standard library only.
- `--jobs N` shares the test classes among worker processes and takes the union, so the report is the same as one process gives. `--timings FILE` balances the shares by the seconds each class took; `--record` refreshes the table.
- A progress line for every class (UTC time, duration, load average), a heartbeat, and a table of how each worker spent the run.
- `--hook MODULE:FUNCTION` runs the suite inside a context manager entered once tracing has begun (to raise a time limit that a trace would trip).
- `--exclude-abstract` leaves out a function body that is only `raise NotImplementedError`.
- A test that fails under the trace is run again without it; only one that fails both ways is a problem.
