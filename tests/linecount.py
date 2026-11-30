"""The line-coverage report line, as each Python version counts it."""
import sys


def lines(total: int, missed: int, empties: int = 1) -> str:
    """The line-coverage report line. `total` is as Python 3.9 counts it, where an empty module has one executable line.
    From Python 3.12 an empty module has none, so each empty `__init__.py` of a fixture package counts one less."""
    if sys.version_info >= (3, 12):
        total -= empties
    return f"{total} executable lines, {missed} not run: {100.0 * (total - missed) / total:.1f}% line coverage\n"

