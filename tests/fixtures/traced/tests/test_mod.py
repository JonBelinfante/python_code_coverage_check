import sys
import unittest

from sample.mod import one


class NoTraceHere(unittest.TestCase):
    def test_it_passes_only_without_a_trace(self):
        self.assertEqual(one(), 1)
        self.assertIsNone(sys.gettrace())
