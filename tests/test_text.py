"""Tests of the text helpers."""
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))

from wordtools.text import count_words, truncate


class CountWords(unittest.TestCase):
    def test_counts(self):
        self.assertEqual(count_words("a b c"), 3)


class Truncate(unittest.TestCase):
    def test_truncates(self):
        self.assertEqual(truncate("abcdef", 3), "abc")


if __name__ == "__main__":
    unittest.main()
