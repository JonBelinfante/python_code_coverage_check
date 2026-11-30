"""Line coverage: the executable lines of each file, and the report of the ones that did not run.

Executable lines come from the compiled code objects (dis.findlinestarts). With --exclude-abstract, two kinds of line that
run no code are left out: a docstring, and the body of an abstract hook (a function whose body is only
`raise NotImplementedError`, which each subclass overrides).
"""
import ast
import dis
import glob
import os
import types


def not_code(source: str) -> set:
    """The lines that hold a docstring or the body of an abstract hook: they are not executed, so they are not counted."""
    out = set()
    for node in ast.walk(ast.parse(source)):
        if _is_docstring(node):
            out.update(range(node.lineno, node.end_lineno + 1))
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            out |= _abstract_body(node)
    return out


def _is_docstring(node: ast.AST) -> bool:
    return isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant) and isinstance(node.value.value, str)


def _abstract_body(node) -> set:
    """The lines of a body that is only `raise NotImplementedError`: every subclass overrides it."""
    body = node.body[1:] if ast.get_docstring(node) is not None else node.body
    if len(body) == 1 and isinstance(body[0], ast.Raise) and _raises_not_implemented(body[0]):
        return set(range(body[0].lineno, body[0].end_lineno + 1))
    return set()


def _raises_not_implemented(statement: ast.Raise) -> bool:
    exc = statement.exc
    if exc is None:
        return False
    exc = exc.func if isinstance(exc, ast.Call) else exc
    return isinstance(exc, ast.Name) and exc.id == "NotImplementedError"


def executable_lines(code: types.CodeType, out: set) -> set:
    for _, line in dis.findlinestarts(code):
        if line:  # Python 3.12 and later also report line 0 and None for compiler-made code.
            out.add(line)
    for const in code.co_consts:
        if isinstance(const, types.CodeType):
            executable_lines(const, out)
    return out


def python_files(packages: list) -> list:
    """Every .py file under the package directories, in a fixed order."""
    found = []
    for package in packages:
        found += glob.glob(os.path.join(package, "**", "*.py"), recursive=True)
    return sorted(found)


def lines_of(path: str, exclude_abstract: bool) -> set:
    with open(path, encoding="utf-8") as f:
        source = f.read()
    lines = executable_lines(compile(source, path, "exec"), set())
    return lines - not_code(source) if exclude_abstract else lines


def report(run: dict, packages: list, root: str, exclude_abstract: bool = False) -> int:
    """Print each executable line that did not run and the percentage; 0 if every line ran, else 1."""
    total = missed = 0
    for path in python_files(packages):
        lines = lines_of(path, exclude_abstract)
        gone = sorted(lines - run.get(path, set()))
        total += len(lines)
        missed += len(gone)
        for number in gone:
            print(f"{os.path.relpath(path, root)}:{number}: not run")
    percent = 100.0 * (total - missed) / total if total else 100.0
    print(f"{total} executable lines, {missed} not run: {percent:.1f}% line coverage")
    return 0 if missed == 0 else 1
