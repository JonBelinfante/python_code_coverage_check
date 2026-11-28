import unittest

from sample.mod import Child


class Run(unittest.TestCase):
    def test_child(self):
        self.assertEqual(Child().run(), 1)
