# Solution design

## Overview

The tool runs the `unittest` test classes of a project with the Python trace function (`sys.settrace`) installed on the packages being measured. The trace records which lines ran and which transitions between lines happened. Separately, the possible lines come from the compiled code, and the possible arcs come from the syntax tree. The report is the difference between what was possible and what was seen.

The code is a package of small modules. Only two real classes carry state, and both are tracers. The remaining modules are functions grouped by job. Coordinated Universal Time (UTC) is used for every logged time, and JavaScript Object Notation (JSON) is the format of the files that workers write.

## Module and class structure

```mermaid
classDiagram
    class LineTracer {
        +tuple packages
        +set taken
        +dict run
        +__call__(frame, event, arg) LineTracer
    }
    class ArcTracer {
        +tuple packages
        +set taken
        +dict run
        -dict last
        -dict starts
        -dict continues
        +__call__(frame, event, arg) ArcTracer
        -_line(path, frame)
    }
    class _ArcCollector {
        +set arcs
        +dict unconditional
        +dict continues
        +add(source, target)
        +block(statements, after)
        -_mark_endless(statement)
        -_statement(statement, following)
        -_branching(statement, following)
    }
    class cli {
        <<module>>
        +main(argv) int
        +tracer_factory(options)
        +report(options, taken, run) int
    }
    class options {
        <<module>>
        +parse(argv)
        +worker_args(options) list
    }
    class workers {
        <<module>>
        +collect(options, make_tracer)
        +collect_from_workers(options)
        +work(options, make_tracer) int
        +save(path, tracer, problems, timing)
        +load(paths)
        +worker_report(paths, begun)
    }
    class tracing {
        <<module>>
        +run_traced(tracer, options, shard, label)
        +run_units(names, label)
        +untraced_problems(failed, root)
        +hook_context(spec)
    }
    class units {
        <<module>>
        +unit_names(root, tests)
        +shares(names, jobs, seconds)
        +recorded_seconds(path)
        +write_seconds(seconds, path)
    }
    class lines {
        <<module>>
        +executable_lines(code, out)
        +not_code(source)
        +python_files(packages)
        +report(run, packages, root, exclude_abstract)
    }
    class arcs {
        <<module>>
        +possible_arcs(path)
        +statement_starts(tree)
        +continue_targets(tree)
        +report(taken, packages, root)
    }
    class log {
        <<module>>
        +say(text)
        +clock(moment)
        +load_now()
    }

    cli ..> options : parses
    cli ..> workers : collects
    cli ..> lines : reports
    cli ..> arcs : reports
    cli ..> LineTracer : creates
    cli ..> ArcTracer : creates
    workers ..> tracing : runs shares
    workers ..> units : timings, shares
    workers ..> options : worker_args
    tracing ..> units : finds classes
    tracing ..> log : progress
    workers ..> log : progress
    arcs *-- _ArcCollector : possible_arcs builds
    arcs ..> lines : python_files
    ArcTracer ..> arcs : statement_starts, continue_targets
```

`ArcTracer` does not subclass `LineTracer`. Both expose `taken`, `run` and the same call interface. The functions `workers.save` and `cli.report` rely only on that interface, so the two tracers are interchangeable. A worker that exits with a non-zero status is reported in the same list as the test problems.

## What each part does

**`LineTracer`** ([tracing.py](../covtrace/tracing.py)) is the trace function for `--report lines`. For each `line` event in a file under a measured package, it adds the line number to `run[path]`. It returns itself so that Python keeps tracing inside the frame. It returns `None` for files outside the packages, so those files are not traced at all. The attribute `taken` stays empty, but it lets the tracer be saved in the same way as `ArcTracer`.

**`ArcTracer`** ([arcs.py](../covtrace/arcs.py)) does what `LineTracer` does and also records arcs in `taken`. Each arc is a tuple of the file, the line it left and the line it reached. The tracer keeps the last line seen for each frame in `last`, keyed by frame identity. On each new line, it records the transition from the last line to the new one. A `return` event clears the entry for that frame. Two adjustments make its arcs match the ones that the syntax tree predicts:

- The map `starts` takes every line of a multi-line statement to the first line of that statement. This is needed because CPython (the reference implementation of Python) may report a line inside a dictionary literal or a call.
- The map `continues` takes a `continue` line to the loop header where the loop resumes. This is needed because a `continue` may not produce a line event of its own.

Both tracers match a file to a package by its directory path with a trailing separator, so a module such as `sample_extra.py` is not mistaken for part of `sample/`. The tracer builds both maps for every file under the packages when it is created. The packages must therefore exist at start-up.

**`_ArcCollector`** ([arcs.py](../covtrace/arcs.py)) walks the syntax tree of a file and builds the set of arcs that can be taken. For `if`, `for` and `while`, it adds an arc from the header to the body and an arc to the `else` branch or the next statement. For loops, it also adds an arc from the end of the body back to the header. It descends into functions, classes, `with` bodies, and every part of a `try`: the body, the handlers, the `else` and the `finally`. A loop's `else` is visited too, and the arc that leaves the loop header goes to it. Each part of a `try` runs on to the next part that exists. A `while True:` loop has no line event and no decision, so the collector records it in `unconditional`. Arcs into it go to the first line of its body, and arcs out of it are not counted. The collector does not count the parts of a boolean expression or the paths of an exception.

**`cli`** ([cli.py](../covtrace/cli.py)) is the entry point. The function `main` parses the options and picks the tracer through `tracer_factory`. It then either runs as a worker, when `--shard` is present, or collects the results and prints the reports. If any test fails both with and without the trace, it prints those tests and exits with status 1 without a coverage report.

**`options`** ([options.py](../covtrace/options.py)) defines the command line. The options `--shard` and `--out` are hidden because only a parent process gives them. The function `worker_args` rebuilds the argument list for a worker. It keeps the same measurement but drops `--jobs` and `--record`.

**`tracing`** ([tracing.py](../covtrace/tracing.py)) runs the tests. The function `run_traced` changes into the root. It then installs the tracer and chooses the classes. As it finds them, the `unittest` loader puts the root on `sys.path`. Next, `run_traced` enters the hook and runs those classes. Finally, it removes the tracer. The function `run_units` runs each class with a `unittest` runner whose output is discarded. It records the duration of each class in `TIMES` and logs it. The function `untraced_problems` reruns each failed test on its own in a subprocess without a trace.

**`units`** ([units.py](../covtrace/units.py)) finds every test class with the `unittest` loader and shares the classes among workers. The function `shares` sorts the classes by recorded seconds, longest first, and breaks ties by name. It gives each class to the worker with the least load so far. The result therefore depends only on the names and the timings table. The module also reads and writes the timings file.

**`workers`** ([workers.py](../covtrace/workers.py)) runs the parallel mode. The parent starts one subprocess per share and waits with a heartbeat. Each worker traces its share in `work` and writes a JSON file in `save`. The parent reads the files and takes the union in `load`. It prints the table of how each worker spent the run in `worker_report`, and with `--record` it writes the timings. Without `--jobs`, the function `collect` does the same work in the current process.

**`lines`** ([lines.py](../covtrace/lines.py)) computes the executable lines of a file from compiled code objects with `dis.findlinestarts`. It can remove docstring lines and abstract-body lines through `not_code`. It prints the missed lines and the percentage.

**`arcs.report`** compares `possible_arcs` for each file with the arcs taken, and prints the missed ones.

**`log`** ([log.py](../covtrace/log.py)) writes timestamped progress lines to standard error.

## Workflow

```mermaid
flowchart TD
    A([python3 -B -m covtrace ...]) --> B[options.parse]
    B --> C{--shard given?}
    C -- yes: this is a worker --> W[workers.work]
    C -- no --> D{--jobs greater than 1?}
    D -- no --> E[run_traced in this process]
    D -- yes --> F[start one worker process per share]
    F --> W
    W --> G[run_traced on this worker's share]
    G --> H[save: arcs, lines, problems, timing to JSON]
    H --> I[parent waits with heartbeat, then loads and unions the files]
    E --> J{problems?}
    I --> J
    J -- yes --> X[print problems, exit 1]
    J -- no --> L[arcs.report: possible arcs minus arcs taken]
    L --> M[lines.report: executable lines minus lines run]
    M --> N{anything missed?}
    N -- yes --> Y([exit 1])
    N -- no --> Z([exit 0])
```

## Traced run of one process

```mermaid
sequenceDiagram
    participant R as run_traced
    participant T as Tracer
    participant H as Hook context
    participant U as run_units
    participant S as Subprocess

    R->>R: chdir to root
    R->>T: sys.settrace(tracer)
    R->>R: chosen_units (the loader adds root to sys.path)
    R->>H: enter hook (traced)
    R->>U: run each class
    loop each line event in a measured file
        U-->>T: line event
        T->>T: add to run, and add arc if ArcTracer
    end
    U-->>R: ids of failed tests
    R->>H: leave hook
    R->>T: sys.settrace(None)
    loop each failed test
        R->>S: python -B -m unittest test_id (no trace)
        S-->>R: pass: note logged / fail: problem
    end
```

## Parallel run and why it is repeatable

```mermaid
sequenceDiagram
    participant P as Parent
    participant W1 as Worker 1
    participant W2 as Worker 2
    participant F as JSON files

    P->>W1: start --shard 1/2
    P->>W2: start --shard 2/2
    Note over W1,W2: each finds the same classes, then takes its share by units.shares
    W1->>F: worker-1.json
    W2->>F: worker-2.json
    P->>F: load and union
    P->>P: reports, exit code
```

The shares are decided by sorted names and the timings table, so every worker computes the same split. A union of sets does not depend on the order of the files, so the report equals the single-process report. Timings affect only how the work is split, not what is reported.

## Design decisions

| Decision | Reason |
|---|---|
| Possible lines come from compiled code, and possible arcs come from the syntax tree. | The two sets are known without running anything, so the report cannot depend on what happened to run. |
| One trace serves both lines and arcs. | The suite does not have to run twice. |
| Test classes are the unit of sharing. | The `unittest` loader can load a class by name in a fresh process. |
| Workers write files, and the parent takes the union. | Sets merge without any ordering concern, and no shared state is needed. |
| Failed tests are rerun without the trace. | A trace can slow code enough to break a time limit, so the untraced run decides pass or fail. |
| Progress goes to standard error. | Standard output holds only the report, so it can be compared or parsed. |
