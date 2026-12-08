# python-kind: test
import unittest

from sample.mod import find, settle


class Else(unittest.TestCase):
    """Only some of the branches."""
    def test_find(self):
        """An item that is absent."""
        self.assertEqual(find([1], 2), False)

    def test_settle(self):
        """A plain number."""
        self.assertEqual(settle("2"), 2)
