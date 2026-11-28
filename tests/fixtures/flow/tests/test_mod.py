import unittest

from sample.mod import first_big, parse, skip_odd, wrapped


class Flow(unittest.TestCase):
    def test_continue(self):
        self.assertEqual(skip_odd([1, 2, 3, 4]), [2, 4])

    def test_endless_loop(self):
        self.assertEqual(first_big([1, 20]), 20)

    def test_try(self):
        self.assertEqual((parse("4"), parse("x")), (4, -1))

    def test_with_and_multiline(self):
        self.assertEqual(wrapped(1), {"a": 1, "b": 2})
