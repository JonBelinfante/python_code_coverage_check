# python-kind: library
"""Share the test classes among workers and unite what they trace.

Each worker traces its share and writes the lines run and the arcs taken
to a file; the parent takes the union. A union does not depend on order,
so the result is the same as one process gives (`--jobs 1`). The shares
are balanced by the seconds each class took in an earlier run
(--timings), and the same table gives the same shares.
"""

from __future__ import annotations

__all__ = [
    "collect",
    "collect_from_workers",
    "load",
    "merged_seconds",
    "record",
    "save",
    "start_workers",
    "wait_for",
    "work",
    "worker_report",
]

import argparse
from collections.abc import Callable
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
from typing import Any

from covtrace import options as cli_options
from covtrace import tracing, units
from covtrace.arcs import ArcTracer
from covtrace.log import load_now, say

HEARTBEAT_SECONDS = 30
PERCENT = 100.0
FINISHED = "finished"


def _read(path: str) -> dict[str, Any]:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def save(
    path: str,
    tracer: tracing.LineTracer | ArcTracer,
    problems: list[str],
    timing: dict[str, float] | None = None,
) -> None:
    """Write what a worker found, and how the time went.

    Args:
        path: The file to write.
        tracer: The tracer that holds the arcs taken and the lines run.
        problems: The tests that fail with and without the trace.
        timing: How the worker spent its time.
    """
    data = {
        "taken": sorted([list(arc) for arc in tracer.taken]),
        "run": {
            name: sorted(lines) for name, lines in sorted(tracer.run.items())
        },
        "problems": problems,
        "seconds": tracing.TIMES,
        "timing": timing or {},
    }
    with Path(path).open("w", encoding="utf-8", newline="\n") as f:
        json.dump(data, f)


def load(
    paths: list[str],
) -> tuple[
    set[tuple[str, int, int]], dict[str, set[int]], list[str]
]:
    """Take the union of what the workers found.

    Args:
        paths: The workers' files.

    Returns:
        The arcs taken, the lines run by file, and the problems.
    """
    taken, run, problems = set(), {}, []
    for path in paths:
        data = _read(path)
        taken |= {tuple(arc) for arc in data["taken"]}
        for name, lines in data["run"].items():
            run.setdefault(name, set()).update(lines)
        problems += data["problems"]
    return taken, run, sorted(problems)


def work(
    options: argparse.Namespace,
    make_tracer: Callable[[], tracing.LineTracer | ArcTracer],
) -> int:
    """Run as a worker: trace one share and write the result to `--out`.

    Args:
        options: The parsed command line; `--shard I/N` has I from 1.
        make_tracer: The function that makes the tracer.

    Returns:
        0.
    """
    number, count = (int(part) for part in options.shard.split("/"))
    label, began = f"[worker {number}/{count}] ", time.time()
    say(f"{label}started, {load_now()}")
    tracer = make_tracer()
    problems = tracing.run_traced(tracer, options, (number, count), label)
    seconds = units.recorded_seconds(options.timings)
    expected = sum(seconds.get(name, 0.0) for name in tracing.TIMES)
    timing = {
        "worker": number,
        "began": began,
        FINISHED: time.time(),
        "classes": len(tracing.TIMES),
        "busy": round(sum(tracing.TIMES.values()), 1),
        "expected": round(expected, 1),
    }
    say(
        f"{label}finished: {timing['classes']} classes, "
        f"{timing['busy']}s of tests in "
        f"{timing[FINISHED] - began:.0f}s, {load_now()}"
    )
    save(options.out, tracer, problems, timing)
    return 0


def start_workers(
    options: argparse.Namespace, jobs: int, folder: str
) -> list[tuple[subprocess.Popen[bytes], str]]:
    """Start the worker processes.

    Each worker finds covtrace as the parent did.

    Args:
        options: The parsed command line.
        jobs: The number of workers.
        folder: The folder for their output files.

    Returns:
        A (process, output file) pair for each worker.
    """
    here = str(Path(__file__).resolve().parent.parent)
    search = filter(None, [here, os.environ.get("PYTHONPATH")])
    env = dict(os.environ, PYTHONPATH=os.pathsep.join(search))
    started = []
    for number in range(1, jobs + 1):
        out = str(Path(folder) / f"worker-{number}.json")
        command = [
            sys.executable,
            "-B",
            "-m",
            "covtrace",
            *cli_options.worker_args(options),
            "--shard",
            f"{number}/{jobs}",
            "--out",
            out,
        ]
        process = subprocess.Popen(command, cwd=options.root, env=env)
        started.append((process, out))
    return started


def wait_for(started: list[tuple[subprocess.Popen[bytes], str]]) -> list[int]:
    """Wait for the workers with a heartbeat.

    Args:
        started: The (process, output file) pairs.

    Returns:
        The exit codes.
    """
    begun = time.monotonic()
    codes = []
    for process, _ in started:
        while True:
            try:
                codes.append(process.wait(timeout=HEARTBEAT_SECONDS))
                break
            except subprocess.TimeoutExpired:
                say(
                    f"still tracing: {len(codes)} of {len(started)} workers "
                    f"done after {time.monotonic() - begun:.0f}s, "
                    f"{load_now()}"
                )
    return codes


def merged_seconds(paths: list[str]) -> dict[str, float]:
    """Merge the seconds per class from the workers' files.

    Args:
        paths: The workers' files.

    Returns:
        The seconds by class.
    """
    seconds = {}
    for path in paths:
        seconds.update(_read(path)["seconds"])
    return seconds


def _row(row: dict[str, float], begun: float, last: float) -> str:
    return (
        f"{row['worker']:>6}  {row['classes']:>7}  "
        f"{row['expected']:>7.0f}s  {row['busy']:>3.0f}s  "
        f"{row['began'] - begun:>6.0f}s  "
        f"{row[FINISHED] - begun:>7.0f}s  "
        f"{last - row[FINISHED]:>14.0f}s"
    )


def worker_report(paths: list[str], begun: float) -> list[str]:
    """Make the table of how the workers spent the run.

    It shows classes, the seconds the table expected and the seconds it
    took, when each started and finished (seconds after the run began),
    and how long each sat idle at the end waiting for the last.

    Args:
        paths: The workers' files.
        begun: When the run began, in seconds since the epoch.

    Returns:
        The lines of the table.
    """
    rows = [_read(path)["timing"] for path in paths]
    last = max(row[FINISHED] for row in rows)
    lines = [
        "worker  classes  expected  took  started  finished  idle at the end"
    ]
    lines += [_row(row, begun, last) for row in rows]
    idle = sum(last - row[FINISHED] for row in rows)
    span = (last - begun) * len(rows)
    lines.append(
        f"the run took {last - begun:.0f}s; the workers sat idle for "
        f"{idle:.0f}s of {span:.0f}s ({PERCENT * idle / span:.0f}%)"
    )
    return lines


def record(seconds: dict[str, float], path: str) -> None:
    """Write the table of seconds and say so.

    Args:
        seconds: The seconds by class.
        path: The file to write.
    """
    units.write_seconds(seconds, path)
    say(f"wrote the seconds of {len(seconds)} classes to {path}")


def collect_from_workers(
    options: argparse.Namespace,
) -> tuple[set[tuple[str, int, int]], dict[str, set[int]], list[str]]:
    """Run the suite in workers and take the union of what they found.

    It waits with a heartbeat and prints how they spent the run.

    Args:
        options: The parsed command line.

    Returns:
        The arcs taken, the lines run by file, and the problems.
    """
    begun = time.time()
    say(
        f"tracing the suite with {options.jobs} workers on "
        f"{os.cpu_count()} cores, {load_now()}; "
        "each class is logged as it finishes"
    )
    with tempfile.TemporaryDirectory() as folder:
        started = start_workers(options, options.jobs, folder)
        codes = wait_for(started)
        if any(codes):
            problems = [
                f"worker {number} exited with status {code}"
                for number, code in enumerate(codes, 1)
                if code
            ]
            return set(), {}, problems
        outs = [out for _, out in started]
        for line in worker_report(outs, begun):
            say(line)
        if options.record:
            record(merged_seconds(outs), options.timings)
        return load(outs)


def collect(
    options: argparse.Namespace,
    make_tracer: Callable[[], tracing.LineTracer | ArcTracer],
) -> tuple[
    set[tuple[str, int, int]], dict[str, set[int]], list[str]
]:
    """Trace the whole suite, in this process or in workers.

    Args:
        options: The parsed command line.
        make_tracer: The function that makes the tracer.

    Returns:
        The arcs taken, the lines run by file, and the problems.
    """
    if options.jobs > 1:
        return collect_from_workers(options)
    tracer = make_tracer()
    say(f"tracing the suite in this process, {load_now()}")
    problems = tracing.run_traced(tracer, options)
    if options.record:
        record(tracing.TIMES, options.timings)
    return tracer.taken, tracer.run, problems
