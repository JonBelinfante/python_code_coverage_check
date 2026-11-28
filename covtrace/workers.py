"""Share the test classes among worker processes and take the union of what they trace.

Each worker traces its share and writes the lines run and the arcs taken to a file; the parent takes the union. A union does
not depend on order, so the result is the same as one process gives (`--jobs 1`). The shares are balanced by the seconds each
class took in an earlier run (--timings), and the same table gives the same shares.
"""
import json
import os
import subprocess
import sys
import tempfile
import time

from covtrace import options as cli_options
from covtrace import tracing, units
from covtrace.log import load_now, say

HEARTBEAT_SECONDS = 30


def save(path: str, tracer, problems: list, timing: dict = None) -> None:
    """Write what a worker found: the arcs taken, the lines run, the problems and how the time went."""
    data = {"taken": sorted([list(arc) for arc in tracer.taken]),
            "run": {name: sorted(lines) for name, lines in sorted(tracer.run.items())},
            "problems": problems, "seconds": tracing.TIMES, "timing": timing or {}}
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(data, f)


def load(paths: list) -> tuple:
    """The union of what the workers found: (arcs taken, lines run by file, problems)."""
    taken, run, problems = set(), {}, []
    for path in paths:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        taken |= {tuple(arc) for arc in data["taken"]}
        for name, lines in data["run"].items():
            run.setdefault(name, set()).update(lines)
        problems += data["problems"]
    return taken, run, sorted(problems)


def work(options, make_tracer) -> int:
    """A worker: trace the classes of share I of N (I from 1) and write the result to `--out`."""
    number, count = (int(part) for part in options.shard.split("/"))
    label, began = f"[worker {number}/{count}] ", time.time()
    say(f"{label}started, {load_now()}")
    tracer = make_tracer()
    problems = tracing.run_traced(tracer, options, (number, count), label)
    seconds = units.recorded_seconds(options.timings)
    timing = {"worker": number, "began": began, "finished": time.time(), "classes": len(tracing.TIMES),
              "busy": round(sum(tracing.TIMES.values()), 1),
              "expected": round(sum(seconds.get(name, 0.0) for name in tracing.TIMES), 1)}
    say(f"{label}finished: {timing['classes']} classes, {timing['busy']}s of tests in "
        f"{timing['finished'] - began:.0f}s, {load_now()}")
    save(options.out, tracer, problems, timing)
    return 0


def start_workers(options, jobs: int, folder: str) -> list:
    """Start the worker processes; return (process, output file) pairs. Each worker finds covtrace as the parent did."""
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    env = dict(os.environ, PYTHONPATH=os.pathsep.join(filter(None, [here, os.environ.get("PYTHONPATH")])))
    started = []
    for number in range(1, jobs + 1):
        out = os.path.join(folder, f"worker-{number}.json")
        command = [sys.executable, "-B", "-m", "covtrace", *cli_options.worker_args(options), "--shard", f"{number}/{jobs}",
                   "--out", out]
        started.append((subprocess.Popen(command, cwd=options.root, env=env), out))
    return started


def wait_for(started: list) -> list:
    """Wait for the workers with a heartbeat; return the exit codes."""
    begun = time.monotonic()
    codes = []
    for process, _ in started:
        while True:
            try:
                codes.append(process.wait(timeout=HEARTBEAT_SECONDS))
                break
            except subprocess.TimeoutExpired:
                say(f"still tracing: {len(codes)} of {len(started)} workers done after "
                    f"{time.monotonic() - begun:.0f}s, {load_now()}")
    return codes


def merged_seconds(paths: list) -> dict:
    """The seconds per class from the workers' files."""
    seconds = {}
    for path in paths:
        with open(path, encoding="utf-8") as f:
            seconds.update(json.load(f)["seconds"])
    return seconds


def worker_report(paths: list, begun: float) -> list:
    """The table of how the workers spent the run: classes, the seconds the table expected and the seconds it took, when each
    started and finished (seconds after the run began), and how long each sat idle at the end waiting for the last."""
    rows = []
    for path in paths:
        with open(path, encoding="utf-8") as f:
            rows.append(json.load(f)["timing"])
    last = max(row["finished"] for row in rows)
    lines = ["worker  classes  expected  took  started  finished  idle at the end"]
    for row in rows:
        lines.append(f"{row['worker']:>6}  {row['classes']:>7}  {row['expected']:>7.0f}s  {row['busy']:>3.0f}s  "
                     f"{row['began'] - begun:>6.0f}s  {row['finished'] - begun:>7.0f}s  {last - row['finished']:>14.0f}s")
    idle = sum(last - row["finished"] for row in rows)
    span = (last - begun) * len(rows)
    lines.append(f"the run took {last - begun:.0f}s; the workers sat idle for {idle:.0f}s of {span:.0f}s "
                 f"({100.0 * idle / span:.0f}%)")
    return lines


def record(seconds: dict, path: str) -> None:
    units.write_seconds(seconds, path)
    say(f"wrote the seconds of {len(seconds)} classes to {path}")


def collect_from_workers(options) -> tuple:
    """Start the workers, wait for them with a heartbeat, print how they spent the run and take the union of what they found."""
    begun = time.time()
    say(f"tracing the suite with {options.jobs} workers on {os.cpu_count()} cores, {load_now()}; "
        "each class is logged as it finishes")
    with tempfile.TemporaryDirectory() as folder:
        started = start_workers(options, options.jobs, folder)
        codes = wait_for(started)
        if any(codes):
            return set(), {}, [f"worker {n} exited with status {code}" for n, code in enumerate(codes, 1) if code]
        outs = [out for _, out in started]
        for line in worker_report(outs, begun):
            say(line)
        if options.record:
            record(merged_seconds(outs), options.timings)
        return load(outs)


def collect(options, make_tracer) -> tuple:
    """(arcs taken, lines run, problems) for the whole suite: in this process for one job, else from the workers."""
    if options.jobs > 1:
        return collect_from_workers(options)
    tracer = make_tracer()
    say(f"tracing the suite in this process, {load_now()}")
    problems = tracing.run_traced(tracer, options)
    if options.record:
        record(tracing.TIMES, options.timings)
    return tracer.taken, tracer.run, problems
