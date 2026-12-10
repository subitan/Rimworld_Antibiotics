#!/usr/bin/env python3
"""Tests for scripts/playtest.py that need no game:  python scripts/test_playtest.py"""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import playtest  # noqa: E402


def log(*entries):
    return "\n".join(f"2026-12-10 00:00:00.000  {e}" for e in entries)


class Problems(unittest.TestCase):
    """problems() lists why a run didn't pass."""

    GOOD = "PASS A.b\nPASS C.d\nDONE\n"

    def test_all_passed(self):
        self.assertEqual(playtest.problems(self.GOOD, log("INFO [Verse] fine")), [])

    def test_a_failure(self):
        found = playtest.problems("PASS A.b\nFAIL C.d: Exception: oops\nDONE\n", "")
        self.assertEqual(found, ["FAIL C.d: Exception: oops"])

    def test_no_tests(self):
        self.assertEqual(playtest.problems("DONE\n", ""), ["no tests ran"])

    def test_never_finished(self):
        self.assertEqual(len(playtest.problems("", "")), 1)
        self.assertEqual(len(playtest.problems("PASS A.b\n", "")), 1)

    def test_errors_in_the_log(self):
        error = "ERROR [Verse] Could not find class"
        found = playtest.problems(self.GOOD, log("INFO [Verse] fine", error, "WARN [Verse] hm",
                                                 "ERROR [Vulkan] from the graphics driver"))
        self.assertEqual(len(found), 1)
        self.assertIn(error, found[0])


if __name__ == "__main__":
    unittest.main()
