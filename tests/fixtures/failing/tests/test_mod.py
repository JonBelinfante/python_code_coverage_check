# python-kind: test
import unittest

from sample.mod import one


class Broken(unittest.TestCase):
    """A test that always fails."""
    def test_it_fails(self):
        """The expected value is wrong."""
        self.assertEqual(one(), 2)
