import unittest

from sample.mod import find, settle


class Else(unittest.TestCase):
    def test_find(self):
        self.assertEqual((find([1], 1), find([1], 2), find([1], 0)), (True, False, None))

    def test_settle(self):
        self.assertEqual((settle("9"), settle("x"), settle("2"), settle("stop")),
                         ([9, 5], [-1], [2], [-1, 0]))
