import unittest

from sample.mod import limit


class Limit(unittest.TestCase):
    def test_the_hook_raised_it(self):
        self.assertEqual(limit(), 5)
