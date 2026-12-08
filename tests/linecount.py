# python-kind: library
"""The line-coverage report line that the tests expect."""

__all__ = ["lines"]

PERCENT = 100.0


def lines(total: int, missed: int) -> str:
    """Make the line-coverage report line that is expected.

    Args:
        total: The executable lines of the fixture package.
        missed: The lines expected not to run.

    Returns:
        The report line.
    """
    percent = PERCENT * (total - missed) / total
    return (
        f"{total} executable lines, {missed} not run: "
        f"{percent:.1f}% line coverage\n"
    )
