import unittest

from sample.mod import one


class Broken(unittest.TestCase):
    def test_it_fails(self):
        self.assertEqual(one(), 2)
