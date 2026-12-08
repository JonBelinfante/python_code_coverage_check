# python-kind: test
import sys
import unittest

from sample.mod import one


class NoTraceHere(unittest.TestCase):
    """A test that a trace breaks."""
    def test_it_passes_only_without_a_trace(self):
        """No trace function is set."""
        self.assertEqual(one(), 1)
        self.assertIsNone(sys.gettrace())
