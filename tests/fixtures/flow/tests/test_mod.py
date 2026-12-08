# python-kind: test
import unittest

from sample.mod import first_big, parse, skip_odd, wrapped


class Flow(unittest.TestCase):
    """Each kind of flow."""
    def test_continue(self):
        """A loop with `continue`."""
        self.assertEqual(skip_odd([1, 2, 3, 4]), [2, 4])

    def test_endless_loop(self):
        """A `while True:` left by `break`."""
        self.assertEqual(first_big([1, 20]), 20)

    def test_try(self):
        """Both sides of a `try`."""
        self.assertEqual((parse("4"), parse("x")), (4, -1))

    def test_with_and_multiline(self):
        """A `with` and a long literal."""
        self.assertEqual(wrapped(1), {"a": 1, "b": 2})
