# python-kind: library
"""Line coverage: the executable lines, and the ones that did not run.

Executable lines come from the compiled code objects
(dis.findlinestarts). With --exclude-abstract, two kinds of line that
run no code are left out:
a docstring, and the body of an abstract hook (a function whose body is
only `raise NotImplementedError`, which each subclass overrides).
"""

from __future__ import annotations

__all__ = [
    "executable_lines",
    "lines_of",
    "not_code",
    "python_files",
    "report",
    "shown_path",
]

import ast
import dis
import glob
from importlib import abc
from pathlib import Path
import sys
import types

PERCENT = 100.0


def not_code(source: str) -> set[int]:
    """Find the lines of docstrings and abstract hook bodies.

    They are not executed, so they are not counted.

    Args:
        source: The text of a file.

    Returns:
        The line numbers.
    """
    out = set()
    for node in ast.walk(ast.parse(source)):
        if _is_docstring(node):
            out.update(range(node.lineno, node.end_lineno + 1))
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            out |= _abstract_body(node)
    return out


def _is_docstring(node: ast.AST) -> bool:
    return (
        isinstance(node, ast.Expr)
        and isinstance(node.value, ast.Constant)
        and isinstance(node.value.value, str)
    )


def _abstract_body(node: ast.AST) -> set[int]:
    # A body that is only `raise NotImplementedError`: every subclass
    # overrides it.
    body = node.body[1:] if ast.get_docstring(node) is not None else node.body
    if (
        len(body) == 1
        and isinstance(body[0], ast.Raise)
        and _raises_not_implemented(body[0])
    ):
        return set(range(body[0].lineno, body[0].end_lineno + 1))
    return set()


def _raises_not_implemented(statement: ast.Raise) -> bool:
    exc = statement.exc
    if exc is None:
        return False
    exc = exc.func if isinstance(exc, ast.Call) else exc
    return isinstance(exc, ast.Name) and exc.id == "NotImplementedError"


def executable_lines(code: types.CodeType, out: set[int]) -> set[int]:
    """Collect the executable lines of a code object and its children.

    Args:
        code: The compiled code.
        out: The set that the lines are added to.

    Returns:
        The same set.
    """
    for _, line in dis.findlinestarts(code):
        # Python 3.12 and later also report line 0 and None for
        # compiler-made code.
        if line:
            out.add(line)
    for const in code.co_consts:
        if isinstance(const, types.CodeType):
            executable_lines(const, out)
    return out


def python_files(packages: list[str]) -> list[str]:
    """Find every .py file under the package directories.

    Args:
        packages: The package directories.

    Returns:
        The paths, in a fixed order.
    """
    found = []
    for package in packages:
        pattern = str(Path(package) / "**" / "*.py")
        found += glob.glob(pattern, recursive=True)
    return sorted(found)


def shown_path(path: str, root: str) -> str:
    """Name a file as the report shows it.

    Args:
        path: The file.
        root: The project root.

    Returns:
        The path relative to the root, or in full if it is not under it.
    """
    try:
        return str(Path(path).relative_to(root))
    except ValueError:
        return path


def lines_of(path: str, *, exclude_abstract: bool) -> set[int]:
    """Find the lines of a file that count towards coverage.

    Args:
        path: The file to read.
        exclude_abstract: Whether to leave out lines that run no code.

    Returns:
        The line numbers.
    """
    source = Path(path).read_text(encoding="utf-8")
    code = abc.InspectLoader.source_to_code(source, path)
    lines = executable_lines(code, set())
    return lines - not_code(source) if exclude_abstract else lines


def report(
    run: dict[str, set[int]],
    packages: list[str],
    root: str,
    *,
    exclude_abstract: bool = False,
) -> int:
    """Print each executable line that did not run and the percentage.

    Args:
        run: The lines that ran, by file.
        packages: The package directories.
        root: The project root, which file names are shown against.
        exclude_abstract: Whether to leave out lines that run no code.

    Returns:
        0 if every line ran, else 1.
    """
    total = missed = 0
    for path in python_files(packages):
        lines = lines_of(path, exclude_abstract=exclude_abstract)
        gone = sorted(lines - run.get(path, set()))
        total += len(lines)
        missed += len(gone)
        for number in gone:
            name = shown_path(path, root)
            sys.stdout.write(f"{name}:{number}: not run\n")
    percent = PERCENT * (total - missed) / total if total else PERCENT
    sys.stdout.write(
        f"{total} executable lines, {missed} not run: "
        f"{percent:.1f}% line coverage\n"
    )
    return 0 if missed == 0 else 1
