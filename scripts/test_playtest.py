#!/usr/bin/env python3
"""Tests for scripts/playtest.py that need no game:  python scripts/test_playtest.py"""

import shutil
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import playtest  # noqa: E402


def log(*entries):
    return "\n".join(f"2026-12-10 00:00:00.000  {e}" for e in entries)


class Problems(unittest.TestCase):
    """problems() lists why a run didn't pass."""

    GOOD = "PASS A.b\nPASS C.d\nDONE\n"
    MODS = ["ludeon.rimworld", "subitan.antibiotics"]
    GOOD_LOG = log("INFO [Verse] Initializing new game with mods:",
                   "INFO [Verse] fine").replace("mods:", "mods:\n  - Ludeon.RimWorld\n  - subitan.antibiotics\n    at X")

    def problems(self, results, log=GOOD_LOG):
        return playtest.problems(results, log, self.MODS)

    def test_all_passed(self):
        self.assertEqual(self.problems(self.GOOD), [])

    def test_wrong_mods(self):
        for extra in ["\n  - Ludeon.RimWorld.Royalty", ""]:
            bad = self.GOOD_LOG.replace("\n  - subitan.antibiotics", extra)
            self.assertEqual(len(self.problems(self.GOOD, bad)), 1, extra)

    def test_unreadable_log(self):
        self.assertEqual(len(self.problems(self.GOOD, "something else")), 1)

    def test_a_failure(self):
        found = self.problems("PASS A.b\nFAIL C.d: Exception: oops\nDONE\n")
        self.assertEqual(found, ["FAIL C.d: Exception: oops"])

    def test_no_tests(self):
        self.assertEqual(self.problems("DONE\n"), ["no tests ran"])

    def test_never_finished(self):
        self.assertEqual(len(self.problems("")), 1)
        self.assertEqual(len(self.problems("PASS A.b\n")), 1)

    def test_errors_in_the_log(self):
        error = "ERROR [Verse] Could not find class"
        found = self.problems(self.GOOD, self.GOOD_LOG + "\n" + log(error, "WARN [Verse] hm", "ERROR [Vulkan] driver"))
        self.assertEqual(len(found), 1)
        self.assertIn(error, found[0])

    def test_errors_from_our_code(self):
        error = log("ERROR [Other] oops") + "\n    at Antibiotics.Game.ResistanceTracker.X()"
        found = self.problems(self.GOOD, self.GOOD_LOG + "\n" + error)
        self.assertEqual(len(found), 1)
        self.assertIn("ResistanceTracker", found[0])

    def test_warnings_about_this_mod(self):
        found = self.problems(self.GOOD, self.GOOD_LOG + "\n" + log("WARN [Other] Antibiotics_Penicillin is odd"))
        self.assertEqual(len(found), 1)

    def test_warnings_that_only_passed_through_our_code(self):
        warning = log("WARN [Verse] The game's own problem") + "\n    at Antibiotics.PlayTests.PlayTestRunner.X()"
        self.assertEqual(self.problems(self.GOOD, self.GOOD_LOG + "\n" + warning), [])


class ModsConfig(unittest.TestCase):
    def test_expansions_are_known_but_not_active(self):
        root = ET.fromstring(playtest.mods_config("1.7", ["core", "mod"], ["royalty"]).split("?>", 1)[1])
        self.assertEqual([li.text for li in root.find("activeMods")], ["core", "mod"])
        self.assertEqual([li.text for li in root.find("knownExpansions")], ["royalty"])


class Expansions(unittest.TestCase):
    """expansions() lists the installed expansions, in the order the game loads them."""

    def installed(self, *names):
        data = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, data)
        for name in names:
            (data / name / "About").mkdir(parents=True)
            (data / name / "About" / "About.xml").write_text(
                f"<ModMetaData><packageId>Ludeon.RimWorld.{name}</packageId></ModMetaData>", encoding="utf-8")
        (data / "NotAMod").mkdir()
        return playtest.expansions(data)

    def test_in_release_order(self):
        self.assertEqual(
            self.installed("Anomaly", "Biotech", "Core", "Ideology", "Newest", "Odyssey", "Royalty"),
            [f"ludeon.rimworld.{n}" for n in ("royalty", "ideology", "biotech", "anomaly", "odyssey", "newest")])

    def test_none(self):
        self.assertEqual(self.installed("Core"), [])


if __name__ == "__main__":
    unittest.main()
