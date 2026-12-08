# python-kind: test
import unittest

from sample.mod import sign, total


class Sign(unittest.TestCase):
    """The sign."""
    def test_negative(self):
        """A negative number."""
        self.assertEqual(sign(-3), -1)

    def test_positive(self):
        """A positive number."""
        self.assertEqual(sign(3), 1)


class Total(unittest.TestCase):
    """The sum."""
    def test_some(self):
        """Two items."""
        self.assertEqual(total([1, 2]), 3)


class Empty(unittest.TestCase):
    """The sum of nothing."""
    def test_none(self):
        """No items."""
        self.assertEqual(total([]), 0)
