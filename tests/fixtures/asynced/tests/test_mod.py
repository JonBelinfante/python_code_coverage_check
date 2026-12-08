# python-kind: test
import asyncio
import unittest

from sample.mod import guarded, pick, small


async def _run() -> list[object]:
    return [
        await pick(1),
        await pick(0),
        await small([1, 2, 3]),
        await guarded(4),
        await guarded(0),
    ]


class Async(unittest.TestCase):
    """The asynchronous functions."""
    def test_all_the_branches(self):
        """Every branch is taken."""
        self.assertEqual(asyncio.run(_run()), [1, 0, [1], 4, 0])
