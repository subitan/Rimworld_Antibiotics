#!/usr/bin/env python3
"""Run the tests in Source/PlayTests inside RimWorld 1.7, on a new colony.

    py -3 scripts/playtest.py        (Windows)
    python3 scripts/playtest.py      (macOS)

Builds the working tree's DLLs, points Mods/Antibiotics at the checkout (dev mode), and starts the
game with only Core, this mod and its tests (and the expansions you own, with --include-expansions).
The game gets a save folder of its own, so your saves, settings and mod list aren't touched, but its
log (Player.log) is replaced. Close RimWorld first.
"""

import argparse
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import release

TEST_MOD_ID = "subitan.antibiotics.playtests"
TEST_LINK_NAME = "AntibioticsPlayTests"
TEST_TARGET = "//Source/PlayTests:playtests"

# In the order they came out, which is the order the game loads them in.
EXPANSIONS = [f"ludeon.rimworld.{name}" for name in ("royalty", "ideology", "biotech", "anomaly", "odyssey")]

ABOUT_XML = f"""<?xml version="1.0" encoding="utf-8"?>
<ModMetaData>
    <name>Antibiotics play tests</name>
    <author>Subitan</author>
    <packageId>{TEST_MOD_ID}</packageId>
    <supportedVersions><li>1.7</li></supportedVersions>
</ModMetaData>
"""

PREFS_XML = """<?xml version="1.0" encoding="utf-8"?>
<PrefsData>
    <volumeMaster>0</volumeMaster>
    <screenWidth>1280</screenWidth>
    <screenHeight>720</screenHeight>
    <fullscreen>False</fullscreen>
    <runInBackground>True</runInBackground>
    <devMode>True</devMode>
</PrefsData>
"""


def expansions(data):
    """The ids of the expansions in the game's Data folder, in the order the game loads them."""
    ids = [release.package_id(d) for d in sorted(data.iterdir())
           if d.name != "Core" and (d / "About" / "About.xml").is_file()]
    return sorted(ids, key=lambda i: EXPANSIONS.index(i) if i in EXPANSIONS else len(EXPANSIONS))


def mods_config(version, mods, known):
    """The text of a ModsConfig.xml. `known` names every installed expansion: the game turns on any
    that isn't listed as known, whether or not it's in `mods`."""
    def items(ids):
        return "".join(f"<li>{i}</li>" for i in ids)
    return (f'<?xml version="1.0" encoding="utf-8"?>\n<ModsConfigData><version>{version}</version>'
            f"<activeMods>{items(mods)}</activeMods>"
            f"<knownExpansions>{items(known)}</knownExpansions></ModsConfigData>\n")


def loaded_mods(log):
    """The ids of the mods the new game started with, in lower case. Empty if the log doesn't say."""
    m = re.search(r"Initializing new game with mods:\s*?^((?:^  - .*\n?)*)", log, re.MULTILINE)
    return [line.strip()[2:].lower() for line in m.group(1).splitlines()] if m else []


def problems(results, log, mods):
    """Why a run didn't pass, given the text of its results file and of the game's log, and the ids
    of the mods it should have had."""
    lines = results.splitlines()
    found = [line for line in lines if line.startswith("FAIL")]
    if "DONE" not in lines:
        found.append("the tests didn't finish")
    elif not any(line.startswith(("PASS", "FAIL")) for line in lines):
        found.append("no tests ran")
    if loaded_mods(log) != [m.lower() for m in mods]:
        found.append(f"the game should have loaded {mods}, but the log says {loaded_mods(log)}")
    found += [e["text"] for e in release.parse_log(log) if
              (e["level"] == "ERROR" and (e["category"] == "Verse" or "antibiotics" in e["text"].lower())) or
              (e["level"] != "INFO" and "antibiotics" in e["head"].lower())]
    return found


def make_test_mod(folder):
    (folder / "About").mkdir(parents=True)
    (folder / "About" / "About.xml").write_text(ABOUT_XML, encoding="utf-8")
    release.bazel("build", TEST_TARGET)
    execroot = Path(release.bazel("info", "execution_root").strip())
    outputs = release.bazel("cquery", "--output=files", TEST_TARGET).splitlines()
    (folder / "Assemblies").mkdir()
    for dll in [f for f in outputs if f.endswith(".dll")]:
        shutil.copyfile(execroot / dll, folder / "Assemblies" / Path(dll).name)


def run(args):
    game = release.locate_game(args.game_dir)
    if not game.exe:
        raise release.Fail(f"no game executable found in {game.dir} (pass --game-dir)")
    if release.game_running(game.exe):
        raise release.Fail("RimWorld is running. Close it and run this again.")

    work = Path(tempfile.mkdtemp(prefix="antibiotics-playtest-"))
    try:
        run_in(work, game, args.timeout, args.include_expansions)
    finally:
        shutil.rmtree(work, ignore_errors=True)
    print("PASS")


def run_in(work, game, timeout, include_expansions):
    data = work / "data"
    if "=" in str(data):
        # The game would ignore -savedatafolder, and use the player's own folder.
        raise release.Fail(f"the temporary folder's path can't have = in it: {data}")

    release.step("Build")
    make_test_mod(work / "mod")
    release.build_assemblies(release.REPO, from_worktree=True)
    release.set_link(game.mods, "dev")

    installed = expansions(game.data)
    mods = ["ludeon.rimworld", *(installed if include_expansions else []), release.our_package_id(), TEST_MOD_ID]
    (data / "Config").mkdir(parents=True)
    (data / "Config" / "Prefs.xml").write_text(PREFS_XML, encoding="utf-8")
    (data / "Config" / "ModsConfig.xml").write_text(mods_config(game.version, mods, installed), encoding="utf-8")
    results_file = data / "playtest-results.txt"
    logs = release.log_candidates(data, None) + release.log_candidates(release.user_dir(None), None)

    release.step("Run RimWorld")
    link = game.mods / TEST_LINK_NAME
    if release.is_link(link):
        release.remove_link(link)
    release.make_link(work / "mod", link)
    started = time.time()
    proc = None
    closed = True
    try:
        proc = subprocess.Popen([str(game.exe), "-quicktest", f"-savedatafolder={data}"], cwd=str(game.dir))
        try:
            proc.wait(timeout)  # The tests close the game when they're done.
        except subprocess.TimeoutExpired:
            closed = False
    finally:
        try:
            if proc and proc.poll() is None:
                proc.kill()
                proc.wait(30)
        finally:
            release.remove_link(link)
    print(f"  ran for {time.time() - started:.0f} s")

    log = max((p for p in logs if p.is_file() and p.stat().st_mtime >= started), default=None,
              key=lambda p: p.stat().st_mtime)
    if not log:
        raise release.Fail("the game wrote no log in the expected places: " + ", ".join(map(str, logs)))
    print(f"  log: {log}")
    results = results_file.read_text(encoding="utf-8") if results_file.is_file() else ""

    release.step("Results")
    print("".join(f"  {line}\n" for line in results.splitlines()), end="")
    found = problems(results, log.read_text(encoding="utf-8", errors="replace"), mods)
    if not closed:
        found.append(f"RimWorld was still running after {timeout} s")
    if found:
        raise release.Fail("\n  ".join(["the play tests didn't pass:"] + found))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--game-dir", help="the RimWorld folder (default: found in your Steam libraries)")
    ap.add_argument("--include-expansions", action="store_true", help="also turn on the official expansions")
    ap.add_argument("--timeout", type=int, default=300, help="seconds to wait for the tests (default 300)")
    args = ap.parse_args()
    try:
        run(args)
    except release.Fail as e:
        sys.stdout.flush()
        print(f"FAIL: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
