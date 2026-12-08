# python-kind: library
"""Branch (arc) coverage, from the same traced run as the line coverage.

The possible arcs come from the AST: from each `if`, `for` and `while`
to its body, to its else (or to the next statement), and each loop body
back to its header. The taken arcs come from a line trace of the test
suite. It does not count the parts of a boolean expression or the paths
of an exception; coverage tools that do, report slightly differently.
"""

from __future__ import annotations

__all__ = [
    "ArcTracer",
    "continue_targets",
    "possible_arcs",
    "report",
    "statement_starts",
]

import ast
import os
from pathlib import Path
import sys
import types

from covtrace import lines

PERCENT = 100.0


def statement_starts(tree: ast.AST) -> dict[int, int]:
    """Map each line to the first line of its statement.

    CPython may attribute a line of a multi-line statement (such as a
    dict literal) to a line inside it.

    Args:
        tree: The syntax tree of a file.

    Returns:
        The first line of the innermost statement, by line.
    """
    starts = {}
    statements = [
        node for node in ast.walk(tree) if isinstance(node, ast.stmt)
    ]
    for node in sorted(
        statements, key=lambda each: -(each.end_lineno - each.lineno)
    ):
        for line in range(node.lineno, node.end_lineno + 1):
            starts[line] = node.lineno
    return starts


def _is_endless(statement: ast.AST) -> bool:
    if not isinstance(statement, ast.While):
        return False
    if not isinstance(statement.test, ast.Constant):
        return False
    # Only a literal `True`: `while 1:` is not treated as endless.
    return isinstance(statement.test.value, bool) and statement.test.value


def _resumes_at(loop: ast.stmt) -> int:
    return loop.body[0].lineno if _is_endless(loop) else loop.lineno


def continue_targets(tree: ast.AST) -> dict[int, int]:
    """Find the line that runs after each `continue`.

    A `continue` emits no line event of its own; the next line run is
    the loop's header.

    Args:
        tree: The syntax tree of a file.

    Returns:
        The line that runs next, by the line of the `continue`.
    """
    targets = {}

    def walk(node: ast.AST, loop: ast.stmt | None) -> None:
        for child in ast.iter_child_nodes(node):
            if isinstance(child, ast.Continue) and loop is not None:
                targets[child.lineno] = _resumes_at(loop)
            elif isinstance(child, (ast.For, ast.AsyncFor, ast.While)):
                walk(child, child)
            else:
                walk(child, loop)

    walk(tree, None)
    return targets


class _ArcCollector:
    """The arcs a file can take, found from its syntax tree.

    Attributes:
        arcs: The arcs found so far.
        unconditional: The first body line of each `while True:`.
        continues: The `continue` targets of the file.
    """

    def __init__(self, tree: ast.AST) -> None:
        self.arcs: set[tuple[int, int]] = set()
        # The header of `while True:` -> the first line of its body.
        self.unconditional: dict[int, int] = {}
        self.continues = continue_targets(tree)

    def add(self, source: int, target: int) -> None:
        if source in self.unconditional:
            return
        target = self.continues.get(target, target)
        self.arcs.add((source, self.unconditional.get(target, target)))

    def block(self, statements: list[ast.stmt], after: int | None) -> None:
        for index, statement in enumerate(statements):
            following = (
                statements[index + 1].lineno
                if index + 1 < len(statements)
                else after
            )
            self._mark_endless(statement)
            self._statement(statement, following)

    def _mark_endless(self, statement: ast.stmt) -> None:
        if _is_endless(statement):
            self.unconditional[statement.lineno] = statement.body[0].lineno

    def _statement(self, statement: ast.stmt, following: int | None) -> None:
        handlers = (
            ((ast.If, ast.For, ast.While), self._branching),
            (
                (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef),
                self._definition,
            ),
            (ast.AsyncFor, self._async_for),
            (ast.Try, self._try),
            ((ast.With, ast.AsyncWith), self._with),
        )
        for kinds, handle in handlers:
            if isinstance(statement, kinds):
                handle(statement, following)
                return

    def _definition(self, statement: ast.stmt, _: int | None) -> None:
        self.block(statement.body, None)

    def _async_for(self, statement: ast.stmt, following: int | None) -> None:
        # CPython 3.9 reports a stray line event of the loop body
        # when an `async for` ends, so the arcs out of its header are
        # not counted; the branches inside it are.
        self.block(statement.body, statement.lineno)
        self.block(statement.orelse, following)

    def _with(self, statement: ast.stmt, following: int | None) -> None:
        self.block(statement.body, following)

    def _try(self, statement: ast.stmt, following: int | None) -> None:
        # Each part runs on to the next part that exists (else, then
        # finally), and finally runs on to `following`.
        after_finally = (
            statement.finalbody[0].lineno if statement.finalbody else following
        )
        after_else = (
            statement.orelse[0].lineno if statement.orelse else after_finally
        )
        self.block(statement.body, after_else)
        for handler in statement.handlers:
            self.block(handler.body, after_finally)
        self.block(statement.orelse, after_finally)
        self.block(statement.finalbody, following)

    def _branching(self, statement: ast.stmt, following: int | None) -> None:
        # Arcs to the body and to the else or the next statement. A
        # loop's else runs when the loop ends without a `break`, so the
        # arc out of the header goes to it.
        if statement.body:
            self.add(statement.lineno, statement.body[0].lineno)
        if statement.orelse:
            self.add(statement.lineno, statement.orelse[0].lineno)
            self.block(statement.orelse, following)
        elif following is not None:
            self.add(statement.lineno, following)
        if isinstance(statement, ast.If):
            self.block(statement.body, following)
        else:
            self.block(statement.body, statement.lineno)


def possible_arcs(path: str) -> set[tuple[int, int]]:
    """Find the arcs of a file.

    CPython gives `while True:` no line event, and it has no decision,
    so its header is not a node: an arc into it goes to the first line
    of its body, and an arc out of it is not counted.

    Args:
        path: The file to read.

    Returns:
        Each arc as (from line, to line).
    """
    tree = ast.parse(Path(path).read_text(encoding="utf-8"))
    collector = _ArcCollector(tree)
    collector.block(tree.body, None)
    return collector.arcs


class ArcTracer:
    """A line trace that records the arcs taken and the lines that ran.

    Attributes:
        packages: The path prefixes of the packages traced.
        taken: The arcs taken, as (file, from line, to line).
        run: The lines that ran, by file, for the line report.
        last: The previous line of each live frame.
        starts: The statement starts of each file.
        continues: The `continue` targets of each file.
    """

    def __init__(self, packages: list[str]) -> None:
        """Read the packages that will be traced.

        Args:
            packages: The package directories.
        """
        # `sample/` must not match `sample_x.py`.
        self.packages = tuple(
            package.rstrip(os.sep) + os.sep for package in packages
        )
        self.taken: set[tuple[str, int, int]] = set()
        self.run: dict[str, set[int]] = {}
        self.last: dict[int, int] = {}
        self.starts: dict[str, dict[int, int]] = {}
        self.continues: dict[str, dict[int, int]] = {}
        for path in lines.python_files(packages):
            tree = ast.parse(Path(path).read_text(encoding="utf-8"))
            self.starts[path] = statement_starts(tree)
            self.continues[path] = continue_targets(tree)

    def __call__(
        self, frame: types.FrameType, event: str, arg: object
    ) -> ArcTracer | None:
        """Record one trace event.

        Args:
            frame: The frame that is running.
            event: The kind of event.
            arg: The value that goes with the event; not used.

        Returns:
            This tracer, or None for a frame outside the packages.
        """
        path = frame.f_code.co_filename
        if not path.startswith(self.packages):
            return None
        if event == "line":
            self._line(path, frame)
        elif event == "return":
            self.last.pop(id(frame), None)
        return self

    def _line(self, path: str, frame: types.FrameType) -> None:
        self.run.setdefault(path, set()).add(frame.f_lineno)
        line = self.starts[path].get(frame.f_lineno, frame.f_lineno)
        previous = self.last.get(id(frame))
        header = self.continues[path].get(line)
        if header is not None:
            # A `continue` may or may not emit its own line event:
            # the arc is to the loop header either way.
            if previous is not None and previous != line:
                self.taken.add((path, previous, header))
            line = header
        elif previous is not None and previous != line:
            self.taken.add((path, previous, line))
        self.last[id(frame)] = line


def report(
    taken: set[tuple[str, int, int]],
    packages: list[str], root: str
) -> int:
    """Print each arc not taken and the percentage.

    Args:
        taken: The arcs taken, as (file, from line, to line).
        packages: The package directories.
        root: The project root, which file names are shown against.

    Returns:
        0 if every possible arc was taken, else 1.
    """
    total = missed = 0
    for path in lines.python_files(packages):
        arcs = possible_arcs(path)
        got = {
            (source, target)
            for file, source, target in taken
            if file == path
        }
        gone = sorted(arcs - got)
        total += len(arcs)
        missed += len(gone)
        for source, target in gone:
            name = lines.shown_path(path, root)
            sys.stdout.write(f"{name}:{source} -> {target}\n")
    # With no decision yet, there is nothing to take.
    percent = PERCENT * (total - missed) / total if total else PERCENT
    sys.stdout.write(
        f"{total} possible branch arcs, {missed} not taken: "
        f"{percent:.1f}% branch coverage\n"
    )
    return 0 if missed == 0 else 1
