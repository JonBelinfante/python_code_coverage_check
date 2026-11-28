import unittest

import sample_extra
from sample.mod import one


class Sibling(unittest.TestCase):
    def test_a_module_whose_name_starts_like_the_package(self):
        self.assertEqual((one(), sample_extra.two()), (1, 2))
