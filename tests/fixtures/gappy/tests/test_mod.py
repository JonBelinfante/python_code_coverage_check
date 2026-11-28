import unittest

from sample.mod import sign, total


class Some(unittest.TestCase):
    def test_positive(self):
        self.assertEqual(sign(3), 1)

    def test_empty(self):
        self.assertEqual(total([]), 0)
