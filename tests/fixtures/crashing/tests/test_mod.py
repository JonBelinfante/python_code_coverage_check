import os
import unittest

from sample.mod import one


class Crashes(unittest.TestCase):
    def test_the_process_dies(self):
        one()
        os._exit(3)
