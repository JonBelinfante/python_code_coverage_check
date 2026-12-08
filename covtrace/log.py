# python-kind: library
"""Progress lines on standard error.

They never reach standard output and never change a result.
"""

from __future__ import annotations

__all__ = ["clock", "load_now", "say"]

import os
import sys
import time

MILLISECONDS = 1000


def clock(moment: float | None = None) -> str:
    """Give the time of day in UTC, to the millisecond.

    Args:
        moment: Seconds since the epoch; now if not given.

    Returns:
        The time, such as 12:01:03.482Z.
    """
    moment = time.time() if moment is None else moment
    seconds = time.strftime("%H:%M:%S", time.gmtime(moment))
    return seconds + f".{int(moment * MILLISECONDS) % MILLISECONDS:03d}Z"


def load_now() -> str:
    """Give the one-minute load average of the machine.

    With it, a slow run can be read against what else was running.

    Returns:
        The load, as text.
    """
    return f"load {os.getloadavg()[0]:.1f}"


def say(text: str) -> None:
    """Write one line of progress to standard error, with the time.

    Args:
        text: What happened.
    """
    sys.stderr.write(f"{clock()} {text}\n")
    sys.stderr.flush()
