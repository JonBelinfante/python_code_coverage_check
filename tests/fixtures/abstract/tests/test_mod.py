# python-kind: test
import unittest

from sample.mod import Child


class Run(unittest.TestCase):
    """The filled-in hook."""
    def test_child(self):
        """The subclass runs."""
        self.assertEqual(Child().run(), 1)
