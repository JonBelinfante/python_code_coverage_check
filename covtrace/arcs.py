"""Branch (arc) coverage, from the same traced run as the line coverage.

The possible arcs come from the AST: from each `if`, `for` and `while` to its body, to its else (or to the next statement),
and each loop body back to its header. The taken arcs come from a line trace of the test suite. It does not count the parts
of a boolean expression or the paths of an exception; coverage tools that do, report slightly differently.
"""
import ast
import os

from covtrace import lines


def statement_starts(tree) -> dict:
    """Each line to the first line of the statement it belongs to: CPython may attribute a line of a multi-line
    statement (such as a dict literal) to a line inside it."""
    starts = {}
    statements = [n for n in ast.walk(tree) if isinstance(n, ast.stmt)]
    for node in sorted(statements, key=lambda n: -(n.end_lineno - n.lineno)):
        for line in range(node.lineno, node.end_lineno + 1):
            starts[line] = node.lineno
    return starts


def continue_targets(tree) -> dict:
    """A `continue` emits no line event of its own; the next line run is the loop's header."""
    targets = {}

    def resumes_at(loop):
        forever = isinstance(loop, ast.While) and isinstance(loop.test, ast.Constant) and loop.test.value is True
        return loop.body[0].lineno if forever else loop.lineno

    def walk(node, loop):
        for child in ast.iter_child_nodes(node):
            if isinstance(child, ast.Continue) and loop is not None:
                targets[child.lineno] = resumes_at(loop)
            elif isinstance(child, (ast.For, ast.AsyncFor, ast.While)):
                walk(child, child)
            else:
                walk(child, loop)

    walk(tree, None)
    return targets


class _ArcCollector:
    """The arcs a file can take, found from its syntax tree."""

    def __init__(self, tree) -> None:
        self.arcs: set = set()
        self.unconditional: dict = {}  # the header of `while True:` -> the first line of its body
        self.continues = continue_targets(tree)

    def add(self, source: int, target: int) -> None:
        if source in self.unconditional:
            return
        target = self.continues.get(target, target)
        self.arcs.add((source, self.unconditional.get(target, target)))

    def block(self, statements: list, after) -> None:
        for index, statement in enumerate(statements):
            following = statements[index + 1].lineno if index + 1 < len(statements) else after
            self._mark_endless(statement)
            self._statement(statement, following)

    def _mark_endless(self, statement) -> None:
        if isinstance(statement, ast.While) and isinstance(statement.test, ast.Constant) and statement.test.value is True:
            self.unconditional[statement.lineno] = statement.body[0].lineno

    def _statement(self, statement, following) -> None:
        if isinstance(statement, (ast.If, ast.For, ast.While)):
            self._branching(statement, following)
        elif isinstance(statement, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            self.block(statement.body, None)
        elif isinstance(statement, ast.AsyncFor):
            # CPython 3.9 reports a stray line event of the loop body when an `async for` ends, so the arcs out of its header
            # are not counted; the branches inside it are.
            self.block(statement.body, statement.lineno)
            self.block(statement.orelse, following)
        elif isinstance(statement, ast.Try):
            self._try(statement, following)
        elif isinstance(statement, (ast.With, ast.AsyncWith)):
            self.block(statement.body, following)

    def _try(self, statement, following) -> None:
        """A `try`: each part runs on to the next part that exists (else, then finally), and finally runs on to `following`."""
        after_finally = statement.finalbody[0].lineno if statement.finalbody else following
        after_else = statement.orelse[0].lineno if statement.orelse else after_finally
        self.block(statement.body, after_else)
        for handler in statement.handlers:
            self.block(handler.body, after_finally)
        self.block(statement.orelse, after_finally)
        self.block(statement.finalbody, following)

    def _branching(self, statement, following) -> None:
        """An `if`, `for` or `while`: arcs to its body and to its else or the next statement. A loop's else runs when the
        loop ends without a `break`, so the arc out of the header goes to it."""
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


def possible_arcs(path: str) -> set:
    """The arcs of the file. CPython gives `while True:` no line event, and it has no decision, so its header is
    not a node: an arc into it goes to the first line of its body, and an arc out of it is not counted."""
    with open(path, encoding="utf-8") as f:
        tree = ast.parse(f.read())
    collector = _ArcCollector(tree)
    collector.block(tree.body, None)
    return collector.arcs


class ArcTracer:
    """A line trace of the packages that records the arcs taken, as (file, from line, to line), and the lines that ran."""

    def __init__(self, packages: list) -> None:
        self.packages = tuple(package.rstrip(os.sep) + os.sep for package in packages)  # `sample/` must not match `sample_x.py`
        self.taken: set = set()
        self.run: dict = {}  # the lines that ran, for the line report, from the same trace
        self.last: dict = {}
        self.starts: dict = {}
        self.continues: dict = {}
        for path in lines.python_files(packages):
            with open(path, encoding="utf-8") as f:
                tree = ast.parse(f.read())
            self.starts[path] = statement_starts(tree)
            self.continues[path] = continue_targets(tree)

    def __call__(self, frame, event, arg):
        path = frame.f_code.co_filename
        if not path.startswith(self.packages):
            return None
        if event == "line":
            self._line(path, frame)
        elif event == "return":
            self.last.pop(id(frame), None)
        return self

    def _line(self, path: str, frame) -> None:
        self.run.setdefault(path, set()).add(frame.f_lineno)
        line = self.starts[path].get(frame.f_lineno, frame.f_lineno)
        previous = self.last.get(id(frame))
        if line in self.continues[path]:
            # a `continue` may or may not emit its own line event: the arc is to the loop header either way
            header = self.continues[path][line]
            if previous is not None and previous != line:
                self.taken.add((path, previous, header))
            line = header
        elif previous is not None and previous != line:
            self.taken.add((path, previous, line))
        self.last[id(frame)] = line


def report(taken: set, packages: list, root: str) -> int:
    """Print each arc not taken and the percentage; 0 if every possible arc was taken, else 1."""
    total = missed = 0
    for path in lines.python_files(packages):
        arcs = possible_arcs(path)
        got = {(a, b) for p, a, b in taken if p == path}
        gone = sorted(arcs - got)
        total += len(arcs)
        missed += len(gone)
        for source, target in gone:
            print(f"{os.path.relpath(path, root)}:{source} -> {target}")
    percent = 100.0 * (total - missed) / total if total else 100.0  # no decision yet: nothing to take
    print(f"{total} possible branch arcs, {missed} not taken: {percent:.1f}% branch coverage")
    return 0 if missed == 0 else 1
