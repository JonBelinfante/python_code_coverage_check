# python-kind: test
import unittest

from sample.mod import one
import sample_extra


class Sibling(unittest.TestCase):
    """A module beside the package."""
    def test_a_module_whose_name_starts_like_the_package(self):
        """Both functions run."""
        self.assertEqual((one(), sample_extra.two()), (1, 2))
