# python-kind: test
import os
import unittest

from sample.mod import one


class Crashes(unittest.TestCase):
    """A test that stops its worker."""
    def test_the_process_dies(self):
        """The process ends with status 3."""
        one()
        os._exit(3)
