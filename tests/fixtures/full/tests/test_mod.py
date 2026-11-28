import unittest

from sample.mod import sign, total


class Sign(unittest.TestCase):
    def test_negative(self):
        self.assertEqual(sign(-3), -1)

    def test_positive(self):
        self.assertEqual(sign(3), 1)


class Total(unittest.TestCase):
    def test_some(self):
        self.assertEqual(total([1, 2]), 3)


class Empty(unittest.TestCase):
    def test_none(self):
        self.assertEqual(total([]), 0)
