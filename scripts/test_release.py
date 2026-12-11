#!/usr/bin/env python3
"""Tests for scripts/release.py that need no game: what ships, the build, and the Mods link.
CI runs these on Windows, macOS and Linux:  python scripts/test_release.py
"""

import contextlib
import io
import os
import re
import shutil
import subprocess
import sys
import tempfile
import types
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import release  # noqa: E402

# Build into a temporary folder, never the real dist/: the game may be using it (release mode).
_TMP = Path(tempfile.mkdtemp(prefix="antibiotics-test-"))
release.DIST = _TMP / "dist"
release.BUILD_INFO = _TMP / "dist.build.json"
release.CHECKS = _TMP / "dist.checks.json"


DLLS = {f"{version}/Assemblies/{name}" for version in ("1.4", "1.5", "1.6", "1.7")
        for name in ("Antibiotics.Core.dll", "Antibiotics.dll")}

REAL_COMPILE_ASSEMBLIES = release.compile_assemblies


def fake_compile_assemblies(from_worktree=False):
    """Stands in for the real one, which runs Bazel."""
    built = {}
    for dll in sorted(DLLS):
        folder, name = dll.rsplit("/", 1)
        path = _TMP / "bazel-out" / name
        path.parent.mkdir(exist_ok=True)
        path.write_bytes(b"dll")
        built.setdefault(folder, []).append(path)
    return built


release.compile_assemblies = fake_compile_assemblies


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

    def test_code(self):
        for p in ["Source/Core/ResistancePressure.cs", "Source/Game/BUILD.bazel", "MODULE.bazel",
                  "MODULE.bazel.lock", ".bazelversion", ".bazelrc", "paket.dependencies", "paket.lock"]:
            self.assertTrue(release.is_code(p), p)
        for p in ["Source/Core.Tests/ResistancePressureTests.cs", "Source/PlayTests/Check.cs", "BUILD.bazel", "scripts/release.py",
                  "Defs/Penicillin.xml", ".bazelrc.user"]:
            self.assertFalse(release.is_code(p), p)


class Build(unittest.TestCase):
    def test_build_holds_exactly_the_shipped_files_of_head(self):
        release.build()
        built = sorted(p.relative_to(release.DIST).as_posix()
                       for p in release.DIST.rglob("*") if p.is_file())
        self.assertEqual(built, sorted(set(release.shipped_paths("HEAD")) | DLLS))
        self.assertIn("About/About.xml", built)
        self.assertFalse(any(b.startswith(("scripts/", ".git")) for b in built))

    def test_the_last_build_is_kept_if_the_code_does_not_build(self):
        release.build()
        before = release.dist_manifest(), release.BUILD_INFO.read_text(encoding="utf-8")
        for from_worktree in (False, True):
            with mock.patch.object(release, "compile_assemblies", side_effect=release.Fail("no")):
                with self.assertRaises(release.Fail):
                    release.build(from_worktree)
            self.assertEqual((release.dist_manifest(), release.BUILD_INFO.read_text(encoding="utf-8")), before)


class Assemblies(unittest.TestCase):
    """build_assemblies(), with a stand-in for Bazel."""

    def setUp(self):
        self.execroot = Path(tempfile.mkdtemp())
        self.dest = Path(tempfile.mkdtemp())
        self.commands = []
        self.status = ""
        patches = [
            mock.patch.object(release, "compile_assemblies", REAL_COMPILE_ASSEMBLIES),
            mock.patch.object(release, "bazel", self.bazel),
            mock.patch.object(release, "git", lambda *args: self.status),
        ]
        for p in patches:
            p.start()
            self.addCleanup(p.stop)
        self.addCleanup(shutil.rmtree, self.execroot)
        self.addCleanup(shutil.rmtree, self.dest)

    def bazel(self, *args):
        self.commands.append(args)
        if args[0] == "info":
            return f"{self.execroot}\n"
        if args[0] == "cquery":
            out = []
            for target in re.findall(r"//[\w/.:]+", args[-1]):
                name = "Antibiotics.Core" if "/Core:" in target else "Antibiotics"
                for ext in ("dll", "pdb"):
                    path = "out/" + target.strip("/").replace(":", "/") + f"/{name}.{ext}"
                    (self.execroot / path).parent.mkdir(parents=True, exist_ok=True)
                    (self.execroot / path).write_text(target, encoding="utf-8")
                    out.append(path)
            return "\n".join(out) + "\n"
        return ""

    def files(self):
        return {p.relative_to(self.dest).as_posix(): p.read_text(encoding="utf-8")
                for p in self.dest.rglob("*") if p.is_file()}

    def test_each_version_gets_its_own_build(self):
        release.build_assemblies(self.dest)
        self.assertEqual(self.files(), {
            "1.4/Assemblies/Antibiotics.Core.dll": "//Source/Core:core_net472",
            "1.4/Assemblies/Antibiotics.dll": "//Source/Game:game_1.4",
            "1.5/Assemblies/Antibiotics.Core.dll": "//Source/Core:core_net472",
            "1.5/Assemblies/Antibiotics.dll": "//Source/Game:game_1.5",
            "1.6/Assemblies/Antibiotics.Core.dll": "//Source/Core:core_net472",
            "1.6/Assemblies/Antibiotics.dll": "//Source/Game:game_1.6",
            "1.7/Assemblies/Antibiotics.Core.dll": "//Source/Core:core_net10.0",
            "1.7/Assemblies/Antibiotics.dll": "//Source/Game:game_1.7",
        })

    def test_everything_is_built_optimized_first(self):
        release.build_assemblies(self.dest)
        self.assertEqual(self.commands[0][0], "build")
        targets = [t for t in self.commands[0] if t.startswith("//")]
        self.assertEqual(set(targets), {t for needed in release.ASSEMBLIES.values() for t in needed})
        for command in self.commands:
            self.assertIn("--compilation_mode=opt", command)

    def test_leftovers_are_removed(self):
        stray = self.dest / "1.7" / "Assemblies" / "Old.dll"
        stray.parent.mkdir(parents=True)
        stray.write_text("old", encoding="utf-8")
        release.build_assemblies(self.dest)
        self.assertNotIn("1.7/Assemblies/Old.dll", self.files())

    def test_a_missing_dll_fails(self):
        with mock.patch.object(release, "bazel", lambda *args: str(self.execroot)):
            with self.assertRaises(release.Fail):
                release.build_assemblies(self.dest)

    def test_a_release_build_refuses_uncommitted_code(self):
        self.status = " M Source/Game/x.cs\0"
        with self.assertRaises(release.Fail):
            release.build_assemblies(self.dest)
        release.build_assemblies(self.dest, from_worktree=True)

    def test_a_release_build_allows_other_uncommitted_changes(self):
        self.status = " M ROADMAP.md\0?? Source/Core.Tests/x.cs\0"
        release.build_assemblies(self.dest)

    def test_builds_say_whether_they_are_for_release(self):
        mock.patch.stopall()
        calls = []

        def compile_assemblies(from_worktree=False):
            calls.append(from_worktree)
            return fake_compile_assemblies()

        with mock.patch.object(release, "compile_assemblies", compile_assemblies):
            release.build()
            release.build(from_worktree=True)
        self.assertEqual(calls, [False, True])

    def test_a_dll_in_use_fails_cleanly(self):
        (self.dest / "1.7" / "Assemblies").mkdir(parents=True)
        with mock.patch.object(release, "_rmtree", side_effect=PermissionError("in use")):
            with self.assertRaises(release.Fail):
                release.build_assemblies(self.dest)

    def test_dev_commands_build_into_the_checkout(self):
        mods = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, mods)
        for command in (["assemblies"], ["link", "dev", "--mods-dir", str(mods)]):
            with mock.patch.object(release, "build_assemblies") as build, \
                    mock.patch.object(release, "set_link"), \
                    mock.patch.object(release, "mods_dir_from", lambda args: (mods, None)):
                release.main(command)
            build.assert_called_once_with(release.REPO, from_worktree=True)

    def test_dev_mode_is_not_turned_on_if_the_code_does_not_build(self):
        with mock.patch.object(release, "build_assemblies", side_effect=release.Fail("no")), \
                mock.patch.object(release, "set_link") as set_link, \
                mock.patch.object(release, "mods_dir_from", lambda args: (self.dest, None)):
            self.assertEqual(release.main(["link", "dev"]), 1)
        set_link.assert_not_called()

    def test_every_supported_version_loads_only_its_own_build(self):
        about = ET.parse(release.REPO / "About" / "About.xml").getroot()
        folders = ET.parse(release.REPO / "LoadFolders.xml").getroot()
        for version in [li.text for li in about.findall("supportedVersions/li")]:
            loaded = [li.text for li in folders.findall(f"v{version}/li")]
            self.assertEqual(loaded, ["/", version])
            self.assertIn(f"{version}/Assemblies", release.ASSEMBLIES)


class Bazel(unittest.TestCase):
    """bazel(), with Python standing in for Bazel."""

    def run_as_bazel(self, exe, *args):
        with mock.patch.dict(os.environ, {"BAZEL": str(exe)}):
            return release.bazel(*args)

    def test_returns_what_it_prints(self):
        self.assertEqual(self.run_as_bazel(sys.executable, "-c", "print('hello')").strip(), "hello")

    def test_an_error_fails_cleanly(self):
        with self.assertRaises(release.Fail):
            self.run_as_bazel(sys.executable, "-c", "raise SystemExit(3)")

    def test_a_wrong_path_fails_cleanly(self):
        with self.assertRaises(release.Fail):
            self.run_as_bazel(_TMP / "no-such-bazel", "info")

    def test_missing_fails_cleanly(self):
        with mock.patch.object(release.shutil, "which", lambda name: None):
            with self.assertRaises(release.Fail):
                self.run_as_bazel("", "info")


class DirtyPaths(unittest.TestCase):
    def dirty(self, status):
        with mock.patch.object(release, "git", lambda *args: status):
            return release.dirty_paths(release.is_code)

    def test_finds_the_wanted_paths(self):
        self.assertEqual(self.dirty(" M Source/Game/a.cs\0 M ROADMAP.md\0"), [" M Source/Game/a.cs"])

    def test_finds_renames_into_and_out_of_the_wanted_paths(self):
        # git gives the new path first, then the old one.
        self.assertEqual(self.dirty("R  Source/Game/a.cs\0notes/a.cs\0"), ["R  Source/Game/a.cs"])
        self.assertEqual(self.dirty("R  notes/a.cs\0Source/Game/a.cs\0"), ["R  Source/Game/a.cs"])
        self.assertEqual(self.dirty("R  notes/b\0notes/a\0"), [])

    def test_reads_on_after_a_rename(self):
        self.assertEqual(self.dirty("R  notes/b\0notes/a\0 M MODULE.bazel\0"), [" M MODULE.bazel"])

    def test_code_and_descriptions_count_as_shipped(self):
        for path in ("Source/Game/a.cs", "CHANGELOG.md", "Descriptions/in-game.txt", "Descriptions/workshop.txt"):
            with mock.patch.object(release, "git", lambda *args: f" M {path}\0 M ROADMAP.md\0"):
                self.assertEqual(release.dirty_shipped_paths(), [f" M {path}"])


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
        release.record_pass("aaa", "h1", "1.7.1", False, "log1")
        release.record_pass("aaa", "h1", "1.7.1", True, "log2")
        self.assertEqual({p["expansions"] for p in release.load_passes()}, {False, True})
        release.record_pass("bbb", "h2", "1.7.1", False, "log3")  # a new commit drops the old records
        self.assertEqual([p["commit"] for p in release.load_passes()], ["bbb"])


class Gate(unittest.TestCase):
    """`release.py check`, with a stand-in for the game."""

    LOG = ("2026-12-10 00:00:00.000  INFO [Verse] starting\n"
           f"2026-12-10 00:00:00.000 ERROR [Verse] {release.MARKER_XML}\n"
           f"2026-12-10 00:00:00.000 ERROR [Verse] {release.MARKER_CONFIG}\n")
    MODS_CONFIG = ("<ModsConfigData><activeMods><li>someone.else</li></activeMods>"
                   "<knownExpansions><li>ludeon.rimworld.royalty</li></knownExpansions></ModsConfigData>")

    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.dir)
        for name in ("Mods", "Data", "user/Config"):
            (self.dir / name).mkdir(parents=True)
        self.mods_config = self.dir / "user" / "Config" / "ModsConfig.xml"
        self.mods_config.write_text(self.MODS_CONFIG, encoding="utf-8")
        self.log = self.LOG
        self.mods_in_game = None
        game = types.SimpleNamespace(dir=self.dir, data=self.dir / "Data", mods=self.dir / "Mods",
                                     version="1.7.1 rev1", exe=self.dir / "RimWorld.exe")
        if release.CHECKS.exists():
            release.CHECKS.unlink()
        for name, value in [("locate_game", lambda arg: game),
                            ("game_running", lambda exe: False),
                            ("dirty_shipped_paths", lambda: []),
                            ("version_refusals", lambda version: []),
                            ("subprocess", types.SimpleNamespace(
                                run=self.run_command, Popen=self.start_game,
                                CalledProcessError=subprocess.CalledProcessError)),
                            ("time", types.SimpleNamespace(time=release.time.time, sleep=lambda s: None))]:
            p = mock.patch.object(release, name, value)
            p.start()
            self.addCleanup(p.stop)
        p = mock.patch.object(release.tempfile, "gettempdir", lambda: str(_TMP))  # where check() keeps its logs
        p.start()
        self.addCleanup(p.stop)

    def run_command(self, command, **kwargs):
        if command[0] == "git":
            return subprocess.run(command, **kwargs)
        return types.SimpleNamespace(returncode=0)

    def start_game(self, command, **kwargs):
        self.mods_in_game = [li.text for li in ET.parse(self.mods_config).findall("activeMods/li")]
        (self.dir / "Player.log").write_text(self.log, encoding="utf-8")
        return types.SimpleNamespace(poll=lambda: None, kill=lambda: None, wait=lambda timeout: None)

    def check(self, *args):
        try:
            return release.main(["check", "--user-dir", str(self.dir / "user"), "--settle", "0", "--timeout", "20",
                                 "--log-file", str(self.dir / "Player.log"), *args])
        finally:
            release.remove_link(self.dir / "Mods" / release.LINK_NAME)
            self.assertEqual(self.mods_config.read_text(encoding="utf-8"), self.MODS_CONFIG)

    def test_a_pass_counts(self):
        self.assertEqual(self.check(), 0)
        self.assertEqual(self.mods_in_game, ["ludeon.rimworld", "subitan.antibiotics"])
        self.assertEqual(self.check("--include-expansions"), 0)
        self.assertEqual(self.mods_in_game, ["ludeon.rimworld", "ludeon.rimworld.royalty", "subitan.antibiotics"])
        self.assertEqual([p["expansions"] for p in release.load_passes()], [False, True])

    def test_an_error_fails(self):
        self.log += "2026-12-10 00:00:00.000 ERROR [Verse] oops\n"
        self.assertEqual(self.check(), 1)
        self.assertEqual(release.load_passes(), [])

    def test_a_pass_of_an_unfinished_version_does_not_count(self):
        with mock.patch.object(release, "version_refusals", lambda version: ["not finished"]):
            self.assertEqual(self.check(), 0)
        self.assertEqual(release.load_passes(), [])

    def test_a_pass_of_uncommitted_changes_does_not_count(self):
        with mock.patch.object(release, "dirty_shipped_paths", lambda: [" M Defs/x.xml"]):
            self.assertEqual(self.check("--allow-dirty"), 0)
        self.assertEqual(release.load_passes(), [])


class UploadRefusals(unittest.TestCase):
    """build_refusals() decides whether dist/ may be uploaded; it must accept only the exact
    build of HEAD that passed both gate runs on this game version."""

    def setUp(self):
        if release.CHECKS.exists():
            release.CHECKS.unlink()
        self.info = release.build()
        self.head = self.info["commit"]
        self.dirty = bool(release.dirty_shipped_paths())  # a developer's own uncommitted edits

    def refusals(self):
        r = release.build_refusals(self.head, "1.7.1")
        return [x for x in r if not x.startswith("uncommitted changes")]

    def pass_both(self, build_hash=None):
        for exp in (False, True):
            release.record_pass(self.head, build_hash or self.info["manifest_hash"], "1.7.1", exp, "log")

    def test_accepts_the_tested_build(self):
        self.pass_both()
        self.assertEqual(self.refusals(), [])

    def test_needs_both_gate_runs(self):
        release.record_pass(self.head, self.info["manifest_hash"], "1.7.1", False, "log")
        self.assertEqual(len(self.refusals()), 1)

    def test_refuses_a_pass_for_another_build_or_game_version(self):
        self.pass_both(build_hash="something-else")
        self.assertEqual(len(self.refusals()), 2)
        if release.CHECKS.exists():
            release.CHECKS.unlink()
        self.pass_both()
        self.assertEqual(len(release.build_refusals(self.head, "1.7.2")) - self.dirty, 2)

    def test_refuses_a_dist_changed_after_the_build(self):
        self.pass_both()
        (release.DIST / "Defs" / "stray.xml").write_text("<Defs/>", encoding="utf-8")
        self.assertTrue(any("dist/ changed" in r and "added Defs/stray.xml" in r for r in self.refusals()))

    def test_refuses_an_edited_file(self):
        self.pass_both()
        with open(release.DIST / "About" / "About.xml", "a", encoding="utf-8") as f:
            f.write("\n<!-- edited -->\n")
        self.assertTrue(any("changed About/About.xml" in r for r in self.refusals()))

    def test_refuses_another_commit(self):
        self.pass_both()
        self.assertTrue(any("not a build of HEAD" in r for r in release.build_refusals("0" * 40, "1.7.1")))


class TagRule(unittest.TestCase):
    def test_tooling_only_commits_after_the_tag_are_fine(self):
        # a772b85 changes only tooling after the tag at 9631b95; 559205d ships different files.
        try:
            release.git("cat-file", "-e", "9631b95^{commit}")
        except Exception:
            self.skipTest("history not available (shallow clone)")
        a = release.shipped_blobs("9631b95")
        self.assertIn("About/About.xml", a)
        self.assertEqual(a, release.shipped_blobs("a772b85"))
        self.assertNotEqual(a, release.shipped_blobs("559205d"))


    def test_code_changes_are_not_fine(self):
        self.assertIn("Source/Game/ResistanceTracker.cs", release.shipped_blobs("HEAD"))


class ChangeNote(unittest.TestCase):
    TEXT = ("# Changelog\n\nIntro.\n\n## 0.1.20\n\n- wrong\n\n## v0.1.2 (2026-12-09)\n\n"
            "- **Added** `x`, see [the docs](https://example.com), and\n  a wrapped line.\n* Second.\n\n"
            "## 0.1.1\n\n- older\n\n## 0.1.0\n\n")

    def test_section_becomes_plain_text(self):
        want = "- Added x, see the docs, and a wrapped line.\n- Second."
        self.assertEqual(release.changelog_section(self.TEXT, "0.1.2"), want)
        self.assertEqual(release.changelog_section(self.TEXT.replace("\n", "\r\n"), "0.1.2"), want)

    def test_missing_or_empty_section(self):
        self.assertIsNone(release.changelog_section(self.TEXT, "0.1"))
        self.assertIsNone(release.changelog_section(self.TEXT, "0.1.0"))
        self.assertIsNone(release.changelog_section("", "0.1.2"))

    def test_newest_entry_fits(self):
        # Not Version.txt's entry: main's version is ahead of the changelog until it has changes for
        # players. `release.py upload` refuses a version without an entry.
        text = (release.REPO / "CHANGELOG.md").read_text(encoding="utf-8")
        version = re.search(r"^## v?(\S+)", text, re.M).group(1)
        changes = release.changelog_section(text, version)
        self.assertTrue(changes, f"CHANGELOG.md's '## {version}' section is empty")
        # Room for the title and the link.
        self.assertLess(len(changes.encode("utf-8")), release.CHANGE_NOTE_MAX - 500)


class Descriptions(unittest.TestCase):
    """The descriptions players see, which say the version and what's new in it."""

    CHANGELOG = "# Changelog\n\n## 0.4.0\n\n- New & better.\n- Cheaper.\n\n## 0.3.0\n\n- Old.\n"

    def render(self, template, version, changelog=CHANGELOG):
        return release.render_description(template, version, changelog, bbcode=False)

    def test_says_the_version_and_the_changes(self):
        self.assertEqual(self.render("Version {version}\n\nHello.\n\n{changes}\n", "0.4.0"),
                         "Version 0.4.0\n\nHello.\n\nNew in 0.4.0:\n- New & better.\n- Cheaper.")

    def test_a_version_that_is_not_out_yet(self):
        self.assertEqual(self.render("Version {version}\n\n{changes}\n", "0.4.0-dev"),
                         "Version 0.4.0-dev (not released yet)\n\nNew in 0.4.0:\n- New & better.\n- Cheaper.")

    def test_no_changes_yet(self):
        self.assertEqual(self.render("Version {version}\n\n{changes}\n\nBye.\n", "0.5.0-dev"),
                         "Version 0.5.0-dev (not released yet)\n\nBye.")

    def test_bbcode(self):
        text = release.render_description("{changes}", "0.4.0", self.CHANGELOG, bbcode=True)
        self.assertEqual(text, "[h2]New in 0.4.0[/h2]\n[list]\n[*]New & better.\n[*]Cheaper.\n[/list]")

    def test_templates_must_say_the_version_and_the_changes(self):
        for template in ("Version {version}", "{changes}"):
            with self.assertRaises(release.Fail):
                release.check_template("x.txt", template)
        release.check_template("x.txt", "{version} {changes}")

    def test_about_is_filled_in_and_the_rest_is_kept(self):
        about = ("<M>\r\n    <name>N</name>\r\n    <description>old\r\ntext</description>\r\n"
                 "    <modVersion>0.1</modVersion>\r\n    <author>A</author>\r\n</M>")
        want = ("<M>\r\n    <name>N</name>\r\n    <description>a &amp; b\r\n\r\nc</description>\r\n"
                "    <modVersion>0.4.0</modVersion>\r\n    <author>A</author>\r\n</M>")
        self.assertEqual(release.fill_about(about, "0.4.0", "a & b\n\nc"), want)
        self.assertEqual(release.fill_about(want, "0.4.0", "a & b\n\nc"), want)

    def test_about_without_the_fields_fails(self):
        with self.assertRaises(release.Fail):
            release.fill_about("<M><description>x</description></M>", "0.4.0", "x")

    def test_up_to_date(self):
        self.assertEqual(release.about_text(), release.ABOUT.read_bytes().decode("utf-8"),
                         "run `release.py describe`")
        text = release.workshop_description(release.read_text)
        self.assertIn(release.mod_version(), text)
        self.assertNotIn("{", text)
        self.assertLess(len(text.encode("utf-8")), release.DESCRIPTION_MAX)

    def test_describe_updates_about(self):
        about = _TMP / "About.xml"
        about.write_bytes(release.ABOUT.read_bytes().replace(b"</modVersion>", b"9</modVersion>"))
        with mock.patch.object(release, "ABOUT", about):
            self.assertEqual(release.main(["describe"]), 0)
        self.assertEqual(about.read_bytes(), release.ABOUT.read_bytes())

    def test_describe_shows_the_workshop_description(self):
        about = _TMP / "About.xml"
        about.write_bytes(release.ABOUT.read_bytes())
        out = io.StringIO()
        with mock.patch.object(release, "ABOUT", about), contextlib.redirect_stdout(out):
            release.main(["describe"])
        self.assertIn(release.workshop_description(release.read_text), out.getvalue())

    def test_an_outdated_description_is_refused(self):
        self.assertEqual(release.description_refusals(), [])
        about = _TMP / "About.xml"
        about.write_bytes(release.ABOUT.read_bytes().replace(b"</modVersion>", b"9</modVersion>"))
        with mock.patch.object(release, "ABOUT", about):
            self.assertEqual(len(release.description_refusals()), 1)

    def test_only_finished_versions_are_uploaded(self):
        self.assertEqual(release.version_refusals("0.4.0"), [])
        self.assertEqual(len(release.version_refusals("0.4.0-dev")), 1)


class WorkshopTags(unittest.TestCase):
    def test_tags_like_the_game(self):
        self.assertEqual(release.workshop_tags(["1.4", "1.6.4000", "1.6", "1.7"]), ["Mod", "1.4", "1.6", "1.7"])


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
        self.assertIsNotNone(url)
        self.assertRegex(url, r"^https://github\.com/[^/]+/[^/]+$")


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
