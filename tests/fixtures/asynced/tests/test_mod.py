import asyncio
import unittest

from sample.mod import guarded, pick, small


class Async(unittest.TestCase):
    def test_all_the_branches(self):
        async def run():
            return [await pick(1), await pick(0), await small([1, 2, 3]), await guarded(4), await guarded(0)]

        self.assertEqual(asyncio.run(run()), [1, 0, [1], 4, 0])
