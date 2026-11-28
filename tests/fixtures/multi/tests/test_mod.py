import unittest

from other.mod import two
from sample.mod import one


class Both(unittest.TestCase):
    def test_one(self):
        self.assertEqual(one(1), 1)

    def test_two(self):
        self.assertEqual((two(1), two(0)), (2, 0))
