#!/usr/bin/env python3
"""Build, link and release-check this RimWorld mod. Works on Windows and macOS; needs only
Python 3.9+ (the version macOS ships), git, and Bazel (on the PATH, or named by BAZEL).

The game sees this mod through one link in its Mods folder, Mods/Antibiotics: a junction on
Windows, a symlink on macOS. It points at one of two places:

  dev mode      the git checkout, so the game loads your working tree as it is
  release mode  dist/, a build that holds only the files that ship

Commands:

  release.py link dev        point Mods/Antibiotics at the checkout (the normal state)
  release.py link release    point it at dist/ (build first)
  release.py link status     show where it points and what dist/ was built from
  release.py link off        remove the link
  release.py build           copy the shipped files of HEAD into dist/, and build the mod's DLLs
  release.py assemblies      rebuild the checkout's DLLs, for dev mode, after changing the code
  release.py describe        put the version and its changes into the mod's in-game description,
                             and show the Workshop's
  release.py upload          upload dist/ to the Workshop through the running Steam client
  release.py check           the release gate: build HEAD, switch to release mode, load the
                             game with only Core (or Core and the expansions with
                             --include-expansions) and this mod, and fail on load errors

The game, its Mods folder and its user-data folder are found automatically (Steam libraries on
Windows and macOS). Override them with --game-dir, --mods-dir, --user-dir and --log-file, or
set RIMWORLD_DIR. RELEASE.md describes the release process.
"""

import argparse
import difflib
import hashlib
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tarfile
import tempfile
import time
import xml.etree.ElementTree as ET
from datetime import datetime
from pathlib import Path
from xml.sax.saxutils import escape

REPO = Path(__file__).resolve().parent.parent
DIST = REPO / "dist"
BUILD_INFO = REPO / "dist.build.json"
CHECKS = REPO / "dist.checks.json"  # clean gate passes for the current HEAD
LINK_NAME = "Antibiotics"

ABOUT = REPO / "About" / "About.xml"
# The descriptions players see: {version} and {changes} stand for the mod's version, and what's
# new in it.
IN_GAME_TEMPLATE = "Descriptions/in-game.txt"
WORKSHOP_TEMPLATE = "Descriptions/workshop.txt"
DESCRIPTION_FILES = {IN_GAME_TEMPLATE, WORKSHOP_TEMPLATE, "CHANGELOG.md"}

# What ships: these top-level folders and files, version folders such as 1.6/, and any folder
# LoadFolders.xml names. Everything else in the repo (scripts, docs, CI, .git) stays out.
SHIPPED_DIRS = {"About", "Assemblies", "Defs", "Languages", "News", "Patches", "Sounds", "Textures"}
SHIPPED_FILES = {"LICENSE", "LICENSE.md", "LoadFolders.xml", "README.md", "Version.txt"}
# The DLLs aren't in git: they're built from this code, into these folders, by these Bazel targets.
CODE_FILES = {".bazelrc", ".bazelversion", "MODULE.bazel", "MODULE.bazel.lock",
              "paket.dependencies", "paket.lock"}
ASSEMBLIES = {
    "1.4/Assemblies": ["//Source/Core:core_net472", "//Source/Game:game_1.4"],
    "1.5/Assemblies": ["//Source/Core:core_net472", "//Source/Game:game_1.5"],
    "1.6/Assemblies": ["//Source/Core:core_net472", "//Source/Game:game_1.6"],
    "1.7/Assemblies": ["//Source/Core:core_net10.0", "//Source/Game:game_1.7"],
}
VERSION_DIR = re.compile(r"^\d+\.\d+$")

MARKER_FILE = "zz_ReleaseCheckMarker.xml"
MARKER_XML = "ReleaseCheckMarkerXml"
MARKER_CONFIG = "ReleaseCheckMarkerConfig"

IS_WINDOWS = os.name == "nt"
IS_MAC = sys.platform == "darwin"


class Fail(Exception):
    pass


def step(msg):
    print(f"== {msg}", flush=True)


def git(*args, binary=False):
    out = subprocess.run(["git", "-C", str(REPO), *args], check=True, capture_output=True)
    return out.stdout if binary else out.stdout.decode("utf-8")


# --- what ships -----------------------------------------------------------------------------

def load_folder_dirs(text):
    """Top-level folders named in a LoadFolders.xml."""
    if not text:
        return set()
    try:
        root = ET.fromstring(text)
    except ET.ParseError as e:
        raise Fail(f"LoadFolders.xml does not parse: {e}")
    dirs = set()
    for li in root.iter("li"):
        top = (li.text or "").strip().strip("/\\").replace("\\", "/").split("/")[0]
        if top and top != ".":
            dirs.add(top)
    return dirs


def is_shipped(path, extra_dirs):
    parts = path.split("/")
    top = parts[0]
    if parts[-1] == MARKER_FILE:
        return False
    if len(parts) == 1:
        return top in SHIPPED_FILES
    return top in SHIPPED_DIRS or top in extra_dirs or bool(VERSION_DIR.match(top))


def is_code(path):
    """Whether the mod's DLLs depend on this file."""
    tests = ("Source/Core.Tests/", "Source/PlayTests/")
    return path in CODE_FILES or (path.startswith("Source/") and not path.startswith(tests))


def shipped_paths(rev=None):
    """Shipped files at a commit, or in the working tree (tracked and untracked, not ignored)."""
    if rev:
        names = git("ls-tree", "-r", "-z", "--name-only", rev).split("\0")
        try:
            lf = git("show", f"{rev}:LoadFolders.xml")
        except subprocess.CalledProcessError:
            lf = ""
    else:
        names = git("ls-files", "-z", "--cached", "--others", "--exclude-standard").split("\0")
        names = [n for n in names if n and (REPO / n).is_file()]
        lf_path = REPO / "LoadFolders.xml"
        lf = lf_path.read_text(encoding="utf-8") if lf_path.is_file() else ""
    extra = load_folder_dirs(lf)
    return sorted({n for n in names if n and is_shipped(n, extra)})


def dirty_paths(wanted):
    """Uncommitted changes to the paths that wanted() accepts."""
    out = git("status", "--porcelain", "-z", "--untracked-files=all")
    dirty = []
    entries = out.split("\0")
    i = 0
    while i < len(entries):
        e = entries[i]
        i += 1
        if not e:
            continue
        code, path = e[:2], e[3:]
        paths = [path]
        if "R" in code or "C" in code:  # renames and copies carry the old path as the next entry
            paths.append(entries[i])
            i += 1
        dirty += [f"{code} {p}" for p in paths if wanted(p)]
    return dirty


def dirty_shipped_paths():
    """Uncommitted changes to the shipped files, or to the code or descriptions they're made from."""
    extra = load_folder_dirs((REPO / "LoadFolders.xml").read_text(encoding="utf-8")
                             if (REPO / "LoadFolders.xml").is_file() else "")
    return dirty_paths(lambda path: is_shipped(path, extra) or is_code(path) or path in DESCRIPTION_FILES)


# --- build ----------------------------------------------------------------------------------

def _rmtree(path):
    def retry_writable(func, p, _exc):  # read-only files (e.g. from git on Windows)
        os.chmod(p, stat.S_IWRITE)
        func(p)
    if sys.version_info >= (3, 12):
        shutil.rmtree(path, onexc=retry_writable)
    else:
        shutil.rmtree(path, onerror=retry_writable)


def dist_manifest():
    """{relative path: sha256} of every file now in dist/, so later steps can tell whether
    dist/ still holds exactly what was built and tested."""
    out = {}
    for p in sorted(DIST.rglob("*")):
        if p.is_file():
            out[p.relative_to(DIST).as_posix()] = hashlib.sha256(p.read_bytes()).hexdigest()
    return out


def manifest_hash(manifest):
    return hashlib.sha256(json.dumps(manifest, sort_keys=True).encode("utf-8")).hexdigest()


def manifest_changes(expected, actual):
    changes = [f"added {p}" for p in sorted(set(actual) - set(expected))]
    changes += [f"removed {p}" for p in sorted(set(expected) - set(actual))]
    changes += [f"changed {p}" for p in sorted(set(expected) & set(actual)) if expected[p] != actual[p]]
    return changes


def bazel(*args):
    """Run Bazel in the checkout, and return what it prints to stdout."""
    exe = os.environ.get("BAZEL") or shutil.which("bazel") or shutil.which("bazelisk")
    if not exe:
        raise Fail("Bazel not found. Install Bazelisk as `bazel`, or set BAZEL to its path.")
    try:
        r = subprocess.run([exe, *args], cwd=str(REPO), stdout=subprocess.PIPE)
    except OSError as e:
        raise Fail(f"could not run {exe}: {e}")
    if r.returncode != 0:
        raise Fail(f"`bazel {args[0]}` failed (see above)")
    return r.stdout.decode("utf-8")


def compile_assemblies(from_worktree=False):
    """Build the mod's DLLs, and return where Bazel put them: {folder they ship in: [paths]}. Bazel
    builds the working tree, so unless that's what's wanted, refuse if its code differs from HEAD's."""
    if not from_worktree:
        dirty = dirty_paths(is_code)
        if dirty:
            raise Fail("uncommitted changes to the mod's code:\n  " + "\n  ".join(dirty))
    opt = "--compilation_mode=opt"
    bazel("build", opt, *[t for targets in ASSEMBLIES.values() for t in targets])
    execroot = Path(bazel("info", opt, "execution_root").strip())
    built = {}
    for folder, targets in ASSEMBLIES.items():
        outputs = bazel("cquery", opt, "--output=files", " + ".join(targets)).splitlines()
        dlls = [execroot / f for f in outputs if f.endswith(".dll")]
        if len(dlls) != len(targets):
            raise Fail(f"expected {len(targets)} DLLs for {folder}, but Bazel made {len(dlls)}")
        built[folder] = dlls
    return built


def copy_assemblies(built, dest):
    """Replace the DLLs in dest with the ones compile_assemblies() built."""
    for folder, dlls in built.items():
        out = dest / folder
        try:
            if out.exists():
                _rmtree(out)
            out.mkdir(parents=True)
            for dll in dlls:
                shutil.copyfile(dll, out / dll.name)
        except OSError as e:
            raise Fail(f"could not replace the DLLs in {out}; close RimWorld if it's running ({e})")


def build_assemblies(dest, from_worktree=False):
    """Build the mod's DLLs into dest. See compile_assemblies() for from_worktree."""
    copy_assemblies(compile_assemblies(from_worktree), dest)


def build(from_worktree=False):
    """Fill dist/ with the shipped files of HEAD (or of the working tree, for test runs), and the
    DLLs built from its code."""
    if is_link(DIST):
        raise Fail(f"{DIST} is a link; refusing to build into it")
    head = git("rev-parse", "HEAD").strip()
    files = shipped_paths(None if from_worktree else "HEAD")
    if "About/About.xml" not in files:
        raise Fail("About/About.xml is not in the build")
    assemblies = compile_assemblies(from_worktree)  # before dist/ is wiped, as this can fail
    if BUILD_INFO.exists():  # so a build that fails partway is never described as a good one
        BUILD_INFO.unlink()
    if DIST.exists():
        _rmtree(DIST)
    DIST.mkdir()
    if from_worktree:
        for name in files:
            dest = DIST / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(REPO / name, dest)
    else:
        tops = sorted({n.split("/")[0] for n in files})
        data = git("archive", "--format=tar", "HEAD", "--", *tops, binary=True)
        wanted = set(files)
        with tempfile.TemporaryFile() as tmp:
            tmp.write(data)
            tmp.seek(0)
            with tarfile.open(fileobj=tmp) as tar:
                members = [m for m in tar.getmembers() if m.isfile() and m.name in wanted]
                if len(members) != len(wanted):
                    missing = sorted(wanted - {m.name for m in members})
                    raise Fail("these shipped paths are not regular files (symlinks?): " + ", ".join(missing))
                if hasattr(tarfile, "data_filter"):
                    tar.extractall(DIST, members=members, filter="data")
                else:
                    tar.extractall(DIST, members=members)
    copy_assemblies(assemblies, DIST)
    manifest = dist_manifest()
    info = {"commit": head, "worktree": from_worktree, "files": len(manifest),
            "built": datetime.now().isoformat(timespec="seconds"),
            "manifest_hash": manifest_hash(manifest), "manifest": manifest}
    BUILD_INFO.write_text(json.dumps(info, indent=2) + "\n", encoding="utf-8")
    src = "working tree" if from_worktree else f"HEAD {head[:7]}"
    print(f"  built {len(manifest)} files from {src} into {DIST}")
    return info


# --- link -----------------------------------------------------------------------------------

def is_junction(p):
    if hasattr(os.path, "isjunction"):
        return os.path.isjunction(p)
    try:
        st = os.lstat(p)
    except OSError:
        return False
    return getattr(st, "st_reparse_tag", None) == getattr(stat, "IO_REPARSE_TAG_MOUNT_POINT", -1)


def is_link(p):
    return os.path.islink(p) or is_junction(p)


def link_target(p):
    t = os.readlink(p)
    if t.startswith("\\\\?\\"):
        t = t[4:]
    t = Path(t)
    if not t.is_absolute():
        t = Path(p).parent / t
    return Path(os.path.abspath(t))


def same_path(a, b):
    return os.path.normcase(os.path.abspath(a)) == os.path.normcase(os.path.abspath(b))


def remove_link(p):
    """Remove the link itself, never what it points at."""
    if not is_link(p):
        raise Fail(f"{p} is not a link; not removing it")
    if is_junction(p) or (IS_WINDOWS and os.path.isdir(p)):
        os.rmdir(p)  # removes a junction or directory symlink, not the target's contents
    else:
        os.unlink(p)


def make_link(target, p):
    try:
        if IS_WINDOWS:
            import _winapi  # junctions need no admin rights or developer mode, unlike symlinks
            _winapi.CreateJunction(str(target), str(p))
        else:
            os.symlink(str(target), str(p), target_is_directory=True)
    except OSError as e:
        raise Fail(f"could not link {p} -> {target}: {e}")


def require_mods_dir(mods_dir):
    if not Path(mods_dir).is_dir():
        raise Fail(f"Mods folder {mods_dir} not found; pass --mods-dir")


def package_id(mod_dir):
    about = Path(mod_dir) / "About" / "About.xml"
    try:
        el = ET.parse(about).getroot().find("packageId")
    except (OSError, ET.ParseError):
        return None
    return el.text.strip().lower() if el is not None and el.text else None


def our_package_id():
    pid = package_id(REPO)
    if not pid:
        raise Fail("no packageId in About/About.xml")
    return pid


def duplicates(mods_dir, link):
    """Other entries in the Mods folder with this mod's packageId. The game loads only one
    copy of a packageId from the Mods folder and logs an error for the rest."""
    pid = our_package_id()
    found = []
    for child in sorted(Path(mods_dir).iterdir()):
        if same_path(child, link) or not child.is_dir():
            continue
        if package_id(child) == pid:
            found.append(child)
    return found


def link_mode(target):
    if same_path(target, REPO):
        return "dev"
    if same_path(target, DIST):
        return "release"
    return "other"


def set_link(mods_dir, mode):
    require_mods_dir(mods_dir)
    link = Path(mods_dir) / LINK_NAME
    target = REPO if mode == "dev" else DIST
    if mode == "release" and not (DIST / "About" / "About.xml").is_file():
        raise Fail("dist/ has no build. Run `release.py build` (or `release.py check`) first.")
    dups = duplicates(mods_dir, link)
    if dups:
        raise Fail("other copies of this mod are in the Mods folder; move them out first:\n  " +
                   "\n  ".join(str(d) for d in dups))
    if os.path.lexists(link):
        if not is_link(link):
            raise Fail(f"{link} is a real folder, not a link. Move it out of the Mods folder first.")
        if same_path(link_target(link), target):
            print(f"  {link} -> {target} ({mode} mode), unchanged")
            return
        remove_link(link)
    make_link(target, link)
    print(f"  {link} -> {target} ({mode} mode)")


def link_status(mods_dir):
    require_mods_dir(mods_dir)
    link = Path(mods_dir) / LINK_NAME
    if not os.path.lexists(link):
        print(f"  {link} does not exist")
    elif not is_link(link):
        print(f"  {link} is a real folder, not a link")
    else:
        t = link_target(link)
        print(f"  {link} -> {t} ({link_mode(t)} mode)")
    if BUILD_INFO.is_file() and (DIST / "About" / "About.xml").is_file():
        info = json.loads(BUILD_INFO.read_text(encoding="utf-8"))
        src = "working tree" if info["worktree"] else info["commit"][:7]
        head = git("rev-parse", "HEAD").strip()
        note = "" if info["commit"] == head and not info["worktree"] else "  (not HEAD)"
        print(f"  dist/: {info['files']} files from {src}, built {info['built']}{note}")
    else:
        print("  dist/: not built")
    for d in duplicates(mods_dir, link):
        print(f"  WARNING: another copy of this mod is in the Mods folder: {d}")


# --- game and user data ---------------------------------------------------------------------

def steam_roots():
    roots = []
    if IS_WINDOWS:
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam") as k:
                roots.append(Path(winreg.QueryValueEx(k, "SteamPath")[0]))
        except OSError:
            pass
        roots.append(Path(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")) / "Steam")
    elif IS_MAC:
        roots.append(Path.home() / "Library" / "Application Support" / "Steam")
    else:
        roots += [Path.home() / ".steam" / "steam", Path.home() / ".local" / "share" / "Steam"]
    libs = []
    for root in roots:
        libs.append(root)
        vdf = root / "steamapps" / "libraryfolders.vdf"
        if vdf.is_file():
            for m in re.finditer(r'"path"\s+"(.+?)"', vdf.read_text(encoding="utf-8", errors="replace")):
                libs.append(Path(m.group(1).replace("\\\\", "\\")))
    seen, out = set(), []
    for lib in libs:
        g = lib / "steamapps" / "common" / "RimWorld"
        key = os.path.normcase(str(g))
        if key not in seen and g.is_dir():
            seen.add(key)
            out.append(g)
    return out


class Game:
    def __init__(self, game_dir):
        self.dir = Path(game_dir)
        apps = sorted(self.dir.glob("*.app"))
        bases = [self.dir] + [b for a in apps for b in (a, a / "Contents" / "Resources")]
        self.base = next((b for b in bases if (b / "Data" / "Core").is_dir()), None)
        if not self.base:
            raise Fail(f"no Data/Core folder under {self.dir}; is this the RimWorld folder?")
        self.data = self.base / "Data"
        self.mods = next((b / "Mods" for b in [self.base] + bases if (b / "Mods").is_dir()), self.base / "Mods")
        vf = next((b / "Version.txt" for b in [self.base] + bases if (b / "Version.txt").is_file()), None)
        self.version = vf.read_text(encoding="utf-8").strip() if vf else "unknown"
        self.exe = None
        if IS_WINDOWS:
            self.exe = next((p for p in (self.dir / "RimWorld.exe", self.dir / "RimWorldWin64.exe") if p.is_file()), None)
        elif IS_MAC:
            for a in apps:
                macos = a / "Contents" / "MacOS"
                exes = sorted(p for p in macos.iterdir() if p.is_file() and os.access(p, os.X_OK)) if macos.is_dir() else []
                if exes:
                    self.exe = exes[0]
                    break
        else:
            self.exe = next((p for p in sorted(self.dir.glob("RimWorld*")) if p.is_file() and os.access(p, os.X_OK)), None)


def locate_game(arg):
    if arg:
        return Game(arg)
    if os.environ.get("RIMWORLD_DIR"):
        return Game(os.environ["RIMWORLD_DIR"])
    found = steam_roots()
    if not found:
        raise Fail("RimWorld not found in any Steam library. Pass --game-dir or set RIMWORLD_DIR.")
    if len(found) > 1:
        print(f"  RimWorld found in {len(found)} places; using {found[0]} (pass --game-dir to choose)")
    return Game(found[0])


def mods_dir_from(args, need_game=False):
    if args.mods_dir and not need_game:
        return Path(args.mods_dir), None
    game = locate_game(args.game_dir)
    return (Path(args.mods_dir) if args.mods_dir else game.mods), game


def user_dir(arg):
    if arg:
        return Path(arg)
    if IS_WINDOWS:
        return Path(os.environ["USERPROFILE"]) / "AppData" / "LocalLow" / "Ludeon Studios" / "RimWorld by Ludeon Studios"
    if IS_MAC:
        return Path.home() / "Library" / "Application Support" / "RimWorld"
    return Path.home() / ".config" / "unity3d" / "Ludeon Studios" / "RimWorld by Ludeon Studios"


def log_candidates(udir, arg):
    if arg:
        return [Path(arg)]
    c = [udir / "Logs" / "Player.log", udir / "Player.log"]
    if IS_MAC:
        c.append(Path.home() / "Library" / "Logs" / "Ludeon Studios" / "RimWorld by Ludeon Studios" / "Player.log")
    return c


def game_running(exe):
    name = exe.name
    if IS_WINDOWS:
        out = subprocess.run(["tasklist", "/FI", f"IMAGENAME eq {name}", "/NH"], capture_output=True, text=True).stdout
        return name.lower() in out.lower()
    return subprocess.run(["pgrep", "-x", name], capture_output=True).returncode == 0


def kill_game(exe):
    if IS_WINDOWS:
        subprocess.run(["taskkill", "/F", "/IM", exe.name], capture_output=True)
    else:
        subprocess.run(["pkill", "-x", exe.name], capture_output=True)


# --- the release gate -----------------------------------------------------------------------

MARKER_DEFS = f"""<?xml version="1.0" encoding="utf-8"?>
<!-- Written by scripts/release.py check and deleted when it finishes. Never commit this file. -->
<Defs>
  <HediffDef>
    <defName>{MARKER_XML}</defName>
    <label>release check marker</label>
    <releaseCheckNoSuchField>1</releaseCheckNoSuchField>
  </HediffDef>
  <ThingDef>
    <defName>{MARKER_CONFIG}</defName>
  </ThingDef>
</Defs>
"""

ENTRY_HEAD = re.compile(r"^\d{4}-\d\d-\d\d \S+\s+(INFO|WARN|ERROR)\s+\[([^\]]+)\]")


def parse_log(text):
    """Group the log into entries: a headline "date time LEVEL [Category] message" plus its
    continuation lines (stack traces)."""
    entries, cur = [], None
    for line in text.splitlines():
        m = ENTRY_HEAD.match(line)
        if m:
            if cur:
                entries.append(cur)
            cur = {"level": m.group(1), "category": m.group(2), "head": line, "text": line}
        elif cur:
            cur["text"] += "\n" + line
    if cur:
        entries.append(cur)
    return entries


def def_names(root):
    names = set()
    for f in (root / "Defs").rglob("*.xml"):
        if f.name == MARKER_FILE:
            continue
        for el in ET.parse(f).getroot().iter("defName"):
            if el.text:
                names.add(el.text.strip())
    return sorted(names)


def check(args):
    game = locate_game(args.game_dir)
    mods = Path(args.mods_dir) if args.mods_dir else game.mods
    udir = user_dir(args.user_dir)
    mods_config = udir / "Config" / "ModsConfig.xml"
    backup = mods_config.with_name(mods_config.name + ".release-check.bak")
    if not game.exe:
        raise Fail(f"no game executable found in {game.dir} (pass --game-dir)")
    if game_running(game.exe):
        raise Fail("RimWorld is running. Close it and run this again.")
    if not mods_config.is_file():
        raise Fail(f"{mods_config} not found (pass --user-dir). Start the game once to create it.")
    if backup.exists():
        raise Fail(f"{backup} exists: a previous run did not finish. Check ModsConfig.xml, then delete the backup.")

    pid = our_package_id()
    mod_version = (REPO / "Version.txt").read_text(encoding="utf-8").strip()
    commit = git("rev-parse", "--short", "HEAD").strip()
    step(f"{pid} {mod_version} ({commit}) on RimWorld {game.version}")

    step("Working tree")
    dirty = dirty_shipped_paths()
    for d in dirty:
        print(f"  {d}")
    if dirty and not args.allow_dirty:
        raise Fail("uncommitted changes to shipped files. Commit, stash or move them (or pass "
                   "--allow-dirty for a test run of the working tree, which cannot qualify a release).")
    if dirty:
        print("  --allow-dirty: building the working tree; this run does not qualify a release.")
    else:
        print("  clean")

    step("Descriptions")
    for refusal in description_refusals():
        raise Fail(refusal)
    print("  up to date")

    step("Build")
    built = build(from_worktree=bool(dirty))

    step("Static checks")
    r = subprocess.run([sys.executable, "-I", str(REPO / "scripts" / "validate_mod.py"),
                        "--mod-root", str(DIST), "--game-data", str(game.data)])
    if r.returncode != 0:
        raise Fail("validate_mod.py reported errors")

    step("Release mode")
    set_link(mods, "release")

    names = def_names(DIST)
    words = [pid, LINK_NAME, REPO.name] + names
    word_re = re.compile("|".join(r"\b" + re.escape(w) + r"\b" for w in words), re.IGNORECASE)
    probe_re = re.compile(f"{MARKER_XML}|{MARKER_CONFIG}")

    marker = DIST / "Defs" / MARKER_FILE
    logs = log_candidates(udir, args.log_file)
    before = {p: (p.stat().st_mtime if p.is_file() else 0) for p in logs}
    proc = None
    ids = []
    marker_left = False

    step("Configure mods")
    shutil.copy2(mods_config, backup)
    try:
        marker.write_text(MARKER_DEFS, encoding="utf-8")
        tree = ET.parse(mods_config)
        root = tree.getroot()
        active = root.find("activeMods")
        for li in list(active):
            active.remove(li)
        ids = ["ludeon.rimworld"]
        if args.include_expansions:
            ids += [li.text.strip() for li in root.findall("knownExpansions/li") if li.text]
        ids.append(pid)
        for i in ids:
            ET.SubElement(active, "li").text = i
        tree.write(mods_config, encoding="utf-8", xml_declaration=True)
        print(f"  active: {', '.join(ids)}")

        step("Start RimWorld")
        started = time.time()
        proc = subprocess.Popen([str(game.exe)], cwd=str(game.dir))
        log, last_size, last_change, ready = None, -1, time.time(), False
        while time.time() - started < args.timeout:
            time.sleep(2)
            if proc.poll() is not None:
                raise Fail(f"RimWorld exited during loading (code {proc.returncode})")
            if not log:
                log = next((p for p in logs if p.is_file() and p.stat().st_mtime > max(before[p], started - 1)), None)
                if not log:
                    continue
                print(f"  log: {log}")
            size = log.stat().st_size
            if size != last_size:
                last_size, last_change = size, time.time()
                continue
            text = log.read_text(encoding="utf-8", errors="replace")
            if MARKER_CONFIG in text and time.time() - last_change >= args.settle:
                ready = True
                break
        if not log:
            raise Fail("the game never wrote a log in the expected places: " + ", ".join(map(str, logs)) +
                       ". Pass --log-file.")
        if not ready:
            raise Fail(f"loading did not reach the end within {args.timeout} s: the config-error marker "
                       f"never appeared in {log}. Either loading is stuck or slow (raise --timeout), or the "
                       f"game loaded another copy of {pid} instead of dist/.")
        text = log.read_text(encoding="utf-8", errors="replace")
        if MARKER_XML not in text:
            raise Fail("the XML-error marker never appeared, so dist/'s Defs may not be the ones the game loaded")
        print(f"  loading finished and the log settled after {time.time() - started:.0f} s")
    finally:
        # Each cleanup step is best effort, so that a failure in one (or a second Ctrl+C during
        # the waits) still leaves ModsConfig.xml restored by the innermost finally.
        try:
            try:
                if proc and proc.poll() is None:
                    proc.kill()
                    proc.wait(30)
                # The game may have relaunched itself through Steam. Nothing else was running at
                # the start, so any RimWorld now is ours; give a relaunch a moment to show up.
                for _ in range(5):
                    if game_running(game.exe):
                        kill_game(game.exe)
                        time.sleep(2)
                        break
                    time.sleep(2)
            except Exception as e:
                print(f"  WARNING: could not stop the game: {e}")
            try:
                if marker.exists():
                    marker.unlink()
            except Exception as e:
                marker_left = True
                print(f"  WARNING: could not remove {marker}: {e}")
        finally:
            shutil.copy2(backup, mods_config)
            backup.unlink()
            print("  ModsConfig.xml restored")
    if marker_left:
        raise Fail(f"the marker file is still in dist/ ({marker}); delete it and run the gate again")

    step("Scan log")
    out_dir = Path(tempfile.gettempdir()) / "rimworld-release-check"
    out_dir.mkdir(exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    kept = out_dir / f"{stamp}-{pid}-{mod_version}-rw{game.version.split(' ')[0]}.log".replace(" ", "_")
    shutil.copy2(log, kept)
    entries = parse_log(kept.read_text(encoding="utf-8", errors="replace"))
    if not any(e["category"] == "Verse" for e in entries):
        raise Fail(f"no [Verse] entries in the log: either the game did not get as far as loading mods, "
                   f"or the log is in a format this script does not read (it reads the 1.7 format). See {kept}")
    probes = [e for e in entries if probe_re.search(e["text"])]
    print(f"  marker lines (expected, ignored): {len(probes)}")
    problems = [e for e in entries if not probe_re.search(e["text"]) and (
        (e["level"] == "ERROR" and e["category"] == "Verse") or
        (e["level"] != "INFO" and word_re.search(e["text"])))]
    verse_warnings = [e for e in entries if e["level"] == "WARN" and e["category"] == "Verse" and e not in problems]

    def head(e):
        h = e["head"]
        return h if len(h) <= 300 else h[:300] + " ..."

    summary = [
        f"mod: {pid} {mod_version} ({commit}){' DIRTY' if dirty else ''}",
        f"game: {game.version}",
        f"mods: {', '.join(ids)}",
        f"log: {kept}",
        f"problems: {len(problems)}",
        *[f"  {head(e)}" for e in problems],
        f"other [Verse] warnings (not about this mod): {len(verse_warnings)}",
        *[f"  {head(e)}" for e in verse_warnings],
    ]
    kept.with_suffix(".summary.txt").write_text("\n".join(summary) + "\n", encoding="utf-8")
    print("\n".join(summary))
    print(f"Mods/{LINK_NAME} now points at dist/ (release mode). Do the spawn test from it, then "
          f"`release.py upload`, then `release.py link dev`.")
    if problems:
        raise Fail("load errors found (see above)")
    if dirty:
        print("PASS (working tree build: not a release qualification)")
    elif version_refusals(mod_version()):
        print("PASS (not a release qualification: " + "".join(version_refusals(mod_version())) + ")")
    else:
        # Record the pass only for what was actually tested: the commit that was built, with
        # dist/ unchanged since, and nothing committed or edited meanwhile.
        if git("rev-parse", "HEAD").strip() != built["commit"] or dirty_shipped_paths():
            raise Fail("HEAD or the shipped files changed while the gate ran; run it again")
        if manifest_hash(dist_manifest()) != built["manifest_hash"]:
            raise Fail("dist/ changed while the gate ran; run it again")
        record_pass(built["commit"], built["manifest_hash"], game.version, args.include_expansions, kept)
        print(f"PASS: {pid} {mod_version} ({commit}) loads cleanly on RimWorld {game.version}")


# --- gate records ---------------------------------------------------------------------------

def load_passes():
    if not CHECKS.is_file():
        return []
    try:
        return json.loads(CHECKS.read_text(encoding="utf-8"))
    except ValueError:
        return []


def record_pass(commit, build_hash, game_version, expansions, log):
    """Remember a clean gate pass, so `upload` can require one for the exact build it uploads."""
    passes = [p for p in load_passes() if p.get("commit") == commit]  # keep only this commit's
    passes.append({"commit": commit, "build": build_hash, "game": game_version,
                   "expansions": bool(expansions), "log": str(log),
                   "time": datetime.now().isoformat(timespec="seconds")})
    CHECKS.write_text(json.dumps(passes, indent=2) + "\n", encoding="utf-8")


# --- versions and descriptions --------------------------------------------------------------

# Steam's limit for a description (k_cchPublishedDocumentDescriptionMax), in bytes.
DESCRIPTION_MAX = 8000
DEV_SUFFIX = "-dev"  # ends the version while it's in development


def mod_version():
    """Such as "0.4.0", or "0.4.0-dev" while that's in development."""
    return read_text("Version.txt").split()[0]


def read_text(path):
    """A file in the checkout, with newlines (LF) for line ends."""
    return (REPO / path).read_text(encoding="utf-8")


def committed_text(path):
    """The same file at HEAD."""
    return git("show", f"HEAD:{path}").replace("\r\n", "\n")


def check_template(path, template):
    for token in ("{version}", "{changes}"):
        if token not in template:
            raise Fail(f"{path} doesn't say where {token} goes")


def render_description(template, version, changelog, bbcode):
    released = version[:-len(DEV_SUFFIX)] if version.endswith(DEV_SUFFIX) else version
    changes = changelog_section(changelog, released) or ""
    if changes and bbcode:
        items = re.sub(r"^- ", "[*]", changes, flags=re.M)
        changes = f"[h2]New in {released}[/h2]\n[list]\n{items}\n[/list]"
    elif changes:
        changes = f"New in {released}:\n{changes}"
    shown = version if version == released else f"{version} (not released yet)"
    text = template.replace("{version}", shown).replace("{changes}", changes)
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def workshop_description(read):
    """The Workshop page's description. `read` is read_text or committed_text."""
    template = read(WORKSHOP_TEMPLATE)
    check_template(WORKSHOP_TEMPLATE, template)
    return render_description(template, read("Version.txt").split()[0], read("CHANGELOG.md"), bbcode=True)


def fill_about(about, version, description):
    """The text of an About.xml with this version and description put in."""
    eol = "\r\n" if "\r\n" in about else "\n"
    for field, value in (("modVersion", version), ("description", description)):
        value = escape(value).replace("\n", eol)
        about, n = re.subn(rf"<{field}>.*?</{field}>", lambda m: f"<{field}>{value}</{field}>", about, flags=re.S)
        if n != 1:
            raise Fail(f"About.xml should have one <{field}>, but has {n}")
    return about


def about_text():
    """What About.xml should hold."""
    template = read_text(IN_GAME_TEMPLATE)
    check_template(IN_GAME_TEMPLATE, template)
    version = mod_version()
    description = render_description(template, version, read_text("CHANGELOG.md"), bbcode=False)
    return fill_about(ABOUT.read_bytes().decode("utf-8"), version, description)


def describe():
    """Update About.xml's version and description, and show the Workshop page's."""
    ABOUT.write_bytes(about_text().encode("utf-8"))
    print(f"  {ABOUT} describes {mod_version()}")
    print("  The Workshop page's description, which `release.py upload` sets:\n")
    print(workshop_description(read_text))


def description_refusals():
    if about_text() != ABOUT.read_bytes().decode("utf-8"):
        return ["About.xml's description is out of date. Run `release.py describe`, and commit it."]
    return []


def version_refusals(version):
    if version.endswith(DEV_SUFFIX):
        return [f"Version.txt says {version}, which is in development; take off {DEV_SUFFIX} to release it"]
    return []


# --- Workshop upload ------------------------------------------------------------------------

def github_url():
    try:
        url = git("remote", "get-url", "origin").strip()
    except subprocess.CalledProcessError:
        return None
    m = re.match(r"^(?:git@github\.com:|https://github\.com/)(.+?)(?:\.git)?$", url)
    return f"https://github.com/{m.group(1)}" if m else None


# Steam's limit for a change note (k_cchPublishedDocumentChangeDescriptionMax), in bytes.
CHANGE_NOTE_MAX = 8000


def changelog_section(text, version):
    """The body of "## <version>" in CHANGELOG.md as plain text, or None if it's missing or empty.
    Plain text, because Markdown doesn't render in a Workshop change note."""
    m = re.search(rf"^##[ \t]+v?{re.escape(version)}(?![\w.])[^\n]*\n(.*?)(?=^##[ \t]|\Z)",
                  text.replace("\r\n", "\n"), re.M | re.S)
    if not m:
        return None
    body = re.sub(r"\n[ \t]+(?![-*\s])", " ", m.group(1))     # join wrapped bullet lines
    body = re.sub(r"^([ \t]*)\*[ \t]", r"\1- ", body, flags=re.M)
    body = re.sub(r"^#+[ \t]*", "", body, flags=re.M)
    body = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", body)
    body = body.replace("**", "").replace("`", "")
    return body.strip() or None


def default_change_note(title, version, tag):
    """The committed changelog's entry for this version, with a link to the full release notes."""
    try:
        text = git("show", "HEAD:CHANGELOG.md")
    except subprocess.CalledProcessError:
        text = ""
    changes = changelog_section(text, version)
    if not changes:
        return None
    gh = github_url()
    link = f"\n\nFull release notes: {gh}/releases/tag/{tag}" if gh else ""
    return f"{title} {version}\n\n{changes}{link}"


def build_refusals(head, game_version):
    """Why dist/ must not be uploaded: anything other than exactly the build of HEAD that passed
    both gate runs on this game version."""
    refusals = []
    if dirty_shipped_paths():
        refusals.append("uncommitted changes to shipped files")
    info = json.loads(BUILD_INFO.read_text(encoding="utf-8")) if BUILD_INFO.is_file() else None
    if not info or "manifest" not in info or not (DIST / "About" / "About.xml").is_file():
        return refusals + ["dist/ is not built; run `release.py check`"]
    if info["commit"] != head or info["worktree"]:
        refusals.append("dist/ is not a build of HEAD; run `release.py check` again")
    changes = manifest_changes(info["manifest"], dist_manifest())
    if changes:
        more = f" (and {len(changes) - 5} more)" if len(changes) > 5 else ""
        refusals.append("dist/ changed since it was built: " + ", ".join(changes[:5]) + more +
                        "; run `release.py check` again")
    passed = {p.get("expansions") for p in load_passes()
              if p.get("commit") == head and p.get("build") == info["manifest_hash"]
              and p.get("game") == game_version}
    for exp, label in ((False, "release.py check"), (True, "release.py check --include-expansions")):
        if exp not in passed:
            refusals.append(f"no passing `{label}` for this build on RimWorld {game_version}")
    return refusals


def shipped_blobs(rev):
    """{path: blob id} of the shipped files at a commit, and of the code they're built from."""
    names = set(shipped_paths(rev))
    out = {}
    for line in git("ls-tree", "-r", rev).splitlines():
        meta, path = line.split("	", 1)
        if path in names or is_code(path):
            out[path] = meta.split()[2]
    return out


def tag_refusals(head, tag):
    """The release tag must exist, be pushed, and point at a commit that ships exactly what HEAD
    ships. Later commits that change only tooling or docs don't matter."""
    try:
        tagged = git("rev-parse", "--verify", "--quiet", f"refs/tags/{tag}^{{commit}}").strip()
    except subprocess.CalledProcessError:
        return [f"no tag {tag} (tag the release first)"]
    refusals = []
    if tagged != head and shipped_blobs(tagged) != shipped_blobs(head):
        refusals.append(f"the shipped files at HEAD differ from those at {tag} ({tagged[:7]})")
    try:
        out = git("ls-remote", "--tags", "origin", f"refs/tags/{tag}", f"refs/tags/{tag}^{{}}")
    except subprocess.CalledProcessError:
        return refusals + [f"could not reach origin to check that {tag} is pushed"]
    if tagged not in out.split():
        refusals.append(f"tag {tag} is not pushed to origin (git push origin {tag})")
    return refusals


def workshop_tags(versions):
    """What the game sends: "Mod", plus each supported version as Major.Minor."""
    tags = ["Mod"]
    for v in versions:
        m = re.match(r"^(\d+)\.(\d+)", v)
        if m and f"{m.group(1)}.{m.group(2)}" not in tags:
            tags.append(f"{m.group(1)}.{m.group(2)}")
    return tags


def upload(args):
    import steam_workshop as sw

    game = locate_game(args.game_dir)
    head = git("rev-parse", "HEAD").strip()
    version = mod_version()
    tag = f"v{version}"

    step("Release state")
    refusals = (version_refusals(version) + description_refusals() + build_refusals(head, game.version)
                + tag_refusals(head, tag))
    info = json.loads(BUILD_INFO.read_text(encoding="utf-8")) if BUILD_INFO.is_file() else None
    if game.exe and game_running(game.exe):
        refusals.append("RimWorld is running; close it first")

    about_root = ET.parse(DIST / "About" / "About.xml").getroot() if (DIST / "About" / "About.xml").is_file() \
        else ET.parse(REPO / "About" / "About.xml").getroot()
    base = DIST if info else REPO
    title = (about_root.findtext("name") or "").strip()
    versions = [li.text.strip() for li in about_root.findall("supportedVersions/li") if li.text]
    tags = workshop_tags(versions)
    preview = base / "About" / "Preview.png"
    id_file = base / "About" / "PublishedFileId.txt"
    file_id = int(id_file.read_text(encoding="utf-8").strip()) if id_file.is_file() else None
    if not file_id:
        refusals.append("no About/PublishedFileId.txt; create the item from the game's Mods menu first")
    if not preview.is_file():
        refusals.append("no About/Preview.png")

    if args.change_note_file:
        note = Path(args.change_note_file).read_text(encoding="utf-8").strip()
    elif args.change_note:
        note = args.change_note
    else:
        note = default_change_note(title, version, tag)
        if note is None:
            refusals.append(f"CHANGELOG.md has no committed entry for {version}; add a '## {version}' section "
                            "(or pass --change-note)")
            note = ""
    if len(note.encode("utf-8")) > CHANGE_NOTE_MAX:
        refusals.append(f"the change note is longer than Steam's limit of {CHANGE_NOTE_MAX} bytes")
    description = workshop_description(committed_text)
    if len(description.encode("utf-8")) >= DESCRIPTION_MAX:
        refusals.append(f"the Workshop description reaches Steam's limit of {DESCRIPTION_MAX} bytes")

    files = [p for p in DIST.rglob("*") if p.is_file()] if DIST.is_dir() else []
    size = sum(p.stat().st_size for p in files)
    print(f"  item:        {file_id}  https://steamcommunity.com/sharedfiles/filedetails/?id={file_id}")
    print(f"  title:       {title}")
    print(f"  tags:        {', '.join(tags)}")
    print(f"  content:     {DIST} ({len(files)} files, {size / 1024:.0f} KB)"
          + (f", built from {info['commit'][:7]}" if info else ""))
    print(f"  preview:     {preview}")
    print("  change note:")
    for line in (note or "(none)").splitlines():
        print(f"    {line}".rstrip())

    step("Steam")
    try:
        lib = sw.find_library(game.dir)
        print(f"  library: {lib}")
        steam = sw.Steam(lib)
    except sw.SteamError as e:
        raise Fail(str(e))
    with steam:
        if not steam.logged_on:
            refusals.append("Steam is not logged on")
        sid = steam.steam_id
        print(f"  logged in as SteamID {sid}")
        if file_id:
            try:
                details = sw.published_file_details(file_id)
                print(f"  item: \"{details.get('title')}\", owner {details.get('creator')}")
                current = details.get("description", "")
                if str(details.get("creator")) != str(sid):
                    refusals.append(f"this Steam account ({sid}) does not own item {file_id} "
                                    f"(owner {details.get('creator')})")
                if int(details.get("consumer_app_id", 0)) != sw.RIMWORLD_APP_ID:
                    refusals.append(f"item {file_id} is not a RimWorld item")
            except Exception as e:  # fail closed: never upload to an item we couldn't verify
                refusals.append(f"could not verify who owns item {file_id}: {e}")
            else:
                diff = list(difflib.unified_diff(current.strip().splitlines(), description.splitlines(),
                                                 "description now on the Workshop", "description to upload",
                                                 lineterm=""))
                for line in diff or ["the description on the Workshop stays the same"]:
                    print(f"    {line}".rstrip())

        if refusals:
            raise Fail("not uploading:\n  " + "\n  ".join(refusals))
        if args.dry_run:
            print("DRY RUN: everything is ready; nothing was uploaded.")
            return
        if not args.yes:
            if not sys.stdin.isatty():
                raise Fail("no terminal to confirm in; pass --yes to upload without a prompt "
                           "(in Git Bash on Windows, run through `winpty`, or use PowerShell)")
            if input(f"Upload {title} {version} to the Workshop? Type 'upload' to confirm: ").strip() != "upload":
                raise Fail("not confirmed; nothing was uploaded")

        step("Upload")
        try:
            result, needs_legal = steam.update_item(
                file_id, title=title, content_dir=DIST, preview=preview, tags=tags,
                change_note=note, description=description)
        except sw.SteamError as e:
            raise Fail(str(e))
        if result != 1:
            raise Fail(f"Steam refused the upload: {sw.describe_result(result)}")
        print(f"DONE: uploaded {title} {version} to https://steamcommunity.com/sharedfiles/filedetails/?id={file_id}")
        if needs_legal:
            print("  Steam says the Workshop legal agreement has not been accepted; the item stays hidden "
                  "until you accept it at https://steamcommunity.com/sharedfiles/workshoplegalagreement")


# --- command line ---------------------------------------------------------------------------

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--game-dir", help="the RimWorld folder (default: found in your Steam libraries)")
    common.add_argument("--mods-dir", help="the game's Mods folder (default: the game's own)")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("link", parents=[common], help="point Mods/Antibiotics at the checkout or dist/")
    p.add_argument("mode", choices=["dev", "release", "status", "off"])

    sub.add_parser("assemblies", help="rebuild the checkout's DLLs, for dev mode")

    sub.add_parser("describe", help="put the version and its changes into the mod's in-game description")

    p = sub.add_parser("build", help="copy the shipped files of HEAD into dist/, and build the DLLs")
    p.add_argument("--worktree", action="store_true",
                   help="build the working tree instead of HEAD (for testing; not for release)")

    p = sub.add_parser("check", parents=[common], help="the release gate (see RELEASE.md)")
    p.add_argument("--include-expansions", action="store_true", help="also activate the official expansions")
    p.add_argument("--allow-dirty", action="store_true", help="test the working tree; cannot qualify a release")
    p.add_argument("--user-dir", help="the game's user-data folder (holds Config/ModsConfig.xml)")
    p.add_argument("--log-file", help="the game's Player.log")
    p.add_argument("--timeout", type=int, default=600, help="seconds to wait for loading (default 600)")
    p.add_argument("--settle", type=int, default=30,
                   help="seconds the log must stay unchanged once loading has finished (default 30)")

    p = sub.add_parser("upload", help="upload dist/ to the Steam Workshop through the running Steam client")
    p.add_argument("--game-dir", help="the RimWorld folder (default: found in your Steam libraries)")
    p.add_argument("--dry-run", action="store_true", help="check everything and show the upload, but don't upload")
    p.add_argument("--yes", action="store_true", help="don't ask for confirmation (for remote or scripted use)")
    p.add_argument("--change-note", help="the Workshop change note (default: this version's entry in CHANGELOG.md)")
    p.add_argument("--change-note-file", help="read the change note from a file")
    args = ap.parse_args(argv)

    try:
        if args.cmd == "build":
            step("Build")
            build(from_worktree=args.worktree)
        elif args.cmd == "assemblies":
            step("Assemblies")
            build_assemblies(REPO, from_worktree=True)
        elif args.cmd == "describe":
            step("Descriptions")
            describe()
        elif args.cmd == "link":
            mods, _ = mods_dir_from(args)
            step(f"Link ({mods})")
            if args.mode == "status":
                link_status(mods)
            elif args.mode == "off":
                link = mods / LINK_NAME
                if os.path.lexists(link):
                    remove_link(link)
                    print(f"  removed {link}")
                else:
                    print(f"  {link} does not exist")
            else:
                if args.mode == "dev":
                    build_assemblies(REPO, from_worktree=True)
                set_link(mods, args.mode)
        elif args.cmd == "check":
            check(args)
        elif args.cmd == "upload":
            upload(args)
    except Fail as e:
        sys.stdout.flush()
        print(f"FAIL: {e}", file=sys.stderr)
        return 1
    except subprocess.CalledProcessError as e:
        print(f"FAIL: {' '.join(map(str, e.cmd))} exited with {e.returncode}: "
              f"{(e.stderr or b'').decode('utf-8', 'replace').strip()}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
