# python-kind: test
import unittest

from other.mod import two
from sample.mod import one


class Both(unittest.TestCase):
    """Both packages."""
    def test_one(self):
        """One side only."""
        self.assertEqual(one(1), 1)

    def test_two(self):
        """Both sides."""
        self.assertEqual((two(1), two(0)), (2, 0))
