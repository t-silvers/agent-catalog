import unittest

from calc import clamp


class CalcTests(unittest.TestCase):
    def test_in_range(self) -> None:
        self.assertEqual(clamp(5, 0, 10), 5)
