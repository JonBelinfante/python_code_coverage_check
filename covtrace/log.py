"""Progress lines on standard error. They never reach standard output and never change a result."""
import os
import sys
import time


def clock(moment: float = None) -> str:
    """The time of day in UTC, to the millisecond: 12:01:03.482Z."""
    moment = time.time() if moment is None else moment
    return time.strftime("%H:%M:%S", time.gmtime(moment)) + f".{int(moment * 1000) % 1000:03d}Z"


def load_now() -> str:
    """The one-minute load average of the machine, so a slow run can be read against what else was running."""
    return f"load {os.getloadavg()[0]:.1f}"


def say(text: str) -> None:
    """One line of progress to standard error, with the time of day it was written."""
    print(f"{clock()} {text}", file=sys.stderr, flush=True)
