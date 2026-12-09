#!/usr/bin/env python3
"""Tests for scripts/release.py that need no game: what ships, the build, and the Mods link.
CI runs these on Windows, macOS and Linux:  python scripts/test_release.py
"""

import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import release  # noqa: E402

# Build into a temporary folder, never the real dist/: the game may be using it (release mode).
_TMP = Path(tempfile.mkdtemp(prefix="antibiotics-test-"))
release.DIST = _TMP / "dist"
release.BUILD_INFO = _TMP / "dist.build.json"
release.CHECKS = _TMP / "dist.checks.json"


def tearDownModule():
    shutil.rmtree(_TMP, ignore_errors=True)


class ShippedRules(unittest.TestCase):
    def test_rules(self):
        extra = release.load_folder_dirs("<loadFolders><v1.7><li>/</li><li>Common</li><li>1.7/Extra</li></v1.7></loadFolders>")
        self.assertEqual(extra, {"Common", "1.7"})
        ship = lambda p: release.is_shipped(p, extra)  # noqa: E731
        for p in ["About/About.xml", "Defs/Penicillin.xml", "Textures/Things/a.png", "1.6/Defs/x.xml",
                  "Common/Defs/x.xml", "LICENSE", "README.md", "Version.txt", "LoadFolders.xml"]:
            self.assertTrue(ship(p), p)
        for p in ["scripts/release.py", ".github/workflows/validate.yml", "ROADMAP.md", "RELEASE.md",
                  ".gitignore", "dist/About/About.xml", "Defs/" + release.MARKER_FILE, "notes/x.txt"]:
            self.assertFalse(ship(p), p)


class Build(unittest.TestCase):
    def test_build_holds_exactly_the_shipped_files_of_head(self):
        release.build()
        built = sorted(p.relative_to(release.DIST).as_posix()
                       for p in release.DIST.rglob("*") if p.is_file())
        self.assertEqual(built, release.shipped_paths("HEAD"))
        self.assertIn("About/About.xml", built)
        self.assertFalse(any(b.startswith(("scripts/", ".git")) for b in built))


class Link(unittest.TestCase):
    def setUp(self):
        release.build()
        self.mods = Path(tempfile.mkdtemp())
        self.link = self.mods / release.LINK_NAME

    def tearDown(self):
        if release.is_link(self.link):
            release.remove_link(self.link)
        shutil.rmtree(self.mods)

    def test_dev_release_off(self):
        release.set_link(self.mods, "dev")
        self.assertTrue(release.is_link(self.link))
        self.assertEqual(release.link_mode(release.link_target(self.link)), "dev")
        self.assertTrue((self.link / "scripts" / "release.py").is_file())

        release.set_link(self.mods, "release")
        self.assertEqual(release.link_mode(release.link_target(self.link)), "release")
        self.assertTrue((self.link / "About" / "About.xml").is_file())
        self.assertFalse((self.link / "scripts").exists())

        release.remove_link(self.link)
        self.assertFalse(os.path.lexists(self.link))
        # Removing the link must leave what it pointed at alone.
        self.assertTrue((release.DIST / "About" / "About.xml").is_file())
        self.assertTrue((release.REPO / "About" / "About.xml").is_file())

    def test_refuses_a_real_folder(self):
        self.link.mkdir()
        with self.assertRaises(release.Fail):
            release.set_link(self.mods, "dev")
        self.assertTrue(self.link.is_dir())

    def test_refuses_another_copy_of_the_mod(self):
        shutil.copytree(release.REPO / "About", self.mods / "Antibiotics-Old" / "About")
        with self.assertRaises(release.Fail):
            release.set_link(self.mods, "dev")
        self.assertFalse(os.path.lexists(self.link))

    def test_missing_mods_folder_fails_cleanly(self):
        with self.assertRaises(release.Fail):
            release.set_link(self.mods / "nope", "dev")

    def test_other_mods_are_fine(self):
        (self.mods / "SomeOtherMod" / "About").mkdir(parents=True)
        (self.mods / "SomeOtherMod" / "About" / "About.xml").write_text(
            "<ModMetaData><packageId>someone.other</packageId></ModMetaData>", encoding="utf-8")
        release.set_link(self.mods, "dev")
        self.assertTrue(release.is_link(self.link))


class GateRecords(unittest.TestCase):
    def test_passes_are_kept_per_commit(self):
        release.record_pass("aaa", "1.7.1", False, "log1")
        release.record_pass("aaa", "1.7.1", True, "log2")
        self.assertEqual({p["expansions"] for p in release.load_passes()}, {False, True})
        release.record_pass("bbb", "1.7.1", False, "log3")  # a new commit drops the old records
        self.assertEqual([p["commit"] for p in release.load_passes()], ["bbb"])


class Workshop(unittest.TestCase):
    def test_struct_layout_matches_steam(self):
        import ctypes
        import steam_workshop as sw
        self.assertEqual(ctypes.sizeof(sw._SubmitResult), 16)
        self.assertEqual(sw._SubmitResult.file_id.offset, 8)

    def test_missing_library_fails_cleanly(self):
        import steam_workshop as sw
        with self.assertRaises(sw.SteamError):
            sw.find_library(_TMP)

    def test_github_url(self):
        url = release.github_url()
        self.assertTrue(url is None or url.startswith("https://github.com/"))


class Log(unittest.TestCase):
    def test_parse_log(self):
        text = ("2026-12-08 17:45:44.775  WARN [Verse] something\n"
                "    at Verse.Log.Warning()\n"
                "2026-12-08 17:45:45.000 ERROR [Verse] bad thing\n")
        e = release.parse_log(text)
        self.assertEqual([(x["level"], x["category"]) for x in e], [("WARN", "Verse"), ("ERROR", "Verse")])
        self.assertIn("at Verse.Log.Warning()", e[0]["text"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
