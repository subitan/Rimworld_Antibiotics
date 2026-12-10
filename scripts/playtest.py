#!/usr/bin/env python3
"""Run the tests in Source/PlayTests inside RimWorld 1.7, on a new colony.

    py -3 scripts/playtest.py        (Windows)
    python3 scripts/playtest.py      (macOS)

Builds the working tree's DLLs, points Mods/Antibiotics at the checkout (dev mode), and starts the
game with only Core, this mod and its tests. The game gets a save folder of its own, so your saves,
settings and mod list aren't touched. Close RimWorld first.
"""

import argparse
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


def mods_config(version, mods):
    items = "".join(f"<li>{m}</li>" for m in mods)
    return (f'<?xml version="1.0" encoding="utf-8"?>\n<ModsConfigData><version>{version}</version>'
            f"<activeMods>{items}</activeMods></ModsConfigData>\n")


def problems(results, log):
    """Why a run didn't pass, given the text of its results file and of the game's log."""
    lines = results.splitlines()
    found = [line for line in lines if line.startswith("FAIL")]
    if "DONE" not in lines:
        found.append("the tests didn't finish")
    elif not any(line.startswith(("PASS", "FAIL")) for line in lines):
        found.append("no tests ran")
    found += [e["text"] for e in release.parse_log(log) if e["level"] == "ERROR" and e["category"] == "Verse"]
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

    release.step("Build")
    work = Path(tempfile.mkdtemp(prefix="antibiotics-playtest-"))
    make_test_mod(work / "mod")
    release.build_assemblies(release.REPO, from_worktree=True)
    release.set_link(game.mods, "dev")

    data = work / "data"
    (data / "Config").mkdir(parents=True)
    (data / "Config" / "Prefs.xml").write_text(PREFS_XML, encoding="utf-8")
    (data / "Config" / "ModsConfig.xml").write_text(
        mods_config(game.version, ["ludeon.rimworld", release.our_package_id(), TEST_MOD_ID]), encoding="utf-8")
    results_file = data / "playtest-results.txt"
    logs = release.log_candidates(data, None) + release.log_candidates(release.user_dir(None), None)

    release.step("Run RimWorld")
    link = game.mods / TEST_LINK_NAME
    if release.is_link(link):
        release.remove_link(link)
    release.make_link(work / "mod", link)
    proc = None
    try:
        started = time.time()
        proc = subprocess.Popen([str(game.exe), "-quicktest", f"-savedatafolder={data}"], cwd=str(game.dir))
        while time.time() - started < args.timeout:
            time.sleep(2)
            if results_file.is_file() and "DONE" in results_file.read_text(encoding="utf-8"):
                break
            if proc.poll() is not None:
                print(f"  RimWorld exited (code {proc.returncode})")
                break
        print(f"  ran for {time.time() - started:.0f} s")
    finally:
        if proc and proc.poll() is None:
            proc.kill()
            proc.wait(30)
        release.remove_link(link)

    log = max((p for p in logs if p.is_file() and p.stat().st_mtime >= started), default=None,
              key=lambda p: p.stat().st_mtime)
    if not log:
        raise release.Fail("the game wrote no log in the expected places: " + ", ".join(map(str, logs)))
    print(f"  log: {log}")
    results = results_file.read_text(encoding="utf-8") if results_file.is_file() else ""

    release.step("Results")
    print("".join(f"  {line}\n" for line in results.splitlines()), end="")
    found = problems(results, log.read_text(encoding="utf-8", errors="replace"))
    if found:
        raise release.Fail("\n  ".join(["the play tests didn't pass:"] + found))
    shutil.rmtree(work)
    print("PASS")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--game-dir", help="the RimWorld folder (default: found in your Steam libraries)")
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
