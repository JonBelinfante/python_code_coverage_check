# python-kind: test
import unittest

from sample.mod import limit


class Limit(unittest.TestCase):
    """The limit."""
    def test_the_hook_raised_it(self):
        """Passes only inside the hook."""
        self.assertEqual(limit(), 5)
