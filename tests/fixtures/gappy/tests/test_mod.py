# python-kind: test
import unittest

from sample.mod import sign, total


class Some(unittest.TestCase):
    """Only some of the branches."""
    def test_positive(self):
        """A positive number."""
        self.assertEqual(sign(3), 1)

    def test_empty(self):
        """No items."""
        self.assertEqual(total([]), 0)
