import unittest

from sample.mod import find, settle


class Else(unittest.TestCase):
    def test_find(self):
        self.assertEqual(find([1], 2), False)

    def test_settle(self):
        self.assertEqual(settle("2"), 2)
